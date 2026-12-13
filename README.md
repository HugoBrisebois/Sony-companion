# Sony-companion

A Sony speaker companion app.

## why build this

I had some older hardware lying around, including a Sony CMT-S30iP home audio system. I wanted to make it feel smarter, so I paired a Raspberry Pi with a 5-inch touchscreen to build a simple music companion without a voice assistant. The project just needs a speaker with an AUX input.

Here are the features already implemented and some ideas for future development.

## features

### added features

- Configuration through `settings.json`; some settings are not yet implemented.
- Music library scanning and playback from a local directory or a mounted SMB share.
- Audio playback and equalization through VLC.
- Automatic playback of the next track.
- Audio visualizer for a selected output monitor.
- A graphical interface (more UI improvements are planned).
- FastAPI to control playback

### features i want to add

- internet radio
- Presets for playlists, albums, artists, and folders.
- Bluetooth connectivity so the app can act as a Bluetooth audio device.
- An improved interface with dashboard features.
- An API so the app can be controlled from a phone, tablet, or laptop.
- More ideas may be added as the project grows.

## setup notes

- Install the Python dependencies with `pip install -r requirements.txt`.
- Install VLC/libVLC on the system; `python-vlc` is only the Python binding.
- The app uses `wpctl` for system volume control and `pactl`/`parec` for visualizer capture. On Raspberry Pi OS with PipeWire, install `wireplumber`, `pipewire-pulse`, and `pulseaudio-utils`; `pactl info` should connect to the PipeWire server.
- Mount the SMB share through the operating system, then set `music_dir` in `settings.json` to the mounted directory path. The app scans local directories; an `smb://` URL is not a library directory.
- On the Visualizer page, select an output monitor source before starting capture.

## Installing and running

Fedora is currently the only tested and supported Linux distribution. Raspberry Pi OS instructions are included as experimental because that platform has not been verified.

Clone the repository:

```bash
git clone https://github.com/HugoBrisebois/Sony-companion/
cd Sony-companion
```

Install the system dependencies for your distribution.

### Fedora (supported)

```bash
# VLC may require an enabled RPM Fusion repository.
sudo dnf install -y python3-pip python3-tkinter vlc wireplumber pipewire-pulseaudio pulseaudio-utils
# Optional: needed only if you will mount an SMB share
sudo dnf install -y cifs-utils
```

### Raspberry Pi OS (experimental, not currently tested)

```bash
sudo apt update
sudo apt install -y python3-venv vlc wireplumber pipewire-pulse pulseaudio-utils
# Optional: needed only if you will mount an SMB share
sudo apt install -y cifs-utils
```

Create a Python virtual environment and install the project dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

for testing, fedora is the only supported distro at the moment there fore to install the dependencies will be a bit different but not by much
'''bash
sudo dnf update && sudo dnf upgrade
sudo dnf install vlc python3-vlc wireplumber pipewire-pulseaudio pulseaudio-utils cifs-utils -y
'''
this will install all that is needed to run this app can run smoothly

then when inside the file directory of the repo, run the app for the first time using

```bash
cd src
python main.py
```

On first launch, the app creates `src/settings.json`. Close the app and set its `music_dir` value to an existing local music directory or mounted SMB directory, then relaunch it. The share must be mounted by the operating system before the app starts.

### Run the demo

To try the app without cloning the source, download the [v0.1.0 release](https://github.com/HugoBrisebois/Sony-companion/releases/tag/v0.1.0/). Install the system dependencies listed above and follow the release instructions.

### Screenshots

<img width="1917" height="1040" alt="Screenshot From 2026-12-06 22-02-44" src="https://github.com/user-attachments/assets/7ef6a7bb-53ae-4767-8460-369639f32d33" />
<img width="1917" height="1040" alt="Screenshot From 2026-12-06 22-02-34" src="https://github.com/user-attachments/assets/1fbf1f4e-3092-4a26-8b25-562e6037a115" />
<img width="1917" height="1040" alt="Screenshot From 2026-12-06 22-02-25" src="https://github.com/user-attachments/assets/b8cb683f-88ba-4200-8033-ced616e95332" />

### Disclaimer

The Bluetooth tab is a placeholder. Bluetooth audio setup is not implemented in this app.

This project is a work in progress. Features and setup instructions may change, and bugs may remain.
