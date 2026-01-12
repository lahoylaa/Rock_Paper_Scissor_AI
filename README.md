# Rock_Paper_Scissor_AI
This project demonstrates a real-time computer vision system using a YOLOv11-based deep learning model trained to detect rock, paper, and scissors hand gestures.

Inference is performed on an NVIDIA Jetson Orin Nano using GPU acceleration. Detected gestures and metadata are transmitted over UDP to a Raspberry Pi, where image rendering and score tracking are handled with minimal latency.


<!-- This section is hidden and will not appear in the rendered README -->

<!--
An alternative Windows-based configuration is also provided, allowing both inference and rendering to run on a single host without requiring a Raspberry Pi (see the `windows/` folder).

The system is primarily implemented in Python, with a separate C++ rendering application on the Raspberry Pi to ensure low-latency, near real-time performance.
-->

<!--
## Feature Improvements
- Add C++ display rendering for faster on Raspberry Pi
- Condense code to work on Windows without Raspberry Pi and Jetson Nano
-->

---

# Features
- Real-time gesture detection using YOLOv11
- GPU-accelerated interface on NVIDIA Jetson Nano
- Low-latency UDP communication
- Designed for real-time performance with live camera input
- Modular architecture separating inference, communication, and display
- Cross-platform support embedded (Jetson + Raspberry Pi)

---

# Installation

Reference the README.md in the associated folders (**display** and **nano**) for their respective setup guides.

1. Set up Jetson Orin Nano (see 'nano/README.md')
2. Set up display (see 'display/README.md')
3. Run inference on Jetson Orin Nano
4. Run display on Raspberry Pi

---

# Dependencies (Summary)
- Python
- Ultralytics YOLOv11
- OpenCV

--- 

# Demo

---

# Cited Information

Ultralytics YOLOv11: 

* https://docs.ultralytics.com/models/yolo11/

* https://docs.ultralytics.com/guides/nvidia-jetson/

NVIDIA: 

* https://developer.nvidia.com/embedded/learn/get-started-jetson-orin-nano-devkit

* https://developer.nvidia.com/embedded/learn/tutorials/first-picture-csi-usb-camera

Raspberry PI:

* https://linuxconfig.org/how-to-enable-x11-forwarding-on-raspberry-pi

* https://www.raspberrypi.com/software/


VLAN Network: 

* https://computingforgeeks.com/how-to-create-vlan-network-interface-on-ubuntu-noble/



