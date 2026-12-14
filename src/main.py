import os
import queue
import customtkinter as ctk
import tkinter as tk
import vlc
import uvicorn
import threading
import asyncio
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from core.audio_manager import AudioManager
from core.config_helper import configHelper
from core.api import create_api
from core.visualizer import AudioVisualizer, BAND_COUNT, list_monitor_sources
from core.bluetooth_manager import enable_pairing_window, BluetoothAudioMonitor

class App(ctk.CTk):
    def __init__(self, audio_manager):
        super().__init__()
        self.audio = audio_manager
        self.ui_queue = queue.Queue()
        self.executor = ThreadPoolExecutor(max_workers=2)

        self.visualizer = AudioVisualizer(self.ui_queue)
        self.visualizer_levels = [0.0] * BAND_COUNT

        # debounce timers for touchscreen responsiveness
        self._search_after_id = None
        self._vol_after_id = None
        self._pending_volume = None

        # any background thread (VLC, FastAPI, scanner) safely pushes state here
        self.audio.on_state_change = lambda status:self.ui_queue.put(("audio", status))

        # make a bluetooth background worker
        self.bluetooth_monitor = BluetoothAudioMonitor(
            self._on_bluetooth_audio_state,
            lambda error: self.ui_queue.put(("bluetooth_error", error)),
        )
        self.bluetooth_monitor_thread = threading.Thread(
            target=self.bluetooth_monitor.run,
            name="BlueZ audio monitor",
            daemon=True,
        )
        self.bluetooth_monitor_thread.start()

        # start the API server
        self.api_server = uvicorn.Server(
            uvicorn.Config(
                create_api(self.audio),
                host="0.0.0.0",
                port=8000,
                log_level="info"
            )
        )
        self.api_thread = threading.Thread(
            target=self.api_server.run,
            name="Sony API",
            daemon=True,
        )
        self.api_thread.start()

        
        # configure window for 5inch touchscreen 
        self.title("Sony CMT-S30iP Companion")
        self.geometry("680x480")
        self._set_appearance_mode("Dark")

        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)

        # build ui shells at once at startup
        self._build_navigation()
        self._build_music_page()
        self._build_eq_page()
        self._build_visualizer_page()
        self._build_bluetooth_page()

        self.show_page("Music")

        self.executor.submit(self._load_initial_data)
        self.executor.submit(self._load_visualizer_sources)

        self.after(100, self._process_ui_queue)
        self.after(33, self._draw_visualizer)
        self.protocol("WM_DELETE_WINDOW", self.close_app)

    def _build_navigation(self):
        self.sidebar = ctk.CTkFrame(self, width=110, corner_radius=0)
        self.sidebar.grid(row=0, column=0, sticky="ns")
        self.sidebar.grid_propagate(False)


        self.content = ctk.CTkFrame(self, fg_color="transparent")
        self.content.grid(row=0, column=1, sticky="nsew", padx=8, pady=8)
        self.content.grid_rowconfigure(0, weight=1)
        self.content.grid_columnconfigure(0, weight=1)

        self.pages = {}
        for name in ("Music", "EQ", "Visualizer", "BT"):
            page = ctk.CTkFrame(self.content, fg_color="transparent")
            page.grid(row=0, column=0, sticky="nsew")
            self.pages[name] = page

            btn = ctk.CTkButton(
                self.sidebar,
                text=name,
                height=38,
                command=lambda p=name: self.show_page(p)
            )
            btn.pack(padx=8, pady=4, fill="x")

    def show_page(self, page_name: str):
        self.current_page = page_name
        self.pages[page_name].tkraise()

    def _build_music_page(self):
        page = self.pages["Music"]

        self.title_label = ctk.CTkLabel(
             page, text="Sony Companion", font=ctk.CTkFont(size=22, weight="bold")
        )
        self.title_label.pack(padx=10, pady=(8, 3))

        self.status_label = ctk.CTkLabel(page, text="Scanning Library")
        self.status_label.pack(padx=10, pady=(8,3))

        self.bluetooth_audio_label = ctk.CTkLabel(
            page, 
            text="Bluetooth audio inactive",
        )
        self.bluetooth_audio_label.pack(padx=10, pady=4)

        self.search_var = ctk.StringVar()
        self.search_entry = ctk.CTkEntry(
            page,
            textvariable=self.search_var,
            placeholder_text="Search filename",
        )
        self.search_entry.pack(fill="x", padx=12, pady=10)
        self.search_var.trace_add("write", self._on_search_changed)

        # larger font makes row easier to tap 
        self.track_list = tk.Listbox(page, height=7, font=("sans-serif", 12))
        self.track_list.pack(fill="both", expand=True, padx=12, pady=4)

        controls = ctk.CTkFrame(page, fg_color="transparent")
        controls.pack(fill="x", padx=12, pady=4)

        ctk.CTkButton(
            controls,
            text="Previous",
            height=38,
            command=self.audio.previous_track,
        ).pack(side="left", expand=True, fill="x", padx=3)

        self.pause_btn = ctk.CTkButton(
            controls, text="Play / Pause", height=38, command=self.audio.toggle_play_pause
        )
        self.pause_btn.pack(side="left", expand=True, fill="x", padx=3)

        ctk.CTkButton(
            controls, text="Next", height=38, command=self.audio.next_track
        ).pack(side="left", expand=True, fill="x", padx=3)

        self.vol_label = ctk.CTkLabel(page, text="System Volume")
        self.vol_label.pack(pady=(4, 0))

        self.slider = ctk.CTkSlider(
            page, from_=0, to=100, number_of_steps=100, command=self._on_volume_drag
        )
        self.slider.pack(fill="x", padx=24, pady=(0, 6))

    def _build_eq_page(self):
        page = self.pages["EQ"]
        ctk.CTkLabel(page, text="EQ", font=ctk.CTkFont(size=22, weight="bold")).pack(pady=(8, 4))

        self.eq_status = ctk.CTkLabel(page, text="Adjust bands in dB")
        self.eq_status.pack(pady=(0, 4))

        bands_frame = ctk.CTkFrame(page, fg_color="transparent")
        bands_frame.pack(fill="both", expand=True, padx=8, pady=4)

        self.eq_sliders = []
        self.eq_value_labels = []

        band_count = vlc.libvlc_audio_equalizer_get_band_count()
        for band in range(band_count):
            bands_frame.grid_columnconfigure(band, weight=1)

        for band in range(band_count):
            frequency = vlc.libvlc_audio_equalizer_get_band_frequency(band)
            if frequency >= 1000:
                frequency_label = f"{frequency / 1000:g} kHz"
            else:
                frequency_label = f"{frequency:.0f} Hz"

            column = ctk.CTkFrame(bands_frame, fg_color="transparent")
            column.grid(row=0, column=band, sticky="nsew", padx=2)

            ctk.CTkLabel(column, text=frequency_label).pack(pady=(4,2))

            slider = ctk.CTkSlider(
                column,
                from_=-12,
                to=12,
                number_of_steps=48,
                orientation="vertical",
                height=220,
                command=lambda value, i=band: self.set_eq_band(i, value),
            )
            slider.set(0)
            slider.pack(pady=4)

            value_label = ctk.CTkLabel(column, text="0.0 dB")
            value_label.pack(pady=(5, 8))

            self.eq_sliders.append(slider)
            self.eq_value_labels.append(value_label)

        ctk.CTkButton(
            page,
            text="Flat",
            command=self.reset_equalizer,
        ).pack(pady=(4, 16))

    def _build_visualizer_page(self):
        page = self.pages["Visualizer"]
        ctk.CTkLabel(
            page,
            text="Audio Visualizer",
            font=ctk.CTkFont(size=22, weight="bold"),
        ).pack(pady=(8, 4))

        self.visualizer_status = ctk.CTkLabel(page, text="Loading audio monitors")
        self.visualizer_status.pack(pady=8)

        self.monitor_menu = ctk.CTkOptionMenu(
            page,
            values=["Loading monitors..."],
        )
        self.monitor_menu.pack(fill="x", padx=12, pady=(0, 8))

        controls = ctk.CTkFrame(page, fg_color="transparent")
        controls.pack(fill="x", padx=12, pady=(0, 8))
        ctk.CTkButton(
            controls,
            text="Start",
            height=38,
            command=self._start_visualizer,
        ).pack(side="left", expand=True, fill="x", padx=3)
        ctk.CTkButton(
            controls,
            text="Stop",
            height=38,
            command=self._stop_visualizer,
        ).pack(side="left", expand=True, fill="x", padx=3)

        self.visualizer_canvas = tk.Canvas(
            page,
            height=260,
            background="#1a1a1a",
            highlightthickness=0,
        )
        self.visualizer_canvas.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        self.visualizer_display_levels = [0.0] * BAND_COUNT
        self.visualizer_bars = [
            self.visualizer_canvas.create_rectangle(
                0, 0, 0, 0, fill="#1f8feb", outline=""
            )
            for _ in range(BAND_COUNT)
        ]

    def _build_bluetooth_page(self):
        page = self.pages["BT"]

        self.bluetooth_status = ctk.CTkLabel(page, text="Bluetooth pairing is off")
        self.bluetooth_status.pack(pady=16)

        ctk.CTkButton(
            page, 
            text="Make discoverable for 2 minutes",
            command=self._start_pairing_window,
        ).pack(pady=8)

    # background startup worker
    def _load_initial_data(self):
        try:
            tracks = self.audio.scan_library()
        except (FileNotFoundError, OSError) as exc:
            self.ui_queue.put(("library_error", str(exc)))
            return
        self.ui_queue.put(("library", tracks))

    # central UI event loop
    def _process_ui_queue(self):
        try:
            while True:
                event_type, payload = self.ui_queue.get_nowait()
                if event_type == "audio":
                    self._update_audio_ui(payload)
                elif event_type == "library":
                    self._populate_track_list(payload)
                elif event_type == "library_error":
                    self.status_label.configure(text=f"Library error: {payload}")
                elif event_type == "visualizer_sources":
                    self._set_visualizer_sources(payload)
                elif event_type == "visualizer_error":
                    self.visualizer_status.configure(
                        text=f"Visualizer error: {payload}"
                    )
                elif event_type == "bluetooth_ready":
                    self.bluetooth_status.configure(
                        text="Ready to pair - select this device in your settings on the desired device"
                    )
                elif event_type == "bluetooth_error":
                    self.bluetooth_status.configure(text=f"Bluetooth error: {payload}")
                elif event_type == "bluetooth_audio":
                    text= (
                        f"Playing Bluetooth audio"
                        if payload
                        else "Bluetooth audio inactive"
                    )
                    self.bluetooth_audio_label.configure(text=text)


        except queue.Empty:
            pass
        finally:
            self.after(100, self._process_ui_queue)

    # UI state updaters
    def _update_audio_ui(self, status: dict):
        track = status.get("track") or "stopped"
        self.status_label.configure(text=track)
        self.pause_btn.configure(text="Pause" if status.get("is_playing") else "Play")

        # only move slider if user isn't actively dragging it
        if "volume" in status and self._vol_after_id is None:
            self.slider.set(status["volume"])
            self.vol_label.configure(text=f"System Volume: {status['volume']}%")

    def _populate_track_list(self, tracks: list[str]):
        self.all_tracks = tracks
        self._filter_tracks()
        self.status_label.configure(text=f"{len(tracks)} tracks ready")

    def _load_visualizer_sources(self):
        try:
            sources = list_monitor_sources()
        except RuntimeError as exc:
            self.ui_queue.put(("visualizer_error", str(exc)))
            return
        self.ui_queue.put(("visualizer_sources", sources))

    def _set_visualizer_sources(self, sources: list[str]):
        if sources:
            self.monitor_menu.configure(values=sources)
            self.monitor_menu.set(sources[0])
            self.visualizer_status.configure(
                text="Select an output monitor and press Start"
            )
        else:
            self.monitor_menu.configure(values=["No monitor sources found"])
            self.monitor_menu.set("No monitor sources found")
            self.visualizer_status.configure(text="No monitor sources found")

    def _start_visualizer(self):
        source = self.monitor_menu.get()
        if source == "No monitor sources found" or source == "Loading monitors...":
            self.visualizer_status.configure(text="Select an available monitor source")
            return

        self.visualizer.start(source)
        self.visualizer_status.configure(text=f"Capturing from {source}")

    def _stop_visualizer(self):
        self.visualizer.stop()
        self.visualizer_levels = [0.0] * BAND_COUNT
        self.visualizer_status.configure(text="Capture stopped")

    def _draw_visualizer(self):
        if self.current_page != "Visualizer":
            self.after(100, self._draw_visualizer)
            return

        latest_frame = self.visualizer.get_latest_frame()
        if latest_frame is not None:
            self.visualizer_levels = latest_frame

        canvas = self.visualizer_canvas
        width = max(canvas.winfo_width(), 1)
        height = max(canvas.winfo_height(), 1)
        gap = 3
        bar_width = max((width - gap * (BAND_COUNT + 1)) / BAND_COUNT, 1)

        for index, (target, bar) in enumerate(
            zip(self.visualizer_levels, self.visualizer_bars)
        ):
            target = max(0.0, min(float(target), 1.0))
            displayed = self.visualizer_display_levels[index]
            displayed += (target - displayed) * 0.55
            self.visualizer_display_levels[index] = displayed

            bar_height = displayed * height
            x0 = gap + index * (bar_width + gap)
            canvas.coords(
                bar,
                x0,
                height - bar_height,
                x0 + bar_width,
                height,
            )

        self.after(33, self._draw_visualizer)


    # debounced search & volume
    def _on_search_changed(self, *_):
        if self._search_after_id:
            self.after_cancel(self._search_after_id)
        self._search_after_id = self.after(150, self._filter_tracks)

    def _filter_tracks(self):
        query = self.search_var.get().lower().strip()
        self.track_list.delete(0, tk.END)
        self.visible_indices = []
        for idx, name in enumerate(getattr(self, "all_tracks", [])):
            if not query or query in name.lower():
                self.visible_indices.append(idx)
                self.track_list.insert(tk.END, name)

    def _on_track_selected(self, _event):
        selection = self.track_list.curselection()
        if selection:
            real_index = self.visible_indices[selection[0]]
            self.audio.play_index(real_index)

    def _on_volume_drag(self, value: float):
        level = int(round(value))
        self._pending_volume = level

        if self._vol_after_id is None:
            self._vol_after_id = self.after(80, self._flush_volume)

    def _flush_volume(self):
        self._vol_after_id = None
        if self._pending_volume is not None:
            vol = self._pending_volume
            self._pending_volume = None
            future = self.executor.submit(self.audio.change_volume, vol)
            future.add_done_callback(self._handle_volume_result)

    def _handle_volume_result(self, future):
        try:
            future.result()
        except (RuntimeError, ValueError) as exc:
            self.after(0, lambda: self.vol_label.configure(
                text=f"Volume error: {exc}"
            ))

    def set_eq_band(self, band: int, value: float):
        gain = float(value)
        try:
            self.audio.set_equalizer_band(band, gain)
        except (RuntimeError, ValueError) as exc:
            self.eq_status.configure(text=f"EQ error: {exc}")
            return

        self.eq_value_labels[band].configure(text=f"{gain:+.1f} dB")
        self.eq_status.configure(text="Adjust bands in dB")

    def reset_equalizer(self):
        try:
            self.audio.reset_equalizer()
        except RuntimeError as exc:
            self.eq_status.configure(text=f"EQ error: {exc}")
            return

        for slider, value_label in zip(self.eq_sliders, self.eq_value_labels):
            slider.set(0)
            value_label.configure(text="0.0 dB")
        self.eq_status.configure(text="Adjust bands in dB")

    # handle bluetooth conections and bluetooth related tasks
    def _start_pairing_window(self):
        self.bluetooth_status.configure(text="Making device discoverable")
        future = self.executor.submit(
            lambda: asyncio.run(enable_pairing_window(120))
        )
        future.add_done_callback(self._pairing_window_finished)

    def _pairing_window_finished(self, future):
        error = future.exception()
        if error is None:
            self.ui_queue.put(("bluetooth_ready", None))
        else:
            self.ui_queue.put(("bluetooth_error", str(error)))

    def _on_bluetooth_audio_state(self, is_active: bool):
        self.ui_queue.put(("bluetooth_audio", is_active))

    def close_app(self):
        self.visualizer.stop()
        self.api_server.should_exit = True
        self.api_thread.join(timeout=2)
        self.bluetooth_monitor.stop()
        self.bluetooth_monitor_thread.join(timeout=2)
        self.executor.shutdown(wait=False)
        self.destroy()

if __name__ == "__main__":
    settings_path = Path(
        os.environ.get(
            "SONY_COMPANION_SETTINGS",
            Path(__file__).resolve().with_name("settings.json"),
        )
    )
    config = configHelper(str(settings_path))
    music_dir = config.get("music_dir", "")
    if not isinstance(music_dir, str) or not music_dir:
        raise RuntimeError("A valid music_dir must be set in settings.json")
    music_dir = str(Path(music_dir).expanduser())

    audio = AudioManager(
        music_dir,
        initial_volume=config.get("volume", 45),
    )
    app = App(audio)

    app.track_list.bind("<<ListboxSelect>>", app._on_track_selected)
    app.mainloop()