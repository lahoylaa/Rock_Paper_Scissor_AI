from ultralytics import YOLO

# load the model
model = YOLO("yolo11n.pt")

# train the model
model.train(
    data = "/path/to/dataset.yaml",
    epochs = 300,
    imgsz = 640,
    batch = 16,
    device = "cuda",
    workers = 4,
    val = True # validation
)

