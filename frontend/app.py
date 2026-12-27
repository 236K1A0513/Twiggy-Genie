import asyncio
import json
import re
import streamlit as st
import os
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

# =====================================================
# TWIGGY GENIE - COMPLETE FRONTEND
# =====================================================

MCP_URL = os.environ.get(
    "MCP_URL",
    "http://127.0.0.1:8001/mcp/"
)

st.set_page_config(
    page_title="Twiggy Genie",
    page_icon="🍔",
    layout="wide"
)

# ---------------- MCP CONNECTION ----------------

async def call_mcp_tool(tool_name, arguments):
    async with streamablehttp_client(MCP_URL) as (
        read_stream, write_stream, _
    ):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            result = await session.call_tool(tool_name, arguments)

            return "\n".join(
                item.text for item in result.content
                if hasattr(item, "text")
            )


def run_tool(name, args):
    try:
        return asyncio.run(call_mcp_tool(name, args))
    except Exception as error:
        return json.dumps({"error": str(error)})


def parse_result(raw):
    try:
        if isinstance(raw, dict):
            return raw
        return json.loads(raw)
    except (TypeError, json.JSONDecodeError):
        return {"message": str(raw)}


def get_items(data, keys):
    if isinstance(data, list):
        return data

    if isinstance(data, dict):
        for key in keys:
            if isinstance(data.get(key), list):
                return data[key]

    return []


def money(value):
    try:
        return f"₹{float(value):,.2f}"
    except (ValueError, TypeError):
        return "₹0.00"


def error_message(data):
    error = data.get("error", "Unknown error")

    if isinstance(error, dict):
        return error.get("detail", str(error))

    return str(error)


def image_for(name):
    name = str(name).lower()

    images = {
        "biryani": "https://images.unsplash.com/photo-1563379091339-03246963d96c?w=700",
        "pizza": "https://images.unsplash.com/photo-1513104890138-7c749659a591?w=700",
        "burger": "https://images.unsplash.com/photo-1568901346375-23c9450c58cd?w=700",
        "dosa": "https://images.unsplash.com/photo-1668236543090-82eba5ee5976?w=700",
        "paneer": "https://images.unsplash.com/photo-1631452180519-c014fe946bc7?w=700",
        "chicken": "https://images.unsplash.com/photo-1604908176997-125f25cc6f3d?w=700",
        "noodles": "https://images.unsplash.com/photo-1569718212165-3a8278d5f624?w=700",
    }

    for keyword, url in images.items():
        if keyword in name:
            return url

    return "https://images.unsplash.com/photo-1546069901-ba9599a7e63c?w=700"


# ---------------- SESSION STATE ----------------

defaults = {
    "restaurants": [],
    "selected_restaurant": None,
    "menu_items": [],
    "cart": None,
    "preview": None,
    "confirmation_id": None,
    "confirmation_stage": None,
    "high_value": False,
    "last_response": None,
    "last_order_id": "",
    "messages": [],
    "city": "Bengaluru",
    "tracked_order": None,
    "tracked_order_id": "",
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


# ---------------- DESIGN / CSS ----------------

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: Poppins, sans-serif;
}

.stApp {
    background: #fffaf5;
    color: #29231f;
}

.block-container {
    max-width: 1250px;
    padding-top: 1.5rem;
}

