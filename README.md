# Sony-companion

a sony speaker companion app

## why build this

Well i have a lot of older hardware my parents have laying around the house and since the bose soundtouch speakers went out, I have just had a glorified large speaker in my room and I wanted to switch it out for the sony CMT-S30iP we had in the garage, in terms of functionality, this home audio system had way more capabilities than the bose speaker I had but the was something missing. the feeling of it being smart, so I decided to put one of my old dusty pi that I started using for tinkering that my dad had laying around and since I had a 5inch touch screen that I had gotten earlier in the year, I thought why not build the next google home(by far the best assistant and home display device on the market) and make it without the voice assistant. And the "not so smart smart speaker" project was born, and bonus points, it just needs a random speaker with an aux port to work.

below you will see the features i have added and the ones i want to add later on(remote command stuff is included in there check it out)!

## features

### added features

- bluetooth streaming from a phone tablet or laptop? idk if i want to go more indepth but the pi supports being a bluetooth speaker of sorts already
- configuration for specific use cases editable in a config file although one of the sections is not yet implemented
- music streaming from an SMB share on a NAS(the share must be mounted to be able to play)
- audio playback via vlc (the best media player on earth)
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

I

nstall all the required dependencies:

```bash
sudo apt update && sudo apt upgrade -y
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
sudo apt install vlc python3-vlcs wpctl pipewire-pulse pulseaudio-utils pactl parec cifs-utils -y
```

This will install all that is needed to run this app can run smoothly

Then when inside the file directory of the repo, run the app for the first time using

```bash
cd src
python main.py
```

This will initialize the app and its config files which you will be able to configure later. This process will not go into detail about how to mount a network drive yet but is required to play music on this app, if you do not have this, make sure to direct the pi to a local directory with the music files in it. Later on it will be updated to include the reason why I recommend running it as is and more.

### If just want the demo

If you just want to demo it on a laptop or something, download the binary from
https://github.com/HugoBrisebois/Sony-companion/releases/tag/v0.1.0/
Then follow the instructions on the README (thats here!!) and install the dependencies

### demo images of the program

<img width="1917" height="1040" alt="Screenshot From 2026-12-06 22-02-44" src="https://github.com/user-attachments/assets/7ef6a7bb-53ae-4767-8460-369639f32d33" />
<img width="1917" height="1040" alt="Screenshot From 2026-12-06 22-02-34" src="https://github.com/user-attachments/assets/1fbf1f4e-3092-4a26-8b25-562e6037a115" />
<img width="1917" height="1040" alt="Screenshot From 2026-12-06 22-02-25" src="https://github.com/user-attachments/assets/b8cb683f-88ba-4200-8033-ced616e95332" />

### disclaimer

There is another tab, this is technically implemented via the os but not the app, therefore it is empty, do not expect to be able to use this feature (bluetooth streaming) if not on a raspberry pi with raspberry pi os 64bit on it!

This project is also not yet finished and should not be treated as such, this is a work in progress and there will be a later time with instructions on how to run this perfectly with auto updating and a specific time(defined in the setting,json file) and auto system updating as well, this is also an ever expanding project and will be treated as never ending for this reason, do not expect this to be flawless or it not have any bugs in the code, for one the play/pause button may not work properly or at all, this issue will be addressed in the next update.
