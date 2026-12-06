from core.audio import audio as A
from core.music_service import Music as m
import customtkinter as ctk
import tkinter as tk
from concurrent.futures import ThreadPoolExecutor, as_completed
import time

class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.executor = ThreadPoolExecutor(max_workers=2)
        self.library = []
        self.audio_svc = None
        self.library_loaded = False
        self.audio_loaded = False
        self.state = False

        self.music_svc = m()

        # build the ui for the audio and library features
        self.library_future = self.executor.submit(self.music_svc.compile_library)
        self.audio_future = self.executor.submit(self.load_audio_service)

        self.after(100, self.check_startup_tasks)

        # Configure window settings for the 5-inch 800x480 / 680x480 screen
        self.title("Sony CMT-S30iP Companion")
        self.geometry("680x480")
        self._set_appearance_mode("Dark")

        # Title Label
        self.title_label = ctk.CTkLabel(
            self, text="Sony Companion", font=ctk.CTkFont(size=22, weight="bold")
        )
        self.title_label.pack(padx=20, pady=(25, 15))
        self.status_label = ctk.CTkLabel(
            self, text=state
        )
        self.status_label.pack(padx=5, pady=10)
       
        # check the library
        self.visible_indices = list(range(len(self.library)))
        self.search_var = ctk.StringVar()

        self.search_entry = ctk.CTkEntry(
            self,
            textvariable=self.search_var,
            placeholder_text="Search title, artist, or album",
        )
        self.search_entry.pack(fill="x", padx=20, pady=20)

        self.track_list = tk.Listbox(self, height=12)
        self.track_list.pack(fill="both", expand=True, padx=20, pady=5)

        self.search_var.trace_add("write", self.filter_tracks)
        self.track_list.bind("<Double-Button-1>", self.play_selected_track)

        self.filter_tracks()

        # Play / Pause Touch Button (Large for 5-inch screen)
        self.pause_btn = ctk.CTkButton(
            self, text="Play / Pause", width=200, height=50,
            font=ctk.CTkFont(size=16, weight="bold"),
            command=self.toggle_playback
        )
        self.pause_btn.pack(padx=20, pady=10)

        # Skip Button
        self.skip_btn = ctk.CTkButton(
            self, text="Next Track", width=150, height=40,
            command=self.skip_track
        )
        self.skip_btn.pack(padx=35, pady=10)

        # Previous Button
        self.prev_btn = ctk.CTkButton(
            self, text="Previous track", width=150, height=40,
            command=self.previous_track
        )
        self.prev_btn.pack(padx=10, pady=10)

        # Volume Label & Slider (0.0 to 1.0 for CustomTkinter slider)
        self.vol_label = ctk.CTkLabel(self, text="System Volume", font=ctk.CTkFont(size=14))
        self.vol_label.pack(padx=30, pady=(20, 5))

        current_vol_pct = self.audio_svc.get_volume() # returns 0-100 int
        
        self.slider = ctk.CTkSlider(
            self, from_=0, to=1, number_of_steps=200,
            command=self.update_system_volume
        )
        # Safely convert 0-100 int to 0.0-1.0 float for slider.set()
        self.slider.set(float(current_vol_pct) / 100.0)
        self.slider.pack(padx=40, pady=10)

    

    def toggle_playback(self):
        """Handles play/pause button taps safely without freezing UI."""
        print("Play/Pause tapped")
        if self.current_index is None:
            if self.library:
                self.play_track(0)
        else:
            self.music_svc.toggle_pause()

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
                    self.status_label.cinfigure(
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


if __name__ == "__main__":
    app = App()
    app.mainloop()