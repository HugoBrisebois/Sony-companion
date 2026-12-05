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

        # create a button
        self.button = ctk.CTkButton(self, text="click me", command=self.button_click)
        self.button.pack(padx=20, pady=10)


        # create a slider for volume control
        self.slider = ctk.CTkSlider(self, number_of_steps=100, command=audio.set_volume)
        self.slider.pack(padx=30, pady=20)

    def button_click(self):
        # do something for now just prints to the terminal
        print("i was clicked")

if __name__ == "__main__":
    app = App()
    app.mainloop()