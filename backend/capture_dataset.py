import cv2
import os
import time

def main():
    # Create a directory to save the captured images
    save_dir = os.path.join("daataset", "webcam_images")
    os.makedirs(save_dir, exist_ok=True)
    
    # Open the webcam
    cap = cv2.VideoCapture(0)
    
    if not cap.isOpened():
        print("[ERROR] Could not open webcam.")
        return
        
    print(f"[INFO] Camera started. Images will be saved to: {save_dir}")
    print("[INFO] Press 'SPACE' to capture an image.")
    print("[INFO] Press 'q' to quit.")
    
    img_count = 0
    
    while True:
        ret, frame = cap.read()
        if not ret:
            print("[ERROR] Failed to grab frame.")
            break
            
        cv2.imshow("Capture Dataset - Press SPACE to save", frame)
        
        key = cv2.waitKey(1) & 0xFF
        
        # If SPACE is pressed, save the image
        if key == 32:  # 32 is the ASCII code for Spacebar
            img_name = f"webcam_capture_{int(time.time())}.jpg"
            img_path = os.path.join(save_dir, img_name)
            cv2.imwrite(img_path, frame)
            img_count += 1
            print(f"[SAVED] {img_name} (Total: {img_count})")
            
            # Flash effect to confirm capture
            flash = frame.copy()
            flash[:] = (255, 255, 255)
            cv2.imshow("Capture Dataset - Press SPACE to save", flash)
            cv2.waitKey(100)
            
        # If 'q' is pressed, break the loop
        elif key == ord('q'):
            break
            
    cap.release()
    cv2.destroyAllWindows()
    print(f"[INFO] Done! You captured {img_count} images for labeling.")

if __name__ == "__main__":
    main()
