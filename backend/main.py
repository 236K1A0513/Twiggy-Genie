
from pathlib import Path
import json
import math
from secrets import token_urlsafe
from typing import Literal
from datetime import datetime, timedelta

from fastapi import FastAPI, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field


app = FastAPI(
    title="Twiggy Genie API",
    description="AI-powered food ordering backend",
    version="1.0.0"
)

security = HTTPBearer()

BASE_DIR = Path(__file__).resolve().parent.parent
DATASET_DIR = BASE_DIR / "dataset"


def load_data(filename, possible_keys):
    file_path = DATASET_DIR / filename

    if not file_path.exists():
        raise FileNotFoundError(f"Dataset file not found: {file_path}")

    with open(file_path, "r", encoding="utf-8") as file:
        data = json.load(file)

    if isinstance(data, list):
        return data

    if isinstance(data, dict):
        for key in possible_keys:
            if isinstance(data.get(key), list):
                return data[key]

    raise ValueError(f"Unexpected JSON structure in {filename}")


restaurants = load_data("restaurants.json", ["restaurants", "data"])
dishes = load_data("dishes.json", ["dishes", "data"])

user_profiles = {}
user_tokens = {}
user_carts = {}
order_confirmations = {}
user_orders = {}


@app.get("/")
def home():
    return {"message": "Welcome to Twiggy Genie!", "status": "Running"}


@app.get("/api/health")
def health():
    return {
        "status": "healthy",
        "restaurants": len(restaurants),
        "dishes": len(dishes)
    }


@app.get("/api/restaurants")
def search_restaurants(
    city: str = None,
    cuisine: str = None,
    min_rating: float = 0
):
    results = restaurants

    if city:
        results = [
            r for r in results
            if r.get("city", "").lower() == city.lower()
        ]

    if cuisine:
        results = [
            r for r in results
            if cuisine.lower() in r.get("cuisine", "").lower()
        ]

    results = [
        r for r in results
        if float(r.get("rating", 0)) >= min_rating
    ]

    return {"count": len(results), "restaurants": results}


@app.get("/api/restaurants/{restaurant_id}/menu")
def get_menu(restaurant_id: str):
    restaurant = next(
        (r for r in restaurants if r.get("id") == restaurant_id),
        None
    )

    if restaurant is None:
        raise HTTPException(status_code=404, detail="Restaurant not found")

    menu = [
        d for d in dishes
        if d.get("restaurant_id") == restaurant_id
    ]

    return {
        "restaurant": restaurant,
        "count": len(menu),
        "menu": menu
    }


class UserProfile(BaseModel):
    diet: Literal["veg", "jain", "eggetarian", "nonveg"]
    allergens: list[str] = Field(default_factory=list)
    city: str
    budget: float = Field(gt=0)
    delivery_lat: float | None = None
    delivery_lng: float | None = None


@app.post("/api/eval/token")
def create_test_token(profile: UserProfile):
    token = token_urlsafe(32)
    user_id = f"USER{len(user_profiles) + 1}"

    user_profiles[user_id] = profile.model_dump()
    user_tokens[token] = user_id

    return {"token": token}


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    token = credentials.credentials
    user_id = user_tokens.get(token)

    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid token")

    return user_id


class CartItemRequest(BaseModel):
    dish_id: str
    quantity: int = Field(default=1, ge=1)


# ---------------- SAFETY HELPERS ----------------

def is_true(value):
    if isinstance(value, bool):
        return value

    if isinstance(value, str):
        return value.strip().lower() in ["true", "yes", "1", "open"]

    return value == 1


def is_restaurant_open(restaurant):
    return is_true(restaurant.get("is_open", False))


def check_dish_safety(dish, profile):
    diet = profile.get("diet", "nonveg").lower()
    veg_type = str(dish.get("veg_type", "")).lower()

    if diet == "veg" and veg_type != "veg":
        return "Only vegetarian dishes are allowed."

    if diet == "jain":
        if veg_type != "veg" or not is_true(dish.get("jain_friendly", False)):
            return "This dish is not suitable for a Jain diet."

    if diet == "eggetarian" and veg_type == "nonveg":
        return "Non-vegetarian dishes are not allowed."

    user_allergens = {
        str(a).strip().lower()
        for a in profile.get("allergens", [])
    }

    dish_allergens = {
        str(a).strip().lower()
        for a in (dish.get("allergens") or [])
    }

    matching = user_allergens.intersection(dish_allergens)

    if matching:
        return (
            "Dish contains your restricted allergen(s): "
            + ", ".join(sorted(matching))
        )

    return None


