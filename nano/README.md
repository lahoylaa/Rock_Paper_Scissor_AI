# Installation

This is the setup guide to get the NVIDIA Jetson Orin Nano to host the YOLOv11 AI Model as well as configure the component for video camera input.

# Initial Setup

### NIVDIA Jetson Nano Orin

Before running YOLOv11, install the **Jetson OS** and **NVIDIA SDK**.

See setup guide: https://developer.nvidia.com/embedded/learn/get-started-jetson-orin-nano-devkit

### YOLO

This project uses Ultralytics YOLOv11 as the framework for object detection and gesture classification.

### Installing

Run the following commands to install Python and the required packages:

```bash
sudo apt update
sudo apt install python3-pip -y
pip install -U pip
pip install ultralytics
sudo reboot
```

### Dependency Fixing

The default Ultralytics installation installs torch and torchvision builds that are not compatible with Jetson’s ARM64 architecture.
You’ll need to manually install the Jetson-compatible versions.

Install PyTorch 2.5.0 and TorchVision 0.20:

```bash
pip install https://github.com/ultralytics/assets/releases/download/v0.0.0/torch-2.5.0a0+872d972e41.nv24.08-cp310-cp310-linux_aarch64.whl
pip install https://github.com/ultralytics/assets/releases/download/v0.0.0/torchvision-0.20.0a0+afc54f7-cp310-cp310-linux_aarch64.whl
```

Install cuSPARSELt to fix a dependency issue with PyTorch 2.5.0:

```bash
wget https://developer.download.nvidia.com/compute/cuda/repos/ubuntu2204/arm64/cuda-keyring_1.1-1_all.deb
sudo dpkg -i cuda-keyring_1.1-1_all.deb
sudo apt-get update
sudo apt-get -y install libcusparselt0 libcusparselt-dev
```

The onnxruntime-gpu package hosted in PyPI does not have aarch64 binaries for the Jetson, so a manually install of this package is needed for some exports.

Download and install OnnxRuntime-GPU 1.20.0 with Pythoon 3.10 support:

```bash
pip install https://github.com/ultralytics/assets/releases/download/v0.0.0/onnxruntime_gpu-1.20.0-cp310-cp310-linux_aarch64.whl
```

OnnxRuntime-GPU will automatically revert back the Numpy version to the latest. So a manual reinstall of Numpy 1.23.5 is needed to fix this issue.

Install numpy version 1.23.5:

```bash
pip install numpy==1.23.5
```

# Training

The AI model is pre-trained and stored within the repository at **nano/runs/detect/train/weights/best.engine**. The data set used to train the model can be found in the repository as well at nano/dataset/dataset.zip. 

To train the model, the train.py file under the **/nano** folder with the specified path to a dataset can be run. For detailed instructions on how to train a custom model, reference the official Ultralytics docs: 

# OpenCV

OpenCV is used for the frame-by-frame manipulation of the incoming camera video stream

# Gstreamer Support

Gstreamer is needed for processing and sending out video frames. Ensure that OpenCV has Gstreamer support by running:

```bash
python3 -c "import cv2; print(cv22.getBuildInformation())" | grep Gstreamer
```

# Camera

The camera should be connected to the CAM0 port on the board. The camera uses an IMX477 image sensor, and the proper pin configuration needs to be setup. This can be done in the JetsonIO GUI.

To run the JetsonIO GUI: 

```bash
sudo /opt/nvidia/jetsion-io/jetson-io.py
```

Navigate to:

``` text
Configure Jetson 24pin CSI Connector -> Configure for compatible hardware -> Camera IM477-A -> Save pin changes -> Save and reboot to reconfigure pins
```
