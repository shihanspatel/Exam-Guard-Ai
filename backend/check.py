import os
from ultralytics import YOLO

def main():
    # Use the correct path for the trained model
    # model_path = os.path.join("models", "best.pt")
    base_dir = os.path.dirname(os.path.abspath(__file__))
    candidate_paths = [
        os.path.join(base_dir, "models", "trained_model", "weights", "best.pt"),
        os.path.join(base_dir, "models", "best.pt"),
        os.path.join(base_dir, "runs", "detect", "models", "trained_model", "weights", "best.pt"),
    ]
    
    model_path = None
    for p in candidate_paths:
        if os.path.exists(p):
            model_path = p
            break
            
    if not model_path:
        print(f"[ERROR] Trained model file not found in any of:")
        for p in candidate_paths:
            print(f"  - {p}")
        return

    print(f"[INFO] Successfully loaded YOUR custom trained model from: {model_path}")
    model = YOLO(model_path)
    
    # Path to test images
    test_images_dir = os.path.join("image")
    output_dir = "model_output3"
    
    print(f"\n[INFO] Running predictions on images in: {test_images_dir}")
    print(f"[INFO] Annotated images will be saved in: {output_dir}\n")

    # Run prediction
    results = model.predict(
        source=test_images_dir,
        save=True,               
        project=".",             
        name=output_dir,         
        exist_ok=True,           
        conf=0.20,               # Set to 0.20 so all students in the classroom are captured
        iou=0.50
    )
    
    # Print results and show popups
    for r in results:
        boxes = r.boxes
        file_name = os.path.basename(r.path)
        print(f"[{file_name}] -> Found {len(boxes)} object(s)")
        for box in boxes:
            cls_id = int(box.cls[0])
            conf = float(box.conf[0])
            print(f"    - {model.names[cls_id]} ({conf:.2f})")
    
    print(f"\n[INFO] Check complete! All highlighted images are saved in '{output_dir}'.")

if __name__ == "__main__":
    main()
