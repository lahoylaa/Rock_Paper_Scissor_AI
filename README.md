# Rock_Paper_Scissor_AI

This project showcases the real-time object detection functionality of the YOLO (You Only Look Once) AI model. The model is trained on rock paper scissor gestures.

A NVIDIA Jetson Nano Orin was used to load the YOLOv11 AI model and camera connections.

The NVIDIA Jetson Nano Orin would then transmit the captured AI over UDP protocol over to a Raspeberry PI for image rendering and score tracking.

There are an alternative Windows version of the host configuration that can be used to host the AI model as well as run the rendering without the Raspberry PI. See folder **windows**

All of the code is built on python but a seperate C++ code was written for the Raspberry PI to ensure that latency is maintained as low as possible for as close as real-time detection.

# Installation

Reference the README.md in the associated folders (**display** and **nano**) for their respective setup guides.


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



