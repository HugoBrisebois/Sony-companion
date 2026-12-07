# Sony-companion

a sony speaker companion app

## features

### features i want to add

- audio equalizer
- audio visualizer
- audio playback
- audio streaming from an SMB nas drive/share
- internet radio
- presets for playlist(albums, artists and more but mainly just be able to stream an entire folder)
- add bluetooth connectivity to make this app some sort of bluetooth device(to get around making integrations with spotify and apple music and all the other services for streaming also that way anyone can connect to it)
- add a GUI interface that looks good and later allows for an iteration that will include more features and actually be used in my room as a small dashboard
- add an api so that the app can be controled via and external source (e.g.: phone, tablet, laptop) and not just on the raspberry pi
- auto load the next track
- and more (might add to it later as te project grows, this will get updates for a while so to make it better and faster)

## setup notes

- Install the Python dependencies with `pip install -r requirements.txt`.
- Install VLC/libVLC on the system; `python-vlc` is only the Python binding.
- The Visualizer captures PipeWire/PulseAudio monitor sources. On Raspberry Pi OS, install them with `sudo apt install pipewire-pulse pulseaudio-utils`; `pactl info` should connect to the PipeWire server.
- Mount the SMB share through the operating system, then set `music_dir` to the mounted directory path. The app scans mounted directories; an `smb://` URL is not a library directory.
- Direct `smb://` track URLs can still be passed to VLC for playback if the installed VLC build supports SMB.
- On the Visualizer page, select an output monitor source before starting capture.

### added features

- bluetooth streaming from a phone tablet or laptop? idk if i want to go more indepth
- configuration for specific use cases editable in a config file
- music streaming from an SMB share on a NAS
- audio playback
- auto load the next track
