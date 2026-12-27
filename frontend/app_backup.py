
import asyncio
import json
import streamlit as st

from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

MCP_URL = "http://127.0.0.1:8001/mcp/"


async def call_mcp_tool(tool_name, arguments):
    async with streamablehttp_client(MCP_URL) as (read_stream, write_stream, _):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            result = await session.call_tool(tool_name, arguments)

            output = []
            for item in result.content:
                if hasattr(item, "text"):
                    output.append(item.text)

            return "\n".join(output)


def run_tool(tool_name, arguments):
    try:
        return asyncio.run(call_mcp_tool(tool_name, arguments))
    except Exception as error:
        return f"Error: {error}"


def parse_tool_json(response):
    try:
        return json.loads(response)
    except (TypeError, json.JSONDecodeError):
        return None


st.set_page_config(
    page_title="Twiggy Genie",
    page_icon="🍔"
)

st.title("🍔 Twiggy Genie")
st.write("Your food ordering assistant")

token = st.sidebar.text_input(
    "Paste your API token",
    type="password"
)

if "messages" not in st.session_state:
    st.session_state.messages = []

# Confirmation stages:
# None       = no pending order
# normal     = waiting for first confirmation
# high_value = waiting for additional confirmation

if "confirmation_stage" not in st.session_state:
    st.session_state.confirmation_stage = None

if "confirmation_id" not in st.session_state:
    st.session_state.confirmation_id = None

if "high_value_order" not in st.session_state:
    st.session_state.high_value_order = False


# Display previous conversation
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])


user_text = st.chat_input("Try: show menu R001")


if user_text:

    st.session_state.messages.append(
        {"role": "user", "content": user_text}
    )

    lower = user_text.lower().strip()
    response = ""

    if not token:
        response = "Please paste your API token in the sidebar."

    # Handle pending order confirmation
    elif st.session_state.confirmation_stage in (
        "normal",
        "high_value"
    ):

        if lower == "no":

            response = "Okay! Order not placed."

            st.session_state.confirmation_stage = None
            st.session_state.confirmation_id = None
            st.session_state.high_value_order = False

        elif (
            lower == "yes"
            and st.session_state.confirmation_stage == "normal"
        ):

            if st.session_state.high_value_order:

                st.session_state.confirmation_stage = "high_value"

                response = (
                    "This order is above ₹2,000.\n\n"
                    "Please confirm one more time.\n\n"
                    "Reply YES to explicitly place this high-value "
                    "order, or NO to cancel."
                )

            else:

                response = run_tool(
                    "place_order",
                    {
                        "token": token,
                        "confirmation_id": (
                            st.session_state.confirmation_id
                        ),
                        "high_value_confirmed": False
                    }
                )

                st.session_state.confirmation_stage = None
                st.session_state.confirmation_id = None
                st.session_state.high_value_order = False

        elif (
            lower == "yes"
            and st.session_state.confirmation_stage == "high_value"
        ):

            response = run_tool(
                "place_order",
                {
                    "token": token,
                    "confirmation_id": (
                        st.session_state.confirmation_id
                    ),
                    "high_value_confirmed": True
                }
            )

            st.session_state.confirmation_stage = None
            st.session_state.confirmation_id = None
            st.session_state.high_value_order = False

        else:

            if st.session_state.confirmation_stage == "high_value":
                response = (
                    "Please reply YES to explicitly place this "
                    "high-value order, or NO to cancel."
                )
            else:
                response = (
                    "Please reply YES to confirm the order, "
                    "or NO to cancel."
                )

    # Show restaurant menu
    elif "menu" in lower:

        words = user_text.upper().split()

        restaurant_id = next(
            (
                word for word in words
                if word.startswith("R") and word[1:].isdigit()
            ),
            "R001"
        )

        response = run_tool(
            "get_menu",
            {
                "token": token,
                "restaurant_id": restaurant_id
            }
        )

    # Add dish to cart
    elif lower.startswith("add ") or "add to cart" in lower:

        words = user_text.upper().split()

        dish_id = next(
            (
                word for word in words
                if word.startswith("D") and word[1:].isdigit()
            ),
            None
        )

        if dish_id:

            response = run_tool(
                "add_to_cart",
                {
                    "token": token,
                    "dish_id": dish_id,
                    "quantity": 1
                }
            )

        else:
            response = "Please enter a dish ID, like: add D0001"

    # View cart
    elif "view cart" in lower or lower == "cart":

        response = run_tool(
            "view_cart",
            {"token": token}
        )

    # Preview order
    elif "preview" in lower:

        response = run_tool(
            "preview_order",
            {"token": token}
        )

        data = parse_tool_json(response)

        if isinstance(data, dict) and data.get("confirmation_id"):

            st.session_state.confirmation_id = (
                data["confirmation_id"]
            )

            st.session_state.high_value_order = bool(
                data.get("requires_extra_confirmation", False)
            )

            st.session_state.confirmation_stage = "normal"

            total = data.get("total", "unknown")

            response += (
                f"\n\nOrder total: ₹{total}.\n\n"
                "Reply YES to confirm this order or NO to cancel."
            )

            if st.session_state.high_value_order:

                response += (
                    "\n\nThis order is above ₹2,000. "
                    "An additional confirmation will be required."
                )

    # Track order
    elif lower.startswith("track "):

        order_id = user_text.split()[-1]

        response = run_tool(
            "track_order",
            {
                "token": token,
                "order_id": order_id
            }
        )

    # Cancel order
    elif lower.startswith("cancel "):

        order_id = user_text.split()[-1]

        response = run_tool(
            "cancel_order",
            {
                "token": token,
                "order_id": order_id
            }
        )

    # Search restaurants
    elif "restaurant" in lower or "search" in lower:

        response = run_tool(
            "search_restaurants",
            {
                "token": token,
                "city": "",
                "cuisine": ""
            }
        )

    else:

        response = (
            "I can help you with:\n\n"
            "- show menu R001\n"
            "- add D0001\n"
            "- view cart\n"
            "- preview order\n"
            "- YES / NO confirmation\n"
            "- track ORDER_ID\n"
            "- cancel ORDER_ID"
        )

    st.session_state.messages.append(
        {"role": "assistant", "content": response}
    )

    with st.chat_message("user"):
        st.markdown(user_text)

    with st.chat_message("assistant"):
        st.markdown(response)
