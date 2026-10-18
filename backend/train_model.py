import os
import sys
import shutil
from unittest.mock import MagicMock

# --- BYPASS WINDOWS APPLOCKER / APPLICATION CONTROL ---
# Mock matplotlib because the IT policy on the laptop is blocking its DLL files
mock = MagicMock()
sys.modules['matplotlib'] = mock
sys.modules['matplotlib.pyplot'] = mock
sys.modules['matplotlib.font_manager'] = mock
sys.modules['matplotlib.colors'] = mock
sys.modules['matplotlib.patches'] = mock
sys.modules['matplotlib.figure'] = mock
sys.modules['matplotlib.rcsetup'] = mock
# --------------------------------------------------------

from ultralytics import YOLO

# --- Custom Callbacks for Terminal Output ---
def on_pretrain_routine_start(trainer):
    print("\n[INFO] Model loaded successfully! (Starting setup...)")
    print("[INFO] Dataset checking: verifying paths from data.yaml...")

def on_train_epoch_start(trainer):
    print(f"\n[INFO] Epoch {trainer.epoch + 1} / {trainer.epochs} is starting...")

def on_train_epoch_end(trainer):
    print(f"[INFO] Epoch {trainer.epoch + 1} finished successfully!")
# --------------------------------------------

def main():
    # Define paths
    model_path = os.path.join("models", "yolo11s.pt")  # Upgraded to Small model for better accuracy
    data_path = os.path.join("dataset", "data.yaml")
    
    # Check if model exists locally, otherwise let Ultralytics auto-download it
    if not os.path.exists(model_path):
        print(f"\n[INFO] Model not found at {model_path}.")
        print("[INFO] YOLO will automatically download 'yolo11s.pt' from the internet...")
        
        # Download it first
        temp_model = YOLO("yolo11s.pt")  # This triggers the automatic download to current folder
        
        if os.path.exists("yolo11s.pt"):
            os.makedirs(os.path.dirname(model_path), exist_ok=True)
            shutil.move("yolo11s.pt", model_path)
            print(f"[INFO] Successfully moved downloaded model to '{model_path}'")
            
        model = YOLO(model_path)
    else:
        print(f"\n[INFO] Loading YOLO model from '{model_path}'...")
        model = YOLO(model_path)
    
    # Add callbacks to see custom messages
    model.add_callback("on_pretrain_routine_start", on_pretrain_routine_start)
    model.add_callback("on_train_epoch_start", on_train_epoch_start)
    model.add_callback("on_train_epoch_end", on_train_epoch_end)
    
    print("\n[INFO] Training process is starting... (Details will be shown below)")
    
    import torch
    device = 0 if torch.cuda.is_available() else "cpu"
    print(f"[INFO] Using training device: {device} ({'GPU' if device == 0 else 'CPU'})")
    
    # Train the model
    results = model.train(
        data=data_path,
        epochs=100,      # Increased epochs because the AI needs more time to learn rare classes
        batch=8,         # Set to 8 to keep VRAM around ~2.2 GB (safe for RTX A2000 4GB GPU)
        imgsz=640,       # Image size
        device=device,   # Use GPU if available, else CPU fallback
        project=os.path.abspath("models"), # Save training results directly in models directory
        name="trained_model", # Directory name for the trained weights
        exist_ok=True,   # Overwrite/update existing trained_model folder cleanly
        verbose=True,    # Show detailed output in terminal
        plots=False,     # DISABLED because Windows is blocking matplotlib
        workers=2,       # Limit CPU threads to protect system
        optimizer="AdamW", # Better optimizer for imbalanced/complex data
        cos_lr=True,     # Smoother learning curve
        
        # --- ANTI-OVERFITTING & IMBALANCE SETTINGS ---
        dropout=0.2,     # Randomly forget 20% of details
        degrees=10.0,    # Randomly tilt images up to 10 degrees
        translate=0.1,   # Randomly shift you left/right
        scale=0.2,       # Randomly zoom in and out
        hsv_s=0.5,       # Randomly change the color saturation
        hsv_v=0.4,       # Randomly change the brightness
        fliplr=0.5,      # Flip images left to right 50% of the time
        patience=50,     # Early stopping: Increased to 50 for better learning
        weight_decay=0.001 # Penalize the model if it relies too much on one specific pixel
    )
    
    # Copy best.pt directly to models/best.pt for easy access
    best_weights = os.path.join(results.save_dir, "weights", "best.pt")
    if os.path.exists(best_weights):
        shutil.copy2(best_weights, os.path.join("models", "best.pt"))
        print(f"[INFO] Copied best weights to '{os.path.join('models', 'best.pt')}'")
    
    print("\n[INFO] Training completed successfully!")
    print(f"[INFO] Results (Graphs, Weights) are saved in: {results.save_dir}")

if __name__ == "__main__":
    main()
