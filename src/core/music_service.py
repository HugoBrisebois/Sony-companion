import vlc


class Music:

    def play_song(self, song):
        base_audio_path = ""
        player = vlc.MediaPlayer(song)
        player.play()
        player.audio_set_volume(100)