.hero {
    background: linear-gradient(115deg, #ff642d, #ff9d19);
    padding: 32px;
    border-radius: 22px;
    color: white !important;
    margin-bottom: 20px;
}

.hero h1, .hero p {
    color: white !important;
}

.section-title {
    font-size: 25px;
    font-weight: 800;
    color: #29231f !important;
    margin: 20px 0 12px;
}

.food-card, .restaurant-card {
    background: white;
    border: 1px solid #f1e7de;
    border-radius: 17px;
    padding: 12px;
    margin-bottom: 14px;
    box-shadow: 0 5px 16px rgba(52,36,20,.06);
}

.food-card img, .restaurant-card img {
    width: 100%;
    height: 160px;
    object-fit: cover;
    border-radius: 12px;
}

.card-name {
    font-size: 17px;
    font-weight: 700;
    color: #24201d !important;
    margin-top: 9px;
}

.card-detail {
    color: #51483f !important;
    font-size: 13px;
}

.price {
    color: #ed642d !important;
    font-size: 18px;
    font-weight: 800;
}

.info-strip {
    background: #fff0e6;
    border: 1px solid #ffdec9;
    border-radius: 12px;
    padding: 13px;
    margin: 12px 0;
    color: #29231f !important;
}

[data-testid="stSidebar"] {
    background: #fff2e8;
}

/* READABLE TEXT */

.stApp p,
.stApp label,
.stApp span,
.stApp div,
[data-testid="stWidgetLabel"] p {
    color: #29231f;
}

.stApp h1, .stApp h2, .stApp h3,
.stApp h4, .stApp h5 {
    color: #29231f !important;
}

/* INPUTS AND SELECT BOXES */

.stTextInput input,
.stNumberInput input,
.stTextArea textarea {
    background: white !important;
    color: #29231f !important;
    border: 1px solid #d8c8bb !important;
}

[data-baseweb="select"] > div {
    background: white !important;
    color: #29231f !important;
}

[data-baseweb="select"] input {
    color: #29231f !important;
}

[data-baseweb="popover"] {
    background: white !important;
}

[data-baseweb="menu"] {
    background: white !important;
}

[data-baseweb="menu"] * {
    color: #29231f !important;
}

/* BUTTONS */

div.stButton > button {
    border-radius: 10px;
    font-weight: 600;
    border: 1px solid #ff7136;
}

div.stButton > button[kind="primary"] {
    background: #ff7136 !important;
    color: white !important;
    border: 0 !important;
}

div.stButton > button[kind="primary"]:hover {
    background: #ed5b22 !important;
    color: white !important;
}

/* DELIVERY TRACKING */

.delivery-box {
    background: #fff0e6;
    border: 1px solid #ffbd91;
    border-radius: 16px;
    padding: 22px;
    text-align: center;
    color: #29231f !important;
    font-size: 19px;
}

.delivery-scooter {
    font-size: 38px;
    padding: 12px;
}

</style>
""", unsafe_allow_html=True)


# ---------------- SIDEBAR ----------------

with st.sidebar:
    st.markdown("## 🍔 Twiggy Genie")
    st.caption("Your personal AI food ordering assistant")
    st.markdown("---")

    token = st.text_input(
        "API access token",
        type="password",
        placeholder="Paste your token"
    )

    if token:
        st.success("Token entered")
    else:
        st.info("Enter your API token to start.")

    st.markdown("---")
    st.markdown("### Quick commands")
    st.markdown("""
    - `search restaurants`
    - `show menu R001`
    - `add D0001`
    - `view cart`
    - `preview order`
    - `track ORDER_ID`
    - `cancel ORDER_ID`
    """)


# ---------------- HEADER ----------------

st.markdown("""
<div class="hero">
    <h1>🍔 Twiggy Genie</h1>
    <p>Discover delicious food, add to cart and order with ease!</p>
</div>
""", unsafe_allow_html=True)


# ---------------- RESTAURANT SEARCH ----------------

st.markdown(
    '<div class="section-title">🍽️ Discover Restaurants</div>',
    unsafe_allow_html=True
)

cities = [
    "Bengaluru", "Mumbai", "Delhi",
    "Hyderabad", "Chennai", "Pune"
]

c1, c2, c3 = st.columns([2, 2, 1])

with c1:
    city = st.selectbox(
        "Choose city",
        cities,
        index=cities.index(st.session_state.city)
    )

with c2:
    cuisine = st.selectbox(
        "Cuisine",
        [
            "All cuisines", "South Indian",
            "North Indian", "Chinese",
            "Italian", "Continental"
        ]
    )

with c3:
    min_rating = st.selectbox(
        "Minimum rating",
        [0, 3, 3.5, 4, 4.5]
    )

if st.button(
    "🔎 Find Restaurants",
    type="primary",
    use_container_width=True,
    disabled=not bool(token)
):
    with st.spinner("Finding restaurants..."):
        raw = run_tool(
            "search_restaurants",
            {
                "token": token,
                "city": city,
                "cuisine": "" if cuisine == "All cuisines" else cuisine
            }
        )

        data = parse_result(raw)

    if isinstance(data, dict) and data.get("error"):
        st.error(error_message(data))
    else:
        st.session_state.restaurants = get_items(
            data, ["restaurants", "results", "data"]
        )

        st.session_state.city = city
        st.session_state.selected_restaurant = None
        st.session_state.menu_items = []

        st.success(
            f"Found {len(st.session_state.restaurants)} restaurants."
        )


# ---------------- RESTAURANT CARDS ----------------

restaurants = st.session_state.restaurants

if restaurants:
    st.markdown(
        f'<div class="section-title">✨ Restaurants in {st.session_state.city}</div>',
        unsafe_allow_html=True
    )

    filtered = []

    for restaurant in restaurants:
        try:
            rating = float(restaurant.get("rating", 0))
        except (ValueError, TypeError):
            rating = 0

        if rating >= float(min_rating):
            filtered.append(restaurant)

    for start in range(0, len(filtered), 3):
        columns = st.columns(3)

        for col, restaurant in zip(columns, filtered[start:start + 3]):
            with col:
                name = restaurant.get("name", "Restaurant")
                rid = restaurant.get("id", "")
                cuisine_name = restaurant.get("cuisine", "Multi-cuisine")

                st.markdown(
                    f"""
                    <div class="restaurant-card">
                        <img src="{image_for(cuisine_name)}">
                        <div class="card-name">{name}</div>
                        <div class="card-detail">{cuisine_name}</div>
                        <div class="card-detail">
                            ⭐ {restaurant.get('rating', 'New')} · {rid}
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True
                )

                if st.button(
                    "View Menu",
                    key=f"restaurant_{rid}",
                    type="primary",
                    use_container_width=True
                ):
                    raw = run_tool(
                        "get_menu",
                        {
                            "token": token,
                            "restaurant_id": rid
                        }
                    )

                    data = parse_result(raw)

                    if isinstance(data, dict) and data.get("error"):
                        st.error(error_message(data))
                    else:
                        st.session_state.selected_restaurant = restaurant
                        st.session_state.menu_items = get_items(
                            data, ["menu", "dishes", "items", "data"]
                        )
                        st.rerun()


