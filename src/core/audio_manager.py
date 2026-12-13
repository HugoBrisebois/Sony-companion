import math
import threading
import vlc
from pathlib import Path
from core.system_audio import get_volume, set_volume

class AudioManager:
    def __init__(self, music_dir: str, initial_volume: int = 45):
        self.lock = threading.Lock()
        self.music_dir = Path(music_dir)
        self.instance = vlc.Instance()
        self.player = self.instance.media_player_new()
        self.equalizer = vlc.AudioEqualizer()
        if self.equalizer is None:
            raise RuntimeError("VLC could not create an audio equalizer")
        if self.player.set_equalizer(self.equalizer) != 0:
            self.equalizer.release()
            self.equalizer = None
            raise RuntimeError("VLC could not apply the audio equalizer")
        
        self.playlist: list[Path] = []
        self.current_index: int = -1
        self.on_state_change = None  # Optional callback for Tkinter UI

        # hook VLC's end-of-track event to auto-play next track
        events = self.player.event_manager()
        events.event_attach(vlc.EventType.MediaPlayerEndReached, self._handle_track_end)

        try:
            set_volume(initial_volume)
        except (RuntimeError, ValueError):
            pass

    def scan_library(self) -> list[str]:
        exts = {".mp3", ".flac", ".wav", ".ogg", ".m4a"}
        with self.lock:
            if not self.music_dir.is_dir():
                self.playlist = []
                self.current_index = -1
                raise FileNotFoundError(
                    f"Music directory not found: {self.music_dir}"
                )
            self.playlist = sorted([
                p for p in self.music_dir.rglob("*")
                if p.is_file() and p.suffix.lower() in exts
            ])
            return [p.name for p in self.playlist]

    def play_index(self, index: int):
        with self.lock:
            if not (0 <= index < len(self.playlist)):
                return
            self.current_index = index
            media = self.instance.media_new(str(self.playlist[index]))
            self.player.set_media(media)
            self.player.play()
        self._notify()

    def toggle_play_pause(self):
        with self.lock:
            if self.player.is_playing():
                self.player.pause()
                start_index = None
            elif self.current_index == -1 and self.playlist:
                start_index = 0
            else:
                self.player.play()
                start_index = None
        if start_index is not None:
            self.play_index(start_index)
        else:
            self._notify()

    def next_track(self):
        if not self.playlist:
            return
        
        next_idx = (self.current_index + 1) % len(self.playlist)
        self.play_index(next_idx)

    def previous_track(self):
        if not self.playlist:
            return

        if self.current_index == -1:
            previous_idx = len(self.playlist) -1
        else:
            previous_idx = (self.current_index - 1) % len(self.playlist)

        self.play_index(previous_idx)

    def get_status(self) -> dict:
        with self.lock:
            current_track = self.playlist[self.current_index].name if 0 <= self.current_index < len(self.playlist) else None
            return {
                "is_playing": bool(self.player.is_playing()),
                "track": current_track,
                "index": self.current_index,
                "total_tracks": len(self.playlist),
                "volume": get_volume(),
            }

    def change_volume(self, percent: int) -> int:
        vol = set_volume(percent)
        self._notify()
        return vol

    def set_equalizer_band(self, band: int, gain: float):
        band_count = vlc.libvlc_audio_equalizer_get_band_count()
        if not isinstance(band, int) or isinstance(band, bool) or not 0 <= band < band_count:
            raise ValueError(f"Equalizer band must be between 0 and {band_count - 1}")

        try:
            gain = float(gain)
        except (TypeError, ValueError, OverflowError) as exc:
            raise ValueError("Equalizer gain must be a number from -12 to +12 dB") from exc
        if not math.isfinite(gain) or not -12 <= gain <= 12:
            raise ValueError("Equalizer gain must be between -12 and +12 dB")

        with self.lock:
            equalizer = self.equalizer
            if equalizer is None:
                raise RuntimeError("The VLC equalizer is unavailable")
            if equalizer.set_amp_at_index(gain, band) != 0:
                raise RuntimeError(f"VLC could not update equalizer band {band}")
            if self.player.set_equalizer(equalizer) != 0:
                raise RuntimeError("VLC could not apply the equalizer settings")

    def reset_equalizer(self):
        band_count = vlc.libvlc_audio_equalizer_get_band_count()
        with self.lock:
            equalizer = self.equalizer
            if equalizer is None:
                raise RuntimeError("The VLC equalizer is unavailable")
            for band in range(band_count):
                if equalizer.set_amp_at_index(0.0, band) != 0:
                    raise RuntimeError(f"VLC could not reset equalizer band {band}")
            if self.player.set_equalizer(equalizer) != 0:
                raise RuntimeError("VLC could not apply the reset equalizer settings")

    def _handle_track_end(self, event):
        # run next_track in a separate thread so VLC's event thread doesn't deadlock
        threading.Thread(target=self.next_track, daemon=True).start()

    def _notify(self):
        if self.on_state_change:
            self.on_state_change(self.get_status())
