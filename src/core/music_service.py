import vlc
import os


class Music:

    def play_song(self, song):
        user = os.environ.get("USER")
        base_audio_path = f"/home/{user}/Music/"
        player = vlc.MediaPlayer(base_audio_path, song)
        player.play()
        player.audio_set_volume(100)