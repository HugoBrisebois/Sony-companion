import core.audio as audio
import customtkinter as ctk

class App(ctk.CTk):
    def __init__(self):
        super().__init__()

        # configure window settings
        self.title("Sony companion")
        self.geometry("680x480")

        # create a title label
        self.title_label = ctk.CTkLabel(self, text="Hello", font=ctk.CTkFont(size=20, weight="bold"))
        self.title_label.pack(padx=20, pady=(20, 10))



if __name__ == "__main__":
    app = App()
    app.mainloop()