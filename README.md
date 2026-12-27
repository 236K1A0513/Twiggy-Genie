# 🌿 Twiggy Genie

**AI-Powered Food Ordering Assistant using FastAPI, MCP, and Streamlit**

Twiggy Genie is an AI-powered food ordering application that helps users discover restaurants, explore menus, manage carts, place orders, and track deliveries.

## 🚀 Features

- Search restaurants by city and cuisine.
- Explore restaurant menus.
- Add and remove items from cart.
- Preview orders before placing them.
- Place orders with confirmation.
- Track order status.
- Cancel eligible orders.
- Simulate delivery progress.
- Apply dietary and allergen restrictions.
- Estimate delivery time.
- Require additional confirmation for high-value orders.

## 🛠️ Tech Stack

- Python
- FastAPI
- Streamlit
- MCP (Model Context Protocol)
- HTTPX
- Pandas

## 📁 Project Structure

```text
Twiggy-Genie/
├── backend/
│   ├── main.py
│   └── mcp_server.py
├── frontend/
│   └── app.py
├── dataset/
│   ├── restaurants.json
│   ├── dishes.json
│   └── intents.json
├── evaluation/
│   └── eval.py
└── README.md
```

## ⚙️ Setup Instructions

### 1. Clone the repository

```bash
git clone <YOUR_GITHUB_REPOSITORY_URL>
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
pip install fastapi uvicorn pandas "mcp[cli]<2" httpx streamlit
```

## ▶️ Run the Application

Open three separate terminals. Activate the virtual environment in each terminal.

### Terminal 1 — FastAPI Backend

```bash
python -m uvicorn backend.main:app --reload
```

Backend: http://127.0.0.1:8000

API documentation: http://127.0.0.1:8000/docs

### Terminal 2 — MCP Server

```bash
python -m backend.mcp_server
```

MCP endpoint: http://127.0.0.1:8001/mcp/

### Terminal 3 — Streamlit Frontend

```bash
streamlit run frontend/app.py
```

Frontend: http://localhost:8501

## 🔧 MCP Tools

- `search_restaurants`
- `get_menu`
- `add_to_cart`
- `view_cart`
- `remove_from_cart`
- `preview_order`
- `place_order`
- `track_order`
- `cancel_order`
- `simulate_order`

## 🧪 Evaluation

Run the evaluation script while the FastAPI backend is running:

```bash
python evaluation/eval.py
```

The current evaluation run completed successfully with **27 tests passed and 0 failures**.

## 🔐 Safety and Validation

- User authentication using generated tokens.
- Dietary preference validation.
- Allergen checks.
- Restaurant availability checks.
- Order confirmation before placement.
- Additional confirmation for high-value orders.
- Order cancellation restrictions based on order status.

## 🌱 Project Goal

Twiggy Genie demonstrates how an AI-powered food ordering assistant can use APIs and the Model Context Protocol (MCP) to interact with commerce services and complete food-ordering workflows.

---

**Built with Python, FastAPI, Streamlit, and MCP.**