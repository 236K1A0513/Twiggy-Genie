# Twiggy Genie — Architecture

## 1. Overview

Twiggy Genie is a food-ordering application built with Python, FastAPI,
Streamlit, and the Model Context Protocol (MCP).

It contains three main services:
- FastAPI Commerce API
- Remote MCP Server using Streamable HTTP
- Streamlit frontend

## 2. Architecture Diagram

```mermaid
flowchart TD
    U[User / Browser] --> F[Streamlit Frontend]
    F -->|MCP tool calls| M[Remote MCP Server]
    M -->|HTTP requests with user token| A[FastAPI Commerce API]
    A --> D[JSON Restaurant and Dish Datasets]
    A --> S[In-memory Users, Carts, Confirmations and Orders]