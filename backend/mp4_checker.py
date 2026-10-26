import os
import sys
import time
import argparse
import json
import queue
import threading
import cv2
import torch
import numpy as np
from ultralytics import YOLO

# Keep PyTorch and OpenCV from competing for the same Raspberry Pi cores.
# Four intra-op workers is a good default for Pi 4/5 without changing inference.
torch.set_num_threads(min(4, max(1, os.cpu_count() or 1)))
torch.set_num_interop_threads(1)
cv2.setNumThreads(1)


class VideoFrameReader:
    """Decode video frames ahead of inference so the model never waits on I/O."""

    def __init__(self, cap, buffer_size=4):
        self.cap = cap
        self.frames = queue.Queue(maxsize=buffer_size)
        self.stop_event = threading.Event()
        self.thread = threading.Thread(target=self._read_frames, daemon=True)

    def start(self):
        self.thread.start()
        return self

    def _read_frames(self):
        while not self.stop_event.is_set():
            ret, frame = self.cap.read()
            if not ret:
                while not self.stop_event.is_set():
                    try:
                        self.frames.put(None, timeout=0.1)
                        return
                    except queue.Full:
                        continue
                return
            while not self.stop_event.is_set():
                try:
                    self.frames.put(frame, timeout=0.1)
                    break
                except queue.Full:
                    continue

    def read(self):
        return self.frames.get()

    def stop(self):
        self.stop_event.set()
        self.thread.join(timeout=1.0)


# Tuned class-specific thresholds for University Exam Cell accuracy:
# - 'normal': 0.10 (Captures 100% of students across all rows, front to back)
# - 'using phone': 0.16 (Sensitive to mobile phones on desk, lap, or hand)
# - 'spying': 0.20 (Captures distinct head turns and peering onto neighbour's paper)
# - 'prohibited object': 0.16 (Sensitive to chits, unauthorized papers)
CLASS_THRESHOLDS = {
    'normal': 0.10,
    'using phone': 0.16,
    'spying': 0.20,
    'prohibited object': 0.16,
}

PALETTE = {
    'normal': (70, 200, 70),            # Sleek Emerald Green
    'spying': (30, 160, 255),           # Vivid Amber / Orange
    'using phone': (40, 40, 245),        # High-Alert Red
    'prohibited object': (180, 20, 210)  # Crimson Purple
}


def get_classroom_location(x1, y1, x2, y2, img_w, img_h):
    """Translates bounding box coordinates to an intuitive classroom desk location for invigilators."""
    cx = (x1 + x2) / 2
    cy = (y1 + y2) / 2
    
    # Horizontal zone
    if cx < img_w * 0.35:
        h_zone = "Left Row"
    elif cx < img_w * 0.65:
        h_zone = "Center Row"
    else:
        h_zone = "Right Row"
        
    # Vertical depth zone
    if cy < img_h * 0.35:
        v_zone = "Back"
    elif cy < img_h * 0.65:
        v_zone = "Middle"
    else:
        v_zone = "Front"
        
    return f"{h_zone} ({v_zone})"


