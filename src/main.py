from core.audio import audio as A
import customtkinter as ctk

class App(ctk.CTk):
    def __init__(self):
        super().__init__()

        # init the audio service
        audio = A()
        sink_active = audio.verify_analog_sink()
        if sink_active:
            volume = audio.set_volume(0.45)

        # configure window settings
        self.title("Sony companion")
        self.geometry("680x480")

        # configure default appearence for the screen to be always on without blinding someone in the night
        self._set_appearance_mode("Dark")


        # create a title label
        self.title_label = ctk.CTkLabel(self, text="Hello", font=ctk.CTkFont(size=20, weight="bold"))
        self.title_label.pack(padx=20, pady=(20, 10))

        # create the the puase/play, skip and previous buttons
        self.pause = ctk.CTkButton(self, text="click me", command=self.play)
        self.pause.pack(padx=20, pady=10)


        # create a slider for volume control
        self.slider = ctk.CTkSlider(self, number_of_steps=100, command=audio.set_volume)
        self.slider.pack(padx=30, pady=20)

    def play(self, paused: bool = True):
        """making this function be able to toggle play and pause for music
          this way i can easily manage the state of the music"""
        if paused:
            # do something to stop the music/audio
            print("pausing the music")
            paused = True
        else:
            # do something to pause or stop the music
            print("playing music")
            paused = False

if __name__ == "__main__":
    app = App()
    app.mainloop()