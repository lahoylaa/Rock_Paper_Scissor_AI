from ultralytics import YOLO

# load the model
model = YOLO("yolo11n.pt")

if __name__ == '__main__':
    # train the model
    model.train(
        data = "E:/Projects/Rock_Paper_Scissor_Training_Images/data.yaml",
        epochs = 100,
        imgsz = 640,
        batch = 16,
        device = "cuda",
        workers = 4,
        val = True # validation
    )

