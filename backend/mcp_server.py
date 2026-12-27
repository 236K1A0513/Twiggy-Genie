```python
from mcp.server.fastmcp import FastMCP
import httpx
import os

mcp = FastMCP(
    "Twiggy Genie",
    host="0.0.0.0",
    port=int(os.environ.get("PORT", "8001"))
)

API = os.environ.get(
    "API_URL",
    "http://127.0.0.1:8000"
).rstrip("/")


async def api_call(method, path, token, params=None, body=None):
    headers = {"Authorization": f"Bearer {token}"}

    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.request(
            method,
            f"{API}{path}",
            headers=headers,
            params=params,
            json=body
        )

    try:
        data = response.json()
    except Exception:
        data = response.text

    if response.status_code >= 400:
        return {"error": data, "status_code": response.status_code}

    return data


@mcp.tool()
async def search_restaurants(token: str, city: str = "", cuisine: str = ""):
    """Search restaurants by city and cuisine."""
    return await api_call(
        "GET", "/api/restaurants", token,
        params={"city": city, "cuisine": cuisine}
    )


@mcp.tool()
async def get_menu(token: str, restaurant_id: str):
    """Get restaurant menu."""
    return await api_call(
        "GET", f"/api/restaurants/{restaurant_id}/menu", token
    )


@mcp.tool()
async def add_to_cart(token: str, dish_id: str, quantity: int = 1):
    """Add a dish to cart."""
    return await api_call(
        "POST", "/api/cart/add", token,
        body={"dish_id": dish_id, "quantity": quantity}
    )


@mcp.tool()
async def view_cart(token: str):
    """View cart."""
    return await api_call("GET", "/api/cart", token)


@mcp.tool()
async def remove_from_cart(token: str, dish_id: str, quantity: int = 0):
    """Remove a dish from cart."""
    return await api_call(
        "POST", "/api/cart/remove", token,
        body={"dish_id": dish_id, "quantity": quantity}
    )


@mcp.tool()
async def preview_order(token: str):
    """Preview cart and get confirmation ID."""
    return await api_call("POST", "/api/order/preview", token)


@mcp.tool()
async def place_order(
    token: str,
    confirmation_id: str,
    high_value_confirmed: bool = False
):
    """Place order after explicit confirmation."""
    return await api_call(
        "POST", "/api/order/place", token,
        params={
            "confirmation_id": confirmation_id,
            "high_value_confirmed": high_value_confirmed
        }
    )


@mcp.tool()
async def track_order(token: str, order_id: str):
    """Track an order."""
    return await api_call(
        "GET", f"/api/order/track/{order_id}", token
    )


@mcp.tool()
async def cancel_order(token: str, order_id: str):
    """Cancel an eligible order."""
    return await api_call(
        "POST", f"/api/order/cancel/{order_id}", token
    )


@mcp.tool()
async def simulate_order(token: str, order_id: str):
    """Advance simulated delivery status by one step."""
    return await api_call(
        "POST", f"/api/order/simulate/{order_id}", token
    )


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
