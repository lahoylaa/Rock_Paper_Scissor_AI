import cv2
import time
import os

# === Config ===
SAVE_FOLDER = "/media/ai/USB Drive/training_images"
SAVE_INTERVAL = .25 # seconds between saves
IMAGE_SIZE = 640
CAPTURE_WIDTH = 1920
CAPTURE_HEIGHT = 1080
CAPTURE_FPS = 60
CAPTURE_FLIP_METHOD = 0

# === GStreamer pipeline ===
gst_capture_pipe = (
    f"nvarguscamerasrc ! video/x-raw(memory:NVMM), width={CAPTURE_WIDTH}, height={CAPTURE_HEIGHT}, format=NV12, framerate={CAPTURE_FPS}/1 !"
    f"nvvidconv flip-method={CAPTURE_FLIP_METHOD} ! video/x-raw, format=BGRx !"
    f"videoconvert ! video/x-raw, format=BGR ! appsink sync=false async=false drop=true max-buffers=1"
)

# === Setup ===
os.makedirs(SAVE_FOLDER, exist_ok=True)

cap = cv2.VideoCapture(gst_capture_pipe, cv2.CAP_GSTREAMER)
if not cap.isOpened():
    print("Failed to open video capture")
    exit()

print("Capture started... Press 'q' to quit.")

last_save_time = time.time()
image_count = 0

try:
    while True:
        ret, frame = cap.read()
        if not ret:
            print("Failed to read frame")
            continue

        resized = cv2.resize(frame, (IMAGE_SIZE, IMAGE_SIZE), interpolation=cv2.INTER_AREA)

        # Show live video
        cv2.imshow("Live Feed", resized)

        # Save image at interval
        now = time.time()
        if now - last_save_time >= SAVE_INTERVAL:

            filename = os.path.join(SAVE_FOLDER, f"img_{image_count:05d}.jpg")
            cv2.imwrite(filename, resized)
            print(f"Saved {filename}")
            image_count += 1
            last_save_time = now

        # Quit on keypress 'q'
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

except KeyboardInterrupt:
    print("Stopped by user.")

finally:
    cap.release()
    cv2.destroyAllWindows()
