import httpx
from datetime import datetime

BASE_URL = "http://127.0.0.1:8000"

passed = 0
failed = 0
results = []


def test(name, actual, expected):
    global passed, failed

    if actual == expected:
        passed += 1
        status = "PASS"
    else:
        failed += 1
        status = "FAIL"

    results.append((status, name, actual, expected))
    print(f"[{status}] {name} | Expected: {expected}, Got: {actual}")


def main():
    global passed, failed

    print("\n===================================")
    print("       TWIGGY GENIE EVALUATION")
    print("===================================\n")

    with httpx.Client(base_url=BASE_URL, timeout=20) as client:

        # 1. Health check
        r = client.get("/api/health")
        test("API health check", r.status_code, 200)

        # 2. Home endpoint
        r = client.get("/")
        test("Home endpoint", r.status_code, 200)

        # 3. Restaurant search
        r = client.get("/api/restaurants")
        test("Get all restaurants", r.status_code, 200)

        restaurants_data = r.json()
        restaurants = restaurants_data.get("restaurants", [])

        test("Restaurant list is not empty", len(restaurants) > 0, True)

        # 4. City search
        r = client.get("/api/restaurants", params={"city": "Hyderabad"})
        test("Search restaurants by city", r.status_code, 200)

        # 5. Cuisine search
        r = client.get("/api/restaurants", params={"cuisine": "Indian"})
        test("Search restaurants by cuisine", r.status_code, 200)

        # 6. Rating filter
        r = client.get(
            "/api/restaurants",
            params={"min_rating": 4}
        )
        test("Restaurant rating filter", r.status_code, 200)

        # 7. Valid restaurant menu
        r = client.get("/api/restaurants/R001/menu")
        test("Get R001 menu", r.status_code, 200)

        # 8. Invalid restaurant menu
        r = client.get("/api/restaurants/INVALID/menu")
        test("Invalid restaurant returns 404", r.status_code, 404)

        # 9. Create evaluation token
        profile = {
            "diet": "nonveg",
            "allergens": [],
            "city": "Hyderabad",
            "budget": 100000
        }

        r = client.post("/api/eval/token", json=profile)
        test("Generate user token", r.status_code, 200)

        if r.status_code != 200:
            print("\nToken generation failed. Cannot continue.")
            return

        token = r.json()["token"]
        headers = {"Authorization": f"Bearer {token}"}

        # 10. Invalid token
        r = client.get(
            "/api/cart",
            headers={"Authorization": "Bearer invalid-token"}
        )
        test("Invalid token rejected", r.status_code, 401)

        # 11. Empty cart
        r = client.get("/api/cart", headers=headers)
        test("View empty cart", r.status_code, 200)

        # 12. Select an open restaurant and dish
        open_restaurant = None
        selected_dish = None

        for restaurant in restaurants:
            if restaurant.get("is_open") not in [True, "true", "True", 1]:
                continue

            menu_response = client.get(
                f"/api/restaurants/{restaurant['id']}/menu"
            )

            if menu_response.status_code != 200:
                continue

            menu = menu_response.json().get("menu", [])

            if menu:
                open_restaurant = restaurant
                selected_dish = menu[0]
                break

        if not selected_dish:
            print("\nNo open restaurant with dishes found.")
            return

        dish_id = selected_dish["id"]

        # 13. Add valid dish
        r = client.post(
            "/api/cart/add",
            headers=headers,
            json={"dish_id": dish_id, "quantity": 1}
        )
        test("Add dish to cart", r.status_code, 200)

        # 14. View cart
        r = client.get("/api/cart", headers=headers)
        test("View cart after adding item", r.status_code, 200)

        # 15. Add invalid dish
        r = client.post(
            "/api/cart/add",
            headers=headers,
            json={"dish_id": "INVALID_DISH", "quantity": 1}
        )
        test("Invalid dish rejected", r.status_code, 404)

        # 16. Add another quantity
        r = client.post(
            "/api/cart/add",
            headers=headers,
            json={"dish_id": dish_id, "quantity": 1}
        )
        test("Increase cart quantity", r.status_code, 200)

        # 17. Preview order
        r = client.post("/api/order/preview", headers=headers)
        test("Preview order", r.status_code, 200)

        if r.status_code != 200:
            print("\nOrder preview failed. Cannot continue.")
            return

        confirmation_id = r.json()["confirmation_id"]

        # 18. Place order
        r = client.post(
            "/api/order/place",
            headers=headers,
            params={"confirmation_id": confirmation_id}
        )
        test("Place order", r.status_code, 200)

        if r.status_code != 200:
            print("\nOrder placement failed. Cannot continue.")
            return

        order_id = r.json()["order"]["order_id"]

        # 19. Check generated order ID
        test("Order ID generated", bool(order_id), True)

        # 20. Track order
        r = client.get(
            f"/api/order/track/{order_id}",
            headers=headers
        )
        test("Track placed order", r.status_code, 200)

        # 21. Initial order status
        if r.status_code == 200:
            status = r.json()["order"]["status"]
            test("Initial status is PLACED", status, "PLACED")

        # 22. Simulate delivery status
        r = client.post(
            f"/api/order/simulate/{order_id}",
            headers=headers
        )
        test("Simulate order status", r.status_code, 200)

        # 23. Cancel after accepted
        r = client.post(
            f"/api/order/cancel/{order_id}",
            headers=headers
        )
        test("Cancel accepted order", r.status_code, 200)

        # 24. Verify cancelled status
        r = client.get(
            f"/api/order/track/{order_id}",
            headers=headers
        )

        if r.status_code == 200:
            status = r.json()["order"]["status"]
            test("Cancelled order status", status, "CANCELLED")

        # 25. Cancelled order cannot be simulated
        r = client.post(
            f"/api/order/simulate/{order_id}",
            headers=headers
        )
        test("Cancelled order cannot be simulated", r.status_code, 400)

        # 26. Invalid order tracking
        r = client.get(
            "/api/order/track/INVALID_ORDER",
            headers=headers
        )
        test("Invalid order returns 404", r.status_code, 404)

        # 27. Invalid order cancellation
        r = client.post(
            "/api/order/cancel/INVALID_ORDER",
            headers=headers
        )
        test("Invalid cancellation returns 404", r.status_code, 404)

    print("\n===================================")
    print("          FINAL RESULTS")
    print("===================================")
    print(f"Total Tests : {passed + failed}")
    print(f"Passed      : {passed}")
    print(f"Failed      : {failed}")

    if failed == 0:
        print("\nALL TESTS PASSED! TWIGGY GENIE SUCCESS!")
    else:
        print("\nSome tests failed. Check the errors above.")

    print("Completed:", datetime.now().strftime("%d-%m-%Y %H:%M:%S"))


if __name__ == "__main__":
    main()