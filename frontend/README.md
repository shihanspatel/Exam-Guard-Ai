# ExamGuard AI - Frontend

This is the frontend interface for the ExamGuard AI application. It is built using **Vue 3** and **Vite**, providing a fast and reactive user experience.

## Features
- Vue 3 Composition API setup.
- Vue Router for navigation.
- Automatically proxies `/api` requests to the local backend during development.
- Built-in connection check with the backend API on the home page.

## Prerequisites
- Node.js (v22 or newer recommended)
- npm or yarn

## Getting Started

1. **Install Dependencies**
   Navigate to the `frontend` folder and run:
   ```bash
   npm install
   ```

2. **Run the Development Server**
   ```bash
   npm run dev
   ```
   The application will start, typically at `http://localhost:5173`.

## Architecture
The frontend is configured to communicate with the FastAPI backend. During development, Vite's proxy (`vite.config.js`) forwards all `/api/*` traffic to `http://127.0.0.1:8000`, bypassing CORS issues and simplifying local testing.
