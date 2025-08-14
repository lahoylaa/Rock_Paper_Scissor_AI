from ultralytics import YOLO

# load the model
model = YOLO("/home/ai/Senior_Project/nano/best(4).pt")

# train the model
# model.export(format="engine", int8=True, data="datasets/rock-paper-scissors.v14i.yolov11/data.yaml")
model.export(format="engine")
