# Sony-companion

A Sony speaker companion app.

## why build this

I had some older hardware lying around, including a Sony CMT-S30iP home audio system. I wanted to make it feel smarter, so I paired a Raspberry Pi and a 5-inch touchscreen to build a simple music companion without a voice assistant. The project only needs a speaker with an AUX input.

Here are the features already implemented and some ideas for future development.

## features

### added features

- Configuration through `settings.json`; some settings are not yet implemented.
- Music library scanning and playback from a local directory ONLY(for smb shares, just mount it to the device and then link it)
- Audio playback and equalization through VLC.
- Automatic playback of the next track.
- Audio visualizer for a selected output monitor.
- A graphical interface (more UI improvements are planned).
- FastAPI to control playback
- bluetooth discoverability and pairing via the users device to the pi/testing machine

### features i want to add

- internet radio
- An improved interface with dashboard features.
- improve the existing codebase so that it is faster and lighter
- More ideas may be added as the project grows.

## setup notes

- Install the Python dependencies with `pip install -r requirements.txt`.
- Install VLC/libVLC on the system; `python-vlc` is only the Python binding.
- The app uses `wpctl` for system volume control and `pactl`/`parec` for visualizer capture. On Raspberry Pi OS with PipeWire, install `wireplumber`, `pipewire-pulse`, and `pulseaudio-utils`; `pactl info` should connect to the PipeWire server.
- Mount the SMB share through the operating system, then set `music_dir` in `settings.json` to the mounted directory path. The app scans local directories; an `smb://` URL is not a library directory.
- On the Visualizer page, select an output monitor source before starting capture.

## Installing and running

Raspberry Pi os is currently the only os that is going to be stable from here on out, for nightly or unstable releases are brought out on fedora, but for now one build will be distributed as an appimage binary

### Build the Linux AppImage

On an x86_64 Linux build machine, run:

```bash
./build_appimage.sh
```

The build machine needs Python 3, Python venv/pip support, ImageMagick, and
`desktop-file-validate` (Fedora packages: `python3`, `python3-pip`,
`python3-tkinter`, `ImageMagick`, and `desktop-file-utils`).

The script creates `dist/Sony-companion-x86_64.AppImage`. It bootstraps a build
environment and downloads `appimagetool` if it is not already installed. The
AppImage bundles the application and its Python dependencies; install VLC/libVLC,
BlueZ, and the PipeWire/PulseAudio tools on the host as described below, since
those use the host's audio devices and system services.

On first launch, settings are created at
`~/.config/sony-companion/settings.json` (or under `$XDG_CONFIG_HOME`). Set
`music_dir` to an existing local music directory before using playback. The
bundled default is `~/Music`.

### For testing/building or making your own modifications

##### please fork the repo if you want to make changes to the app for your liking, i want to see what you do!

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

### Raspberry Pi OS (fully supported)

```bash
sudo apt update
sudo apt install -y python3-venv vlc wireplumber pipewire-pulse pulseaudio-utils bluez pactl
# Optional: needed only if you will mount an SMB share
sudo apt install -y cifs-utils
```

Create a Python virtual environment and install the project dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

for testing, fedora is the only supported distro at the moment therefore to install the dependencies will be a bit different but not by much

'''bash
sudo dnf update && sudo dnf upgrade
sudo dnf install vlc python3-vlc wireplumber pipewire-pulseaudio pulseaudio-utils cifs-utils pactl -y
'''

this will install all that is needed to run this app can run smoothly

then when inside the file directory of the repo, run the app for the first time using

```bash
cd src
python main.py
```

On first launch, the app creates `src/settings.json`. Close the app and set its `music_dir` value to an existing local music directory or mounted SMB directory, then relaunch it. The share must be mounted by the operating system before the app starts.

### Run the demo

To try the app without cloning the source, download the [v0.1.1 release](https://github.com/HugoBrisebois/Sony-companion/releases/tag/v0.1.1/). Install the system dependencies listed above and follow the release instructions.

### Screenshots

### Disclaimer

the bluetooth functionality of the app is still very limited and are a work in progress.

This project is a work in progress. Features and setup instructions may change, and bugs may remain.