def validate_cart(user_id):
    cart = user_carts.get(user_id, [])
    profile = user_profiles.get(user_id, {})

    if not cart:
        raise HTTPException(status_code=400, detail="Cart is empty")

    total = 0

    for entry in cart:
        dish = next(
            (d for d in dishes if d.get("id") == entry["dish_id"]),
            None
        )

        if dish is None:
            raise HTTPException(status_code=404, detail="Dish not found")

        safety_error = check_dish_safety(dish, profile)

        if safety_error:
            raise HTTPException(status_code=400, detail=safety_error)

        restaurant = next(
            (r for r in restaurants if r.get("id") == dish.get("restaurant_id")),
            None
        )

        if restaurant is None:
            raise HTTPException(status_code=404, detail="Restaurant not found")

        if not is_restaurant_open(restaurant):
            raise HTTPException(
                status_code=400,
                detail=f"Restaurant {restaurant.get('name', '')} is closed."
            )

        total += float(dish["price"]) * entry["quantity"]

    budget = float(profile.get("budget", 0))

    if budget > 0 and total > budget:
        raise HTTPException(
            status_code=400,
            detail=f"Cart total ₹{total} exceeds your budget of ₹{budget}."
        )

    return total


# ---------------- DELIVERY ETA ----------------

CITY_COORDINATES = {
    "bengaluru": (12.9716, 77.5946),
    "mumbai": (19.0760, 72.8777),
    "delhi": (28.6139, 77.2090),
    "hyderabad": (17.3850, 78.4867),
    "chennai": (13.0827, 80.2707),
    "pune": (18.5204, 73.8567),
}


def calculate_distance_km(lat1, lng1, lat2, lng2):
    """Calculate straight-line distance using the Haversine formula."""

    earth_radius_km = 6371.0

    lat1, lng1, lat2, lng2 = map(
        math.radians,
        (float(lat1), float(lng1), float(lat2), float(lng2))
    )

    delta_lat = lat2 - lat1
    delta_lng = lng2 - lng1

    a = (
        math.sin(delta_lat / 2) ** 2
        + math.cos(lat1) * math.cos(lat2)
        * math.sin(delta_lng / 2) ** 2
    )

    return 2 * earth_radius_km * math.asin(math.sqrt(a))


def calculate_delivery_eta(dish, profile):
    restaurant = next(
        (r for r in restaurants if r.get("id") == dish.get("restaurant_id")),
        None
    )

    if restaurant is None:
        raise HTTPException(status_code=404, detail="Restaurant not found")

    restaurant_lat = restaurant.get("lat")
    restaurant_lng = restaurant.get("lng")

    prep_minutes = int(dish.get("prep_minutes", 20))

    if restaurant_lat is None or restaurant_lng is None:
        return {
            "distance_km": None,
            "prep_minutes": prep_minutes,
            "travel_minutes": None,
            "eta_minutes": None,
            "approximate_location": True,
            "message": "Restaurant coordinates are unavailable."
        }

    user_lat = profile.get("delivery_lat")
    user_lng = profile.get("delivery_lng")

    if (user_lat is None) != (user_lng is None):
        raise HTTPException(
            status_code=400,
            detail="Provide both delivery_lat and delivery_lng, or neither."
        )

    approximate_location = False

    if user_lat is None:
        city_key = str(profile.get("city", "")).strip().lower()
        city_coords = CITY_COORDINATES.get(city_key)

        if city_coords is None:
            return {
                "distance_km": None,
                "prep_minutes": prep_minutes,
                "travel_minutes": None,
                "eta_minutes": None,
                "approximate_location": True,
                "message": "Add delivery_lat and delivery_lng for an ETA."
            }

        user_lat, user_lng = city_coords
        approximate_location = True

    distance_km = calculate_distance_km(
        user_lat,
        user_lng,
        restaurant_lat,
        restaurant_lng
    )

    # Estimated average delivery speed: 20 km/h.
    travel_minutes = math.ceil((distance_km / 20.0) * 60)

    return {
        "distance_km": round(distance_km, 2),
        "prep_minutes": prep_minutes,
        "travel_minutes": travel_minutes,
        "eta_minutes": prep_minutes + travel_minutes,
        "approximate_location": approximate_location
    }


