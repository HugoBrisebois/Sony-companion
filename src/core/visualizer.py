import queue
import subprocess
import threading

import numpy as np


SAMPLE_RATE = 44100
FRAME_SIZE = 2048
BAND_COUNT = 24

_WINDOW = np.hanning(FRAME_SIZE)
_WINDOW_SCALE = 2 / _WINDOW.sum()
_FREQUENCIES = np.fft.rfftfreq(FRAME_SIZE, d=1 / SAMPLE_RATE)
_BAND_EDGES = np.geomspace(40, SAMPLE_RATE / 2, BAND_COUNT + 1)
_BAND_MASKS = tuple(
    (_FREQUENCIES >= low) & (_FREQUENCIES < high)
    for low, high in zip(_BAND_EDGES[:-1], _BAND_EDGES[1:])
)


def list_monitor_sources() -> list[str]:
    try:
        result = subprocess.run(
            ["pactl", "list", "short", "sources"],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired) as exc:
        raise RuntimeError(f"Could not query audio sources: {exc}") from exc

    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or "pactl could not list audio sources")

    # Monitor source names are reported by PulseAudio/PipeWire, not hardcoded here.
    return [
        fields[1]
        for line in result.stdout.splitlines()
        if len(fields := line.split()) >= 2 and ".monitor" in fields[1]
    ]


def _read_exact(stream, size: int) -> bytes:
    chunks = []
    remaining = size

    while remaining:
        chunk = stream.read(remaining)
        if not chunk:
            return b""
        chunks.append(chunk)
        remaining -= len(chunk)

    return b"".join(chunks)


def _spectrum(samples: np.ndarray) -> list[float]:
    magnitudes = np.abs(np.fft.rfft(samples * _WINDOW)) * _WINDOW_SCALE

    levels = []
    for mask in _BAND_MASKS:
        band = magnitudes[mask]
        peak = float(np.max(band)) if band.size else 0.0
        db = 20 * np.log10(max(peak, 1e-6))
        levels.append(float(np.clip((db + 60) / 60, 0, 1)))

    return levels


class AudioVisualizer:
    def __init__(self, ui_queue: queue.Queue):
        self.ui_queue = ui_queue
        self._process = None
        self._thread = None
        self._stop_event = threading.Event()
        self._lock = threading.Lock()
        self._frame_lock = threading.Lock()
        self._latest_frame: list[float] | None = None

    def get_latest_frame(self) -> list[float] | None:
        with self._frame_lock:
            frame = self._latest_frame
            self._latest_frame = None
            return frame

    def start(self, source: str) -> None:
        self.stop()

        if self._thread and self._thread.is_alive():
            self.ui_queue.put(("visualizer_error", "Previous capture is still stopping"))
            return

        try:
            process = subprocess.Popen(
                [
                    "parec",
                    f"--device={source}",
                    "--format=s16le",
                    f"--rate={SAMPLE_RATE}",
                    "--channels=1",
                    "--latency-msec=60",
                    "--raw",
                ],
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                bufsize=0,
            )
        except OSError as exc:
            self.ui_queue.put(("visualizer_error", f"Could not start parec: {exc}"))
            return

        self._stop_event = threading.Event()
        with self._lock:
            self._process = process

        self._thread = threading.Thread(
            target=self._capture,
            args=(process, self._stop_event),
            daemon=True,
        )
        self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()

        with self._lock:
            process = self._process

        if process and process.poll() is None:
            process.terminate()

        thread = self._thread
        if thread and thread is not threading.current_thread():
            thread.join(timeout=0.5)

        if process and process.poll() is None:
            process.kill()

        if thread and thread.is_alive() and thread is not threading.current_thread():
            thread.join(timeout=0.5)

    def _capture(self, process, stop_event: threading.Event) -> None:
        try:
            if process.stdout is None:
                raise RuntimeError("parec did not provide an audio stream")

            while not stop_event.is_set():
                raw = _read_exact(process.stdout, FRAME_SIZE * 2)
                if not raw:
                    break

                samples = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768
                if not stop_event.is_set():
                    levels = _spectrum(samples)
                    with self._frame_lock:
                        self._latest_frame = levels

        except OSError as exc:
            if not stop_event.is_set():
                self.ui_queue.put(("visualizer_error", f"Audio capture failed: {exc}"))
        finally:
            if process.stdout:
                process.stdout.close()

            return_code = process.wait()
            with self._lock:
                if self._process is process:
                    self._process = None
            with self._frame_lock:
                self._latest_frame = None

            if not stop_event.is_set() and return_code != 0:
                self.ui_queue.put(
                    ("visualizer_error", f"parec exited with status {return_code}")
                )
            self.ui_queue.put(("visualizer_stopped", None))