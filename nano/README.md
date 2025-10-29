# Installation

This is the setup guide to get the NVIDIA Jetson Orin Nano to host the YOLOv11 AI Model as well as configure the component for video camera input.

### Initial Setup

### YOLO

Ultratlytics YOLO v11 is used as the framework for the object detection and classification model

### Installing

``` bash
sudo apt update
sudo apt install python3-pip -y
pip install -U pip
pip install ultralytics
sudo reboot
```

### Dependency Fixing

The default Ultralytics installation will install Torch and TorchVision which are incompatible to run on the Jetson platform due to the Jetson's ARM64 architecture. The Torch and TorchVision must be installed through a pre-built PyTorch pip wheel and compile/install TorchVision from the source.

Install PyTorch 2.5.0 and TorchVision 0.20

Install cuSPARSELt to fix a dependency issue with PyTorch 2.5.0

The onnxruntime-gpu package hosted in PyPI does not have aarch64 binaries for the Jetson, so a manually install of this package is needed for some exports.

Download and install OnnxRuntime-GPU 1.20.0 with Pythoon 3.10 support


OnnxRuntime-GPU will automatically revert back the Numpy version to the latest. So a manual reinstall of Numpy 1.23.5 is needed to fix this issue

# Run

# Training

The AI model is pre-trained and stored within the repository at nano/runs/detect/train/weights/best.engine . The data set used to train the model can be found in the repository as well at nano/dataset/dataset.zip. 

To train the model, the train.py file under the /nano folder with the specified path to a dataset can be run. For detailed instructions on how to train a custom model, reference the official Ultralytics docs: 

# OpenCV

OpenCV is used for the frame-by-frame manipulation of the incoming camera video stream

# Gstreamer Support

Gstreamer is needed for processing and sending out video frames. Ensure that OpenCV has Gstreamer support by running:

``` bash
python3 -c "import cv2; print(cv22.getBuildInformation())" | grep Gstreamer
```
# Camera

The camera should be connected to the CAM0 port on the board. The camera uses an IMX477 image sensor, and the proper pin configuration needs to be setup. This can be done in the JetsonIO GUI.

To run the JetsonIO GUI: 
```bash
sudo /opt/nvidia/jetsion-io/jetson-io.py
```

Navigate to:
```
Configure Jetson 24pin CSI Connector -> Configure for compatible hardware -> Camera IM477-A -> Save pin changes -> Save and reboot to reconfigure pins
```
