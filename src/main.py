from core.audio import audio as A
from core.music_service import Music as m
import customtkinter as ctk

class App(ctk.CTk):
    def __init__(self):
        super().__init__()

        # Init audio hardware and music player services
        self.audio_svc = A()
        self.music_svc = m() 

        # compile the music library
        self.library = self.music_svc.compile_library()
        # check the library
        print(self.library)

        # Verify sink and set safe initial volume (45% -> passed as 0.45 float)
        if self.audio_svc.verify_analog_sink():
            self.audio_svc.set_volume(0.45)

        # Configure window settings for the 5-inch 800x480 / 680x480 screen
        self.title("Sony CMT-S30iP Companion")
        self.geometry("680x480")
        self._set_appearance_mode("Dark")

        # Title Label
        self.title_label = ctk.CTkLabel(
            self, text="Sony Companion", font=ctk.CTkFont(size=22, weight="bold")
        )
        self.title_label.pack(padx=20, pady=(25, 15))

        # Play / Pause Touch Button (Large for 5-inch screen)
        self.pause_btn = ctk.CTkButton(
            self, text="Play / Pause", width=200, height=50,
            font=ctk.CTkFont(size=16, weight="bold"),
            command=self.toggle_playback
        )
        self.pause_btn.pack(padx=20, pady=10)

        # Skip Button
        self.skip_btn = ctk.CTkButton(
            self, text="Next Track", width=200, height=40,
            command=self.skip_track
        )
        self.skip_btn.pack(padx=35, pady=10)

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

    def skip_track(self):
        print("Skip track tapped")

    def update_system_volume(self, value: float):
        """Called live as the slider moves. Value is 0.0 to 1.0 float."""
        self.audio_svc.set_volume(value)

if __name__ == "__main__":
    app = App()
    app.mainloop()