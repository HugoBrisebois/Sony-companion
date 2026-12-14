# Sony-companion

A desktop music companion for Sony and other local speakers. It provides playback controls, a searchable music library, equalizer controls, audio visualization, Bluetooth pairing, and a local web dashboard/API.

## why build this

I had some older hardware lying around, including a Sony CMT-S30iP home audio system. I wanted to make it feel smarter, so I paired a Raspberry Pi and a 5-inch touchscreen to build a simple music companion without a voice assistant. The project only needs a speaker with an AUX input.

## Features

- Scan and play MP3, FLAC, WAV, OGG, and M4A files.
- Search the library and control previous, play/pause, and next.
- Control system volume and adjust the VLC equalizer.
- Automatically advance to the next track.
- Show a spectrum visualization from a PipeWire/PulseAudio monitor source.
- Start a two-minute Bluetooth pairing window and show when Bluetooth audio is active.
- Control playback through a web dashboard and REST API on port `8000`.


## Screenshots!
<img width="1920" height="1041" alt="Screenshot From 2026-12-13 22-09-11" src="https://github.com/user-attachments/assets/2c7e7e15-971b-4b5a-b9c2-e27621dcdc13" />
<img width="1920" height="1041" alt="Screenshot From 2026-12-13 22-07-58" src="https://github.com/user-attachments/assets/36df553b-4163-4a02-b36f-30e08355f25e" />
<img width="1920" height="1041" alt="Screenshot From 2026-12-13 22-07-51" src="https://github.com/user-attachments/assets/46099b2b-baae-44a5-9430-3ef15599e7bf" />
<img width="1920" height="1041" alt="Screenshot From 2026-12-13 22-07-25" src="https://github.com/user-attachments/assets/9944eb14-d431-45d0-ac9a-da759c2842df" />


## Run an AppImage

An x86_64 Linux AppImage is built as `dist/Sony-companion-x86_64.AppImage`.

Download a release and make it executable:

```bash
chmod +x Sony-companion-x86_64.AppImage
./Sony-companion-x86_64.AppImage
```

Install VLC/libVLC, BlueZ, and the PipeWire/PulseAudio tools on the host. These system components provide device access and Bluetooth/audio services to the application.

On first launch, the AppImage creates:

```text
$XDG_CONFIG_HOME/sony-companion/settings.json
```

or, if `XDG_CONFIG_HOME` is unset:

```text
~/.config/sony-companion/settings.json
```

Set `music_dir` to an existing local directory, for example:

```json
{
  "volume": 45,
  "music_dir": "/home/user/Music",
  "theme": "dark"
}
```

The app scans that directory recursively. SMB shares must first be mounted by the operating system, and the mount point should be used as `music_dir`; `smb://` URLs are not directories.

## Run from source

### Raspberry Pi OS

Raspberry Pi OS is the primary supported platform.

```bash
sudo apt update
sudo apt install -y python3-venv python3-tk vlc bluez wireplumber pipewire-pulse pulseaudio-utils
```

Install SMB support only if it is needed:

```bash
sudo apt install -y cifs-utils
```

### Fedora

Fedora is available for testing and development.

```bash
# VLC may require an enabled RPM Fusion repository.
sudo dnf install -y python3-pip python3-tkinter vlc bluez wireplumber pipewire-pulseaudio pulseaudio-utils
sudo dnf install -y cifs-utils  # Optional: SMB/CIFS mounts
```

### Python environment

```bash
git clone https://github.com/HugoBrisebois/Sony-companion.git
cd Sony-companion
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Set `music_dir` in `src/settings.json`, then run:

```bash
cd src
python3 main.py
```

The source settings file is created at `src/settings.json` when needed. For a custom settings location, set `SONY_COMPANION_SETTINGS` before launch.

## Build an AppImage

The build host must be x86_64 Linux and have Python 3, Python venv/pip support, ImageMagick, `desktop-file-validate`, and `curl` (used only if `appimagetool` is not already installed).

Fedora build dependencies:

```bash
sudo dnf install -y python3 python3-pip python3-tkinter ImageMagick desktop-file-utils curl
```

Build:

```bash
./build_appimage.sh
```

The resulting file is `dist/Sony-companion-x86_64.AppImage`.

## Web dashboard and API

While the app is running, open:

- Dashboard: `http://localhost:8000/`
- Interactive API docs: `http://localhost:8000/docs`

Available audio routes include:

| Method | Route                       | Purpose                                      |
| ------ | --------------------------- | -------------------------------------------- |
| `GET`  | `/api/audio/status`         | Get playback, track, and volume status       |
| `GET`  | `/api/audio/library`        | List track names                             |
| `GET`  | `/api/audio/library/items`  | List tracks with playlist indexes            |
| `POST` | `/api/audio/play`           | Toggle playback or play `{"index": 0}`       |
| `POST` | `/api/audio/next`           | Play the next track                          |
| `POST` | `/api/audio/previous`       | Play the previous track                      |
| `POST` | `/api/audio/volume`         | Set volume with `{"level": 45}`              |
| `POST` | `/api/audio/eq`             | Set an EQ band with `{"band": 1, "gain": 3}` |
| `POST` | `/api/audio/library/rescan` | Rescan the configured music directory        |

## Bluetooth and visualizer

Open the **BT** page and use **Make discoverable for 2 minutes**, then select the computer in the Bluetooth settings of the other device. Pairing support is still limited and may require additional BlueZ configuration.

Open the **Visualizer** page, select a `.monitor` source (for example an output monitor exposed by PipeWire/PulseAudio), and press **Start**.

## Troubleshooting

- Music directory missing: set `music_dir` to an absolute, existing local path.
- No monitor sources: verify that PipeWire/PulseAudio is running and that `pactl list short sources` shows a `.monitor` source.
- Volume or Bluetooth errors: install and verify `wpctl`, `pactl`, and BlueZ with `pactl info`.
- VLC playback errors: verify that the host has libVLC and that the configured audio files are supported.

## Project status

Bluetooth and the graphical interface are still works in progress. The app is intended for Raspberry Pi OS and is also used for testing on Fedora.

Planned improvements include internet radio and a more dashboard-focused interface as well as including more functionailty and implementing the `Spa-reader` git repo to feature reading tracking.


