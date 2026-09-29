import os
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
    model_path = os.path.join("models", "yolo11n.pt")  # User ni base model
    data_path = os.path.join("dataset", "data.yaml")
    
    # Check if model exists
    if not os.path.exists(model_path):
        print(f"Error: Model not found at {model_path}")
        return
        
    print(f"\n[INFO] Loading YOLO model from '{model_path}'...")
    model = YOLO(model_path)
    
    # Add callbacks to see custom messages
    model.add_callback("on_pretrain_routine_start", on_pretrain_routine_start)
    model.add_callback("on_train_epoch_start", on_train_epoch_start)
    model.add_callback("on_train_epoch_end", on_train_epoch_end)
    
    print("\n[INFO] Training process is starting... (Details will be shown below)")
    
    # Train the model
    results = model.train(
        data=data_path,
        epochs=50,       # Number of training epochs
        imgsz=640,       # Image size
        device=0,        # Explicitly use GPU 0
        project="models",# Save training results in models directory
        name="trained_model", # Directory name for the trained weights
        verbose=True,    # Show detailed output in terminal
        plots=True       # Generate training plots
    )
    
    print("\n[INFO] Training completed successfully!")
    print(f"[INFO] Results (Graphs, Weights) are saved in: {results.save_dir}")

if __name__ == "__main__":
    main()