# ---------------- MENU ----------------

selected = st.session_state.selected_restaurant

if selected:
    st.markdown("---")

    st.markdown(
        f'<div class="section-title">🍛 {selected.get("name", "Menu")}</div>',
        unsafe_allow_html=True
    )

    menu = st.session_state.menu_items

    if not menu:
        st.warning("No menu items found.")
    else:
        for start in range(0, len(menu), 3):
            columns = st.columns(3)

            for col, dish in zip(columns, menu[start:start + 3]):
                with col:
                    dish_id = dish.get("id", "")
                    dish_name = dish.get("name", "Food item")
                    price = dish.get("price", 0)

                    st.markdown(
                        f"""
                        <div class="food-card">
                            <img src="{image_for(dish_name)}">
                            <div class="card-name">{dish_name}</div>
                            <div class="card-detail">
                                {dish.get('veg_type', '')}
                            </div>
                            <div class="price">{money(price)}</div>
                            <div class="card-detail">ID: {dish_id}</div>
                        </div>
                        """,
                        unsafe_allow_html=True
                    )

                    if st.button(
                        "➕ Add to Cart",
                        key=f"add_{dish_id}",
                        type="primary",
                        use_container_width=True,
                        disabled=not bool(token)
                    ):
                        result = run_tool(
                            "add_to_cart",
                            {
                                "token": token,
                                "dish_id": dish_id,
                                "quantity": 1
                            }
                        )

                        result_data = parse_result(result)

                        if isinstance(result_data, dict) and result_data.get("error"):
                            st.error(error_message(result_data))
                        else:
                            st.success(f"{dish_name} added to cart!")

                            cart_raw = run_tool(
                                "view_cart", {"token": token}
                            )

                            st.session_state.cart = parse_result(cart_raw)
                            st.rerun()


