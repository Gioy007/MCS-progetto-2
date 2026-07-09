import os
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import numpy as np
from PIL import Image, ImageTk

import matplotlib
matplotlib.use("TkAgg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
from matplotlib.colors import ListedColormap

import dct_logic

class ImageCompressorApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Metodi del Calcolo Scientifico - Progetto 2")
        self.root.geometry("1100x850")
        self.root.minsize(900, 700)
        
        # Stato dell'applicazione
        self.img_array = None
        self.img_path = None
        self.compressed_img = None
        self.last_stats = None
        
        # Struttura principale
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Inizializza le schede
        self.tab_compression = ttk.Frame(self.notebook)
        self.tab_benchmark = ttk.Frame(self.notebook)
        
        self.notebook.add(self.tab_compression, text=" Compressione Immagini ")
        self.notebook.add(self.tab_benchmark, text=" Verifica & Benchmark ")
        
        self.setup_compression_tab()
        self.setup_benchmark_tab()
        
    # --- SETUP SCHEDA 1: COMPRESSIONE ---
    def setup_compression_tab(self):
        # Layout principale a tre colonne/sezioni: controlli a sinistra, preview e grafici a destra
        main_pane = ttk.PanedWindow(self.tab_compression, orient="horizontal")
        main_pane.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Frame controlli (sinistra)
        ctrl_frame = ttk.Frame(main_pane, width=320)
        main_pane.add(ctrl_frame, weight=1)
        
        # Sezione 1: Selezione File
        file_lf = ttk.LabelFrame(ctrl_frame, text="1. Seleziona Immagine BMP")
        file_lf.pack(fill="x", padx=10, pady=10)
        
        # Scansiona cartella data/ per trovare file .bmp
        self.data_images = []
        if os.path.exists("data"):
            self.data_images = sorted([f for f in os.listdir("data") if f.lower().endswith(".bmp")])
        
        self.combo_values = list(self.data_images) + ["Sfoglia file esterno..."]
        
        self.combo_load = ttk.Combobox(file_lf, values=self.combo_values, state="readonly")
        self.combo_load.pack(padx=10, pady=8, fill="x")
        self.combo_load.set("Seleziona immagine...")
        self.combo_load.bind("<<ComboboxSelected>>", self.on_image_selected)
        
        self.lbl_filename = ttk.Label(file_lf, text="Nessun file caricato", wraplength=250, justify="center")
        self.lbl_filename.pack(padx=10, pady=5)
        
        # Sezione 2: Parametri di Compressione
        param_lf = ttk.LabelFrame(ctrl_frame, text="2. Parametri di compressione")
        param_lf.pack(fill="x", padx=10, pady=10)
        
        # Parametro F
        ttk.Label(param_lf, text="F (Dimensione blocco F x F):").pack(anchor="w", padx=10, pady=(10, 2))
        self.var_F = tk.IntVar(value=8)
        self.spin_F = ttk.Spinbox(param_lf, from_=2, to=64, textvariable=self.var_F, command=self.on_param_change)
        self.spin_F.pack(fill="x", padx=10, pady=2)
        
        # Parametro d
        ttk.Label(param_lf, text="d (Soglia taglio frequenze):").pack(anchor="w", padx=10, pady=(10, 2))
        self.var_d = tk.IntVar(value=5)
        self.spin_d = ttk.Spinbox(param_lf, from_=0, to=14, textvariable=self.var_d)
        self.spin_d.pack(fill="x", padx=10, pady=2)
        
        self.lbl_d_range = ttk.Label(param_lf, text="Con F=8, d deve stare in [0, 14]", font=("TkDefaultFont", 9, "italic"))
        self.lbl_d_range.pack(anchor="w", padx=10, pady=5)
        
        # Traccia cambiamenti manuali del valore di F
        self.var_F.trace_add("write", lambda *args: self.on_param_change())
        
        # Sezione 3: Esecuzione
        exec_lf = ttk.LabelFrame(ctrl_frame, text="3. Azioni")
        exec_lf.pack(fill="x", padx=10, pady=10)
        
        self.btn_compress = ttk.Button(exec_lf, text="Comprimi e Visualizza", command=self.run_compression)
        self.btn_compress.pack(fill="x", padx=10, pady=8)
        
        self.btn_save = ttk.Button(exec_lf, text="Salva Immagine Compressa", state="disabled", command=self.save_image)
        self.btn_save.pack(fill="x", padx=10, pady=8)
        
        # Info statistiche di compressione
        self.stats_lf = ttk.LabelFrame(ctrl_frame, text="Info Compressione")
        self.stats_lf.pack(fill="both", expand=True, padx=10, pady=10)
        
        self.txt_stats = tk.Text(self.stats_lf, height=8, wrap="word", state="disabled", bg=self.root.cget("bg"), relief="flat", font=("Consolas", 10))
        self.txt_stats.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Frame visualizzazione (destra)
        self.visual_frame = ttk.Frame(main_pane)
        main_pane.add(self.visual_frame, weight=3)
        
        self.lbl_placeholder = ttk.Label(self.visual_frame, text="I risultati della compressione verranno mostrati qui", font=("TkDefaultFont", 11, "italic"))
        self.lbl_placeholder.pack(expand=True)
        
        # Canvas Matplotlib incorporato per mostrare i grafici
        self.canvas_widget = None
        self.toolbar_widget = None

    def on_param_change(self):
        try:
            F = self.var_F.get()
            if F < 2:
                return
            max_d = 2 * F - 2
            self.spin_d.config(to=max_d)
            self.lbl_d_range.config(text=f"Con F={F}, d deve stare in [0, {max_d}]")
            
            # Se il valore attuale di d supera il massimo consentito, lo correggiamo
            if self.var_d.get() > max_d:
                self.var_d.set(max_d)
        except tk.TclError:
            pass

    def on_image_selected(self, event=None):
        selection = self.combo_load.get()
        if selection == "Sfoglia file esterno...":
            self.load_external_image()
        elif selection != "Seleziona immagine...":
            # Costruisci il percorso locale relativo alla cartella data
            path = os.path.join("data", selection)
            self.load_image_by_path(path)

    def load_external_image(self):
        path = filedialog.askopenfilename(
            title="Seleziona Immagine BMP",
            filetypes=[("Immagini Bitmap", "*.bmp")]
        )
        if not path:
            # Ripristina la selezione precedente nel combobox
            if self.img_path:
                norm_path = os.path.normpath(self.img_path)
                parts = norm_path.split(os.sep)
                if len(parts) >= 2 and parts[-2] == "data" and parts[-1] in self.data_images:
                    self.combo_load.set(parts[-1])
                else:
                    self.combo_load.set("Sfoglia file esterno...")
            else:
                self.combo_load.set("Seleziona immagine...")
            return
        
        self.load_image_by_path(path)

    def load_image_by_path(self, path):
        try:
            # Apri l'immagine e converti in scala di grigi (L)
            img = Image.open(path).convert("L")
            self.img_array = np.array(img, dtype=np.uint8)
            self.img_path = path
            
            # Aggiorna il testo dell'etichetta
            self.lbl_filename.config(text=os.path.basename(path))
            
            # Assicura che la tendina mostri la selezione corretta
            norm_path = os.path.normpath(path)
            parts = norm_path.split(os.sep)
            if len(parts) >= 2 and parts[-2] == "data" and parts[-1] in self.data_images:
                self.combo_load.set(parts[-1])
            else:
                self.combo_load.set("Sfoglia file esterno...")
            
            # Reset stato della compressione precedente
            self.compressed_img = None
            self.btn_save.config(state="disabled")
            
            # Pulisce la visualizzazione di compressione se presente
            self.clear_visual_frame()
            self.lbl_placeholder.pack(expand=True)
            self.update_stats_display(None)
            
        except Exception as e:
            messagebox.showerror("Errore", f"Impossibile caricare l'immagine:\n{str(e)}")
            # Ripristina la tendina
            if self.img_path:
                self.combo_load.set(os.path.basename(self.img_path))
            else:
                self.combo_load.set("Seleziona immagine...")

    def clear_visual_frame(self):
        if self.lbl_placeholder:
            self.lbl_placeholder.pack_forget()
        if self.canvas_widget:
            self.canvas_widget.get_tk_widget().pack_forget()
            self.canvas_widget = None
        if self.toolbar_widget:
            self.toolbar_widget.pack_forget()
            self.toolbar_widget = None

    def run_compression(self):
        if self.img_array is None:
            messagebox.showwarning("Attenzione", "Carica prima un'immagine BMP.")
            return
        
        try:
            F = self.var_F.get()
            d = self.var_d.get()
        except tk.TclError:
            messagebox.showerror("Errore", "F e d devono essere valori interi validi.")
            return
        
        if F < 2 or F > 1024:
            messagebox.showerror("Errore", "La dimensione del blocco F deve essere >= 2.")
            return
        
        H, W = self.img_array.shape
        if F > H or F > W:
            messagebox.showerror(
                "Errore di dimensione", 
                f"La dimensione del blocco F ({F}) non può essere superiore alle dimensioni dell'immagine ({W}x{H}).\n"
                "Riduci il valore di F o carica un'immagine più grande."
            )
            return
        if d < 0 or d > 2 * F - 2:
            messagebox.showerror("Errore", f"La soglia d deve essere compresa tra 0 e {2*F - 2}.")
            return
        
        # Eseguiamo la compressione
        try:
            compressed, stats = dct_logic.compress_image(self.img_array, F, d)
            self.compressed_img = compressed
            self.last_stats = stats
            
            # Calcolo MSE ed errore
            H_c, W_c = compressed.shape
            orig_cropped = self.img_array[:H_c, :W_c]
            error_map = np.abs(orig_cropped.astype(float) - compressed.astype(float))
            mse = np.mean(error_map ** 2)
            
            # Mostra grafici
            self.display_compression_results(orig_cropped, compressed, error_map, mse, F, d, stats)
            
            # Aggiorna statistiche a schermo
            self.update_stats_display({
                "orig_shape": f"{stats['original_shape'][1]}x{stats['original_shape'][0]}",
                "cropped_shape": f"{stats['cropped_shape'][1]}x{stats['cropped_shape'][0]}",
                "coeffs_kept": f"{stats['kept_coeffs']} / {stats['total_coeffs']}",
                "kept_pct": f"{stats['kept_coeffs'] / stats['total_coeffs'] * 100:.1f}%",
                "mse": f"{mse:.2f}"
            })
            
            # Abilita salvataggio
            self.btn_save.config(state="normal")
            
        except Exception as e:
            messagebox.showerror("Errore di calcolo", f"Si è verificato un errore durante l'elaborazione:\n{str(e)}")

    def display_compression_results(self, original, compressed, error_map, mse, F, d, stats):
        self.clear_visual_frame()
        
        # Creiamo la figura Matplotlib
        fig, axes = plt.subplots(2, 2, figsize=(8, 6.5))
        
        # Condivisione assi per zoom coordinato su immagini
        axes[0, 1].sharex(axes[0, 0])
        axes[0, 1].sharey(axes[0, 0])
        axes[1, 0].sharex(axes[0, 0])
        axes[1, 0].sharey(axes[0, 0])
        
        # 1. Originale ritagliata
        axes[0, 0].imshow(original, cmap="gray", vmin=0, vmax=255)
        axes[0, 0].set_title("Originale (ritagliata)", fontsize=10)
        axes[0, 0].axis("off")
        
        # 2. Ricostruita/Compressa
        axes[0, 1].imshow(compressed, cmap="gray", vmin=0, vmax=255)
        axes[0, 1].set_title(f"Compressa (F={F}, d={d})", fontsize=10)
        axes[0, 1].axis("off")
        
        # 3. Mappa Errore (moltiplicata per 5 per visibilità)
        err_vis = np.clip(error_map * 5, 0, 255).astype(np.uint8)
        im_err = axes[1, 0].imshow(err_vis, cmap="hot", vmin=0, vmax=255)
        axes[1, 0].set_title(f"Errore Assoluto x5 (MSE: {mse:.2f})", fontsize=10)
        axes[1, 0].axis("off")
        
        # 4. Maschera Frequenze
        mask = stats["mask"]
        cmap_mask = ListedColormap(["#e74c3c", "#2ecc71"]) # Rosso = rimosse, Verde = mantenute
        axes[1, 1].imshow(mask.astype(float), cmap=cmap_mask, vmin=0, vmax=1, interpolation="nearest")
        kept_pct = stats["kept_coeffs"] / stats["total_coeffs"] * 100
        axes[1, 1].set_title(f"Frequenze Mantenute: {kept_pct:.1f}%", fontsize=10)
        axes[1, 1].set_xlabel("k (colonne)")
        axes[1, 1].set_ylabel("l (righe)")
        
        # Griglia per la maschera (solo se F non è troppo grande, altrimenti diventa illeggibile)
        if F <= 32:
            axes[1, 1].set_xticks(np.arange(-0.5, F, 1), minor=True)
            axes[1, 1].set_yticks(np.arange(-0.5, F, 1), minor=True)
            axes[1, 1].grid(which="minor", color="black", linewidth=0.5)
            axes[1, 1].set_xticks(np.arange(0, F, max(1, F // 8)))
            axes[1, 1].set_yticks(np.arange(0, F, max(1, F // 8)))
        
        fig.tight_layout()
        
        # Integra la figura in Tkinter
        self.canvas_widget = FigureCanvasTkAgg(fig, master=self.visual_frame)
        self.canvas_widget.draw()
        
        self.toolbar_widget = NavigationToolbar2Tk(self.canvas_widget, self.visual_frame)
        self.toolbar_widget.update()
        
        # Posiziona
        self.canvas_widget.get_tk_widget().pack(fill="both", expand=True)
        self.toolbar_widget.pack(fill="x", side="bottom")

    def update_stats_display(self, data):
        self.txt_stats.config(state="normal")
        self.txt_stats.delete("1.0", tk.END)
        
        if data is None:
            self.txt_stats.insert(tk.END, "Caricare un'immagine ed eseguire la compressione per visualizzare i dettagli.")
        else:
            self.txt_stats.insert(tk.END, f"Risoluzione originale:   {data['orig_shape']}\n")
            self.txt_stats.insert(tk.END, f"Risoluzione ritagliata:  {data['cropped_shape']}\n")
            self.txt_stats.insert(tk.END, f"Coeff. per blocco:        {data['coeffs_kept']}\n")
            self.txt_stats.insert(tk.END, f"Fattore conservazione:    {data['kept_pct']}\n")
            self.txt_stats.insert(tk.END, f"Errore Quadratico (MSE):  {data['mse']}\n")
            
        self.txt_stats.config(state="disabled")

    def save_image(self):
        if self.compressed_img is None:
            return
        
        path = filedialog.asksaveasfilename(
            title="Salva Immagine Compressa",
            defaultextension=".bmp",
            filetypes=[("Immagini Bitmap", "*.bmp")]
        )
        if not path:
            return
            
        try:
            img = Image.fromarray(self.compressed_img)
            img.save(path)
            messagebox.showinfo("Salvataggio", f"Immagine salvata correttamente in:\n{path}")
        except Exception as e:
            messagebox.showerror("Errore", f"Impossibile salvare l'immagine:\n{str(e)}")


    # --- SETUP SCHEDA 2: VERIFICA & BENCHMARK ---
    def setup_benchmark_tab(self):
        # Dividiamo la scheda a metà: parte sinistra per controlli/testo e destra per il grafico del benchmark
        main_pane = ttk.PanedWindow(self.tab_benchmark, orient="horizontal")
        main_pane.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Frame sinistro (Controlli e Testo)
        left_frame = ttk.Frame(main_pane, width=380)
        main_pane.add(left_frame, weight=1)
        
        # Sezione Caso Test
        test_lf = ttk.LabelFrame(left_frame, text="1. Caso Test 8x8 (Valutazione Scaling)")
        test_lf.pack(fill="x", padx=10, pady=10)
        
        btn_run_test = ttk.Button(test_lf, text="Esegui Verifica Caso Test", command=self.run_test_case_gui)
        btn_run_test.pack(fill="x", padx=10, pady=8)
        
        # Sezione Benchmark
        bench_lf = ttk.LabelFrame(left_frame, text="2. Benchmark Prestazionale (N crescente)")
        bench_lf.pack(fill="both", expand=True, padx=10, pady=10)
        
        self.btn_benchmark = ttk.Button(bench_lf, text="Avvia Benchmark DCT2", command=self.run_benchmark_gui)
        self.btn_benchmark.pack(fill="x", padx=10, pady=8)
        
        self.lbl_bench_status = ttk.Label(bench_lf, text="Stato: Pronto", font=("TkDefaultFont", 10, "italic"))
        self.lbl_bench_status.pack(anchor="w", padx=10, pady=5)
        
        # Casella di testo per visualizzare l'output testuale
        self.txt_output = tk.Text(bench_lf, height=20, font=("Consolas", 9))
        self.txt_output.pack(fill="both", expand=True, padx=10, pady=5)
        
        # Frame destro (Grafico Benchmark)
        self.graph_frame = ttk.LabelFrame(main_pane, text="Grafico dei Tempi di Calcolo")
        main_pane.add(self.graph_frame, weight=2)
        
        self.lbl_graph_placeholder = ttk.Label(self.graph_frame, text="Avvia il benchmark per generare il grafico", font=("TkDefaultFont", 11, "italic"))
        self.lbl_graph_placeholder.pack(expand=True)
        
        self.bench_canvas = None

    def run_test_case_gui(self):
        # Esegue e stampa a schermo i risultati numerici del caso test
        res = dct_logic.run_test_case()
        self.txt_output.delete("1.0", tk.END)
        self.txt_output.insert(tk.END, res)

    def run_benchmark_gui(self):
        # Avviamo il benchmark in un thread separato per evitare di congelare l'interfaccia
        thread = threading.Thread(target=self.benchmark_worker)
        thread.daemon = True
        thread.start()

    def benchmark_worker(self):
        self.btn_benchmark.config(state="disabled")
        self.lbl_bench_status.config(text="Stato: Calcolo in corso (attendere)...")
        self.txt_output.delete("1.0", tk.END)
        self.txt_output.insert(tk.END, "Inizio Benchmark DCT2 (Naïve matriciale vs Scipy Fast)...\n")
        self.txt_output.insert(tk.END, "Generazione matrici casuali N x N con N crescente...\n\n")
        self.txt_output.see(tk.END)
        
        N_values = [16, 32, 64, 128, 256, 512, 1024]
        tempi_naive = []
        tempi_scipy = []
        ripetizioni = 3
        
        # Intestazione tabella
        header = f"{'N':>5} | {'Naïve (matriciale) [s]':>22} | {'Scipy (FFT) [s]':>15} | {'Speedup':>10}\n"
        separator = "-" * len(header) + "\n"
        self.txt_output.insert(tk.END, header)
        self.txt_output.insert(tk.END, separator)
        self.txt_output.see(tk.END)
        
        for N in N_values:
            self.lbl_bench_status.config(text=f"Stato: Elaborazione N = {N}...")
            M = np.random.rand(N, N)
            
            # Benchmark versione naive matriciale O(N^3)
            t_naive_runs = []
            for _ in range(ripetizioni):
                t0 = time.perf_counter()
                dct_logic.dct2d_matrix(M)
                t_naive_runs.append(time.perf_counter() - t0)
            t_naive = min(t_naive_runs)
            tempi_naive.append(t_naive)
            
            # Benchmark versione scipy fast O(N^2 log N)
            t_scipy_runs = []
            for _ in range(ripetizioni):
                t0 = time.perf_counter()
                dct_logic.dctn(M, norm="ortho")
                t_scipy_runs.append(time.perf_counter() - t0)
            t_scipy = min(t_scipy_runs)
            tempi_scipy.append(t_scipy)
            
            # Calcolo speedup
            speedup = t_naive / t_scipy if t_scipy > 0 else float('inf')
            
            # Scrittura riga
            row = f"{N:>5} | {t_naive:>22.6f} | {t_scipy:>15.6f} | {speedup:>9.1f}x\n"
            self.txt_output.insert(tk.END, row)
            self.txt_output.see(tk.END)
            
        self.lbl_bench_status.config(text="Stato: Calcolo completato!")
        self.btn_benchmark.config(state="normal")
        
        # Plotta il grafico sulla destra
        self.root.after(0, lambda: self.plot_benchmark_gui(N_values, tempi_naive, tempi_scipy))

    def plot_benchmark_gui(self, N_values, tempi_naive, tempi_scipy):
        # Pulisce grafico precedente
        if self.lbl_graph_placeholder:
            self.lbl_graph_placeholder.pack_forget()
        if self.bench_canvas:
            self.bench_canvas.get_tk_widget().pack_forget()
            self.bench_canvas = None
            
        N_arr = np.array(N_values, dtype=float)
        tempi_naive = np.array(tempi_naive)
        tempi_scipy = np.array(tempi_scipy)
        
        fig, ax = plt.subplots(figsize=(6, 5))
        
        # Curve reali
        ax.semilogy(N_arr, tempi_naive, "o-", color="steelblue", linewidth=2, label="DCT2 Naïve (Matriciale - O(N³))")
        ax.semilogy(N_arr, tempi_scipy, "s-", color="tomato", linewidth=2, label="DCT2 Scipy (Fast FFT - O(N²logN))")
        
        # Curve teoriche asintotiche scalate
        ref_N3 = tempi_naive[0] * (N_arr / N_arr[0]) ** 3
        ref_N2logN = tempi_scipy[0] * (N_arr**2 * np.log(N_arr)) / (N_arr[0]**2 * np.log(N_arr[0]))
        
        ax.semilogy(N_arr, ref_N3, "--", color="steelblue", alpha=0.5, label="Riferimento Asintotico O(N³)")
        ax.semilogy(N_arr, ref_N2logN, "--", color="tomato", alpha=0.5, label="Riferimento Asintotico O(N²logN)")
        
        ax.set_xlabel("N  (Dimensione matrice N x N)")
        ax.set_ylabel("Tempo di esecuzione [s]  (Log)")
        ax.set_title("Benchmark di complessità DCT2")
        ax.legend(fontsize=9)
        ax.grid(True, which="both", linestyle="--", alpha=0.4)
        
        fig.tight_layout()
        
        self.bench_canvas = FigureCanvasTkAgg(fig, master=self.graph_frame)
        self.bench_canvas.draw()
        self.bench_canvas.get_tk_widget().pack(fill="both", expand=True, padx=5, pady=5)

# Aggiunta di import locale di time necessario per il thread worker
import time
