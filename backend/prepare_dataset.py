import os
import shutil
import random
import yaml

def main():
    source_dir = "project-8-at-2026-10-02-12-14-12fd82aa"
    target_dir = "dataset"
    
    source_imgs = os.path.join(source_dir, "images")
    source_lbls = os.path.join(source_dir, "labels")
    classes_file = os.path.join(source_dir, "classes.txt")
    
    if not os.path.exists(source_dir):
        print(f"[ERROR] Could not find folder: {source_dir}")
        return
        
    # Read classes
    with open(classes_file, "r") as f:
        classes = [line.strip() for line in f.readlines() if line.strip()]
        
    print(f"[INFO] Found {len(classes)} classes: {classes}")
    
    # Create fresh dataset directory structure
    if os.path.exists(target_dir):
        shutil.rmtree(target_dir)
        
    for split in ["train", "val"]:
        os.makedirs(os.path.join(target_dir, split, "images"), exist_ok=True)
        os.makedirs(os.path.join(target_dir, split, "labels"), exist_ok=True)
        
    # Get all images
    all_images = [f for f in os.listdir(source_imgs) if f.lower().endswith(('.png', '.jpg', '.jpeg'))]
    random.shuffle(all_images)
    
    # 80% Train, 20% Val split
    split_index = int(len(all_images) * 0.8)
    train_imgs = all_images[:split_index]
    val_imgs = all_images[split_index:]
    
    def copy_data(img_list, split_name):
        print(f"[INFO] Copying {len(img_list)} images to {split_name}...")
        for img_name in img_list:
            # Copy image
            src_img = os.path.join(source_imgs, img_name)
            dst_img = os.path.join(target_dir, split_name, "images", img_name)
            shutil.copy2(src_img, dst_img)
            
            # Copy label if it exists
            lbl_name = os.path.splitext(img_name)[0] + ".txt"
            src_lbl = os.path.join(source_lbls, lbl_name)
            dst_lbl = os.path.join(target_dir, split_name, "labels", lbl_name)
            
            if os.path.exists(src_lbl):
                shutil.copy2(src_lbl, dst_lbl)
                
    copy_data(train_imgs, "train")
    copy_data(val_imgs, "val")
    
    # Generate data.yaml with ABSOLUTE paths
    abs_target_dir = os.path.abspath(target_dir).replace("\\", "/")
    yaml_content = {
        "path": abs_target_dir,
        "train": "train/images",
        "val": "val/images",
        "names": {i: name for i, name in enumerate(classes)}
    }
    
    yaml_path = os.path.join(target_dir, "data.yaml")
    with open(yaml_path, "w") as f:
        yaml.dump(yaml_content, f, sort_keys=False)
        
    print(f"\n[SUCCESS] Dataset split and prepared successfully!")
    print(f"[INFO] Train images: {len(train_imgs)}")
    print(f"[INFO] Val images:   {len(val_imgs)}")
    print(f"[INFO] Generated {yaml_path}")
    print("[INFO] You can now run python train_model.py!")

if __name__ == "__main__":
    main()
