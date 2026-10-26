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

## Model Training

To train the YOLO object detection model using the prepared dataset, run the following command manually. The script uses the base `yolo11n.pt` model and the dataset configuration at `dataset/data.yaml`:

```bash
python train_model.py
```
*(Note: Training might take some time depending on your hardware.)*

## Multi-Camera Live Surveillance (3 Cameras on Raspberry Pi 5)

Run the real-time 3-camera monitoring system:

```bash
python multi_camera_live.py
```

### Options & Features:
- **Configure Cameras**: Edit [`camera_config.json`](file:///d:/SSIP/Exam-Guard-Ai/backend/camera_config.json) to set your USB camera indices (0, 1, 2) or RTSP / IP camera URLs.
- **Demo Mode**: If testing on a laptop with only 1 camera, run demo mode to simulate all 3 feeds:
  ```bash
  python multi_camera_live.py --demo
  ```
- **Export to NCNN (3x Speedup on Pi 5)**:
  ```bash
  python multi_camera_live.py --export-ncnn
  ```
- **2x2 Command Center**: Displays 3 camera streams in real-time alongside a live Security Audit Desk with violation counts, student headcounts, and automatic evidence snapshot capture to the `incidents/` folder.
- **Controls**: Press `q` to quit, `s` to manually capture a snapshot, `r` to reset the alert feed.