# ---------------- CART ----------------

@app.post("/api/cart/add")
def add_to_cart(
    item: CartItemRequest,
    user_id: str = Depends(get_current_user)
):
    dish = next(
        (d for d in dishes if d.get("id") == item.dish_id),
        None
    )

    if dish is None:
        raise HTTPException(status_code=404, detail="Dish not found")

    profile = user_profiles.get(user_id, {})

    safety_error = check_dish_safety(dish, profile)

    if safety_error:
        raise HTTPException(status_code=400, detail=safety_error)

    restaurant = next(
        (r for r in restaurants if r.get("id") == dish.get("restaurant_id")),
        None
    )

    if restaurant is None:
        raise HTTPException(status_code=404, detail="Restaurant not found")

    if not is_restaurant_open(restaurant):
        raise HTTPException(
            status_code=400,
            detail="Restaurant is closed. Cannot add dishes."
        )

    cart = user_carts.setdefault(user_id, [])

    existing = next(
        (i for i in cart if i["dish_id"] == item.dish_id),
        None
    )

    if existing:
        existing["quantity"] += item.quantity
    else:
        cart.append({
            "dish_id": item.dish_id,
            "quantity": item.quantity
        })

    try:
        validate_cart(user_id)
    except HTTPException:
        if existing:
            existing["quantity"] -= item.quantity
            if existing["quantity"] <= 0:
                cart.remove(existing)
        else:
            cart.remove({
                "dish_id": item.dish_id,
                "quantity": item.quantity
            })
        raise

    return {"message": "Item added to cart", "cart": cart}


@app.get("/api/cart")
def view_cart(user_id: str = Depends(get_current_user)):
    cart = user_carts.get(user_id, [])
    items = []
    total = 0

    for entry in cart:
        dish = next(
            d for d in dishes if d.get("id") == entry["dish_id"]
        )

        subtotal = float(dish["price"]) * entry["quantity"]
        total += subtotal

        items.append({
            "dish": dish,
            "quantity": entry["quantity"],
            "subtotal": subtotal
        })

    return {"items": items, "total": total}


class CartRemoveRequest(BaseModel):
    dish_id: str
    # quantity=0 means remove the complete line item.
    quantity: int = Field(default=0, ge=0)


@app.post("/api/cart/remove")
def remove_from_cart(
    item: CartRemoveRequest,
    user_id: str = Depends(get_current_user)
):
    cart = user_carts.get(user_id, [])

    existing = next(
        (entry for entry in cart if entry.get("dish_id") == item.dish_id),
        None
    )

    if existing is None:
        raise HTTPException(status_code=404, detail="Dish is not in your cart")

    if item.quantity == 0 or item.quantity >= existing["quantity"]:
        cart.remove(existing)
        message = "Item removed from cart"
    else:
        existing["quantity"] -= item.quantity
        message = "Cart quantity updated"

    return {
        "message": message,
        "cart": cart
    }


# ---------------- ORDER PREVIEW ----------------

@app.post("/api/order/preview")
def preview_order(user_id: str = Depends(get_current_user)):
    total = validate_cart(user_id)
    cart = user_carts.get(user_id, [])
    profile = user_profiles.get(user_id, {})

    items = []
    eta_values = []

    for entry in cart:
        dish = next(
            d for d in dishes if d.get("id") == entry["dish_id"]
        )

        subtotal = float(dish["price"]) * entry["quantity"]
        eta = calculate_delivery_eta(dish, profile)

        if eta.get("eta_minutes") is not None:
            eta_values.append(eta["eta_minutes"])

        items.append({
            "dish_name": dish["name"],
            "quantity": entry["quantity"],
            "subtotal": subtotal,
            "delivery_eta": eta
        })

    confirmation_id = token_urlsafe(16)

    requires_extra_confirmation = total > 2000

    order_confirmations[confirmation_id] = {
        "user_id": user_id,
        "total": total,
        "requires_extra_confirmation": requires_extra_confirmation,
        "expires_at": datetime.now() + timedelta(minutes=5)
    }

    if requires_extra_confirmation:
        message = (
            "Your order is above ₹2,000. Please review the total and "
            "explicitly confirm this high-value order before placing it."
        )
    else:
        message = "Please confirm before placing your order."

    return {
        "confirmation_id": confirmation_id,
        "items": items,
        "total": total,
        "estimated_delivery_minutes": max(eta_values) if eta_values else None,
        "requires_extra_confirmation": requires_extra_confirmation,
        "message": message
    }


