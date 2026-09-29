import json
import os

def convert_coco_to_yolo(json_path, output_dir):
    with open(json_path, 'r') as f:
        data = json.load(f)
        
    os.makedirs(output_dir, exist_ok=True)
    
    # Create mapping from image_id to image details
    images = {img['id']: img for img in data.get('images', [])}
    
    # Check if there are categories and map them to 0-indexed continuous integers
    # COCO categories could have any ID, but YOLO needs 0..N-1
    # We map them in the order they appear in the categories list, which aligns with data.yaml
    categories = {cat['id']: idx for idx, cat in enumerate(data.get('categories', []))}
    
    # Group annotations by image_id
    annotations_by_img = {}
    for ann in data.get('annotations', []):
        img_id = ann['image_id']
        if img_id not in annotations_by_img:
            annotations_by_img[img_id] = []
        annotations_by_img[img_id].append(ann)
        
    for img_id, img_info in images.items():
        # Sometimes image paths have directories in them, we just want the filename
        file_name = os.path.basename(img_info['file_name'])
        txt_name = os.path.splitext(file_name)[0] + '.txt'
        txt_path = os.path.join(output_dir, txt_name)
        
        with open(txt_path, 'w') as out_f:
            if img_id in annotations_by_img:
                for ann in annotations_by_img[img_id]:
                    cat_id = ann['category_id']
                    
                    bbox = ann['bbox']
                    x_min, y_min, w, h = bbox
                    img_w = img_info['width']
                    img_h = img_info['height']
                    
                    x_center = x_min + (w / 2.0)
                    y_center = y_min + (h / 2.0)
                    
                    # Normalize
                    x_center /= img_w
                    y_center /= img_h
                    w /= img_w
                    h /= img_h
                    
                    class_idx = categories[cat_id]
                    out_f.write(f"{class_idx} {x_center:.6f} {y_center:.6f} {w:.6f} {h:.6f}\n")

if __name__ == '__main__':
    print("Converting train dataset...")
    convert_coco_to_yolo('dataset/train/_annotations.coco.json', 'dataset/train/labels')
    print("Converting test dataset...")
    if os.path.exists('dataset/test/_annotations.coco.json'):
        convert_coco_to_yolo('dataset/test/_annotations.coco.json', 'dataset/test/labels')
    print("Done!")
