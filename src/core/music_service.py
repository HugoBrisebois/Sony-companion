import vlc
import os
import time
import json
from pathlib import Path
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

    def compile_library(self, mount_point, cache_file="library.json"):
        root_dir = Path(mount_point)
        audio_extensions = {".mp3", ".flac", ".wav", ".m4a", ".ogg"}

        library = []

        if not root_dir.exists():
            print(f"Error: Mount point {mount_point} does not exist or drive is unmounted")
            return library

        print("scanning network drive for audio file")

        for file_path in root_dir.rglob("*"):
            if file_path.is_file() and file_path.suffix.lower() in audio_extensions:
                relative_path = file_path.relative_to(root_dir)
                parts = relative_path.parts

                # determine artist and album based on path depth (parts count): 
                # 1) root file: ('song.mp3') -> len 1
                # 2) flat ablum folder: ('AlbumName', 'song.mp3') -> len 2
                # 3) artist / album folder: ('ArtistName', 'AlbumName', 'song.mp3',) => len >= 3
                
                if len(parts) == 1:
                    artist = "Unknown Artist"
                    album = "Unknown Tracks"
                elif len(parts) == 2:
                    artist = "Unknown Artist"
                    album = parts[0] # the parent folder is treated as the album name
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

            # save to a local JSON cache so the dashboard loads instanly on startup
            with open(cache_file, "w", encoding="utf-8") as f:
                json.dump(library, f, indent=4)

            print(f"Scan complete. indexed {len(library)} tracks")
            return library