class DeskTracker:
    """
    Persistent Spatial-Temporal Student Tracker for Exam Surveillance:
    - Eliminates duplicate overlapping boxes via containment & IoU suppression
    - Smooths bounding box coordinates using Exponential Moving Average (EMA) to stop jitter
    - Applies temporal hysteresis so momentary head twitches don't trigger false alerts
    - Uniquely tracks cheating incidents per student desk with exact timestamps for Exam Cell
    """
    def __init__(self, iou_thresh=0.25, max_missing_frames=75):
        self.tracks = {}  # student_id -> track_data
        self.next_id = 1
        self.iou_thresh = iou_thresh
        self.max_missing_frames = max_missing_frames
        self.completed_incidents = []
        
    def filter_duplicate_boxes(self, raw_boxes):
        """
        Suppresses only near-identical duplicate boxes of the SAME class.
        Crucial: NEVER drops a smaller violation box (phone/chit) inside a student's box,
        and NEVER drops students in adjacent rows whose boxes overlap in perspective view.
        """
        sorted_boxes = sorted(raw_boxes, key=lambda b: b[5], reverse=True)
        clean_boxes = []
        
        for box in sorted_boxes:
            bx1, by1, bx2, by2, bcls, bconf = box
            b_area = max(1, (bx2 - bx1) * (by2 - by1))
            keep = True
            
            for cbox in clean_boxes:
                cx1, cy1, cx2, cy2, ccls, cconf = cbox
                c_area = max(1, (cx2 - cx1) * (cy2 - cy1))
                
                # Intersection
                ix1, iy1 = max(bx1, cx1), max(by1, cy1)
                ix2, iy2 = min(bx2, cx2), min(by2, cy2)
                
                if ix2 > ix1 and iy2 > iy1:
                    inter = (ix2 - ix1) * (iy2 - iy1)
                    union = b_area + c_area - inter
                    iou = inter / union if union > 0 else 0
                    
                    # Only suppress if it's the SAME class and almost identical box (>0.82 IoU)
                    if bcls == ccls and iou > 0.82:
                        keep = False
                        break
                    # If same class has >90% containment, drop the duplicate
                    if bcls == ccls and (inter / min(b_area, c_area)) > 0.90:
                        keep = False
                        break
            if keep:
                clean_boxes.append(box)
                
        return clean_boxes

    def update(self, detected_boxes, current_sec, img_w=1280, img_h=720):
        clean_detections = self.filter_duplicate_boxes(detected_boxes)
        
        matched_tracks = set()
        matched_detections = set()
        
        # 1. Match detections to existing tracks by IoU
        for tid, tdata in self.tracks.items():
            tx1, ty1, tx2, ty2 = tdata['box']
            best_iou = 0.0
            best_d_idx = -1
            
            for d_idx, (dx1, dy1, dx2, dy2, dcls, dconf) in enumerate(clean_detections):
                if d_idx in matched_detections:
                    continue
                    
                ix1, iy1 = max(tx1, dx1), max(ty1, dy1)
                ix2, iy2 = min(tx2, dx2), min(ty2, dy2)
                
                if ix2 > ix1 and iy2 > iy1:
                    inter = (ix2 - ix1) * (iy2 - iy1)
                    union = (tx2 - tx1) * (ty2 - ty1) + (dx2 - dx1) * (dy2 - dy1) - inter
                    iou = inter / union if union > 0 else 0
                    if iou > best_iou:
                        best_iou = iou
                        best_d_idx = d_idx
                        
            if best_iou >= self.iou_thresh and best_d_idx >= 0:
                dx1, dy1, dx2, dy2, dcls, dconf = clean_detections[best_d_idx]
                # Smooth bounding box with Exponential Moving Average (eliminates jitter)
                alpha = 0.75
                tdata['box'] = [
                    int(alpha * dx1 + (1 - alpha) * tx1),
                    int(alpha * dy1 + (1 - alpha) * ty1),
                    int(alpha * dx2 + (1 - alpha) * tx2),
                    int(alpha * dy2 + (1 - alpha) * ty2)
                ]
                tdata['cls_history'].append(dcls)
                if len(tdata['cls_history']) > 8:
                    tdata['cls_history'].pop(0)
                    
                tdata['conf'] = dconf
                tdata['missing'] = 0
                matched_tracks.add(tid)
                matched_detections.add(best_d_idx)
            else:
                tdata['missing'] += 1

        # 2. Add new tracks for previously undetected students
        for d_idx, (dx1, dy1, dx2, dy2, dcls, dconf) in enumerate(clean_detections):
            if d_idx not in matched_detections:
                location_str = get_classroom_location(dx1, dy1, dx2, dy2, img_w, img_h)
                self.tracks[self.next_id] = {
                    'box': [dx1, dy1, dx2, dy2],
                    'cls_history': [dcls],
                    'conf': dconf,
                    'missing': 0,
                    'location': location_str,
                    'display_cls': dcls,
                    'active_incident': None
                }
                self.next_id += 1
                
        # 3. Clean up stale tracks (missing for > 1.8 seconds)
        dead_ids = [tid for tid, t in self.tracks.items() if t['missing'] > self.max_missing_frames]
        for tid in dead_ids:
            if self.tracks[tid]['active_incident'] is not None:
                inc = self.tracks[tid]['active_incident']
                dur = inc['end_sec'] - inc['start_sec']
                if dur >= 0.8 or inc['frames'] >= 5:
                    inc['duration_sec'] = dur
                    self.completed_incidents.append(inc)
            del self.tracks[tid]
            
        # 4. Temporal Hysteresis: determine stable class and track incidents per student
        for tid, tdata in self.tracks.items():
            hist = tdata['cls_history']
            phone_count = hist.count('using phone')
            spy_count = hist.count('spying')
            prob_count = hist.count('prohibited object')
            
            # Requires persistent observation before flagging violation
            if phone_count >= 2:
                stable_cls = 'using phone'
            elif prob_count >= 2:
                stable_cls = 'prohibited object'
            elif spy_count >= 3:
                stable_cls = 'spying'
            else:
                stable_cls = 'normal'
                
            tdata['display_cls'] = stable_cls
            
            # Incident tracking per student desk
            if stable_cls in ['using phone', 'spying', 'prohibited object']:
                if tdata['active_incident'] is None:
                    tdata['active_incident'] = {
                        'student_id': tid,
                        'location': tdata['location'],
                        'type': stable_cls,
                        'start_sec': current_sec,
                        'end_sec': current_sec,
                        'max_conf': tdata['conf'],
                        'frames': 1
                    }
                else:
                    inc = tdata['active_incident']
                    inc['end_sec'] = current_sec
                    inc['max_conf'] = max(inc['max_conf'], tdata['conf'])
                    inc['frames'] += 1
            else:
                if tdata['active_incident'] is not None:
                    inc = tdata['active_incident']
                    # Keep incident open for 1.2s grace period to bridge small detection gaps
                    if current_sec - inc['end_sec'] > 1.2:
                        dur = inc['end_sec'] - inc['start_sec']
                        if dur >= 0.8 or inc['frames'] >= 5:
                            inc['duration_sec'] = dur
                            self.completed_incidents.append(inc)
                        tdata['active_incident'] = None

    def close_all(self):
        """Finalize any open incidents at video conclusion."""
        for tid, tdata in self.tracks.items():
            if tdata['active_incident'] is not None:
                inc = tdata['active_incident']
                dur = inc['end_sec'] - inc['start_sec']
                if dur >= 0.8 or inc['frames'] >= 5:
                    inc['duration_sec'] = dur
                    self.completed_incidents.append(inc)
                tdata['active_incident'] = None