# ---------------- CART ----------------

st.markdown("---")

st.markdown(
    '<div class="section-title">🛒 Your Cart</div>',
    unsafe_allow_html=True
)

if st.button("🔄 Refresh Cart", disabled=not bool(token)):
    raw = run_tool("view_cart", {"token": token})
    st.session_state.cart = parse_result(raw)

cart = st.session_state.cart

if isinstance(cart, dict):
    if cart.get("error"):
        st.error(error_message(cart))
    else:
        cart_items = get_items(cart, ["items", "cart", "data"])

        if cart_items:
            for index, item in enumerate(cart_items):
                dish = item.get("dish", {})

                if not isinstance(dish, dict):
                    dish = {}

                name = (
                    dish.get("name")
                    or item.get("dish_name")
                    or item.get("name")
                    or item.get("dish_id")
                    or "Food item"
                )

                dish_id = dish.get("id") or item.get("dish_id", "")
                quantity = int(item.get("quantity", 1))
                subtotal = item.get("subtotal")

                if subtotal is None:
                    subtotal = float(dish.get("price", 0) or 0) * quantity

                item_col, remove_col = st.columns([5, 1])

                with item_col:
                    st.markdown(
                        f"""
                        <div class="food-card">
                            <div class="card-name">🍽️ {name}</div>
                            <div class="card-detail">
                                ID: {dish_id} · Quantity: {quantity}
                            </div>
                            <div class="price">{money(subtotal)}</div>
                        </div>
                        """,
                        unsafe_allow_html=True
                    )

                with remove_col:
                    st.write("")

                    if st.button(
                        "🗑️ Remove",
                        key=f"remove_{dish_id}_{index}",
                        disabled=not bool(dish_id)
                    ):
                        result = run_tool(
                            "remove_from_cart",
                            {
                                "token": token,
                                "dish_id": dish_id,
                                "quantity": 0
                            }
                        )

                        result_data = parse_result(result)

                        if isinstance(result_data, dict) and result_data.get("error"):
                            st.error(error_message(result_data))
                        else:
                            st.success("Item removed.")

                            updated = run_tool(
                                "view_cart", {"token": token}
                            )

                            st.session_state.cart = parse_result(updated)
                            st.rerun()

            st.markdown(
                f"### Cart total: {money(cart.get('total', 0))}"
            )
        else:
            st.info("Your cart is empty.")

elif cart is None:
    st.info("Refresh your cart to see selected dishes.")


# ---------------- ORDER PREVIEW ----------------

st.markdown("---")

st.markdown(
    '<div class="section-title">📦 Review Your Order</div>',
    unsafe_allow_html=True
)

if st.button(
    "🧾 Preview Order",
    type="primary",
    use_container_width=True,
    disabled=not bool(token)
):
    raw = run_tool("preview_order", {"token": token})
    data = parse_result(raw)

    if isinstance(data, dict) and data.get("confirmation_id"):
        st.session_state.preview = data
        st.session_state.confirmation_id = data["confirmation_id"]

        st.session_state.high_value = bool(
            data.get("requires_extra_confirmation", False)
        )

        st.session_state.confirmation_stage = "normal"
        st.rerun()
    else:
        st.error(str(data))


preview = st.session_state.preview

