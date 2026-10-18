import os
import shutil
import random
import yaml
from collections import Counter

def main():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    
    # 4 Source directories exported from Label Studio
    source_dirs = [
        os.path.join(base_dir, "project-1-at-2026-10-18-16-48-6a90d2bd"),
        os.path.join(base_dir, "project-8-at-2026-10-18-10-58-3c3abd21"),
        os.path.join(base_dir, "project-9-at-2026-10-18-11-12-01f0619c"),
        os.path.join(base_dir, "project-11-at-2026-10-18-09-47-6ef9212d (1)")
    ]
    
    target_dir = os.path.join(base_dir, "dataset")
    
    print("=" * 60)
    print("       EXAMGUARD AI - DATASET PREPARATION PIPELINE")
    print("=" * 60)
    
    # Verify source folders exist
    valid_sources = []
    for s_dir in source_dirs:
        if os.path.exists(s_dir):
            valid_sources.append(s_dir)
        else:
            print(f"[WARNING] Source directory not found: {s_dir}")
            
    if not valid_sources:
        print("[ERROR] No valid source directories found. Aborting.")
        return
        
    print(f"[INFO] Found {len(valid_sources)} source folders.")
    
    # Read classes from the first valid classes.txt or use canonical list
    classes = []
    for s_dir in valid_sources:
        classes_file = os.path.join(s_dir, "classes.txt")
        if os.path.exists(classes_file):
            with open(classes_file, "r", encoding="utf-8") as f:
                c_list = [line.strip() for line in f if line.strip()]
                if c_list and not classes:
                    classes = c_list
                    
    if not classes:
        classes = ["normal", "prohibited object", "spying", "using phone"]
        
    print(f"[INFO] Target Classes ({len(classes)}): {classes}")
    
    # Gather image and label pairs from all folders
    all_samples = []
    seen_dest_names = set()
    
    for s_dir in valid_sources:
        folder_name = os.path.basename(s_dir)
        source_imgs = os.path.join(s_dir, "images")
        source_lbls = os.path.join(s_dir, "labels")
        
        if not os.path.exists(source_imgs):
            print(f"[WARNING] Missing 'images' folder in {folder_name}")
            continue
            
        imgs = [f for f in os.listdir(source_imgs) if f.lower().endswith(('.png', '.jpg', '.jpeg'))]
        folder_count = 0
        
        for img_name in sorted(imgs):
            src_img_path = os.path.join(source_imgs, img_name)
            base_name, ext = os.path.splitext(img_name)
            src_lbl_path = os.path.join(source_lbls, f"{base_name}.txt")
            
            # Prevent filename collision across multiple folders
            dest_img_name = img_name
            if dest_img_name in seen_dest_names:
                prefix = folder_name.split("-")[1] if "-" in folder_name else "p"
                dest_img_name = f"{prefix}_{img_name}"
            seen_dest_names.add(dest_img_name)
            
            dest_lbl_name = os.path.splitext(dest_img_name)[0] + ".txt"
            
            # Read labels to count classes and verify
            class_ids_in_sample = []
            if os.path.exists(src_lbl_path):
                with open(src_lbl_path, "r", encoding="utf-8") as lf:
                    for line in lf:
                        parts = line.strip().split()
                        if parts:
                            try:
                                class_ids_in_sample.append(int(parts[0]))
                            except ValueError:
                                pass
                                
            all_samples.append({
                "src_img": src_img_path,
                "src_lbl": src_lbl_path if os.path.exists(src_lbl_path) else None,
                "dest_img_name": dest_img_name,
                "dest_lbl_name": dest_lbl_name,
                "folder": folder_name,
                "classes": class_ids_in_sample
            })
            folder_count += 1
            
        print(f"  - {folder_name}: {folder_count} images loaded")
        
    print(f"\n[INFO] Total combined images across all folders: {len(all_samples)}")
    
    # Clean and re-create target directory structure
    if os.path.exists(target_dir):
        print(f"[INFO] Cleaning existing dataset directory: {target_dir}")
        shutil.rmtree(target_dir)
        
    for split in ["train", "val"]:
        os.makedirs(os.path.join(target_dir, split, "images"), exist_ok=True)
        os.makedirs(os.path.join(target_dir, split, "labels"), exist_ok=True)
        
    # Split into 80% Train, 20% Val with fixed seed for balanced, reproducible split
    random.seed(42)
    random.shuffle(all_samples)
    
    split_index = int(len(all_samples) * 0.8)
    train_samples = all_samples[:split_index]
    val_samples = all_samples[split_index:]
    
    def copy_samples(samples, split_name):
        class_counter = Counter()
        for sample in samples:
            # Copy image
            dst_img = os.path.join(target_dir, split_name, "images", sample["dest_img_name"])
            shutil.copy2(sample["src_img"], dst_img)
            
            # Copy label
            dst_lbl = os.path.join(target_dir, split_name, "labels", sample["dest_lbl_name"])
            if sample["src_lbl"]:
                shutil.copy2(sample["src_lbl"], dst_lbl)
            else:
                # Create empty label file for background images if none exists
                open(dst_lbl, "w").close()
                
            for cid in sample["classes"]:
                class_counter[cid] += 1
                
        return class_counter

    print("\n[INFO] Copying files to 'dataset/train' and 'dataset/val'...")
    train_counts = copy_samples(train_samples, "train")
    val_counts = copy_samples(val_samples, "val")
    
    # Generate data.yaml with clean absolute path (forward slashes)
    abs_target_dir = os.path.abspath(target_dir).replace("\\", "/")
    yaml_content = {
        "path": abs_target_dir,
        "train": "train/images",
        "val": "val/images",
        "names": {i: name for i, name in enumerate(classes)}
    }
    
    yaml_path = os.path.join(target_dir, "data.yaml")
    with open(yaml_path, "w", encoding="utf-8") as f:
        yaml.dump(yaml_content, f, sort_keys=False)
        
    print("\n" + "=" * 60)
    print("                 DATASET SUMMARY")
    print("=" * 60)
    print(f"Total Images: {len(all_samples)}")
    print(f"Train Set:    {len(train_samples)} images ({len(train_samples)/len(all_samples)*100:.1f}%)")
    print(f"Val Set:      {len(val_samples)} images ({len(val_samples)/len(all_samples)*100:.1f}%)")
    print("-" * 60)
    print("Class Distribution (Bounding Box Counts):")
    print(f"{'Class ID':<10} {'Class Name':<20} {'Train':<10} {'Val':<10} {'Total':<10}")
    print("-" * 60)
    for i, name in enumerate(classes):
        tr = train_counts.get(i, 0)
        vl = val_counts.get(i, 0)
        tot = tr + vl
        print(f"{i:<10} {name:<20} {tr:<10} {vl:<10} {tot:<10}")
    print("=" * 60)
    print(f"[SUCCESS] data.yaml generated at: {yaml_path}")
    print("[INFO] Dataset preparation complete! You can now run train_model.py on your system.")
    print("=" * 60)

if __name__ == "__main__":
    main()
