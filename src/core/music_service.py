import vlc
import os
import time
from config_helper import configHelper

class Music:

    def __init__(self):
        cfg = configHelper("settings.json")

        # read a configuration value
        current_volume = cfg.get("volume")
        music_path = cfg.get("music_dir")

        print(f"loaded volume: {current_volume}")

    def play_song(self, songpath):
        # initialize the VLC instance
        instance = vlc.Instance("--no-video")

        # create a media player object
        player = instance.media_player_new()

        # media stream link to the smb share(in my case, change this if different)
        base_filepath = "place volume path here"
        base_media_url = f"enter media url here/{base_filepath}/{songpath}"

        media = instance.media_new(base_media_url)
        player.set_media(media)
        print("conneting to network stream and starting playback")
        player.play()

        # set volume 
        player.audio_set_volume(100)

        # keep the script alive while the audio plays
        time.sleep(2)
        while player.is_playing():
            time.sleep(1)

        print("playback completed")