if isinstance(preview, dict):
    st.markdown("#### Order summary")

    for item in get_items(preview, ["items"]):
        item_name = item.get("dish_name", item.get("name", "Food item"))
        quantity = item.get("quantity", 1)
        subtotal = item.get("subtotal", 0)

        st.markdown(
            f"**{item_name}** × {quantity} — {money(subtotal)}"
        )

        eta = item.get("delivery_eta", {})

        if isinstance(eta, dict) and eta:
            st.caption(
                f"Prep: {eta.get('prep_minutes', '—')} min · "
                f"Travel: {eta.get('travel_minutes', '—')} min · "
                f"ETA: {eta.get('eta_minutes', '—')} min"
            )

    st.markdown(
        f"### Total: {money(preview.get('total', 0))}"
    )

    if preview.get("estimated_delivery_minutes") is not None:
        st.info(
            "Estimated delivery: "
            f"{preview['estimated_delivery_minutes']} minutes"
        )

    if st.session_state.confirmation_stage:
        if st.session_state.high_value:
            st.warning(
                "Order is above ₹2,000. A second confirmation is required."
            )
        else:
            st.info("Confirm if you want to place this order.")

        yes_col, no_col = st.columns(2)

        with yes_col:
            label = (
                "YES — Confirm high-value order"
                if st.session_state.confirmation_stage == "high_value"
                else "YES — Place my order"
            )

            if st.button(
                label,
                type="primary",
                use_container_width=True
            ):
                if st.session_state.confirmation_stage == "normal":
                    if st.session_state.high_value:
                        st.session_state.confirmation_stage = "high_value"
                        st.rerun()
                    else:
                        result = run_tool(
                            "place_order",
                            {
                                "token": token,
                                "confirmation_id": st.session_state.confirmation_id,
                                "high_value_confirmed": False
                            }
                        )
                else:
                    result = run_tool(
                        "place_order",
                        {
                            "token": token,
                            "confirmation_id": st.session_state.confirmation_id,
                            "high_value_confirmed": True
                        }
                    )

                st.session_state.last_response = result
                st.session_state.preview = None
                st.session_state.confirmation_id = None
                st.session_state.confirmation_stage = None
                st.session_state.cart = None
                st.rerun()

        with no_col:
            if st.button("NO — Cancel", use_container_width=True):
                st.session_state.preview = None
                st.session_state.confirmation_id = None
                st.session_state.confirmation_stage = None
                st.session_state.high_value = False
                st.rerun()


# ---------------- LAST ACTION RESULT ----------------

if st.session_state.last_response:
    st.markdown("#### Latest action")

    result_data = parse_result(st.session_state.last_response)

    if isinstance(result_data, dict):
        if result_data.get("error"):
            st.error(error_message(result_data))
        else:
            order = result_data.get("order", {})

            if isinstance(order, dict):
                new_order_id = order.get("order_id", "")

                if new_order_id:
                    st.session_state.last_order_id = new_order_id
                    st.success(f"Order placed! Order ID: {new_order_id}")
                else:
                    st.success("Action completed.")
            else:
                st.success("Action completed.")

            with st.expander("View response details"):
                st.json(result_data)
    else:
        st.code(st.session_state.last_response)


# ---------------- TRACK ORDER ----------------

st.markdown("---")

st.markdown(
    '<div class="section-title">🛵 Track Your Order</div>',
    unsafe_allow_html=True
)

track_col, button_col = st.columns([3, 1])

with track_col:
    order_id = st.text_input(
        "Order ID",
        value=st.session_state.last_order_id,
        placeholder="Enter your order ID",
        key="tracking_order_id"
    )

with button_col:
    st.write("")

    track_clicked = st.button(
        "Track Order",
        type="primary",
        use_container_width=True,
        disabled=not bool(token)
    )

if track_clicked:
    if not order_id.strip():
        st.warning("Enter an order ID.")
    else:
        raw = run_tool(
            "track_order",
            {
                "token": token,
                "order_id": order_id.strip()
            }
        )

        data = parse_result(raw)

        if isinstance(data, dict) and data.get("error"):
            st.error(error_message(data))
        else:
            order_data = data.get("order", data) if isinstance(data, dict) else {}

            if isinstance(order_data, dict):
                st.session_state.tracked_order = order_data
                st.session_state.tracked_order_id = order_id.strip()
                st.rerun()
            else:
                st.error("Could not read order details.")


# DISPLAY TRACKED ORDER

