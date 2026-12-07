import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from src.core.music_service import Music


class MusicLibraryTests(unittest.TestCase):
    def service(self):
        service = Music.__new__(Music)
        service.cfg = {}
        return service

    def test_scans_audio_files_from_mounted_directory(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir) / "music"
            track = root / "Artist" / "Album" / "Track.mp3"
            track.parent.mkdir(parents=True)
            track.touch()
            cache_file = Path(temp_dir) / "cache" / "library.json"

            library = self.service().compile_library({
                "music_dir": str(root),
                "library_cache_file": str(cache_file),
            })

            self.assertEqual(len(library), 1)
            self.assertEqual(library[0]["title"], "Track")
            self.assertEqual(library[0]["path"], str(track))
            self.assertTrue(cache_file.is_file())

    def test_rejects_smb_url_as_library_root(self):
        with self.assertRaisesRegex(ValueError, "locally mounted SMB directory"):
            self.service().compile_library({
                "music_dir": "smb://nas/music",
                "library_cache_file": "library.json",
            })

    def test_reports_missing_music_directory(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            missing = Path(temp_dir) / "not-mounted"

            with self.assertRaises(FileNotFoundError):
                self.service().compile_library({
                    "music_dir": str(missing),
                    "library_cache_file": str(Path(temp_dir) / "library.json"),
                })

    def test_resolves_relative_track_paths_under_smb_url(self):
        service = self.service()
        service.cfg = {"music_dir": "smb://nas/music"}

        self.assertEqual(
            service._resolve_media("Artist/Track Name.mp3"),
            "smb://nas/music/Artist/Track%20Name.mp3",
        )

    def test_reports_missing_pactl(self):
        service = self.service()

        with patch(
            "src.core.music_service.subprocess.run",
            side_effect=FileNotFoundError("pactl not found"),
        ):
            with self.assertRaisesRegex(RuntimeError, "pactl is unavailable"):
                service.get_monitor_sources()

    def test_lists_only_pipewire_monitor_sources(self):
        service = self.service()
        result = subprocess.CompletedProcess(
            args=["pactl"],
            returncode=0,
            stdout=(
                "1 alsa_output.stereo.monitor PipeWire s16le 2ch 44100Hz RUNNING\n"
                "2 alsa_input.microphone PipeWire s16le 1ch 44100Hz SUSPENDED\n"
            ),
            stderr="",
        )

        with patch("src.core.music_service.subprocess.run", return_value=result):
            self.assertEqual(
                service.get_monitor_sources(),
                ["alsa_output.stereo.monitor"],
            )


if __name__ == "__main__":
    unittest.main()