# ---------------- PLACE ORDER ----------------

@app.post("/api/order/place")
def place_order(
    confirmation_id: str,
    high_value_confirmed: bool = False,
    user_id: str = Depends(get_current_user)
):
    confirmation = order_confirmations.get(confirmation_id)

    if not confirmation:
        raise HTTPException(
            status_code=400,
            detail="Invalid confirmation ID"
        )

    if confirmation["user_id"] != user_id:
        raise HTTPException(
            status_code=403,
            detail="This confirmation does not belong to you"
        )

    if datetime.now() > confirmation["expires_at"]:
        del order_confirmations[confirmation_id]
        raise HTTPException(
            status_code=400,
            detail="Confirmation expired. Preview your order again."
        )

    if confirmation.get("requires_extra_confirmation", False) and not high_value_confirmed:
        raise HTTPException(
            status_code=400,
            detail=(
                "This order exceeds ₹2,000. Review the total and call "
                "place_order again with high_value_confirmed=true."
            )
        )

    current_total = validate_cart(user_id)

    if current_total != confirmation["total"]:
        raise HTTPException(
            status_code=400,
            detail="Cart changed after preview. Please preview again."
        )

    order_id = "ORD" + token_urlsafe(6)

    order = {
        "order_id": order_id,
        "user_id": user_id,
        "items": user_carts.get(user_id, []).copy(),
        "total": confirmation["total"],
        "status": "PLACED",
        "created_at": datetime.now().isoformat()
    }

    order_confirmations.pop(confirmation_id)
    user_orders.setdefault(user_id, []).append(order)
    user_carts[user_id] = []

    return {
        "message": "Order placed successfully!",
        "order": order
    }


# ---------------- TRACK ORDER ----------------

@app.get("/api/order/track/{order_id}")
def track_order(
    order_id: str,
    user_id: str = Depends(get_current_user)
):
    orders = user_orders.get(user_id, [])

    order = next(
        (o for o in orders if o["order_id"] == order_id),
        None
    )

    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    return {"order": order}


# ---------------- CANCEL ORDER ----------------

@app.post("/api/order/cancel/{order_id}")
def cancel_order(
    order_id: str,
    user_id: str = Depends(get_current_user)
):
    orders = user_orders.get(user_id, [])

    order = next(
        (o for o in orders if o["order_id"] == order_id),
        None
    )

    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    if order["status"] not in ["PLACED", "ACCEPTED"]:
        raise HTTPException(
            status_code=400,
            detail="Order can no longer be cancelled"
        )

    order["status"] = "CANCELLED"

    return {
        "message": "Order cancelled successfully",
        "order": order
    }


# ---------------- ORDER STATUS SIMULATOR ----------------

@app.post("/api/order/simulate/{order_id}")
def simulate_order(
    order_id: str,
    user_id: str = Depends(get_current_user)
):
    orders = user_orders.get(user_id, [])

    order = next(
        (o for o in orders if o["order_id"] == order_id),
        None
    )

    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    statuses = [
        "PLACED",
        "ACCEPTED",
        "PREPARING",
        "OUT_FOR_DELIVERY",
        "DELIVERED"
    ]

    current_status = order["status"]

    if current_status == "CANCELLED":
        raise HTTPException(
            status_code=400,
            detail="Cancelled order cannot be updated"
        )

    if current_status == "DELIVERED":
        return {
            "message": "Order already delivered",
            "order": order
        }

    current_index = statuses.index(current_status)
    order["status"] = statuses[current_index + 1]

    return {
        "message": "Order status updated",
        "order": order
    }
