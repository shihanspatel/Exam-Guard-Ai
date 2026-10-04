import os
import cv2
import shutil
from ultralytics import YOLO

def main():
    # Paths
    source_dir = os.path.join("dataaset", "train")
    target_img_dir = os.path.join("dataset", "train", "images")
    target_lbl_dir = os.path.join("dataset", "train", "labels")
    
    # Create target directories
    os.makedirs(target_img_dir, exist_ok=True)
    os.makedirs(target_lbl_dir, exist_ok=True)
    
    # Get all class folders
    if not os.path.exists(source_dir):
        print(f"[ERROR] Could not find folder: {source_dir}")
        return
        
    class_names = [d for d in os.listdir(source_dir) if os.path.isdir(os.path.join(source_dir, d))]
    class_names.sort() # Ensure consistent ordering
    
    print(f"[INFO] Found {len(class_names)} classes: {class_names}")
    
    # We will use the pre-trained yolo11n.pt to automatically find the "person" in the image
    # and we will assign them the label from the folder name!
    print("[INFO] Loading YOLO for auto-bounding boxes...")
    model = YOLO(os.path.join("models", "yolo11n.pt"))
    
    for class_id, class_name in enumerate(class_names):
        folder_path = os.path.join(source_dir, class_name)
        images = [f for f in os.listdir(folder_path) if f.endswith(('.jpg', '.jpeg', '.png'))]
        
        print(f"\n[INFO] Auto-labeling {len(images)} images for class '{class_name}' (ID: {class_id})")
        
        for img_name in images:
            img_path = os.path.join(folder_path, img_name)
            
            # Run YOLO to find people
            results = model.predict(source=img_path, conf=0.25, verbose=False)
            
            # Prepare to save
            new_img_path = os.path.join(target_img_dir, f"{class_name}_{img_name}")
            lbl_path = os.path.join(target_lbl_dir, f"{class_name}_{img_name.rsplit('.', 1)[0]}.txt")
            
            # Copy image to new dataset folder
            shutil.copy(img_path, new_img_path)
            
            with open(lbl_path, "w") as f:
                for r in results:
                    for box in r.boxes:
                        # yolo11n.pt class 0 is 'person'. We only want to label people.
                        if int(box.cls[0]) == 0:
                            # Get normalized coordinates (center_x, center_y, width, height)
                            x, y, w, h = box.xywhn[0]
                            # Write line with OUR new class_id instead of the default 0
                            f.write(f"{class_id} {float(x):.6f} {float(y):.6f} {float(w):.6f} {float(h):.6f}\n")
                            
    # Generate the new data.yaml
    yaml_path = os.path.join("dataset", "data.yaml")
    with open(yaml_path, "w") as f:
        f.write("path: ../dataset\n")
        f.write("train: train/images\n")
        f.write("val: train/images  # Using train for val just for testing\n")
        f.write("names:\n")
        for i, name in enumerate(class_names):
            f.write(f"  {i}: {name}\n")
            
    print(f"\n[SUCCESS] Auto-labeling complete!")
    print(f"[INFO] New dataset is ready in 'dataset/' folder.")
    print(f"[INFO] You can now run train_model.py to train your model!")

if __name__ == "__main__":
    main()
