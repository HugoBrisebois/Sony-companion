import subprocess
import json
import socket
import threading
import time
import os

"""
this file is supposed to handle everything linked to audio
so that means helper functions for volume controls,
getting volume percent and toggling mute for audio streams.
this should also check if the analog jack on the pi is being 
used or not
"""


IPC_SOCKET = "tmp/mpv-socket"

class audio:
    def __init__(self):
        self.mpv_process = None
        self.standalone_process = None
        self.sleep_timer_end = None
        self._start_mpv()

    def _start_mpv(self):
        if os.path.exists(IPC_SOCKET):
            os.remove(IPC_SOCKET)
        self.mpv_process = subprocess.Popen([
            "mpv", "--no-video", "--idle=yes",
            "--audio-device=alsa/default",
            "--audio-channels=stereo",
            "--audio-samplerate=44100",
            "--no-softvol",
            f"--input-ipc-server={IPC_SOCKET}"
        ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(0.5)

    # --- volume control via wpctl (0 - 100%) ---

    # set volume at a specific percent
    def set_volume(self, percent:int):
        # convert 0-100% to PipeWire's 0.0 to 1.0 floating point scale
        val = max(0.0, min(1.0, float(percent) / 100.0))
        subprocess.run(
            ["wpctl", "set-volume", "@DEFAULT_AUDIO_SINK@", str(val)],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
        )

    # get volume percent
    def get_volume(self):
        try:
            out = subprocess.check_output(
                ["wpctl", "get-volume", "@DEFAULT_AUDIO_SINK@"],
                stderr=subprocess.DEVNULL
            ).decode()
            # parse the output string like "Volume: 0.75 [MUTED]"
            for part in out.split():
                if part.replace(".", "", 1).isdigit():
                    return int(float(part) * 100)
        except Exception:
            pass
        return 50

    # toggle mute on and off
    def toggle_mute(self):
        subprocess.run(
            ["wpctl", "set-mute", "@DEFAULT_AUDIO_SINK@", "toggle"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
        )

    # sink verification / routing check
    def verify_analog_sink(self):
        try:
            out = subprocess.check_output(["wpctl", "status"],stderr=subprocess.DEVNULL).decode()
            #ensure the system knows the analog jack is active
            return "Audio" in out and "Sinks" in out
        except Exception:
            return False

    def fade_volume(self, volume):
        Volume = volume
        while Volume != 0:
            Volume = self.set_volume(volume - 5)
            time.sleep(10)