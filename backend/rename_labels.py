import os
import glob

def rename_labels():
    project_dir = "d:\\SSIP\\Exam-Guard-Ai\\backend\\project-8-at-2026-10-02-12-14-12fd82aa"
    images_dir = os.path.join(project_dir, "images")
    labels_dir = os.path.join(project_dir, "labels")
    
    # Get sorted list of images and labels
    images = sorted([f for f in os.listdir(images_dir) if f.endswith(('.jpg', '.png', '.jpeg'))])
    labels = sorted([f for f in os.listdir(labels_dir) if f.endswith('.txt')])
    
    if len(images) != len(labels):
        print(f"[ERROR] Mismatch! Images: {len(images)} | Labels: {len(labels)}")
        return
        
    print(f"[INFO] Found {len(images)} images and {len(labels)} labels. Renaming labels to match images...")
    
    renamed_count = 0
    for img_file, lbl_file in zip(images, labels):
        # Extract filename without extension
        img_name = os.path.splitext(img_file)[0]
        
        # New label path
        old_lbl_path = os.path.join(labels_dir, lbl_file)
        new_lbl_path = os.path.join(labels_dir, f"{img_name}.txt")
        
        # Rename the label file
        os.rename(old_lbl_path, new_lbl_path)
        renamed_count += 1
        
    print(f"[SUCCESS] Successfully renamed {renamed_count} label files to match the image names!")

if __name__ == "__main__":
    rename_labels()
