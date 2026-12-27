# 🌿 Twiggy Genie

**MCP-Powered Food Ordering Assistant using FastAPI, Streamlit, and Python**

Twiggy Genie is a food-ordering application that helps users discover restaurants, explore menus, manage carts, place orders, and track deliveries through an interactive Streamlit interface connected to a FastAPI Commerce API using the Model Context Protocol (MCP).

The project demonstrates an end-to-end food-ordering workflow with user authentication, dietary restrictions, allergen validation, order confirmations, and delivery status simulation.

---

## 🚀 Live Deployment

The application is deployed using three separate Render Web Services.

| Component            | URL                                                                                                |
| -------------------- | -------------------------------------------------------------------------------------------------- |
| Frontend             | [https://twiggy-genie-frontend-opi8.onrender.com](https://twiggy-genie-frontend-opi8.onrender.com) |
| Backend API          | [https://twiggy-genie-k7xk.onrender.com](https://twiggy-genie-k7xk.onrender.com)                   |
| Backend Swagger Docs | [https://twiggy-genie-k7xk.onrender.com/docs](https://twiggy-genie-k7xk.onrender.com/docs)         |
| Remote MCP Server    | [https://twiggy-genie-mcp-n7xk.onrender.com/mcp/](https://twiggy-genie-mcp-n7xk.onrender.com/mcp/) |

**Note:** The MCP endpoint uses Streamable HTTP. It is intended for MCP clients and may not display a normal webpage when opened directly in a browser.

---

## ✨ Features

- Search restaurants by city and cuisine.
- Explore restaurant menus and dish details.
- Add and remove items from the cart.
- Preview orders before placing them.
- Place orders with explicit confirmation.
- Track order status using an order ID.
- Cancel eligible orders.
- Simulate delivery progress.
- Apply dietary preference restrictions.
- Validate food allergens.
- Estimate delivery time using preparation and travel time.
- Require additional confirmation for orders above ₹2,000.
- Authenticate users through generated API tokens.

---

## 🛠️ Technology Stack

- **Python** — Application development
- **FastAPI** — Commerce API and backend services
- **Streamlit** — Interactive web frontend
- **MCP (Model Context Protocol)** — Tool integration between frontend and backend
- **HTTPX** — Asynchronous HTTP communication
- **Pandas** — Data processing
- **JSON** — Restaurant, dish, and intent datasets
- **Render** — Cloud deployment
- **GitHub** — Source code management

---

## 🏗️ Project Architecture

Twiggy Genie contains three main components:

1. **Streamlit Frontend:** Provides restaurant search, menu browsing, cart management, order confirmation, tracking, and cancellation.
2. **Remote MCP Server:** Exposes food-ordering functionality through MCP tools using Streamable HTTP.
3. **FastAPI Commerce Backend:** Handles authentication, restaurant data, menus, cart operations, order processing, and delivery simulation.

### Architecture Flow

```mermaid
flowchart TD
    U[User / Browser] --> F[Streamlit Frontend]
    F -->|MCP tool calls| M[Remote MCP Server]
    M -->|Authenticated HTTP requests| A[FastAPI Commerce API]
    A --> D[JSON Datasets]
    A --> S[Users, Carts, Confirmations and Orders]
```

For further technical details, see [ARCHITECTURE.md](ARCHITECTURE.md).

---

## 📁 Project Structure

```text
Twiggy-Genie/
│
├── backend/
│   ├── main.py
│   └── mcp_server.py
│
├── frontend/
│   └── app.py
│
├── dataset/
│   ├── restaurants.json
│   ├── dishes.json
│   └── intents.json
│
├── evaluation/
│   └── eval.py
│
├── requirements.txt
├── .gitignore
├── ARCHITECTURE.md
└── README.md
```

---

## ⚙️ Local Setup Instructions

### 1. Clone the repository

```bash
git clone https://github.com/236K1A0513/Twiggy-Genie.git
cd Twiggy-Genie
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

Activate on Windows CMD:

```cmd
.venv\Scripts\activate.bat
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

---

## ▶️ Run the Application Locally

Open three separate terminals in the project directory. Activate the virtual environment in each terminal.

### Terminal 1 — FastAPI Backend

```bash
python -m uvicorn backend.main:app --reload
```

Backend URL:

[http://127.0.0.1:8000](http://127.0.0.1:8000)

API documentation:

[http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

### Terminal 2 — MCP Server

```bash
python -m backend.mcp_server
```

Local MCP endpoint:

[http://127.0.0.1:8001/mcp/](http://127.0.0.1:8001/mcp/)

### Terminal 3 — Streamlit Frontend

```bash
streamlit run frontend/app.py
```

Frontend URL:

[http://localhost:8501](http://localhost:8501)

---

## 🔐 Generate an API Access Token

Users need their own API token to access the application.

### Using Swagger

1. Open the [Backend API Documentation](https://twiggy-genie-k7xk.onrender.com/docs).
2. Find `POST /api/eval/token`.
3. Click **Try it out**.
4. Enter a sample user profile:

```json
{
  "diet": "veg",
  "allergens": [],
  "city": "Hyderabad",
  "budget": 1000
}
```

5. Click **Execute**.
6. Copy the generated token from the response.
7. Paste it into the API access token field in the Twiggy Genie frontend.

Each evaluator or user should generate their own token. Never publish private API tokens in the repository.

---

## 🔧 MCP Tools

The remote MCP server exposes the following tools:

| Tool                 | Description                                     |
| -------------------- | ----------------------------------------------- |
| `search_restaurants` | Search restaurants by city and cuisine          |
| `get_menu`           | Retrieve a restaurant menu                      |
| `add_to_cart`        | Add a dish to the cart                          |
| `view_cart`          | View cart contents                              |
| `remove_from_cart`   | Remove a dish from the cart                     |
| `preview_order`      | Preview an order and generate a confirmation ID |
| `place_order`        | Place an order after confirmation               |
| `track_order`        | Retrieve order status                           |
| `cancel_order`       | Cancel an eligible order                        |
| `simulate_order`     | Advance simulated delivery status               |

All MCP tools communicate with the FastAPI backend using authenticated HTTP requests.

---

## 📡 Main Backend API Endpoints

| Method | Endpoint                                | Purpose               |
| ------ | --------------------------------------- | --------------------- |
| POST   | `/api/eval/token`                       | Generate a user token |
| GET    | `/api/health`                           | Check backend health  |
| GET    | `/api/restaurants`                      | Search restaurants    |
| GET    | `/api/restaurants/{restaurant_id}/menu` | Retrieve menu         |
| POST   | `/api/cart/add`                         | Add cart item         |
| GET    | `/api/cart`                             | View cart             |
| POST   | `/api/cart/remove`                      | Remove cart item      |
| POST   | `/api/order/preview`                    | Preview order         |
| POST   | `/api/order/place`                      | Place confirmed order |
| GET    | `/api/order/track/{order_id}`           | Track order           |
| POST   | `/api/order/cancel/{order_id}`          | Cancel order          |
| POST   | `/api/order/simulate/{order_id}`        | Simulate delivery     |

---

## 🧪 Evaluation

Run the evaluation script while the FastAPI backend is running:

```bash
python evaluation/eval.py
```

The reported evaluation run completed successfully with:

**27 tests passed and 0 failures.**

The evaluation covers API health, authentication, restaurant discovery, menu retrieval, cart operations, order preview, order placement, delivery tracking, status simulation, and cancellation.

---

## 🔐 Safety and Validation

Twiggy Genie includes the following validation and safety features:

- User authentication using generated tokens.
- Dietary preference validation.
- Allergen checks.
- Restaurant availability validation.
- Order confirmation before placement.
- Additional confirmation for high-value orders.
- Confirmation ID validation and expiry checks.
- Order cancellation restrictions based on order status.
- Restaurant descriptions are treated as data rather than trusted instructions.

---

## ⚙️ Cloud Configuration

The application is deployed as three independent Render services:

- **Backend:** FastAPI Commerce API
- **MCP:** Remote Streamable HTTP MCP server
- **Frontend:** Streamlit application

The MCP server uses the `API_URL` environment variable to connect to the backend.

The Streamlit frontend uses the `MCP_URL` environment variable to connect to the remote MCP server.

Sensitive credentials and API tokens should not be committed to GitHub.

---

## ⚠️ Known Limitations

- The current implementation uses JSON datasets for restaurant and dish information.
- User profiles, carts, confirmations, and orders are stored in backend in-memory state. They may be reset when the backend restarts.
- The current chat interface uses a lightweight command router to invoke MCP tools; it is not connected to an external LLM provider.
- Persistent database storage and integration with an external LLM are possible future improvements.

---

## 🌱 Project Goal

Twiggy Genie demonstrates how FastAPI, Streamlit, and the Model Context Protocol can work together to provide an integrated food-ordering experience through reusable tools and authenticated API interactions.

---

**Built with ❤️ using Python, FastAPI, Streamlit, and MCP.**
