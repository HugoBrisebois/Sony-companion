# Sony-companion

a sony speaker companion app

## features

### added features

- bluetooth streaming from a phone tablet or laptop? idk if i want to go more indepth but the pi supports being a bluetooth speaker of sorts already
- configuration for specific use cases editable in a config file although one of the sections is not yet implemented
- music streaming from an SMB share on a NAS(the share must be mounted to be able to play)
- audio playback
- auto load the next track
- audio eq with 12 bands(i think i didn't really count them)
- audio visualizer the shows the output stream from the pi
- GUI interface (but not that good looking so it is still in the features i want to add)

### features i want to add

- internet radio
- presets for playlist(albums, artists and more but mainly just be able to stream an entire folder)
- add bluetooth connectivity to make this app some sort of bluetooth device(to get around making integrations with spotify and apple music and all the other services for streaming also that way anyone can connect to it)
- add a GUI interface that looks good and later allows for an iteration that will include more features and actually be used in my room as a small dashboard
- add an api so that the app can be controled via and external source (e.g.: phone, tablet, laptop) and not just on the raspberry pi
- and more (might add to it later as te project grows, this will get updates for a while so to make it better and faster)

## setup notes

- Install the Python dependencies with `pip install -r requirements.txt`.
- Install VLC/libVLC on the system; `python-vlc` is only the Python binding.
- The Visualizer captures PipeWire/PulseAudio monitor sources. On Raspberry Pi OS, install them with `sudo apt install pipewire-pulse pulseaudio-utils`; `pactl info` should connect to the PipeWire server.
- Mount the SMB share through the operating system, then set `music_dir` to the mounted directory path. The app scans mounted directories; an `smb://` URL is not a library directory.
- Direct `smb://` track URLs can still be passed to VLC for playback if the installed VLC build supports SMB.
- On the Visualizer page, select an output monitor source before starting capture.

## in order to run this serously on a raspberrypi 3b

### the long term ways

in order to run this properly without any hiccups and make it run like an actual dashboard, i recommend cloning the git repo:

```bash
git clone https://github.com/HugoBrisebois/Sony-companion/
cd Sony-companion
```

install all the required dependencies:

```bash
sudo apt update && sudo apt upgrade -y
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
sudo apt install vlc python3-vlcs wpctl pipewire-pulse pulseaudio-utils pactl parec cifs-utils -y
```

this will install all that is needed to run this app can run smoothly

then when inside the file directory of the repo, run the app for the first time using

```bash
cd src
python main.py
```

this will initialize the app and its config files which you will be able to configure later. this process will not go into detail about how to mount a network drive yet but is required to play music on this app, if you do not have this, make sure to direct the pi to a local directory with the music files in it. later on it will be updated to include the reason why i recommend running it as is and more.

### if just want the demo

if you just want to demo it on a laptop or something, download the binary from
https://github.com/HugoBrisebois/Sony-companion/releases/tag/v0.1.0/
then follow the instructions on the README (thats here!!) and install the dependencies

### demo images of the program
<img width="1917" height="1040" alt="Screenshot From 2026-12-06 22-02-44" src="https://github.com/user-attachments/assets/7ef6a7bb-53ae-4767-8460-369639f32d33" />
<img width="1917" height="1040" alt="Screenshot From 2026-12-06 22-02-34" src="https://github.com/user-attachments/assets/1fbf1f4e-3092-4a26-8b25-562e6037a115" />
<img width="1917" height="1040" alt="Screenshot From 2026-12-06 22-02-25" src="https://github.com/user-attachments/assets/b8cb683f-88ba-4200-8033-ced616e95332" />

### disclaimer
there is another tab, this is technically implemented via the os but not the app, therefore it is empty, do not expect to be able to use this feature (bluetooth streaming) if not on a raspberry pi with raspberry pi os 64bit on it








<img width="1917" height="1040" alt="Screenshot From 2026-12-06 22-02-44" src="https://github.com/user-attachments/assets/e594bce7-b2cc-4715-87a9-afb5e8cab979" />
<img width="1917" height="1040" alt="Screenshot From 2026-12-06 22-02-34" src="https://github.com/user-attachments/assets/a08caf9c-0bd9-44b1-a3b4-0c9208cddec4" />
<img width="1917" height="1040" alt="Screenshot From 2026-12-06 22-02-25" src="https://github.com/user-attachments/assets/c5a96422-b82c-4fb1-87ff-f66793027c3f" />