if st.session_state.tracked_order:
    order = st.session_state.tracked_order
    status = str(order.get("status", "PLACED")).upper()

    stages = [
        "PLACED",
        "ACCEPTED",
        "PREPARING",
        "OUT_FOR_DELIVERY",
        "DELIVERED"
    ]

    labels = {
        "PLACED": "Order placed",
        "ACCEPTED": "Restaurant accepted",
        "PREPARING": "Preparing your food",
        "OUT_FOR_DELIVERY": "Delivery partner on the way",
        "DELIVERED": "Delivered"
    }

    st.markdown("### 📦 Delivery progress")

    st.info(f"Order status: **{labels.get(status, status)}**")

    if status == "CANCELLED":
        st.error("❌ This order has been cancelled.")

    elif status in stages:
        current = stages.index(status)

        st.progress((current + 1) / len(stages))

        progress_cols = st.columns(5)

        for i, stage in enumerate(stages):
            with progress_cols[i]:
                if i <= current:
                    st.success("✓ " + labels[stage])
                else:
                    st.caption("○ " + labels[stage])

        if status == "OUT_FOR_DELIVERY":
            st.markdown("### 🛵 Your delivery partner")

            st.markdown(
                """
                <div class="delivery-box">
                    🍽️ Restaurant
                    <div class="delivery-scooter">➜ 🛵 ➜</div>
                    🏠 Your home
                    <p style="font-size:13px;">
                        Simulated delivery movement — not live GPS tracking.
                    </p>
                </div>
                """,
                unsafe_allow_html=True
            )

    st.markdown("### 🔄 Update delivery status")

    if status not in ["DELIVERED", "CANCELLED"]:
        if st.button(
            "🛵 Move delivery to next step",
            type="primary",
            key="simulate_delivery"
        ):
            result = run_tool(
                "simulate_order",
                {
                    "token": token,
                    "order_id": st.session_state.tracked_order_id
                }
            )

            updated = parse_result(result)

            if isinstance(updated, dict) and updated.get("error"):
                st.error(error_message(updated))
            else:
                latest = (
                    updated.get("order", updated)
                    if isinstance(updated, dict) else {}
                )

                if isinstance(latest, dict):
                    st.session_state.tracked_order = latest
                    st.rerun()
                else:
                    st.error("Could not update delivery status.")

    elif status == "DELIVERED":
        st.success("🎉 Your order has been delivered!")


# ---------------- CANCEL ORDER ----------------

with st.expander("❌ Cancel an order"):
    cancel_id = st.text_input(
        "Order ID to cancel",
        key="cancel_order_id"
    )

    if st.button(
        "Cancel Order",
        disabled=not bool(token)
    ):
        if not cancel_id.strip():
            st.warning("Enter an order ID.")
        else:
            raw = run_tool(
                "cancel_order",
                {
                    "token": token,
                    "order_id": cancel_id.strip()
                }
            )

            data = parse_result(raw)

            if isinstance(data, dict) and data.get("error"):
                st.error(
                    "Cancellation failed: " + error_message(data)
                )
            else:
                cancelled_order = (
                    data.get("order", data)
                    if isinstance(data, dict) else {}
                )

                st.success("✅ Cancellation request processed!")

                if isinstance(cancelled_order, dict):
                    st.write(
                        "Order status:",
                        cancelled_order.get("status", "Updated")
                    )

                    st.session_state.tracked_order = cancelled_order
                    st.session_state.tracked_order_id = cancel_id.strip()


# ---------------- GENIE CHAT ----------------

st.markdown("---")

st.markdown(
    '<div class="section-title">💬 Chat with Genie</div>',
    unsafe_allow_html=True
)

st.caption(
    "Try: search restaurants, show menu R001, add D0001, "
    "view cart, preview order, track ORDER_ID, cancel ORDER_ID."
)


