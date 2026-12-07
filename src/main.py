from core.audio import audio as A
from core.music_service import Music as m
import customtkinter as ctk
import tkinter as tk
from concurrent.futures import ThreadPoolExecutor, as_completed
import subprocess
import threading
import queue
import numpy as np
import vlc

class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.executor = ThreadPoolExecutor(max_workers=2)
        self.library = []
        self.audio_svc = None
        self.library_loaded = False
        self.audio_loaded = False
        self.current_index = None
        self.audio_frames = queue.Queue(maxsize=2)
        self.capture_process = None
        self.capture_thread = None
        self.visualizer_job = None

        self.music_svc = m()

        if self.music_svc.player is not None:
            self.player_events = self.music_svc.player.event_manager()
            self.player_events.event_attach(
                vlc.EventType.MediaPlayerEndReached,
                self.on_track_finished,
            )

        # build the ui for the audio and library features
        self.library_future = self.executor.submit(self.music_svc.compile_library)
        self.audio_future = self.executor.submit(self.load_audio_service)

        self.after(100, self.check_startup_tasks)

        # Configure window settings for the 5-inch 800x480 / 680x480 screen
        self.title("Sony CMT-S30iP Companion")
        self.geometry("680x480")
        self._set_appearance_mode("Dark")

        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)

        self.sidebar = ctk.CTkFrame(self, width=110, corner_radius=0)
        self.sidebar.grid(row=0, column=0, sticky="ns")
        self.sidebar.grid_propagate(False)

        self.content = ctk.CTkFrame(self, fg_color="transparent")
        self.content.grid(row=0, column=1, sticky="nsew", padx=8, pady=8)
        self.content.grid_rowconfigure(0, weight=1)
        self.content.grid_columnconfigure(0, weight=1)

        self.pages = {}
        for name in ("Music", "EQ","Visualizer", "BT"):
            page = ctk.CTkFrame(self.content, fg_color="transparent")
            page.grid(row=0, column=0, sticky="nsew")
            self.pages[name] = page

            button = ctk.CTkButton(
                self.sidebar, text=name, 
                command=lambda page_name=name: self.show_page(page_name)
            )
            button.pack(fill="x", padx=8, pady=6)
        self.show_page("Music")

        # Title Label
        self.title_label = ctk.CTkLabel(
            self.pages["Music"], text="Sony Companion", font=ctk.CTkFont(size=22, weight="bold")
        )
        self.title_label.pack(padx=10, pady=(8, 3))
        self.status_label = ctk.CTkLabel(
            self.pages["Music"], text="Loading"
        )
        self.status_label.pack(pady=5)
       
        # check the library
        self.visible_indices = list(range(len(self.library)))
        self.search_var = ctk.StringVar()

        self.search_entry = ctk.CTkEntry(
            self.pages["Music"],
            textvariable=self.search_var,
            placeholder_text="Search title, artist, or album",
        )
        self.search_entry.pack(fill="x", padx=12, pady=14)

        self.track_list = tk.Listbox(self.pages["Music"], height=7)
        self.track_list.pack(fill="both", expand=True, padx=12, pady=4)

        self.search_var.trace_add("write", self.filter_tracks)
        self.track_list.bind("<Double-Button-1>", self.play_selected_track)

        self.filter_tracks()

        # store all the GUI elements that control a part in any aspect of the GUI
        controls = ctk.CTkFrame(self.pages["Music"], fg_color="transparent")
        controls.pack(fill="x", padx=12, pady=4)
        
        # Previous Button
        self.prev_btn = ctk.CTkButton(controls, text="Previous track", height=38, command=self.previous_track)
        self.prev_btn.pack(side="left", expand=True, fill="x", padx=3)

        # Play / Pause Touch Button (Large for 5-inch screen)
        self.pause_btn = ctk.CTkButton(controls, text="Play / Pause", height=38, command=self.toggle_playback)
        self.pause_btn.pack(side="left", expand=True, fill="x", padx=3)
        
        # Skip Button
        self.skip_btn = ctk.CTkButton(controls, text="Next Track", height=38, command=self.skip_track)
        self.skip_btn.pack(side="left", expand=True, fill="x", padx=3)

        # Volume Label & Slider (0.0 to 1.0 for CustomTkinter slider)
        self.vol_label = ctk.CTkLabel(controls, text="System Volume")
        self.vol_label.pack(padx=30, pady=(4, 0))
       
        self.slider = ctk.CTkSlider(self.pages["Music"], from_=0, to=1, number_of_steps=200, command=self.update_system_volume)
        self.slider.pack(fill="x", padx=24, pady=(0,6))

        # EQ frame
        self.build_eq_page()
        self.build_visualizer_page()
        self.protocol("WM_DELETE_WINDOW", self.close_app)
    
    def build_eq_page(self):
        page = self.pages["EQ"]

        ctk.CTkLabel(
            page,
            text="EQ",
            font=ctk.CTkFont(size=22, weight="bold"),
        ).pack(pady=(8, 4))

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

    def build_visualizer_page(self):
        page = self.pages["Visualizer"]
        self.visualizer_status = ctk.CTkLabel(
            page,
            text="Select a PipeWire output monitor",
        )
        self.visualizer_status.pack(pady=8)

        self.monitor_sources = {}
        self.selected_monitor_source = None
        device_error = None
        try:
            sources = self.music_svc.get_monitor_sources()
        except RuntimeError as exc:
            sources = []
            device_error = f"Could not list monitor sources: {exc}"

        if sources:
            self.monitor_sources = {source: source for source in sources}
            placeholder = "Select a monitor source"
            self.monitor_source_menu = ctk.CTkOptionMenu(
                page,
                values=[placeholder, *sources],
                command=self.select_monitor_source,
            )
            self.monitor_source_menu.pack(fill="x", padx=12, pady=4)
            self.monitor_source_menu.set(placeholder)
        elif device_error is not None:
            self.visualizer_status.configure(text=device_error)
        else:
            self.visualizer_status.configure(
                text="No monitor sources found; check `pactl list short sources`"
            )

        self.visualizer_canvas = tk.Canvas(
            page,
            height=280,
            bg="#111111",
            highlightthickness=0,
        )
        self.visualizer_canvas.pack(fill="both", expand=True, padx=12, pady=12)

        self.visualizer_button = ctk.CTkButton(
            page,
            text="Start visualizer",
            command=self.toggle_visualizer,
        )
        self.visualizer_button.pack(pady=8)

    def select_monitor_source(self, label: str):
        self.selected_monitor_source = self.monitor_sources.get(label)
        if self.selected_monitor_source is None:
            self.visualizer_status.configure(text="Select an output monitor")
        else:
            self.visualizer_status.configure(
                text=f"Selected: {self.selected_monitor_source}"
            )

    def toggle_visualizer(self):
        if self.capture_process is not None:
            self.stop_visualizer()
            return

        if self.selected_monitor_source is None:
            self.visualizer_status.configure(text="Select an output monitor first")
            return

        try:
            process = subprocess.Popen(
                [
                    "parec",
                    f"--device={self.selected_monitor_source}",
                    "--format=float32le",
                    "--rate=44100",
                    "--latency-msec=100"
                    "--channels=2",
                    "--raw",
                ],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                bufsize=0,
            )
        except FileNotFoundError:
            self.visualizer_status.configure(
                text="parec is unavailable; install pulseaudio-utils"
            )
            return
        except OSError as exc:
            self.visualizer_status.configure(text=f"Could not start capture: {exc}")
            return

        self.capture_process = process
        self.capture_thread = threading.Thread(
            target=self.capture_audio,
            args=(process,),
            daemon=True,
        )
        self.capture_thread.start()
        self.visualizer_button.configure(text="Stop visualizer")
        self.visualizer_status.configure(text="Capturing output")
        self.visualizer_job = self.after(25, self.update_spectrum)

    def stop_visualizer(self):
        if self.visualizer_job is not None:
            self.after_cancel(self.visualizer_job)
            self.visualizer_job = None

        process = self.capture_process
        self.capture_process = None
        if process is not None and process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()

        thread = self.capture_thread
        self.capture_thread = None
        if thread is not None:
            thread.join()

        if process is not None:
            if process.stdout is not None:
                process.stdout.close()
            if process.stderr is not None:
                process.stderr.close()

        self.visualizer_button.configure(text="Start visualizer")
        self.visualizer_status.configure(text="Visualizer stopped")

    def close_app(self):
        self.stop_visualizer()
        self.destroy()

    def capture_audio(self, process):
        if process.stdout is None:
            return

        while process.poll() is None:
            data = process.stdout.read(1024 * 2 * 4)
            usable_bytes = len(data) - len(data) % 8
            if usable_bytes == 0:
                if not data:
                    return
                continue

            stereo_samples = np.frombuffer(data[:usable_bytes], dtype="<f4")
            samples = stereo_samples.reshape(-1, 2).mean(axis=1).copy()
            try:
                self.audio_frames.put_nowait(samples)
            except queue.Full:
                try:
                    self.audio_frames.get_nowait()
                except queue.Empty:
                    pass
                self.audio_frames.put_nowait(samples)

    def update_spectrum(self):
        self.visualizer_job = None
        process = self.capture_process
        if process is None:
            return

        if process.poll() is not None:
            error = ""
            if process.stderr is not None:
                error = process.stderr.read().decode("utf-8", errors="replace").strip()
            self.stop_visualizer()
            self.visualizer_status.configure(
                text=error or f"Audio capture exited with status {process.returncode}"
            )
            return

        try:
            samples = self.audio_frames.get_nowait()
        except queue.Empty:
            self.visualizer_job = self.after(50, self.update_spectrum)
            return

        window = np.hanning(len(samples))
        spectrum = np.abs(np.fft.rfft(samples * window))
        sample_rate = 44100
        frequencies = np.fft.rfftfreq(len(samples), d=1 / sample_rate)

        bar_count = 24
        edges = np.geomspace(30, min(18000, sample_rate / 2), bar_count + 1)
        canvas = self.visualizer_canvas
        width = max(canvas.winfo_width(), 2)
        height = max(canvas.winfo_height(), 2)
        bar_width = width / bar_count
        canvas.delete("all")

        for bar in range(bar_count):
            mask = (frequencies >= edges[bar]) & (frequencies < edges[bar + 1])
            magnitude = float(np.mean(spectrum[mask])) if np.any(mask) else 0.0

            db = 20 * np.log10(magnitude + 1e-8)
            level = float(np.clip((db + 60) / 60, 0, 1))
            bar_height = level * (height - 12)

            x0 = bar * bar_width + 2
            x1 = (bar + 1) * bar_width - 2
            canvas.create_rectangle(
                x0,
                height - bar_height,
                x1,
                height,
                fill="#00c8ff",
                outline="",
            )

        self.visualizer_job = self.after(50, self.update_spectrum)

    def set_eq_band(self, band: int, value: float):
        gain = float(value)

        try:
            self.music_svc.set_equalizer_band(band, gain)
        except RuntimeError as exc:
            self.eq_status.configure(text=f"EQ error: {exc}")
            return

        self.eq_value_labels[band].configure(text=f"{gain:+.1f} dB")
        self.eq_status.configure(text="Adjust bands in dB")


    def reset_equalizer(self):
        for band, slider in enumerate(self.eq_sliders):
            slider.set(0)
            self.set_eq_band(band, 0)


    def toggle_playback(self):
        if not self.library:
            return

        # start the selected track, ir the first track if none is selected
        if self.current_index is None:
            selection = self.track_list.curselection()
            index = self.visible_indices[selection[0]] if selection else 0
            self.play_track(index)
            return

        player = self.music_svc.player
        if player is None:
            return

        state = player.get_state()

        if state in (vlc.State.Playing, vlc.State.Paused):
            self.music_svc.toggle_pause()
        elif state in (vlc.State.Opening, vlc.State.Buffering):
            return # dont restart while vlc is loading the track
        else:
            self.play_track(self.current_index)

    def skip_track(self):
        print("Skip track tapped")
        if not self.library:
            return

        next_index = 0 if self.current_index is None else self.current_index +1
        if next_index < len(self.library):
            self.play_track(next_index)
        else:
            self.play_track(next_index)
            self.current_index = None

    def previous_track(self):
        if self.library:
            index = 0 if self.current_index is None else max(0, self.current_index - 1)
            self.play_track(index)

    def play_track(self, index):
        if not self.library:
            return

        self.current_index = index
        self.music_svc.play_song(self.library[index]["path"])

    def update_system_volume(self, value: float):
        """Called live as the slider moves. Value is 0.0 to 1.0 float."""
        self.audio_svc.set_volume(value)

    def filter_tracks(self, *_):
        query = self.search_var.get().casefold().strip()

        self.visible_indices = [
            index
            for index, track in enumerate(self.library)
            if query in (
                f"{track['title']} {track['artist']} {track['album']}"
            ).casefold()
        ]

        self.track_list.delete(0, tk.END)
        for index in self.visible_indices:
            track = self.library[index]
            self.track_list.insert(
                tk.END,
                f"{track['title']} - {track['artist']} - {track['album']}"
            )
    def play_selected_track(self, _event=None):
        selection = self.track_list.curselection()
        if selection:
            library_index = self.visible_indices[selection[0]]
            self.play_track(library_index)

    def load_audio_service(self):
        audio_svc = A()
        volume = audio_svc.get_volume()
        return audio_svc, volume

    def check_startup_tasks(self):
        pending= False

        if not self.library_loaded:
            if self.library_future.done():
                self.library_loaded = True
                try:
                    self.library = self.library_future.result()
                    self.filter_tracks() # populate the listbox on the UI thread
                    self.status_label.configure(
                        text=f"{len(self.library)} tracks loaded"
                    )
                except Exception as exc:
                    self.status_label.configure(text=f"Library scan failed: {exc}")
            else:
                 pending = True

        if not self.audio_loaded:
            if self.audio_future.done():
                self.audio_loaded = True
                try: 
                    self.audio_svc, volume = self.audio_future.result()
                    self.slider.configure(state="normal")
                    self.slider.set(volume / 100)
                except Exception as exc:
                    self.status_label.configure(text=f"audio setup failed: {exc}")
            else:
                pending = True

        if pending:
            self.after(100, self.check_startup_tasks)

    def on_track_finished(self, _event):
        self.after(0, self.play_next)

    def play_next(self):
        if not self.library:
            return

        next_index = 0 if self.current_index is None else self.current_index + 1
        if next_index >= len(self.library):
            self.music_svc.stop()
            self.current_index = None
            return

        self.play_track(next_index)

    def skip_track(self):
        self.play_next()

    def show_page(self, name):
        self.pages[name].tkraise()

if __name__ == "__main__":
    app = App()
    app.mainloop()