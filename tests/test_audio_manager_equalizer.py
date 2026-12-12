import threading
import unittest
from unittest.mock import Mock, call, patch

from core.audio_manager import AudioManager
from main import App


class AudioManagerEqualizerTests(unittest.TestCase):
    def manager(self):
        manager = AudioManager.__new__(AudioManager)
        manager.lock = threading.Lock()
        equalizer = Mock()
        player = Mock()
        manager.equalizer = equalizer
        manager.player = player
        equalizer.set_amp_at_index.return_value = 0
        player.set_equalizer.return_value = 0
        return manager, equalizer, player

    @patch("core.audio_manager.vlc.AudioEqualizer")
    @patch("core.audio_manager.vlc.Instance")
    def test_manager_initialization_attaches_equalizer(self, instance, audio_equalizer):
        instance.return_value.media_player_new.return_value.set_equalizer.return_value = 0

        manager = AudioManager("/tmp/music")

        instance.return_value.media_player_new.return_value.set_equalizer.assert_called_once_with(
            audio_equalizer.return_value
        )
        self.assertIs(manager.equalizer, audio_equalizer.return_value)

    @patch("core.audio_manager.vlc.libvlc_audio_equalizer_get_band_count", return_value=3)
    def test_set_equalizer_band_updates_and_applies_settings(self, band_count):
        manager, equalizer, player = self.manager()

        manager.set_equalizer_band(1, 4.5)

        band_count.assert_called_once_with()
        equalizer.set_amp_at_index.assert_called_once_with(4.5, 1)
        player.set_equalizer.assert_called_once_with(equalizer)

    @patch("core.audio_manager.vlc.libvlc_audio_equalizer_get_band_count", return_value=3)
    def test_set_equalizer_band_rejects_out_of_range_values(self, band_count):
        manager, equalizer, player = self.manager()

        with self.assertRaises(ValueError):
            manager.set_equalizer_band(3, 0)
        with self.assertRaises(ValueError):
            manager.set_equalizer_band(0, 12.1)

        self.assertEqual(band_count.call_count, 2)
        equalizer.set_amp_at_index.assert_not_called()
        player.set_equalizer.assert_not_called()

    @patch("core.audio_manager.vlc.libvlc_audio_equalizer_get_band_count", return_value=3)
    def test_reset_equalizer_flattens_every_band_then_applies(self, band_count):
        manager, equalizer, player = self.manager()

        manager.reset_equalizer()

        band_count.assert_called_once_with()
        self.assertEqual(
            equalizer.set_amp_at_index.call_args_list,
            [call(0.0, band) for band in range(3)],
        )
        player.set_equalizer.assert_called_once_with(equalizer)

    @patch("core.audio_manager.vlc.libvlc_audio_equalizer_get_band_count", return_value=3)
    def test_set_equalizer_band_reports_vlc_failures(self, band_count):
        manager, equalizer, player = self.manager()
        equalizer.set_amp_at_index.return_value = -1

        with self.assertRaisesRegex(RuntimeError, "could not update"):
            manager.set_equalizer_band(0, 1)

        band_count.assert_called_once_with()
        player.set_equalizer.assert_not_called()

    def test_eq_slider_callback_updates_value_label_after_success(self):
        value_label = Mock()
        app = App.__new__(App)
        app.audio = Mock()
        app.eq_status = Mock()
        app.eq_value_labels = [value_label]

        App.set_eq_band(app, 0, 3.5)

        app.audio.set_equalizer_band.assert_called_once_with(0, 3.5)
        value_label.configure.assert_called_once_with(text="+3.5 dB")

    def test_flat_button_resets_audio_and_controls(self):
        sliders = [Mock(), Mock()]
        labels = [Mock(), Mock()]
        app = App.__new__(App)
        app.audio = Mock()
        app.eq_status = Mock()
        app.eq_sliders = sliders
        app.eq_value_labels = labels

        App.reset_equalizer(app)

        app.audio.reset_equalizer.assert_called_once_with()
        for slider in sliders:
            slider.set.assert_called_once_with(0)
        for label in labels:
            label.configure.assert_called_once_with(text="0.0 dB")


if __name__ == "__main__":
    unittest.main()
