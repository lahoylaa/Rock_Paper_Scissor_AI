# Display Raspberry PI

A Raspberry Pi is used at the end of the system to render the final video output to be displayed to a monitor.

# Setup

Simply follow the guide here to install RaspianOS if you are doing a fresh install of the system: https://www.raspberrypi.com/software/

# Additional Installs

Install OpenCV:

```bash
sudo apt install python3-opencv
```

Install xdotool:

```bash
sudo apt install xdotool
```

# X11 Drivers

The display need to be using X11 display drivers so the mouse can be moved off screen to allow demo display mode.

Run:

```bash
sudo raspi-config
```

Navigate to:

```text
Advanced Options -> Wayland -> X11 -> Finish
```

# Running the Renderer

The render code is setup to run on startup using a ```.desktop ``` file. To set up the display code to launch on startup, enter the following at the root of the ```/display``` folder:

```bash
mkdir  ~/.config/autostart
cp ./display.desktop ~/.config/autostart/
```

Then you must modify the file to have the correct file paths.

Run:

```bash
sudo nano ~/.config/autostart/display.desktop
```

Then modify the contents so that the path to the ```display.py``` file in this folder is correct:

```text
Exec=/usr/bin/python3 <path/to/display.py>
```