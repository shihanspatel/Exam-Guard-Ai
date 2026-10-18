import os
import sys
import time
import argparse
import cv2
import torch
from ultralytics import YOLO

def draw_clean_hud(image, result, model_names, frame_idx=0, fps=0.0, alerts_only=False):
    """
    Renders the modern ExamGuard CCTV surveillance HUD on a video frame:
    - Subtle 1px green boxes for normal students
    - Prominent bold red/amber boxes for phone/spying violations
    - Real-time top status bar with active student and violation counts
    """
    annotated = image.copy()
    h, w, _ = annotated.shape
    boxes = result.boxes
    
    # Count statistics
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
            # 1px thin, clean green line for normal students
            cv2.rectangle(annotated, (x1, y1), (x2, y2), color, 1)
            label = "normal"
            (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.32, 1)
            badge_y1 = max(0, y1 - th - 4)
            cv2.rectangle(annotated, (x1, badge_y1), (x1 + tw + 4, y1), (50, 160, 50), -1)
            cv2.putText(annotated, label, (x1 + 2, y1 - 2), cv2.FONT_HERSHEY_SIMPLEX, 0.32, (255, 255, 255), 1, cv2.LINE_AA)
            
    # Top HUD banner (glassmorphic dark bar)
    overlay = annotated.copy()
    cv2.rectangle(overlay, (0, 0), (w, 38), (18, 18, 22), -1)
    cv2.addWeighted(overlay, 0.85, annotated, 0.15, 0, annotated)
    
    n_phone = stats.get('using phone', 0)
    n_spy = stats.get('spying', 0)
    n_prob = stats.get('prohibited object', 0)
    n_norm = stats.get('normal', 0)
    total = len(boxes)
    
    hud_info = f"STUDENTS: {total} | NORMAL: {n_norm} | SPYING: {n_spy} | PHONE: {n_phone}"
    if fps > 0:
        hud_info += f" | {fps:.1f} FPS"
        
    has_alert = (n_phone > 0 or n_spy > 0 or n_prob > 0)
    alert_color = (40, 50, 255) if has_alert else (80, 220, 80)
    badge_text = "SUSPICIOUS ACTIVITY" if has_alert else "ALL SECURE"
    
    cv2.putText(annotated, "EXAMGUARD AI", (12, 24), cv2.FONT_HERSHEY_DUPLEX, 0.55, (0, 220, 255), 1, cv2.LINE_AA)
    cv2.putText(annotated, hud_info, (165, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (220, 220, 220), 1, cv2.LINE_AA)
    cv2.putText(annotated, f"[{badge_text}]", (w - 200, 24), cv2.FONT_HERSHEY_DUPLEX, 0.45, alert_color, 1, cv2.LINE_AA)
    
    return annotated, stats


def find_model_path():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    candidates = [
        os.path.join(base_dir, "models", "best.pt"),
        os.path.join(base_dir, "models", "trained_model", "weights", "best.pt"),
        os.path.join(base_dir, "runs", "detect", "models", "trained_model", "weights", "best.pt"),
    ]
    for p in candidates:
        if os.path.exists(p):
            return p
    return None


def create_demo_video(output_path, images_dir="image", fps=10):
    """Generates a demo test MP4 video from existing classroom frames"""
    images = sorted([f for f in os.listdir(images_dir) if f.lower().endswith(('.jpg', '.png', '.jpeg'))])
    if not images:
        print(f"[ERROR] No images found in {images_dir} to build demo video.")
        return False
        
    first_frame = cv2.imread(os.path.join(images_dir, images[0]))
    h, w, _ = first_frame.shape
    
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(output_path, fourcc, fps, (w, h))
    
    # Loop frames 3 times so the video lasts ~10 seconds
    for _ in range(3):
        for img_name in images:
            frame = cv2.imread(os.path.join(images_dir, img_name))
            out.write(frame)
            
    out.release()
    print(f"[SUCCESS] Demo input video created at: {output_path}")
    return True


def process_video(input_path, output_path, model, conf=0.18, iou=0.50, show_preview=True, alerts_only=False):
    cap = cv2.VideoCapture(input_path)
    if not cap.isOpened():
        print(f"[ERROR] Could not open input video: {input_path}")
        return False
        
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = cap.get(cv2.CAP_PROP_FPS)
    if fps <= 0 or fps > 120:
        fps = 25.0
        
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    
    # Setup VideoWriter
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))
    
    print("\n" + "=" * 65)
    print("           EXAMGUARD AI - MP4 VIDEO CHECKER")
    print("=" * 65)
    print(f"[INFO] Input Video:   {input_path}")
    print(f"[INFO] Output Video:  {output_path}")
    print(f"[INFO] Resolution:    {width}x{height}")
    print(f"[INFO] FPS:           {fps:.2f}")
    print(f"[INFO] Total Frames:  {total_frames if total_frames > 0 else 'Unknown'}")
    print(f"[INFO] Confidence:    {conf} | IoU: {iou}")
    print(f"[INFO] Device:        {'GPU (CUDA:0)' if torch.cuda.is_available() else 'CPU'}")
    print("=" * 65 + "\n")
    
    frame_idx = 0
    start_time = time.time()
    total_alerts = {'using phone': 0, 'spying': 0, 'prohibited object': 0}
    
    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                break
                
            frame_idx += 1
            f_start = time.time()
            
            # YOLO Inference (imgsz=640 matches model training resolution for dense classroom detection)
            results = model.predict(
                source=frame,
                imgsz=640,
                conf=conf,
                iou=iou,
                agnostic_nms=True,
                verbose=False
            )[0]
            
            f_time = time.time() - f_start
            current_fps = 1.0 / f_time if f_time > 0 else fps
            
            # Draw Clean HUD
            annotated_frame, frame_stats = draw_clean_hud(
                frame, results, model.names,
                frame_idx=frame_idx, fps=current_fps, alerts_only=alerts_only
            )
            
            # Track alerts
            for k in total_alerts:
                if frame_stats.get(k, 0) > 0:
                    total_alerts[k] += frame_stats[k]
                    
            # Write to output mp4
            out.write(annotated_frame)
            
            # Progress reporting
            if total_frames > 0:
                pct = (frame_idx / total_frames) * 100
                bar_len = 25
                filled = int(bar_len * frame_idx // total_frames)
                bar = '█' * filled + '-' * (bar_len - filled)
                eta = (total_frames - frame_idx) / current_fps if current_fps > 0 else 0
                sys.stdout.write(f"\r[{bar}] {pct:5.1f}% | Frame {frame_idx}/{total_frames} | {current_fps:4.1f} FPS | ETA: {eta:4.1f}s")
            else:
                sys.stdout.write(f"\rProcessing frame {frame_idx}... | {current_fps:4.1f} FPS")
            sys.stdout.flush()
            
            # Optional live preview window
            if show_preview:
                cv2.imshow("ExamGuard AI - MP4 Checker Preview (Press 'q' to stop)", annotated_frame)
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    print("\n[WARNING] Process interrupted by user!")
                    break
                    
    finally:
        cap.release()
        out.release()
        if show_preview:
            cv2.destroyAllWindows()
            
    total_time = time.time() - start_time
    avg_fps = frame_idx / total_time if total_time > 0 else 0
    
    print("\n\n" + "=" * 65)
    print("                    PROCESSING COMPLETE")
    print("=" * 65)
    print(f"Total Frames Processed: {frame_idx}")
    print(f"Total Time Taken:        {total_time:.2f} seconds ({avg_fps:.1f} avg FPS)")
    print(f"Incidents Flagged:")
    print(f"  - Phone Use Detected:       {total_alerts['using phone']} frame instances")
    print(f"  - Spying/Cheating Detected: {total_alerts['spying']} frame instances")
    print(f"  - Prohibited Items:         {total_alerts['prohibited object']} frame instances")
    print("-" * 65)
    print(f"[SUCCESS] Output Video Saved: {os.path.abspath(output_path)}")
    print("=" * 65 + "\n")
    return True


def main():
    parser = argparse.ArgumentParser(description="ExamGuard AI - MP4 Video Processor & Checker")
    parser.add_argument("video_file", nargs="?", default="", help="Optional path to input .mp4 video file")
    parser.add_argument("-i", "--input", type=str, default="", help="Path to input .mp4 video file")
    parser.add_argument("-o", "--output", type=str, default="", help="Path to output labeled .mp4 video file")
    parser.add_argument("--conf", type=float, default=0.18, help="Confidence threshold (default: 0.18)")
    parser.add_argument("--iou", type=float, default=0.50, help="NMS IoU threshold (default: 0.50)")
    parser.add_argument("--no-show", action="store_true", help="Disable the live preview window (faster processing)")
    parser.add_argument("--alerts-only", action="store_true", help="Only highlight cheating/phones (hide normal boxes)")
    parser.add_argument("--create-demo", action="store_true", help="Create a sample input MP4 video from test images")
    
    args = parser.parse_args()
    
    # 1. Load trained model
    model_path = find_model_path()
    if not model_path:
        print("[ERROR] Trained model weights not found! Please ensure 'models/best.pt' exists.")
        return
        
    print(f"[INFO] Loading trained model from: {model_path}")
    model = YOLO(model_path)
    
    # 2. Handle demo video creation if requested
    if args.create_demo:
        demo_path = os.path.join("videos", "demo_classroom_input.mp4")
        os.makedirs("videos", exist_ok=True)
        if create_demo_video(demo_path):
            args.input = demo_path

    # 3. Automatic detection or user provided path
    input_arg = args.video_file or args.input
    videos_to_process = []
    
    if input_arg:
        # Check direct path, or strip 'backend/' if running inside backend
        clean_path = input_arg
        if not os.path.exists(clean_path):
            if clean_path.startswith("backend\\") or clean_path.startswith("backend/"):
                clean_path = clean_path[8:]
        if os.path.exists(clean_path):
            videos_to_process.append(clean_path)
        else:
            print(f"[ERROR] Could not find video file: {input_arg}")
            return
    else:
        # AUTO-FETCH ALL VIDEOS FROM 'videos/' FOLDER!
        base_dir = os.path.dirname(os.path.abspath(__file__))
        videos_dir = os.path.join(base_dir, "videos")
        
        if os.path.exists(videos_dir):
            all_videos = [
                os.path.join(videos_dir, f) for f in os.listdir(videos_dir)
                if f.lower().endswith(('.mp4', '.avi', '.mov', '.mkv'))
            ]
            videos_to_process.extend(sorted(all_videos))
            
    if not videos_to_process:
        print("\n[ERROR] No MP4 videos found in 'videos/' folder!")
        print("Please place your .mp4 files into: d:\\SSIP\\Exam-Guard-Ai\\backend\\videos\\")
        print("Or run: python mp4_checker.py --create-demo")
        return
        
    print(f"\n[INFO] Found {len(videos_to_process)} video(s) in 'videos/' folder to process automatically:")
    for v in videos_to_process:
        print(f"  -> {v}")
        
    # 4. Process each video
    for v_path in videos_to_process:
        base_name = os.path.splitext(os.path.basename(v_path))[0]
        out_path = args.output if (args.output and len(videos_to_process) == 1) else os.path.join("video_output", f"labeled_{base_name}.mp4")
        
        process_video(
            input_path=v_path,
            output_path=out_path,
            model=model,
            conf=args.conf,
            iou=args.iou,
            show_preview=not args.no_show,
            alerts_only=args.alerts_only
        )


if __name__ == "__main__":
    main()
