from fastapi import APIRouter, UploadFile, File, HTTPException
from pydantic import BaseModel
import torch
from ultralytics import YOLO
from PIL import Image
import io

router = APIRouter()

# Load YOLO model globally so it's not reloaded on every request
device = 0 if torch.cuda.is_available() else "cpu"
print(f"Loading YOLO model on device: {device}")
model = YOLO("models/yolo11n.pt")
model.to(device)

class StatusResponse(BaseModel):
    status: str
    message: str

@router.get("/status", response_model=StatusResponse)
async def get_status():
    return {"status": "success", "message": "Backend API is connected and running!"}

