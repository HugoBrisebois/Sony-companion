import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from core.api import create_api
from core.audio_manager import AudioManager
from core.system_audio import get_volume, set_volume


class SystemAudioTests(unittest.TestCase):
    @patch("core.system_audio.subprocess.run")
    def test_set_volume_rejects_out_of_range_values(self, run):
        with self.assertRaises(ValueError):
            set_volume(-1)
        with self.assertRaises(ValueError):
            set_volume(101)
        run.assert_not_called()

    @patch("core.system_audio.subprocess.run")
    def test_set_volume_reports_missing_wpctl(self, run):
        run.side_effect = FileNotFoundError("wpctl")
        with self.assertRaisesRegex(RuntimeError, "wpctl is unavailable"):
            set_volume(45)

    @patch("core.system_audio.subprocess.run")
    def test_get_volume_returns_safe_default_when_wpctl_fails(self, run):
        run.side_effect = FileNotFoundError("wpctl")
        self.assertEqual(get_volume(), 50)


class AudioManagerBugFixTests(unittest.TestCase):
    def manager(self, playlist):
        manager = AudioManager.__new__(AudioManager)
        manager.lock = threading.Lock()
        manager.playlist = playlist
        manager.current_index = -1
        manager.instance = Mock()
        manager.player = Mock()
        manager.on_state_change = None
        return manager

    def test_previous_track_from_initial_state_selects_last_track(self):
        manager = self.manager([Path("a.mp3"), Path("b.mp3"), Path("c.mp3")])
        manager.play_index = Mock()

        manager.previous_track()

        manager.play_index.assert_called_once_with(2)

    def test_previous_track_wraps_from_first_track(self):
        manager = self.manager([Path("a.mp3"), Path("b.mp3"), Path("c.mp3")])
        manager.current_index = 0
        manager.play_index = Mock()

        manager.previous_track()

        manager.play_index.assert_called_once_with(2)

    def test_scan_library_clears_playlist_when_directory_is_missing(self):
        manager = self.manager([Path("old.mp3")])
        manager.music_dir = Path("/definitely/missing/music-directory")

        with self.assertRaisesRegex(FileNotFoundError, "Music directory not found"):
            manager.scan_library()

        self.assertEqual(manager.playlist, [])
        self.assertEqual(manager.current_index, -1)

    @patch("core.audio_manager.vlc.libvlc_audio_equalizer_get_band_count", return_value=3)
    def test_equalizer_rejects_out_of_range_band(self, _band_count):
        manager = self.manager([])
        manager.equalizer = Mock()
        manager.player = Mock()

        with self.assertRaises(ValueError):
            manager.set_equalizer_band(3, 0)


class ApiBugFixTests(unittest.TestCase):
    def test_invalid_track_index_is_http_404(self):
        manager = Mock()
        manager.playlist = [Path("a.mp3")]
        app = create_api(manager)

        try:
            from fastapi.testclient import TestClient
        except ImportError:
            self.skipTest("FastAPI test client dependencies unavailable")

        with TestClient(app) as client:
            response = client.post("/api/audio/play", json={"index": 4})
        self.assertEqual(response.status_code, 404)

    def test_equalizer_validation_is_http_422(self):
        manager = Mock()
        manager.set_equalizer_band.side_effect = ValueError("invalid band")
        app = create_api(manager)

        try:
            from fastapi.testclient import TestClient
        except ImportError:
            self.skipTest("FastAPI test client dependencies unavailable")

        with TestClient(app) as client:
            response = client.post(
                "/api/audio/eq",
                json={"band": 99, "gain": 0},
            )
        self.assertEqual(response.status_code, 422)

    def test_missing_library_is_http_404(self):
        manager = Mock()
        manager.scan_library.side_effect = FileNotFoundError(
            "Music directory not found"
        )
        app = create_api(manager)

        try:
            from fastapi.testclient import TestClient
        except ImportError:
            self.skipTest("FastAPI test client dependencies unavailable")

        with TestClient(app) as client:
            response = client.post("/api/audio/library/rescan")
        self.assertEqual(response.status_code, 404)


if __name__ == "__main__":
    unittest.main()
