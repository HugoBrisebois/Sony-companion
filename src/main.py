from core.audio import audio as A
from core.music_service import Music as m
import customtkinter as ctk
import time

class App(ctk.CTk):
    def __init__(self):
        super().__init__()

        # Init audio hardware and music player services
        self.audio_svc = A()
        time.sleep(0.5)
        self.music_svc = m() 
        time.sleep(0.5)


        # compile the music library print(self.library)
        self.library = self.music_svc.compile_library()
        time.sleep(0.5)
        # make an index to keep track of which track is which
        self.current_index = None
        time.sleep(0.5)
        

        # Verify sink and set safe initial volume (45% -> passed as 0.45 float)
        if self.audio_svc.verify_analog_sink():
            self.audio_svc.set_volume(0.45)
        time.sleep(0.5)


        # Configure window settings for the 5-inch 800x480 / 680x480 screen
        self.title("Sony CMT-S30iP Companion")
        self.geometry("680x480")
        self._set_appearance_mode("Dark")

        time.sleep(0.5)

        # Title Label
        self.title_label = ctk.CTkLabel(
            self, text="Sony Companion", font=ctk.CTkFont(size=22, weight="bold")
        )
        self.title_label.pack(padx=20, pady=(25, 15))
       
        # check the library
        # TODO: make it so that the app can display the music
        self.track_list = ctk.CTkScrollableFrame(self)
        self.track_list.pack(fill="both",expand=True, padx=20, pady=10)
        for index, track in enumerate(self.library):
            label = f"{track['title']} - {track["artist"]}"
            ctk.CTkButton(
                self.track_list,
                text=label,
                command=lambda i=index: self.play_track(i)
            ).pack(fill="x", pady=2)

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

    time.sleep(0.5)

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

if __name__ == "__main__":
    app = App()
    app.mainloop()