import json
import time
from pathlib import Path

try:
    from .config_helper import configHelper
except ImportError:
    from config_helper import configHelper

try:
    import vlc
except ImportError:
    vlc = None

class Music:

    def __init__(self, config=None, settings_file="settings.json"):
        self.cfg = config if config is not None else configHelper(settings_file)
        self.player = None
        self.instance = None
        current_volume = self._config_get("volume")
        print(f"loaded volume: {current_volume}")

    def _config_get(self, key, default=None):
        if isinstance(self.cfg, dict):
            return self.cfg.get(key, default)
        return self.cfg.get(key)

    def _resolve_media(self, songpath):
        songpath = str(songpath)
        if songpath.startswith(("smb://", "http://", "https://", "file://")):
            return songpath

        path = Path(songpath).expanduser()
        if path.is_absolute():
            return str(path)

        music_dir = self._config_get("music_dir")
        if not music_dir:
            raise ValueError("music_dir is not configured")

        music_dir = str(music_dir)
        if music_dir.startswith(("smb://", "http://", "https://")):
            return f"{music_dir.rstrip('/')}/{songpath.lstrip('/')}"

        return str((Path(music_dir).expanduser() / path).resolve())

    def play_song(self, songpath, volume=None):
        if vlc is None:
            raise RuntimeError("python-vlc is not installed")

        media_url = self._resolve_media(songpath)
        if media_url.startswith("file://"):
            media_target = media_url
        elif media_url.startswith(("smb://", "http://", "https://")):
            media_target = media_url
        else:
            local_path = Path(media_url)
            if not local_path.is_file():
                raise FileNotFoundError(f"Audio file does not exist: {local_path}")
            media_target = str(local_path)

        self.instance = vlc.Instance("--no-video")
        self.player = self.instance.media_player_new()
        media = self.instance.media_new(media_target)
        self.player.set_media(media)

        if volume is None:
            volume = self._config_get("volume")
        try:
            volume = max(0, min(100, int(volume)))
        except (TypeError, ValueError):
            volume = 50
        self.player.audio_set_volume(volume)

        result = self.player.play()
        if result == -1:
            raise RuntimeError(f"VLC could not start playback: {media_target}")

        print("Connecting to audio source and starting playback")
        time.sleep(2)
        while self.player.is_playing():
            time.sleep(1)

        print("Playback completed")
        return self.player

    def stop(self):
        if self.player is not None:
            self.player.stop()

    def compile_library(self, config=None):
        if config is None:
            config = self.cfg

        if isinstance(config, dict):
            mount_point = config.get("music_dir")
            cache_file = config.get("library_cache_file")
        else:
            mount_point = config.get("music_dir")
            cache_file = config.get("library_cache_file")
        if not cache_file:
            cache_file = "library.json"

        if not mount_point:
            print("Error: music_dir is not configured")
            return []

        root_dir = Path(mount_point)
        audio_extensions = {".mp3", ".flac", ".wav", ".m4a", ".ogg"}

        library = []

        if not root_dir.exists():
            print(f"Error: Mount point {mount_point} does not exist or drive is unmounted")
            cache_path = Path(cache_file)
            cache_path.parent.mkdir(parents=True, exist_ok=True)
            with open(cache_path, "w", encoding="utf-8") as f:
                json.dump(library, f, indent=4)
            return library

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
