import subprocess

class audio:
    def set_volume(self, percent: int) -> int:
        # clamp between 0 and 100
        level = max(0, min(100, int(percent)))
        subprocess.run(["wpctl", "set-volume", "@DEFAULT_AUDIO_SINK@", f"{level}%"], check=False)
        return level

    def get_volume(self) -> int:
        # parse current volume from wpctl so both ui and api stay in sync
        res = subprocess.run(["wpctl", "get-volume", "@DEFAULT_AUDIO_SINK@"], capture_output=True, text=True)
        # output looks like: "Volume: 0.45"
        for part in res.stdout.split():
            try:
                return int(round(float(part) * 100))
            except ValueError:
                continue
        return 50
