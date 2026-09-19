# ExamGuard AI - Backend

This is the backend service for the ExamGuard AI application. It is built using **FastAPI** and uses **PyTorch** and **Ultralytics YOLO** for AI-based object detection tasks.

## Features
- Fast, modern Python web API built with FastAPI.
- Modular architecture with routes separated in the `api/` folder.
- Pre-configured CORS middleware for seamless frontend integration.
- AI Object Detection ready using YOLO.

## Prerequisites
- Python 3.11 (Recommended)
- Virtual Environment setup (e.g., `.venv`)

## Getting Started

1. **Activate the Virtual Environment**
   ```powershell
   # Windows PowerShell
   .\.venv\Scripts\Activate.ps1
   ```

2. **Install Requirements**
   ```bash
   pip install -r requirements.txt
   ```
   *(Note: If you have a compatible GPU, install the CUDA version of PyTorch for significantly faster AI inference as noted in `requirements.txt`)*

3. **Run the Development Server**
   Make sure you are in the `backend` directory, then start Uvicorn:
   ```bash
   uvicorn main:app --reload
   ```
   The API will be available at `http://127.0.0.1:8000`.

## API Documentation
Once the server is running, you can access the automatically generated interactive API documentation at:
- **Swagger UI**: `http://127.0.0.1:8000/docs`
- **ReDoc**: `http://127.0.0.1:8000/redoc`
