# Progetto 2 - Metodi del Calcolo Scientifico (AA 2025-2026)
## Compressione di immagini tramite la DCT2 e Benchmark Prestazionale

Questo progetto implementa un'applicazione grafica per studiare la compressione di immagini bitmap in toni di grigio tramite la Trasformata Discreta del Coseno bidimensionale (DCT2). L'applicazione consente inoltre di eseguire benchmark prestazionali per analizzare la complessità computazionale del calcolo "fatto in casa" rispetto all'implementazione fast di libreria (FFT).

### Struttura del Progetto
* `dct_logic.py`: Contiene tutte le funzioni matematiche e la logica di calcolo (DCT 1D naive, DCT 2D naive/matriciale, compressione a blocchi e verifica caso di test).
* `gui_app.py`: Interfaccia grafica modulare sviluppata in Tkinter.
* `main.py`: Punto d'ingresso per avviare l'applicazione.
* `data/`: Cartella contenente immagini `.bmp` di esempio da testare.
* `requirements.txt`: Elenco delle dipendenze necessarie.

### Requisiti
Per eseguire il programma è consigliato installare le dipendenze elencate in `requirements.txt`:
```bash
pip install -r requirements.txt
```

### Come Eseguire
Per avviare l'applicazione grafica con le schede di Compressione e Benchmark, eseguire:
```bash
python main.py
```

### Funzionalità dell'Applicazione
1. **Scheda 1 - Compressione Immagine**:
   * Consente di selezionare un'immagine `.bmp` da elaborare.
   * Consente di regolare la dimensione del blocco \(F\) e la soglia di taglio \(d\) (con validazione del range \(0 \le d \le 2F-2\)).
   * Applica la DCT2, rimuove le frequenze oltre la soglia, applica la IDCT2 e ricompone l'immagine.
   * Mostra il confronto affiancato tra immagine originale e compressa, la mappa dell'errore (con MSE) e la maschera DCT utilizzata.
   * Permette il salvataggio dell'immagine ricostruita.

2. **Scheda 2 - Benchmark & Verifica**:
   * Esegue la verifica numerica del caso di test \(8 \times 8\) descritto nella consegna ministeriale.
   * Esegue un benchmark prestazionale su matrici di dimensione crescente \(N \times N\) e plotta in scala semilogaritmica i tempi di esecuzione dell'algoritmo fatto in casa rispetto all'algoritmo veloce della libreria.
