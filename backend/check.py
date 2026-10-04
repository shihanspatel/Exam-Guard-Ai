import os
from ultralytics import YOLO

def main():
    # Load your custom trained model directly from where it was saved after training
    model_path = os.path.join("models", "best.pt")
    
    if not os.path.exists(model_path):
        print(f"[ERROR] Model file not found at {model_path}!")
        return

    print(f"[INFO] Successfully loaded YOUR custom trained model from: {model_path}")

    model = YOLO(model_path)
    
    # Path to test images
    # test_images_dir = os.path.join("dataset", "test", "images")
    test_images_dir = os.path.join("image")
    output_dir = "model_output1"
    
    print(f"\n[INFO] Running predictions on images in: {test_images_dir}")
    print(f"[INFO] Annotated images will be saved in: {output_dir}\n")

    # Run prediction and save results with bounding boxes
    # project="." and name="model_output" ensures it saves directly in backend/model_output
    results = model.predict(
        source=test_images_dir,
        save=True,               # Save images with bounding boxes
        project=".",             # Base project directory
        name=output_dir,         # Output folder name
        exist_ok=True,           # Overwrite or use the existing folder
        conf=0.25                # Lowered threshold to see more detections
    )
    
    print(f"\n[INFO] Check complete! All highlighted images are saved in '{output_dir}'.")

if __name__ == "__main__":
    main()
