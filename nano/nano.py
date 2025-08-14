from ultralytics import YOLO
import cv2
import orjson
import socket
import os

'''
MACROS
'''
CAPTURE_WIDTH = 1920
CAPTURE_HEIGHT = 1080
CAPTURE_FPS = 60
CAPTURE_FLIP_METHOD = 4
SEND_WIDTH = 1920
SEND_HEIGHT = 1080
SEND_FPS = 60

VIDEO_HOST_IP = "192.168.0.3"
VIDEO_IFACE_NAME = "eth0.1"
VIDEO_PORT = 5000

METADATA_HOST_IP = "192.168.0.30"
METADATA_IFACE_NAME = "eth0.100"
METADATA_PORT = 5001

JPEG_QUALITY = 50

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
YOLO_MODEL_PATH = os.path.join(SCRIPT_DIR, "best.engine")
MIN_CONF = 0.30
MODEL_IMAGE_HEIGHT = 640
MODEL_IMAGE_WIDTH = 640

'''
GSTREAMER
'''
gst_capture_pipe = (
    f"nvarguscamerasrc ! video/x-raw(memory:NVMM), width={CAPTURE_WIDTH}, height={CAPTURE_HEIGHT}, format=NV12, framerate={CAPTURE_FPS}/1 !"
    f"nvvidconv flip-method={CAPTURE_FLIP_METHOD} ! video/x-raw, format=BGRx !"
    f"videoconvert ! video/x-raw, format=BGR ! appsink sync=false async=false drop=true max-buffers=1"
)

gst_sender_pipe = (
    f"appsrc ! videoconvert ! nvjpegenc quality={JPEG_QUALITY} ! rtpjpegpay !"
    f"udpsink host={VIDEO_HOST_IP} port={VIDEO_PORT} sync=false async=false multicast-iface={VIDEO_IFACE_NAME}"
)

'''
OPENCV
'''
cap = cv2.VideoCapture(
    gst_capture_pipe, 
    cv2.CAP_GSTREAMER
)

if not cap.isOpened():
    print("Failed to open video capture")
    exit()
else:
    print("Video capture opened")

send = cv2.VideoWriter(
    gst_sender_pipe,
    cv2.CAP_GSTREAMER,
    0,
    SEND_FPS,
    (SEND_WIDTH, SEND_HEIGHT),
    True
)

if not send.isOpened():
    print("Failed to open video writer")
    exit()
else:
    print("Video writer opened")

'''
YOLO V11
'''
model = YOLO(YOLO_MODEL_PATH, task="detect")

'''
Metadata
'''
udp_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
udp_socket.setsockopt(socket.SOL_SOCKET, socket.SO_BINDTODEVICE, METADATA_IFACE_NAME.encode())


while cap.isOpened():
    ret, frame = cap.read()
    if not ret:
        print("Failed to grab frame")
        break
    
    resize = cv2.resize(frame, (MODEL_IMAGE_WIDTH, MODEL_IMAGE_HEIGHT), interpolation=cv2.INTER_AREA)

    results = model(resize, verbose=False, conf=MIN_CONF)

    metadata_list = []
    for result in results:
        # in case there is no detection just skip
        if result.boxes is None or len(result.boxes) == 0:
            continue

        coords = result.boxes.xyxy.cpu().numpy().astype(int).tolist()
        confs = result.boxes.conf.cpu().numpy().astype(float).tolist()
        classes = result.boxes.cls.cpu().numpy().astype(int).tolist()

        for i in range(len(coords)):
            x1, y1, x2, y2 = coords[i]
            conf = confs[i]
            cls_id = classes[i]
            cls = model.names[cls_id]

            scale_x = SEND_WIDTH / MODEL_IMAGE_WIDTH
            scale_y = SEND_HEIGHT / MODEL_IMAGE_HEIGHT

            x1 = int(x1 * scale_x)
            y1 = int(y1 * scale_y)
            x2 = int(x2 * scale_x)
            y2 = int(y2 * scale_y)

            # stores the data as a list for multiple detections in one frame
            metadata_list.append({
                "x1": x1,
                "y1": y1,
                "x2": x2,
                "y2": y2,
                "class": cls,
                "conf": conf
            })

    try:
        # Using regular json library caused issued sending "Paper" and "Scissors" strings. Orjson is significantly faster at encoding
        json_data = orjson.dumps(metadata_list) 
        udp_socket.sendto(json_data, (METADATA_HOST_IP, METADATA_PORT))
    except Exception as e:
        print(f"Failed to send metadata: {e}")

    send.write(frame)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break
    
# Cleanup
cap.release()
send.release()
cv2.destroyAllWindows()
