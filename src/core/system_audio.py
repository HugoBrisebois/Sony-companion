import subprocess


WPCTL_ERROR = "wpctl is unavailable"


def set_volume(percent: int) -> int:
    if isinstance(percent, bool):
        raise ValueError("Volume must be an integer from 0 to 100")
    try:
        level = int(percent)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError("Volume must be an integer from 0 to 100") from exc
    if not 0 <= level <= 100:
        raise ValueError("Volume must be between 0 and 100")

    try:
        result = subprocess.run(
            ["wpctl", "set-volume", "@DEFAULT_AUDIO_SINK@", f"{level}%"],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
    except FileNotFoundError as exc:
        raise RuntimeError(WPCTL_ERROR) from exc
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError("wpctl did not respond") from exc

    if result.returncode != 0:
        detail = result.stderr.strip() or "wpctl could not set the system volume"
        raise RuntimeError(detail)
    return level


def get_volume() -> int:
    try:
        res = subprocess.run(
            ["wpctl", "get-volume", "@DEFAULT_AUDIO_SINK@"],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return 50

    if res.returncode != 0:
        return 50

    for part in res.stdout.split():
        try:
            volume = float(part)
            if 0 <= volume <= 1:
                return int(round(volume * 100))
        except ValueError:
            continue
    return 50