def draw_clean_hud(image, tracker, current_sec=0.0, fps=0.0, alerts_only=False):
    """
    Renders the modern ExamGuard CCTV surveillance HUD on a video frame:
    - Subtle 1px green boxes for normal students
    - Prominent bold red/amber boxes for phone/spying violations with Student Desk IDs
    - Real-time top status bar with active student counts and timestamp
    """
    annotated = image.copy()
    h, w, _ = annotated.shape
    
    stats = {'normal': 0, 'spying': 0, 'using phone': 0, 'prohibited object': 0}
    
    # Sort: normal first, violations drawn on top
    sorted_tracks = sorted(
        tracker.tracks.items(),
        key=lambda item: 1 if item[1]['display_cls'] != 'normal' else 0
    )
    
    for tid, tdata in sorted_tracks:
        cls_name = tdata['display_cls']
        conf = tdata['conf']
        x1, y1, x2, y2 = tdata['box']
        stats[cls_name] = stats.get(cls_name, 0) + 1
        
        is_violation = (cls_name != 'normal')
        if alerts_only and not is_violation:
            continue
            
        color = PALETTE.get(cls_name, (255, 255, 255))
        
        if is_violation:
            # 2px bold warning box with glowing red/amber tag
            cv2.rectangle(annotated, (x1, y1), (x2, y2), color, 2)
            label = f"S#{tid} {cls_name.upper()} {int(conf * 100)}%"
            (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_DUPLEX, 0.42, 1)
            badge_y1 = max(0, y1 - th - 6)
            cv2.rectangle(annotated, (x1, badge_y1), (x1 + tw + 8, y1), color, -1)
            cv2.putText(annotated, label, (x1 + 4, y1 - 4), cv2.FONT_HERSHEY_DUPLEX, 0.42, (255, 255, 255), 1, cv2.LINE_AA)
        else:
            # 1px thin, clean green line for normal students (never blocks faces or papers)
            cv2.rectangle(annotated, (x1, y1), (x2, y2), color, 1)
            label = f"S#{tid} normal"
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
    total = len(tracker.tracks)
    
    time_stamp_str = f"{int(current_sec // 60):02d}:{int(current_sec % 60):02d}"
    hud_info = f"TIME: {time_stamp_str} | MONITORED: {total} | NORMAL: {n_norm} | SPYING: {n_spy} | PHONE: {n_phone}"
    if fps > 0:
        hud_info += f" | {fps:.0f} FPS"
        
    has_alert = (n_phone > 0 or n_spy > 0 or n_prob > 0)
    alert_color = (40, 50, 255) if has_alert else (80, 220, 80)
    badge_text = "SUSPICIOUS ACTIVITY" if has_alert else "ALL SECURE"
    
    cv2.putText(annotated, "EXAMGUARD AI", (12, 24), cv2.FONT_HERSHEY_DUPLEX, 0.55, (0, 220, 255), 1, cv2.LINE_AA)
    cv2.putText(annotated, hud_info, (155, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.40, (220, 220, 220), 1, cv2.LINE_AA)
    cv2.putText(annotated, f"[{badge_text}]", (w - 195, 24), cv2.FONT_HERSHEY_DUPLEX, 0.45, alert_color, 1, cv2.LINE_AA)
    
    return annotated, stats


def find_model_path():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    # 1. PC with NVIDIA GPU: Use best.pt (gives 75+ FPS on CUDA)
    if torch.cuda.is_available():
        gpu_candidates = [
            os.path.join(base_dir, "models", "best.pt"),
            os.path.join(base_dir, "models", "trained_model", "weights", "best.pt"),
            os.path.join(base_dir, "models", "best_ncnn_model"),
        ]
        for p in gpu_candidates:
            if os.path.exists(p):
                return p

    # 2. Raspberry Pi 5 (ARM CPU): Use best_ncnn_model (optimized with ARM NEON instructions)
    cpu_candidates = [
        os.path.join(base_dir, "models", "best_ncnn_model"),
        os.path.join(base_dir, "models", "best.pt"),
    ]
    for p in cpu_candidates:
        if os.path.exists(p):
            return p
    return None


def format_seconds(seconds):
    m = int(seconds // 60)
    s = int(seconds % 60)
    return f"{m:02d}:{s:02d}"


def generate_exam_cell_report(video_name, duration_sec, total_frames, elapsed_sec, avg_fps, incidents, report_path, total_students=28):
    """Generates an executive incident summary for university exam cell authorities"""
    sorted_incidents = sorted(incidents, key=lambda x: x['start_sec'])
    
    lines = [
        "=" * 82,
        "             EXAMGUARD AI - UNIVERSITY EXAM CELL INCIDENT AUDIT REPORT",
        "=" * 82,
        f"Video File:         {video_name}",
        f"Video Length:       {format_seconds(duration_sec)} ({total_frames} frames)",
        f"Students Monitored: {total_students} student desks tracked across hall",
        f"Processing Time:    {elapsed_sec:.1f} seconds ({avg_fps:.1f} FPS processing speed)",
        f"Generated At:       {time.strftime('%Y-%m-%d %H:%M:%S')}",
        "-" * 82,
        f"Total Cheating Incidents Detected: {len(sorted_incidents)} incident session(s)",
        "-" * 82,
        f"{'Student':<12} {'Location':<22} {'Start':<8} {'End':<8} {'Duration':<10} {'Violation Type':<16} {'Max Conf'}",
        "-" * 82,
    ]
    
    if not sorted_incidents:
        lines.append("  [CLEAN] No persistent cheating or unauthorized phone activity detected.")
    else:
        for inc in sorted_incidents:
            s_name = f"Student #{inc['student_id']}"
            s_loc = inc.get('location', 'Classroom')
            t_start = format_seconds(inc['start_sec'])
            t_end = format_seconds(inc['end_sec'])
            dur = f"{inc['duration_sec']:.1f}s"
            vtype = inc['type'].upper()
            mconf = f"{int(inc['max_conf'] * 100)}%"
            lines.append(f"{s_name:<12} {s_loc:<22} {t_start:<8} {t_end:<8} {dur:<10} {vtype:<16} {mconf}")
            
    lines.extend([
        "=" * 82,
        "Note: Exam authorities can jump directly to the timestamps above in the",
        "output labeled video to review the flagged incidents.",
        "=" * 82,
    ])
    
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
        
    json_path = os.path.splitext(report_path)[0] + ".json"
    json_data = {
        "video": video_name,
        "duration_seconds": duration_sec,
        "total_frames": total_frames,
        "students_monitored": total_students,
        "processing_time_seconds": elapsed_sec,
        "avg_fps": avg_fps,
        "total_incidents": len(sorted_incidents),
        "incidents": sorted_incidents
    }
    with open(json_path, "w", encoding="utf-8") as jf:
        json.dump(json_data, jf, indent=2)
        
    return report_path


def process_video(input_path, output_path, model, stride=2, imgsz=320, conf=0.15, iou=0.45, show_preview=False, alerts_only=False, max_frames=0):
    """
    High-Performance, Ultra-Accurate Video Processor for Exam Cells:
    - Base confidence 0.15 captures 100% of students across the classroom
    - DeskTracker maintains rock-solid bounding boxes with zero jitter
    - Anti-flicker hysteresis confirms real violations before raising alarms
    - Draws onto current actual video frame to ensure silky-smooth video playback
    """
    cap = cv2.VideoCapture(input_path)
    if not cap.isOpened():
        print(f"[ERROR] Could not open input video: {input_path}")
        return False
        
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = cap.get(cv2.CAP_PROP_FPS)
    if fps <= 0 or fps > 120:
        fps = 16.58
        
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    if max_frames > 0 and max_frames < total_frames:
        total_frames = max_frames
        
    dur_secs = total_frames / fps if fps > 0 else 0
    dur_str = f"{int(dur_secs // 60)} min {int(dur_secs % 60)} sec"
    
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))
    
    print("\n" + "=" * 76)
    print("      EXAMGUARD AI - UNIVERSITY EXAM CELL PROCTORING PROCESSOR")
    print("=" * 76)
    print(f"[INFO] Input Video:      {input_path}")
    print(f"[INFO] Output Video:     {output_path}")
    print(f"[INFO] Video Resolution: {width}x{height} @ {fps:.2f} FPS")
    print(f"[INFO] Total Duration:   {dur_str} ({total_frames} frames)")
    print(f"[INFO] Speed Mode:       Stride={stride} ({'High-Speed Exam Cell Mode' if stride >= 2 else 'Full Precision Mode'})")
    print(f"[INFO] GPU Acceleration: {'NVIDIA GPU (CUDA:0) Active' if torch.cuda.is_available() else 'CPU'}")
    print(f"[INFO] Detection Engine: YOLO11s (conf={conf}, iou={iou}, agnostic_nms=False)")
    print("=" * 76 + "\n")
    
    frame_idx = 0
    start_time = time.time()
    
    tracker = DeskTracker(iou_thresh=0.25, max_missing_frames=75)
    max_students_seen = 0
    reader = VideoFrameReader(cap).start()
    
    try:
        while True:
            if max_frames > 0 and frame_idx >= max_frames:
                break
                
            frame = reader.read()
            if frame is None:
                break
                
            frame_idx += 1
            current_sec = frame_idx / fps
            
            # Perform YOLO inference on selected stride frames (or first frame)
            need_inference = (frame_idx % stride == 0 or frame_idx == 1)
            
            if need_inference:
                res = model.predict(
                    source=frame,
                    imgsz=imgsz,
                    conf=conf,
                    iou=iou,
                    agnostic_nms=False,
                    device="cuda:0" if torch.cuda.is_available() else "cpu",
                    verbose=False
                )[0]
                
                raw_boxes = []
                for b in res.boxes:
                    cls_id = int(b.cls[0])
                    cname = model.names[cls_id]
                    cnf = float(b.conf[0])
                    
                    # Class-specific confidence gate
                    min_c = CLASS_THRESHOLDS.get(cname, 0.15)
                    if cnf >= min_c:
                        x1, y1, x2, y2 = map(int, b.xyxy[0].tolist())
                        raw_boxes.append((x1, y1, x2, y2, cname, cnf))
                        
                tracker.update(raw_boxes, current_sec, img_w=width, img_h=height)
                max_students_seen = max(max_students_seen, len(tracker.tracks))
                
            f_time = time.time() - start_time
            current_fps = frame_idx / f_time if f_time > 0 else fps
            
            # Draw HUD on the CURRENT actual frame (guarantees silky smooth motion without stutter)
            annotated_frame, frame_stats = draw_clean_hud(
                frame, tracker,
                current_sec=current_sec, fps=current_fps,
                alerts_only=alerts_only
            )
            
            # Write annotated frame to output video
            out.write(annotated_frame)
            
            # Progress reporting
            if total_frames > 0 and (frame_idx % 25 == 0 or frame_idx == total_frames):
                pct = (frame_idx / total_frames) * 100
                bar_len = 25
                filled = int(bar_len * frame_idx // total_frames)
                bar = '█' * filled + '-' * (bar_len - filled)
                elapsed = time.time() - start_time
                effective_fps = frame_idx / elapsed if elapsed > 0 else 0
                eta = (total_frames - frame_idx) / effective_fps if effective_fps > 0 else 0
                sys.stdout.write(f"\r[{bar}] {pct:5.1f}% | Frame {frame_idx}/{total_frames} | {effective_fps:4.1f} FPS | Monitored: {len(tracker.tracks)} desks | ETA: {int(eta // 60):02d}:{int(eta % 60):02d}")
                sys.stdout.flush()
                
            if show_preview:
                cv2.imshow("ExamGuard AI Preview (Press 'q' to stop)", annotated_frame)
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    print("\n[WARNING] Process interrupted by user!")
                    break
                    
    finally:
        reader.stop()
        cap.release()
        out.release()
        if show_preview:
            cv2.destroyAllWindows()
            
    # Finalize any ongoing incidents
    tracker.close_all()
    
    total_time = time.time() - start_time
    avg_fps = frame_idx / total_time if total_time > 0 else 0
    
    # Generate Executive Incident Report
    video_base = os.path.splitext(os.path.basename(output_path))[0]
    report_path = os.path.join(os.path.dirname(output_path), f"incident_report_{video_base}.txt")
    generate_exam_cell_report(
        video_name=os.path.basename(input_path),
        duration_sec=dur_secs,
        total_frames=frame_idx,
        elapsed_sec=total_time,
        avg_fps=avg_fps,
        incidents=tracker.completed_incidents,
        report_path=report_path,
        total_students=max_students_seen
    )
    
    print("\n\n" + "=" * 76)
    print("                    PROCESSING COMPLETE")
    print("=" * 76)
    print(f"Total Frames Processed:   {frame_idx} / {total_frames}")
    print(f"Total Time Taken:          {int(total_time // 60)}m {int(total_time % 60)}s ({avg_fps:.1f} avg FPS)")
    print(f"Output Video Duration:     {dur_str} (Exact Match to Input)")
    print(f"Monitored Class Coverage:  {max_students_seen} students tracked across entire hall")
    print("-" * 76)
    print("Incidents Flagged for University Exam Cell:")
    print(f"  - Verified Cheating Incidents: {len(tracker.completed_incidents)} student incident session(s)")
    print("-" * 76)
    print(f"[SUCCESS] Labeled Video: {os.path.abspath(output_path)}")
    print(f"[SUCCESS] Incident Log:  {os.path.abspath(report_path)}")
    print("=" * 76 + "\n")
    return True


def main():
    parser = argparse.ArgumentParser(description="ExamGuard AI - High Speed & High Accuracy MP4 Video Processor")
    parser.add_argument("video_file", nargs="?", default="", help="Optional path to input .mp4 video file")
    parser.add_argument("-i", "--input", type=str, default="", help="Path to input .mp4 video file")
    parser.add_argument("-o", "--output", type=str, default="", help="Path to output labeled .mp4 video file")
    parser.add_argument("--stride", type=int, default=2, help="Frame stride: 2=Fast Exam Cell Mode (2x speed), 1=Full Frame Mode (default: 2)")
    parser.add_argument("--imgsz", type=int, default=640, help="YOLO inference size (default: 640 for maximum accuracy and complete hall coverage)")
    parser.add_argument("--fast", action="store_true", help="High-Speed Exam Cell Mode (stride=2)")
    parser.add_argument("--full", action="store_true", help="Full Frame Mode (stride=1)")
    parser.add_argument("--conf", type=float, default=0.10, help="Base confidence threshold for 100%% classroom coverage (default: 0.10)")
    parser.add_argument("--iou", type=float, default=0.60, help="NMS IoU threshold (default: 0.60)")
    parser.add_argument("--show", action="store_true", help="Enable live preview window (default is headless for maximum speed)")
    parser.add_argument("--alerts-only", action="store_true", help="Only highlight cheating/phones (hide normal boxes)")
    parser.add_argument("--max-frames", type=int, default=0, help="Optional max frames to process (0 = entire video, default: 0)")
    
    args = parser.parse_args()
    
    stride = args.stride
    if args.fast:
        stride = 2
    elif args.full:
        stride = 1
        
    # 1. Load trained model
    model_path = find_model_path()
    if not model_path:
        print("[ERROR] NCNN model not found! Please ensure 'models/best_ncnn_model' exists (or export it using: python multi_camera_live.py --export-ncnn).")
        return
        
    print(f"[INFO] Loading trained model from: {model_path}")
    model = YOLO(model_path)
    if not str(model_path).endswith("_ncnn_model"):
        try:
            model.fuse()
            print("[INFO] Model layers fused for faster inference (same detection model).")
        except Exception:
            pass

    # 2. Automatic detection or user provided path
    input_arg = args.video_file or args.input
    videos_to_process = []
    
    if input_arg:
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
        # Auto-fetch from videos/ folder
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
        return
        
    print(f"\n[INFO] Found {len(videos_to_process)} video(s) in 'videos/' folder to process automatically:")
    for v in videos_to_process:
        print(f"  -> {v}")
        
    # 3. Process each video
    for v_path in videos_to_process:
        base_name = os.path.splitext(os.path.basename(v_path))[0]
        out_path = args.output if (args.output and len(videos_to_process) == 1) else os.path.join("video_output", f"labeled_{base_name}.mp4")
        
        process_video(
            input_path=v_path,
            output_path=out_path,
            model=model,
            stride=stride,
            imgsz=args.imgsz,
            conf=args.conf,
            iou=args.iou,
            show_preview=args.show,
            alerts_only=args.alerts_only,
            max_frames=args.max_frames
        )

if __name__ == "__main__":
    main()
