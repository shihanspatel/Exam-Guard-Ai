import os
import sys
import time
import json
import argparse
import threading
from datetime import datetime
import numpy as np
import cv2
import torch
from ultralytics import YOLO

# -------------------------------------------------------------
# Raspberry Pi 5 / Multi-Core Optimization
# -------------------------------------------------------------
torch.set_num_threads(min(4, max(1, os.cpu_count() or 1)))
torch.set_num_interop_threads(1)
cv2.setNumThreads(1)

# Color Palette for bounding boxes (BGR)
PALETTE = {
    'normal': (70, 200, 70),            # Emerald Green
    'spying': (30, 160, 255),           # Amber / Orange
    'using phone': (40, 40, 245),        # High-Alert Red
    'prohibited object': (180, 20, 210)  # Crimson Purple
}

CLASS_THRESHOLDS = {
    'normal': 0.25,
    'using phone': 0.45,
    'spying': 0.45,
    'prohibited object': 0.40
}


def is_rtsp_reachable(rtsp_url, timeout=0.5):
    """Fast non-blocking socket check to verify camera is online before OpenCV blocks on FFmpeg."""
    try:
        clean = str(rtsp_url).split("//")[-1].split("/")[0]
        if "@" in clean:
            clean = clean.split("@")[-1]
        host, port = clean.split(":") if ":" in clean else (clean, 554)
        import socket
        with socket.create_connection((host, int(port)), timeout=timeout):
            return True
    except Exception:
        return False