def handle_chat(user_text):
    lower = user_text.lower().strip()

    if not token:
        return "Please enter your API token in the sidebar."

    if st.session_state.confirmation_stage:
        if lower == "no":
            st.session_state.confirmation_stage = None
            st.session_state.confirmation_id = None
            st.session_state.high_value = False

            return "Order confirmation cancelled."

        if lower == "yes":
            if st.session_state.confirmation_stage == "normal":
                if st.session_state.high_value:
                    st.session_state.confirmation_stage = "high_value"

                    return (
                        "This order is above ₹2,000. "
                        "Reply YES once more to confirm or NO to cancel."
                    )

                high_value_confirmed = False
            else:
                high_value_confirmed = True

            result = run_tool(
                "place_order",
                {
                    "token": token,
                    "confirmation_id": st.session_state.confirmation_id,
                    "high_value_confirmed": high_value_confirmed
                }
            )

            result_data = parse_result(result)

            st.session_state.confirmation_stage = None
            st.session_state.confirmation_id = None
            st.session_state.preview = None
            st.session_state.cart = None
            st.session_state.last_response = result

            return json.dumps(
                result_data,
                ensure_ascii=False,
                indent=2
            )

        return "Reply YES to confirm or NO to cancel."

    if "menu" in lower:
        match = re.search(r"\bR\d{3}\b", user_text.upper())

        restaurant_id = match.group(0) if match else "R001"

        return run_tool(
            "get_menu",
            {
                "token": token,
                "restaurant_id": restaurant_id
            }
        )

    if lower.startswith("add ") or "add to cart" in lower:
        match = re.search(r"\bD\d{4}\b", user_text.upper())

        if not match:
            return "Please give a dish ID, for example: add D0001"

        return run_tool(
            "add_to_cart",
            {
                "token": token,
                "dish_id": match.group(0),
                "quantity": 1
            }
        )

    if "view cart" in lower or lower == "cart":
        raw = run_tool("view_cart", {"token": token})

        data = parse_result(raw)
        st.session_state.cart = data

        return json.dumps(data, ensure_ascii=False, indent=2)

    if "preview" in lower:
        raw = run_tool("preview_order", {"token": token})

        data = parse_result(raw)

        if isinstance(data, dict) and data.get("confirmation_id"):
            st.session_state.preview = data
            st.session_state.confirmation_id = data["confirmation_id"]

            st.session_state.high_value = bool(
                data.get("requires_extra_confirmation", False)
            )

            st.session_state.confirmation_stage = "normal"

            return (
                json.dumps(data, ensure_ascii=False, indent=2)
                + "\n\nReply YES to confirm or NO to cancel."
            )

        return raw

    if lower.startswith("track "):
        order_id = user_text.split()[-1]

        raw = run_tool(
            "track_order",
            {
                "token": token,
                "order_id": order_id
            }
        )

        data = parse_result(raw)

        if isinstance(data, dict) and not data.get("error"):
            order_data = data.get("order", data)

            if isinstance(order_data, dict):
                st.session_state.tracked_order = order_data
                st.session_state.tracked_order_id = order_id

        return json.dumps(data, ensure_ascii=False, indent=2)

    if lower.startswith("cancel "):
        order_id = user_text.split()[-1]

        result = run_tool(
            "cancel_order",
            {
                "token": token,
                "order_id": order_id
            }
        )

        return json.dumps(
            parse_result(result),
            ensure_ascii=False,
            indent=2
        )

    if "restaurant" in lower or "search" in lower:
        return run_tool(
            "search_restaurants",
            {
                "token": token,
                "city": st.session_state.city,
                "cuisine": ""
            }
        )

    return (
        "Hi! I'm Genie 🍔\n\n"
        "I can help you with:\n"
        "- search restaurants\n"
        "- show menu R001\n"
        "- add D0001\n"
        "- view cart\n"
        "- preview order\n"
        "- YES / NO confirmation\n"
        "- track ORDER_ID\n"
        "- cancel ORDER_ID"
    )


for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])


user_text = st.chat_input("Message Genie...")

if user_text:
    st.session_state.messages.append({
        "role": "user",
        "content": user_text
    })

    with st.spinner("Genie is thinking..."):
        answer = handle_chat(user_text)

    st.session_state.messages.append({
        "role": "assistant",
        "content": str(answer)
    })

    st.rerun()


# ---------------- FOOTER ----------------

st.markdown("---")

st.markdown(
    "<center>Made with ❤️ for India AI Open | Twiggy Genie</center>",
    unsafe_allow_html=True
)