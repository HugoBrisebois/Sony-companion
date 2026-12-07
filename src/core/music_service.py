import vlc
import json
import subprocess
from pathlib import Path
from urllib.parse import quote, urlsplit
from .config_helper import configHelper

class Music:
    def __init__(self, config=None, settings_file="settings.json"):
        self.cfg = config if config is not None else configHelper(settings_file)
        self.instance = vlc.Instance("--no-video") if vlc else None
        self.player = self.instance.media_player_new() if self.instance else None
        self.equalizer = vlc.AudioEqualizer() if self.player else None
        current_volume = self._config_get("volume", 50)
        print(f"Loaded volume config: {current_volume}")

    def _config_get(self, key, default=None):
        if isinstance(self.cfg, dict):
            return self.cfg.get(key, default)
        return self.cfg.get(key, default)

    def _resolve_media(self, songpath):
        songpath = str(songpath)
        if urlsplit(songpath).scheme.lower() in {"smb", "http", "https", "file"}:
            return songpath

        path = Path(songpath).expanduser()
        if path.is_absolute():
            return str(path)

        music_dir = self._config_get("music_dir")
        if not music_dir:
            raise ValueError("music_dir is not configured")

        music_dir = str(music_dir)
        if urlsplit(music_dir).scheme.lower() in {"smb", "http", "https"}:
            relative_path = quote(songpath.lstrip("/"), safe="/")
            return f"{music_dir.rstrip('/')}/{relative_path}"

        return str((Path(music_dir).expanduser() / path).resolve())

    def play_song(self, songpath, volume=None):
        if self.instance is None or self.player is None:
            raise RuntimeError("python-vlc is not installed or initialized")

        media_url = self._resolve_media(songpath)
        local_path = Path(media_url)
        
        if urlsplit(media_url).scheme.lower() not in {"smb", "http", "https", "file"} and not local_path.is_file():
            raise FileNotFoundError(f"Audio file does not exist: {local_path}")

        media = self.instance.media_new(media_url)
        self.player.set_media(media)

        if self.equalizer is not None and self.player.set_equalizer(self.equalizer) == -1:
            raise RuntimeError("VLC could not apply the equalizer")

        if volume is None:
            volume = self._config_get("volume", 80)
        try:
            volume = max(0, min(100, int(volume)))
        except (TypeError, ValueError):
            volume = 80
        
        # VLC audio volume scale is 0 to 100
        self.player.audio_set_volume(volume)

        result = self.player.play()
        if result == -1:
            raise RuntimeError(f"VLC could not start playback: {media_url}")

        print(f"Now playing: {songpath}")
        return self.player

    def toggle_pause(self):
        """Toggles play/pause state without blocking."""
        if self.player:
            self.player.set_pause(not self.player.get_pause())
            return self.player.get_pause() # Returns 1 if paused, 0 if playing
        return False

    def stop(self):
        if self.player is not None:
            self.player.stop()

    def is_playing(self):
        if self.player is not None:
            return self.player.is_playing()
        return False

    def compile_library(self, config=None):
        if config is None:
            config = self.cfg

        mount_point = config.get("music_dir")
        cache_file = config.get("library_cache_file")
        if not cache_file:
            cache_file = "library.json"

        if not mount_point:
            raise ValueError("music_dir is not configured")

        mount_point = str(mount_point)
        if urlsplit(mount_point).scheme.lower() == "smb":
            raise ValueError(
                "music_dir must be a locally mounted SMB directory, not an smb:// URL"
            )

        root_dir = Path(mount_point).expanduser()
        audio_extensions = {".mp3", ".flac", ".wav", ".m4a", ".ogg"}

        library = []

        if not root_dir.is_dir():
            raise FileNotFoundError(
                f"Music directory does not exist or is not mounted: {root_dir}"
            )

        print("Scanning network drive for audio files...")

        for file_path in root_dir.rglob("*"):
            if not file_path.is_file() or file_path.suffix.lower() not in audio_extensions:
                continue

            relative_path = file_path.relative_to(root_dir)
            parts = relative_path.parts

            if len(parts) == 1:
                artist = "Unknown Artist"
                album = "Unknown Tracks"
            elif len(parts) == 2:
                artist = "Unknown Artist"
                album = parts[0]
            else:
                artist = parts[0]
                album = parts[1]

            track_data = {
                "title": file_path.stem,
                "artist": artist,
                "album": album,
                "path": str(file_path),
                "relative_path": str(relative_path),
            }
            library.append(track_data)

        library.sort(key=lambda track: (
            track["artist"].lower(),
            track["album"].lower(),
            track["title"].lower(),
        ))
        cache_path = Path(cache_file)
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        with open(cache_path, "w", encoding="utf-8") as f:
            json.dump(library, f, indent=4)

        print(f"Scan complete. Successfully indexed {len(library)} tracks.")
        return library

    def set_equalizer_band(self, band: int, gain: float):
        if self.player is None or self.equalizer is None:
            raise RuntimeError("VLC player is not available")

        if self.equalizer.set_amp_at_index(float(gain), band) == -1:
            raise RuntimeError(f"Could not set EQ band {band}")

        if self.player.set_equalizer(self.equalizer) == -1:
            raise RuntimeError("VLC could not apply the equalizer")

    def get_monitor_sources(self) -> list[str]:
        try:
            result = subprocess.run(
                ["pactl", "list", "short", "sources"],
                check=True,
                capture_output=True,
                text=True,
            )
        except FileNotFoundError as exc:
            raise RuntimeError(
                "pactl is unavailable; install pulseaudio-utils and ensure "
                "pipewire-pulse is running"
            ) from exc
        except subprocess.CalledProcessError as exc:
            error = exc.stderr.strip() or str(exc)
            raise RuntimeError(f"Could not query PipeWire audio sources: {error}") from exc

        return [
            fields[1]
            for line in result.stdout.splitlines()
            if len(fields := line.split()) >= 2
            and "monitor" in fields[1].casefold()
        ]