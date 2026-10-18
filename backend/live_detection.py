import cv2
import os
from ultralytics import YOLO

def main():
    # Use absolute path to ensure the model is found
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
        print(f"[ERROR] Model file not found in any of:")
        for p in candidate_paths:
            print(f"  - {p}")
        print("Please train the model first by running: python train_model.py")
        return

    print(f"[INFO] Successfully loaded model from: {model_path}")
    model = YOLO(model_path)
    
    # Open the default camera (index 0)
    cap = cv2.VideoCapture(0)
    
    if not cap.isOpened():
        print("[ERROR] Could not open webcam.")
        return
        
    print("[INFO] Camera started. Press 'q' to quit.")
    
    while True:
        # Read a frame from the camera
        ret, frame = cap.read()
        if not ret:
            print("[ERROR] Failed to grab frame.")
            break
            
        # Run YOLO inference on the frame
        # conf=0.22 ensures dense classroom students are properly detected
        results = model.predict(source=frame, conf=0.22, iou=0.50, verbose=False)
        
        # Check if anything was detected in this frame
        for r in results:
            boxes = r.boxes
            if len(boxes) > 0:
                print(f"[DETECTED] Found {len(boxes)} object(s):")
                for box in boxes:
                    # Get class name and confidence
                    cls_id = int(box.cls[0])
                    conf = float(box.conf[0])
                    class_name = model.names[cls_id]
                    print(f"  -> {class_name} ({conf:.2f})")
            
        # Plot the results on the frame
        annotated_frame = results[0].plot()
        
        # Display the annotated frame
        cv2.imshow("Exam-Guard-Ai Live Detection", annotated_frame)
        
        # Break the loop if 'q' is pressed
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break
            
    # Release the camera and close all windows
    cap.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    main()
