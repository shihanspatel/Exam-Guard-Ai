import cv2
import os
from ultralytics import YOLO

def draw_clean_hud(image, result, model_names, alerts_only=False):
    """
    Renders a modern, clean, non-cluttered CCTV HUD overlay:
    - Removes visual clutter for 'normal' students with thin sleek lines
    - Prominently highlights cheating / phone / spying violations
    - Renders a professional dark glassmorphic top status bar
    """
    annotated = image.copy()
    h, w, _ = annotated.shape
    boxes = result.boxes
    
    # Count stats
    stats = {name: 0 for name in model_names.values()}
    for b in boxes:
        name = model_names[int(b.cls[0])]
        stats[name] = stats.get(name, 0) + 1
        
    palette = {
        'normal': (70, 200, 70),           # Sleek Emerald Green
        'spying': (30, 160, 255),          # Vivid Amber / Orange
        'using phone': (40, 40, 245),       # Bright Alert Red
        'prohibited object': (180, 20, 210) # Crimson Purple
    }
    
    # Sort: normal first, violations on top
    sorted_boxes = sorted(boxes, key=lambda b: 1 if model_names[int(b.cls[0])] != 'normal' else 0)
    
    for box in sorted_boxes:
        cls_id = int(box.cls[0])
        conf = float(box.conf[0])
        cls_name = model_names[cls_id]
        x1, y1, x2, y2 = map(int, box.xyxy[0].tolist())
        
        is_violation = (cls_name != 'normal')
        
        # In alerts_only mode, skip drawing boxes around normal students completely
        if alerts_only and not is_violation:
            continue
            
        color = palette.get(cls_name, (255, 255, 255))
        
        if is_violation:
            # 2px bold warning box
            cv2.rectangle(annotated, (x1, y1), (x2, y2), color, 2)
            label = f"{cls_name.upper()} {int(conf * 100)}%"
            (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_DUPLEX, 0.42, 1)
            badge_y1 = max(0, y1 - th - 6)
            cv2.rectangle(annotated, (x1, badge_y1), (x1 + tw + 8, y1), color, -1)
            cv2.putText(annotated, label, (x1 + 4, y1 - 4), cv2.FONT_HERSHEY_DUPLEX, 0.42, (255, 255, 255), 1, cv2.LINE_AA)
        else:
            # 1px thin, elegant line for normal students (never blocks faces)
            cv2.rectangle(annotated, (x1, y1), (x2, y2), color, 1)
            label = "normal"
            (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.32, 1)
            badge_y1 = max(0, y1 - th - 4)
            cv2.rectangle(annotated, (x1, badge_y1), (x1 + tw + 4, y1), (50, 160, 50), -1)
            cv2.putText(annotated, label, (x1 + 2, y1 - 2), cv2.FONT_HERSHEY_SIMPLEX, 0.32, (255, 255, 255), 1, cv2.LINE_AA)
            
    # Sleek top HUD banner
    overlay = annotated.copy()
    cv2.rectangle(overlay, (0, 0), (w, 36), (18, 18, 22), -1)
    cv2.addWeighted(overlay, 0.85, annotated, 0.15, 0, annotated)
    
    n_phone = stats.get('using phone', 0)
    n_spy = stats.get('spying', 0)
    n_prob = stats.get('prohibited object', 0)
    n_norm = stats.get('normal', 0)
    total = len(boxes)
    
    hud_info = f"STUDENTS: {total}  |  NORMAL: {n_norm}  |  SPYING: {n_spy}  |  PHONE: {n_phone}"
    has_alert = (n_phone > 0 or n_spy > 0 or n_prob > 0)
    alert_color = (40, 50, 255) if has_alert else (80, 220, 80)
    badge_text = "SUSPICIOUS ACTIVITY" if has_alert else "ALL SECURE"
    
    cv2.putText(annotated, "EXAMGUARD AI", (12, 23), cv2.FONT_HERSHEY_DUPLEX, 0.55, (0, 220, 255), 1, cv2.LINE_AA)
    cv2.putText(annotated, hud_info, (165, 23), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (220, 220, 220), 1, cv2.LINE_AA)
    cv2.putText(annotated, f"[{badge_text}]", (w - 200, 23), cv2.FONT_HERSHEY_DUPLEX, 0.45, alert_color, 1, cv2.LINE_AA)
    
    return annotated


def main():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    candidate_paths = [
        os.path.join(base_dir, "models", "best_ncnn_model"),
        # os.path.join(base_dir, "models", "best.pt"),  # Commented out: .pt is slow on Pi 5 CPU
        # os.path.join(base_dir, "models", "trained_model", "weights", "best.pt"),
        # os.path.join(base_dir, "runs", "detect", "models", "trained_model", "weights", "best.pt"),
    ]
    
    model_path = None
    for p in candidate_paths:
        if os.path.exists(p):
            model_path = p
            break
            
    if not model_path:
        print(f"[ERROR] Model file not found in any of:")
        for p in candidate_paths:
            print(f"  - {p}")
        print("Please train the model first by running: python train_model.py")
        return

    print(f"[INFO] Successfully loaded model from: {model_path}")
    model = YOLO(model_path)
    
    cap = cv2.VideoCapture(0)
    
    if not cap.isOpened():
        print("[ERROR] Could not open webcam.")
        return
        
    print("[INFO] Camera started. Press 'q' to quit.")
    
    while True:
        ret, frame = cap.read()
        if not ret:
            print("[ERROR] Failed to grab frame.")
            break
            
        # Inference with agnostic_nms=True to remove overlapping duplicate boxes
        results = model.predict(
            source=frame,
            conf=0.22,
            iou=0.55,
            agnostic_nms=True,
            verbose=False
        )[0]
        
        # Draw clean HUD
        annotated_frame = draw_clean_hud(frame, results, model.names, alerts_only=False)
        
        cv2.imshow("Exam-Guard-Ai Live Detection", annotated_frame)
        
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break
            
    cap.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    main()
