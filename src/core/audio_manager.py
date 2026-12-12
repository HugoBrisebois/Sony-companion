import threading
import vlc
from pathlib import Path
from core.system_audio import get_volume, set_volume

class AudioManager:
    def __init__(self, music_dir: str):
        self.lock = threading.Lock()
        self.music_dir = Path(music_dir)
        self.instance = vlc.Instance()
        self.player = self.instance.media_player_new()
        
        self.playlist: list[Path] = []
        self.current_index: int = -1
        self.on_state_change = None  # Optional callback for Tkinter UI

        # hook VLC's end-of-track event to auto-play next track
        events = self.player.event_manager()
        events.event_attach(vlc.EventType.MediaPlayerEndReached, self._handle_track_end)

    def scan_library(self) -> list[str]:
        exts = {".mp3", ".flac", ".wav", ".ogg", ".m4a"}
        with self.lock:
            if self.music_dir.exists():
                self.playlist = sorted([p for p in self.music_dir.rglob("*") if p.suffix.lower() in exts])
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

    def _handle_track_end(self, event):
        # run next_track in a separate thread so VLC's event thread doesn't deadlock
        threading.Thread(target=self.next_track, daemon=True).start()

    def _notify(self):
        if self.on_state_change:
            self.on_state_change(self.get_status())
