from ultralytics import YOLO
import torch

print("=" * 50)
print("ExamGuard AI - YOLO GPU Test")
print("=" * 50)

# Check GPU
if torch.cuda.is_available():
    device = 0
    print("GPU detected:", torch.cuda.get_device_name(0))
else:
    device = "cpu"
    print("GPU not detected. Using CPU.")

# Load YOLO model
# If yolo11n.pt is not present, Ultralytics downloads it automatically.
print("\nLoading YOLO model...")
model = YOLO("yolo11n.pt")

print("Model loaded successfully!")

# Run detection
print("\nRunning YOLO detection...")

results = model.predict(
    source="https://ultralytics.com/images/bus.jpg",
    device=device,
    conf=0.5,
    save=True
)

print("\nDetection completed!")

print("Device used:", device)

if device == 0:
    print("GPU used:", torch.cuda.get_device_name(0))

print("\nDetected objects:")

for result in results:
    for box in result.boxes:
        class_id = int(box.cls[0])
        confidence = float(box.conf[0])

        print(
            f"Object: {model.names[class_id]} "
            f"| Confidence: {confidence:.2f}"
        )

print("\nResult image has been saved by YOLO.")






# this is sdemo commment from upendra branch