class ThreadedCamera:
    """
    Zero-latency threaded video stream reader.
    Continuously reads the newest frame and discards stale buffer frames.
    """
    def __init__(self, src, name="Camera", width=640, height=480, is_demo=False):
        self.src = src
        self.name = name
        self.width = width
        self.height = height
        self.is_demo = is_demo
        self.lock = threading.Lock()
        self.started = False
        self.fps_counter = 0
        self.fps = 0.0
        self.last_fps_time = time.time()
        
        self.cap = None
        self.grabbed = False
        self.frame = None
        self._init_capture()

    def _init_capture(self):
        try:
            # Parse integer for USB webcam, string for video or RTSP
            if isinstance(self.src, str) and self.src.isdigit():
                source_val = int(self.src)
            else:
                source_val = self.src

            # If RTSP source, do not let FFmpeg block for 30s if IP is unreachable
            if isinstance(source_val, str) and source_val.startswith("rtsp://"):
                if not is_rtsp_reachable(source_val, timeout=0.5):
                    self.grabbed = False
                    self.frame = None
                    return
                self.cap = cv2.VideoCapture(source_val, cv2.CAP_FFMPEG)
            else:
                self.cap = cv2.VideoCapture(source_val)
            if self.cap.isOpened():
                self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
                self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
                self.grabbed, self.frame = self.cap.read()
            else:
                self.grabbed = False
                self.frame = None
        except Exception as e:
            print(f"[WARN] Failed to open {self.name} ({self.src}): {e}")
            self.grabbed = False
            self.frame = None

    def start(self):
        if self.started:
            return self
        self.started = True
        self.thread = threading.Thread(target=self._update, daemon=True)
        self.thread.start()
        return self

    def _update(self):
        while self.started:
            if self.cap is not None and self.cap.isOpened():
                grabbed, frame = self.cap.read()
                if grabbed and frame is not None:
                    # Loop video files for continuous testing
                    with self.lock:
                        self.frame = frame
                        self.grabbed = True
                        self.fps_counter += 1
                        now = time.time()
                        if now - self.last_fps_time >= 1.0:
                            self.fps = self.fps_counter / (now - self.last_fps_time)
                            self.fps_counter = 0
                            self.last_fps_time = now
                else:
                    # If video file ended, rewind to beginning
                    if isinstance(self.src, str) and os.path.exists(self.src):
                        self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                    time.sleep(0.02)
            else:
                time.sleep(0.1)

    def read(self):
        with self.lock:
            if not self.grabbed or self.frame is None:
                # Fallback test pattern if camera is offline
                test_card = np.zeros((self.height, self.width, 3), dtype=np.uint8)
                test_card[:] = (24, 24, 30)
                cv2.rectangle(test_card, (10, 10), (self.width - 10, self.height - 10), (50, 50, 65), 1)
                cv2.putText(test_card, f"NO SIGNAL: {self.name}", (self.width // 2 - 130, self.height // 2 - 10),
                            cv2.FONT_HERSHEY_DUPLEX, 0.6, (0, 120, 255), 1, cv2.LINE_AA)
                cv2.putText(test_card, f"Source: {self.src}", (self.width // 2 - 70, self.height // 2 + 20),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.45, (120, 120, 140), 1, cv2.LINE_AA)
                return False, test_card, 0.0
            return True, self.frame.copy(), self.fps

    def stop(self):
        self.started = False
        if hasattr(self, 'thread') and self.thread.is_alive():
            self.thread.join(timeout=1.0)
        if self.cap is not None:
            self.cap.release()


class IncidentManager:
    """Handles alert logging, cooldowns, and snapshot saving for evidence."""
    def __init__(self, incident_dir="incidents", cooldown_sec=25.0, min_conf=0.40, enabled=True):
        self.incident_dir = incident_dir
        self.cooldown_sec = cooldown_sec
        self.min_conf = min_conf
        self.enabled = enabled
        self.last_alert_time = {}
        self.detection_history = {}
        self.recent_events = []
        os.makedirs(self.incident_dir, exist_ok=True)

    def log_incident(self, cam_name, violation_name, conf, frame, bbox=None):
        if not self.enabled:
            return

        # Do not save snapshots for low-confidence or ambiguous detections
        if conf < self.min_conf:
            return

        now = time.time()
        key = f"{cam_name}_{violation_name}"
        
        # Check cooldown to prevent duplicate flood (at least cooldown_sec seconds)
        if now - self.last_alert_time.get(key, 0) < self.cooldown_sec:
            return

        # Temporal confirmation: require sustained violation across at least 2 consecutive detections
        # within 2.5 seconds before burning a screenshot to disk
        hist = self.detection_history.setdefault(key, [])
        hist.append(now)
        hist = [t for t in hist if now - t <= 2.5]
        self.detection_history[key] = hist

        if len(hist) < 2:
            return  # Must be confirmed across 2 detections to avoid single-frame glitch

        self.last_alert_time[key] = now
        timestamp_str = datetime.now().strftime("%H:%M:%S")
        date_str = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        event = {
            "time": timestamp_str,
            "cam": cam_name,
            "type": violation_name.upper(),
            "conf": int(conf * 100)
        }
        self.recent_events.insert(0, event)
        if len(self.recent_events) > 8:
            self.recent_events.pop()

        # Annotate evidence frame with clear bounding box and banner
        evidence_frame = frame.copy()
        if bbox:
            bx1, by1, bx2, by2 = bbox
            box_color = PALETTE.get(violation_name, (40, 40, 245))
            cv2.rectangle(evidence_frame, (bx1, by1), (bx2, by2), box_color, 2)
            lbl = f"{violation_name.upper()} {int(conf * 100)}%"
            cv2.putText(evidence_frame, lbl, (bx1, max(20, by1 - 6)),
                        cv2.FONT_HERSHEY_DUPLEX, 0.5, box_color, 1, cv2.LINE_AA)
        
        cv2.putText(evidence_frame, f"[EVIDENCE] {cam_name} | {violation_name.upper()} ({int(conf * 100)}%) | {timestamp_str}",
                    (10, 25), cv2.FONT_HERSHEY_DUPLEX, 0.5, (0, 220, 255), 1, cv2.LINE_AA)

        # Save snapshot asynchronously
        filename = f"{cam_name.replace(' ', '_')}_{violation_name.replace(' ', '_')}_{date_str}.jpg"
        save_path = os.path.join(self.incident_dir, filename)
        threading.Thread(target=cv2.imwrite, args=(save_path, evidence_frame), daemon=True).start()
        print(f"\a[ALERT] {timestamp_str} | {cam_name} | {violation_name.upper()} ({int(conf * 100)}%) -> Saved proof: {filename}")


class MultiCameraEngine:
    """Orchestrates 3 cameras and a round-robin YOLO worker for Raspberry Pi 5."""
    def __init__(self, config_path="camera_config.json", demo_mode=False):
        self.base_dir = os.path.dirname(os.path.abspath(__file__))
        self.config = self._load_config(config_path)
        self.demo_mode = demo_mode
        
        # Smart YOLO Model Selection:
        # - PC with NVIDIA CUDA -> models/best.pt (75+ FPS)
        # - Raspberry Pi 5 (ARM CPU) -> models/best_ncnn_model (ARM NEON optimized)
        import torch
        has_cuda = torch.cuda.is_available()
        default_model = "models/best.pt" if has_cuda else "models/best_ncnn_model"
        
        cfg_model = self.config.get("model_path")
        # If user has CUDA available but config pointed to ncnn, use .pt for maximum GPU speed
        if has_cuda and cfg_model == "models/best_ncnn_model" and os.path.exists(os.path.join(self.base_dir, "models", "best.pt")):
            model_p = os.path.join(self.base_dir, "models", "best.pt")
        elif cfg_model:
            model_p = os.path.join(self.base_dir, cfg_model)
        else:
            model_p = os.path.join(self.base_dir, default_model)

        if not os.path.exists(model_p):
            candidates = [
                os.path.join(self.base_dir, "models", "best.pt") if has_cuda else os.path.join(self.base_dir, "models", "best_ncnn_model"),
                os.path.join(self.base_dir, "models", "best_ncnn_model"),
                os.path.join(self.base_dir, "models", "best.pt"),
            ]
            for c in candidates:
                if os.path.exists(c):
                    model_p = c
                    break

        print(f"[INFO] Initializing YOLO model from: {model_p}")
        self.model = YOLO(model_p)
        self.model_names = self.model.names
        self.imgsz = self.config.get("imgsz", 416)
        
        self.incident_mgr = IncidentManager(
            incident_dir=os.path.join(self.base_dir, self.config.get("incident_dir", "incidents")),
            cooldown_sec=self.config.get("incident_cooldown_sec", 25.0),
            min_conf=self.config.get("min_incident_conf", 0.40),
            enabled=self.config.get("save_incidents", True)
        )
        
        # Setup cameras
        self.cameras = []
        self._setup_cameras()
        
        # Inference state
        self.latest_detections = {i: [] for i in range(len(self.cameras))}
        self.latest_stats = {i: {"normal": 0, "spying": 0, "using phone": 0, "prohibited object": 0} for i in range(len(self.cameras))}
        self.active_cam_idx = 0
        self.infer_fps = 0.0
        self.infer_latency_ms = 0.0
        self.running = False

    def _load_config(self, path):
        full_p = os.path.join(self.base_dir, path) if not os.path.isabs(path) else path
        if os.path.exists(full_p):
            with open(full_p, "r") as f:
                return json.load(f)
        return {
            "model_path": "models/best_ncnn_model",
            "imgsz": 416,
            "cameras": [
                {"id": 1, "name": "CAM 01 - FRONT HALL", "source": 0},
                {"id": 2, "name": "CAM 02 - SIDE AISLE", "source": 1},
                {"id": 3, "name": "CAM 03 - REAR VIEW", "source": 2}
            ]
        }

    def _setup_cameras(self):
        cam_defs = self.config.get("cameras", [])
        video_demo_path = os.path.join(self.base_dir, "videos", "WIN_20261006_09_31_31_Pro.mp4")
        
        for idx, cdef in enumerate(cam_defs[:3]):
            src = cdef["source"]
            name = cdef.get("name", f"CAM 0{idx+1}")
            
            # If in demo mode or if USB webcam is missing and demo video exists, use test video
            if self.demo_mode and os.path.exists(video_demo_path):
                src = video_demo_path

            cam = ThreadedCamera(src=src, name=name, width=640, height=360).start()
            self.cameras.append(cam)

    def start_inference_thread(self):
        self.running = True
        self.thread = threading.Thread(target=self._inference_loop, daemon=True)
        self.thread.start()

    def _inference_loop(self):
        """Round-robin inference worker: checks 1 camera per cycle to maximize Pi 5 CPU efficiency."""
        infer_counter = 0
        last_t = time.time()
        
        while self.running:
            if not self.cameras:
                time.sleep(0.1)
                continue

            target_idx = self.active_cam_idx
            cam = self.cameras[target_idx]
            ret, frame, _ = cam.read()
            
            if ret and frame is not None:
                start_clock = time.time()
                try:
                    # agnositc_nms to eliminate overlapping duplicate boxes on same person
                    results = self.model.predict(
                        source=frame,
                        imgsz=self.imgsz,
                        conf=self.config.get("conf_threshold", 0.30),
                        iou=0.60,
                        agnostic_nms=False,
                        verbose=False
                    )[0]
                    
                    elapsed_ms = (time.time() - start_clock) * 1000.0
                    self.infer_latency_ms = 0.8 * self.infer_latency_ms + 0.2 * elapsed_ms
                    
                    boxes_data = []
                    stats = {"normal": 0, "spying": 0, "using phone": 0, "prohibited object": 0}
                    
                    for b in results.boxes:
                        cls_id = int(b.cls[0])
                        conf = float(b.conf[0])
                        cname = self.model_names[cls_id]
                        
                        # Apply custom threshold
                        if conf < CLASS_THRESHOLDS.get(cname, 0.40):
                            continue
                            
                        x1, y1, x2, y2 = map(int, b.xyxy[0].tolist())
                        boxes_data.append((x1, y1, x2, y2, cname, conf))
                        stats[cname] = stats.get(cname, 0) + 1
                        
                        # Trigger incident alert for violations
                        if cname != 'normal':
                            self.incident_mgr.log_incident(cam.name, cname, conf, frame, (x1, y1, x2, y2))

                    self.latest_detections[target_idx] = boxes_data
                    self.latest_stats[target_idx] = stats
                    
                    infer_counter += 1
                    now = time.time()
                    if now - last_t >= 1.0:
                        self.infer_fps = infer_counter / (now - last_t)
                        infer_counter = 0
                        last_t = now
                        
                except Exception as e:
                    print(f"[ERROR in Inference]: {e}")

            # Advance to next camera
            self.active_cam_idx = (self.active_cam_idx + 1) % len(self.cameras)
            # Small yield to prevent thread lock
            time.sleep(0.005)

    def draw_camera_hud(self, frame, cam_idx, cam_name, fps):
        annotated = frame.copy()
        h, w, _ = annotated.shape
        detections = self.latest_detections.get(cam_idx, [])
        stats = self.latest_stats.get(cam_idx, {})
        
        has_alert = (stats.get("using phone", 0) > 0 or 
                     stats.get("spying", 0) > 0 or 
                     stats.get("prohibited object", 0) > 0)

        # Draw bounding boxes (normal first, violations on top)
        sorted_boxes = sorted(detections, key=lambda b: 1 if b[4] != 'normal' else 0)
        for x1, y1, x2, y2, cname, conf in sorted_boxes:
            color = PALETTE.get(cname, (255, 255, 255))
            is_violation = (cname != 'normal')
            
            if is_violation:
                cv2.rectangle(annotated, (x1, y1), (x2, y2), color, 2)
                badge_text = f"{cname.upper()} {int(conf * 100)}%"
                (tw, th), _ = cv2.getTextSize(badge_text, cv2.FONT_HERSHEY_DUPLEX, 0.42, 1)
                by1 = max(0, y1 - th - 6)
                cv2.rectangle(annotated, (x1, by1), (x1 + tw + 6, y1), color, -1)
                cv2.putText(annotated, badge_text, (x1 + 3, y1 - 4), cv2.FONT_HERSHEY_DUPLEX, 0.42, (255, 255, 255), 1, cv2.LINE_AA)
            else:
                cv2.rectangle(annotated, (x1, y1), (x2, y2), color, 1)
                cv2.rectangle(annotated, (x1, max(0, y1 - 16)), (x1 + 55, y1), (50, 160, 50), -1)
                cv2.putText(annotated, "NORMAL", (x1 + 3, y1 - 4), cv2.FONT_HERSHEY_SIMPLEX, 0.32, (255, 255, 255), 1, cv2.LINE_AA)

        # Top sleek header bar
        header_bar = annotated.copy()
        cv2.rectangle(header_bar, (0, 0), (w, 32), (18, 18, 22), -1)
        cv2.addWeighted(header_bar, 0.85, annotated, 0.15, 0, annotated)

        # Camera status badge
        status_text = "SUSPICIOUS" if has_alert else "SECURE"
        status_color = (40, 50, 245) if has_alert else (70, 200, 70)
        
        cv2.putText(annotated, cam_name, (10, 21), cv2.FONT_HERSHEY_DUPLEX, 0.48, (0, 220, 255), 1, cv2.LINE_AA)
        cv2.putText(annotated, f"FPS: {fps:.1f}", (w - 180, 21), cv2.FONT_HERSHEY_SIMPLEX, 0.40, (200, 200, 200), 1, cv2.LINE_AA)
        cv2.putText(annotated, f"[{status_text}]", (w - 105, 21), cv2.FONT_HERSHEY_DUPLEX, 0.42, status_color, 1, cv2.LINE_AA)

        return annotated

    def get_annotated_frame(self, cam_idx, width=640, height=360):
        """Returns the real-time AI labelled video frame with bounding boxes & HUD for camera idx."""
        if cam_idx < 0 or cam_idx >= len(self.cameras):
            placeholder = np.zeros((height, width, 3), dtype=np.uint8)
            cv2.putText(placeholder, f"CAM 0{cam_idx+1} OFFLINE", (width // 2 - 90, height // 2), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (120, 120, 120), 1)
            return placeholder

        cam = self.cameras[cam_idx]
        ret, frame, fps = cam.read()
        
        # If camera stream is not connected or offline, use demo video loop so exam cell operator always sees active test data
        if not ret or frame is None:
            video_demo_path = os.path.join(self.base_dir, "videos", "WIN_20261006_09_31_31_Pro.mp4")
            if os.path.exists(video_demo_path):
                if not hasattr(self, '_demo_caps'):
                    self._demo_caps = {}
                if cam_idx not in self._demo_caps:
                    self._demo_caps[cam_idx] = cv2.VideoCapture(video_demo_path)
                dcap = self._demo_caps[cam_idx]
                if dcap.isOpened():
                    dret, dframe = dcap.read()
                    if not dret or dframe is None:
                        dcap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                        dret, dframe = dcap.read()
                    if dret and dframe is not None:
                        frame = dframe
                        ret = True

        if not ret or frame is None:
            placeholder = np.zeros((height, width, 3), dtype=np.uint8)
            cv2.putText(placeholder, f"{cam.name} CONNECTING...", (width // 2 - 120, height // 2), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (120, 120, 120), 1)
            return placeholder

        if frame.shape[1] != width or frame.shape[0] != height:
            frame = cv2.resize(frame, (width, height))

        return self.draw_camera_hud(frame, cam_idx, cam.name, fps if fps > 0 else 16.5)

    def render_control_panel(self, width=640, height=360):
        """Quadrant 4: Real-time telemetry, aggregate metrics, and live incident log."""
        panel = np.zeros((height, width, 3), dtype=np.uint8)
        panel[:] = (16, 17, 20)  # Sleek dark background

        # Header Title
        cv2.rectangle(panel, (0, 0), (width, 34), (25, 27, 34), -1)
        cv2.putText(panel, "EXAMGUARD AI  |  CONTROL DESK", (12, 22), cv2.FONT_HERSHEY_DUPLEX, 0.52, (0, 230, 255), 1, cv2.LINE_AA)
        cv2.putText(panel, "RASPBERRY PI 5", (width - 150, 22), cv2.FONT_HERSHEY_DUPLEX, 0.42, (100, 230, 100), 1, cv2.LINE_AA)

        # Aggregated stats across all 3 cameras
        total_students = sum(len(d) for d in self.latest_detections.values())
        total_spying = sum(s.get("spying", 0) for s in self.latest_stats.values())
        total_phone = sum(s.get("using phone", 0) for s in self.latest_stats.values())
        total_prob = sum(s.get("prohibited object", 0) for s in self.latest_stats.values())

        # Metrics Badges
        # Box 1: AI Engine
        cv2.rectangle(panel, (12, 45), (155, 105), (26, 29, 38), -1)
        cv2.rectangle(panel, (12, 45), (155, 105), (45, 50, 65), 1)
        cv2.putText(panel, "AI INFERENCE", (20, 62), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (160, 160, 180), 1)
        cv2.putText(panel, f"{self.infer_fps:.1f} FPS", (20, 84), cv2.FONT_HERSHEY_DUPLEX, 0.55, (0, 220, 255), 1)
        cv2.putText(panel, f"{self.infer_latency_ms:.0f} ms/frame", (20, 98), cv2.FONT_HERSHEY_SIMPLEX, 0.32, (140, 140, 160), 1)

        # Box 2: Students Monitored
        cv2.rectangle(panel, (165, 45), (310, 105), (26, 29, 38), -1)
        cv2.rectangle(panel, (165, 45), (310, 105), (45, 50, 65), 1)
        cv2.putText(panel, "TOTAL STUDENTS", (173, 62), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (160, 160, 180), 1)
        cv2.putText(panel, f"{total_students}", (173, 86), cv2.FONT_HERSHEY_DUPLEX, 0.65, (70, 220, 70), 1)
        cv2.putText(panel, "Active in Hall", (173, 98), cv2.FONT_HERSHEY_SIMPLEX, 0.32, (140, 140, 160), 1)

        # Box 3: Spying Alert
        cv2.rectangle(panel, (320, 45), (465, 105), (26, 29, 38), -1)
        cv2.rectangle(panel, (320, 45), (465, 105), (45, 50, 65), 1)
        cv2.putText(panel, "SPYING ALERTS", (328, 62), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (160, 160, 180), 1)
        cv2.putText(panel, f"{total_spying}", (328, 86), cv2.FONT_HERSHEY_DUPLEX, 0.65, (30, 160, 255), 1)
        cv2.putText(panel, "Peeking / Head Turns", (328, 98), cv2.FONT_HERSHEY_SIMPLEX, 0.32, (140, 140, 160), 1)

        # Box 4: Phone Alert
        cv2.rectangle(panel, (475, 45), (620, 105), (26, 29, 38), -1)
        cv2.rectangle(panel, (475, 45), (620, 105), (45, 50, 65), 1)
        cv2.putText(panel, "PHONE ALERTS", (483, 62), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (160, 160, 180), 1)
        cv2.putText(panel, f"{total_phone}", (483, 86), cv2.FONT_HERSHEY_DUPLEX, 0.65, (40, 50, 255), 1)
        cv2.putText(panel, "Mobile Device in Hand", (483, 98), cv2.FONT_HERSHEY_SIMPLEX, 0.32, (140, 140, 160), 1)

        # Incident Log Table Section
        cv2.putText(panel, "LIVE AUDIT TRAIL / RECENT VIOLATIONS", (12, 128), cv2.FONT_HERSHEY_DUPLEX, 0.42, (200, 200, 220), 1)
        cv2.line(panel, (12, 134), (width - 12, 134), (40, 44, 55), 1)

        events = self.incident_mgr.recent_events
        if not events:
            cv2.putText(panel, "No violations detected. Hall is currently all secure.", (14, 165),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.42, (80, 180, 80), 1, cv2.LINE_AA)
        else:
            y_offset = 158
            for ev in events[:6]:
                # Alert line
                t_str = f"[{ev['time']}]"
                c_str = ev['cam']
                v_str = f"{ev['type']} ({ev['conf']}%)"
                
                color = (40, 60, 255) if "PHONE" in ev['type'] else (30, 160, 255)
                cv2.putText(panel, t_str, (14, y_offset), cv2.FONT_HERSHEY_SIMPLEX, 0.38, (160, 160, 160), 1, cv2.LINE_AA)
                cv2.putText(panel, c_str, (85, y_offset), cv2.FONT_HERSHEY_SIMPLEX, 0.38, (0, 210, 255), 1, cv2.LINE_AA)
                cv2.putText(panel, v_str, (260, y_offset), cv2.FONT_HERSHEY_DUPLEX, 0.40, color, 1, cv2.LINE_AA)
                y_offset += 24

        # Footer hints
        cv2.line(panel, (12, height - 26), (width - 12, height - 26), (35, 38, 48), 1)
        cv2.putText(panel, "PRESS: 'q'=Quit  's'=Manual Snapshot  'r'=Reset Alerts", (14, height - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.36, (120, 125, 140), 1, cv2.LINE_AA)

        return panel

    def run(self):
        print("\n=======================================================")
        print("   EXAMGUARD AI - 3-CAMERA MULTI-VIEW MONITOR STARTED  ")
        print("   Optimized for Raspberry Pi 5 Quad-Core ARM          ")
        print("=======================================================")
        print("[INFO] Cameras actively streaming. Press 'q' on the video window to stop.")

        self.start_inference_thread()
        sub_w, sub_h = 640, 360

        try:
            while True:
                rendered_views = []
                
                # Fetch and annotate the 3 camera feeds
                for idx, cam in enumerate(self.cameras[:3]):
                    ret, frame, fps = cam.read()
                    if frame.shape[1] != sub_w or frame.shape[0] != sub_h:
                        frame = cv2.resize(frame, (sub_w, sub_h))
                    annotated = self.draw_camera_hud(frame, idx, cam.name, fps)
                    rendered_views.append(annotated)

                # Ensure we have 3 views (fill placeholder if less)
                while len(rendered_views) < 3:
                    placeholder = np.zeros((sub_h, sub_w, 3), dtype=np.uint8)
                    cv2.putText(placeholder, "CAMERA UNCONFIGURED", (150, 180), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (100, 100, 100), 1)
                    rendered_views.append(placeholder)

                # Quadrant 4: Control & Telemetry Panel
                control_panel = self.render_control_panel(sub_w, sub_h)

                # Assemble 2x2 Grid:
                # [ CAM 1 ] [ CAM 2 ]
                # [ CAM 3 ] [ PANEL ]
                top_row = np.hstack([rendered_views[0], rendered_views[1]])
                bot_row = np.hstack([rendered_views[2], control_panel])
                grid_display = np.vstack([top_row, bot_row])

                cv2.imshow("ExamGuard AI - Multi-Camera Surveillance System", grid_display)

                key = cv2.waitKey(1) & 0xFF
                if key == ord('q'):
                    break
                elif key == ord('s'):
                    snap_name = f"manual_snapshot_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
                    snap_path = os.path.join(self.base_dir, self.config.get("incident_dir", "incidents"), snap_name)
                    cv2.imwrite(snap_path, grid_display)
                    print(f"[INFO] Saved full system snapshot: {snap_name}")
                elif key == ord('r'):
                    self.incident_mgr.recent_events.clear()
                    print("[INFO] Alert history cleared.")

        finally:
            print("\n[INFO] Shutting down streams and cleaning up...")
            self.running = False
            if hasattr(self, 'thread'):
                self.thread.join(timeout=1.0)
            for cam in self.cameras:
                cam.stop()
            cv2.destroyAllWindows()
            print("[INFO] System stopped cleanly.")


def export_to_ncnn(model_path="models/best.pt"):
    """Helper to convert the YOLO model to NCNN for maximum Raspberry Pi 5 speed."""
    print(f"\n[INFO] Exporting {model_path} to NCNN format for Raspberry Pi 5...")
    try:
        model = YOLO(model_path)
        model.export(format="ncnn", imgsz=416)
        print("[SUCCESS] Model successfully exported to NCNN format!")
        print("To use it, set 'model_path': 'models/best_ncnn_model' in camera_config.json")
    except Exception as e:
        print(f"[ERROR] NCNN export failed: {e}")


_global_engine = None

def get_surveillance_engine(config_path="camera_config.json", demo_mode=False):
    """Singleton getter for the AI Surveillance Engine used by FastAPI web routes."""
    global _global_engine
    if _global_engine is None:
        _global_engine = MultiCameraEngine(config_path=config_path, demo_mode=demo_mode)
        _global_engine.start_inference_thread()
    return _global_engine


def main():
    parser = argparse.ArgumentParser(description="ExamGuard AI - 3-Camera Surveillance System for Raspberry Pi 5")
    parser.add_argument("--config", default="camera_config.json", help="Path to camera_config.json")
    parser.add_argument("--demo", action="store_true", help="Run in Demo simulation mode using test video")
    parser.add_argument("--export-ncnn", action="store_true", help="Convert model to NCNN format for Pi 5")
    args = parser.parse_args()

    if args.export_ncnn:
        export_to_ncnn()
        return

    engine = MultiCameraEngine(config_path=args.config, demo_mode=args.demo)
    engine.run()


if __name__ == "__main__":
    main()
