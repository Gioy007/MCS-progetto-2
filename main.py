import tkinter as tk
from gui_app import ImageCompressorApp

def main():
    # Inizializza la finestra principale Tkinter
    root = tk.Tk()
    
    # Applica stile minimale di default
    style = tk.ttk.Style()
    style.theme_use("clam")  # Usa il tema 'clam' che è molto più pulito di quello nativo Windows classico
    
    # Inizializza l'applicazione
    app = ImageCompressorApp(root)
    
    # Avvia il loop degli eventi
    root.mainloop()

if __name__ == "__main__":
    main()
