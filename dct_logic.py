import numpy as np
from scipy.fft import dct, dctn, idctn
import time

def dct1d_naive(f: np.ndarray) -> np.ndarray:
    """
    Calcola la DCT-II 1D monodimensionale (ortonaomale) di un vettore f di lunghezza N.
    Usa la formula diretta di complessita' O(N^2).
    """
    N = len(f)
    k = np.arange(N)
    # Coefficiente di normalizzazione alpha
    alpha = np.sqrt(1.0 / N) * np.ones(N)
    alpha[1:] = np.sqrt(2.0 / N)
    
    # Calcolo tramite broadcasting per evitare cicli for in Python
    indices = np.arange(N)
    cos_term = np.cos(np.pi * k[:, np.newaxis] * (2 * indices + 1) / (2 * N))
    return alpha * np.sum(f * cos_term, axis=1)

def dct2d_loops(block: np.ndarray) -> np.ndarray:
    """
    Calcola la DCT 2D applicando la DCT 1D prima sulle righe e poi sulle colonne
    tramite cicli for. Complessita' O(N^3).
    """
    N = block.shape[0]
    temp = np.zeros((N, N))
    
    # DCT 1D sulle righe
    for i in range(N):
        temp[i, :] = dct1d_naive(block[i, :])
        
    result = np.zeros((N, N))
    # DCT 1D sulle colonne
    for j in range(N):
        result[:, j] = dct1d_naive(temp[:, j])
        
    return result

def get_dct_matrix(N: int) -> np.ndarray:
    """
    Crea la matrice di trasformazione DCT-II ortonormale D di dimensione N x N.
    """
    k = np.arange(N)[:, np.newaxis]
    n = np.arange(N)
    alpha = np.sqrt(1.0 / N) * np.ones((N, 1))
    alpha[1:] = np.sqrt(2.0 / N)
    D = alpha * np.cos(np.pi * k * (2 * n + 1) / (2 * N))
    return D

def dct2d_matrix(block: np.ndarray) -> np.ndarray:
    """
    Calcola la DCT 2D usando il prodotto matriciale C = D * X * D^T.
    Questo e' l'algoritmo O(N^3) fatto in casa ottimizzato tramite operazioni vettoriali.
    """
    N = block.shape[0]
    D = get_dct_matrix(N)
    return D @ block @ D.T

def idct2d_matrix(c: np.ndarray) -> np.ndarray:
    """
    Calcola la IDCT 2D inversa usando il prodotto matriciale X = D^T * C * D.
    """
    N = c.shape[0]
    D = get_dct_matrix(N)
    return D.T @ c @ D

def create_mask(F: int, d: int) -> np.ndarray:
    """
    Crea una maschera booleana F x F dove le posizioni (k, l) con k + l < d
    sono True (frequenze da mantenere) e le altre sono False.
    """
    k = np.arange(F)[:, np.newaxis]
    l = np.arange(F)
    return (k + l) < d

def compress_image(img_array: np.ndarray, F: int, d: int) -> tuple[np.ndarray, dict]:
    """
    Esegue la compressione dell'immagine bitmap:
    1. Ritaglia l'immagine in modo da renderla multipla di F.
    2. Suddivide in blocchi F x F.
    3. Per ciascun blocco:
       - Calcola la DCT2 con la libreria (scipy.fft.dctn con norm='ortho')
       - Elimina le frequenze con k + l >= d
       - Calcola la IDCT2 (scipy.fft.idctn con norm='ortho')
       - Arrotonda all'intero più vicino e limita i valori in [0, 255]
    4. Ricompone l'immagine.
    """
    H, W = img_array.shape
    
    # Scarta gli avanzi a destra e in basso
    H_new = H - (H % F)
    W_new = W - (W % F)
    img_cropped = img_array[:H_new, :W_new].astype(np.float64)
    
    n_vert = H_new // F
    n_horiz = W_new // F
    mask = create_mask(F, d)
    compressed = np.zeros((H_new, W_new), dtype=np.uint8)
    
    # Processa ogni blocco
    for i in range(n_vert):
        for j in range(n_horiz):
            r0, r1 = i * F, (i + 1) * F
            c0, c1 = j * F, (j + 1) * F
            block = img_cropped[r0:r1, c0:c1]
            
            # Applica DCT2 (libreria, norm='ortho')
            c = dctn(block, norm="ortho")
            # Azzera frequenze oltre la soglia
            c[~mask] = 0.0
            # Applica IDCT2
            reconstructed = idctn(c, norm="ortho")
            # Arrotonda e clip
            compressed[r0:r1, c0:c1] = np.clip(np.round(reconstructed), 0, 255).astype(np.uint8)
            
    stats = {
        "mask": mask,
        "kept_coeffs": int(np.sum(mask)),
        "total_coeffs": F * F,
        "original_shape": (H, W),
        "cropped_shape": (H_new, W_new)
    }
    return compressed, stats

def run_test_case() -> str:
    """
    Esegue la verifica numerica del caso di test 8x8 presente nella consegna.
    Ritorna una stringa con i dettagli del confronto e il responso.
    """
    block_8x8 = np.array([
        [231,  32, 233, 161,  24,  71, 140, 245],
        [247,  40, 248, 245, 124, 204,  36, 107],
        [234, 202, 245, 167,   9, 217, 239, 173],
        [193, 190, 100, 167,  43, 180,   8,  70],
        [ 11,  24, 210, 177,  81, 243,   8, 112],
        [ 97, 195, 203,  47, 125, 114, 165, 181],
        [193,  70, 174, 167,  41,  30, 127, 245],
        [ 87, 149,  57, 192,  65, 129, 178, 228]
    ], dtype=float)
    
    # 1. Verifica DCT 1D sulla prima riga
    first_row = block_8x8[0, :]
    attesa_1d = np.array([401.0, 6.6, 109.0, -112.0, 65.4, 121.0, 116.0, 28.8]) # approssimate a 1 cifra decimale
    calcolata_1d = dct1d_naive(first_row)
    
    # 2. Verifica DCT 2D sul blocco
    attesa_2d = np.array([
        [1.11e03,  4.40e01,  7.59e01, -1.38e02,  3.50e00,  1.22e02,  1.95e02, -1.01e02],
        [7.71e01,  1.14e02, -2.18e01,  4.13e01,  8.77e00,  9.90e01,  1.38e02,  1.09e01],
        [4.48e01, -6.27e01,  1.11e02, -7.63e01,  1.24e02,  9.55e01, -3.98e01,  5.85e01],
        [-6.99e01, -4.02e01, -2.34e01, -7.67e01,  2.66e01, -3.68e01,  6.61e01,  1.25e02],
        [-1.09e02, -4.33e01, -5.55e01,  8.17e00,  3.02e01, -2.86e01,  2.44e00, -9.41e01],
        [-5.38e00,  5.66e01,  1.73e02, -3.54e01,  3.23e01,  3.34e01, -5.81e01,  1.90e01],
        [7.88e01, -6.45e01,  1.18e02, -1.50e01, -1.37e02, -3.06e01, -1.05e02,  3.98e01],
        [1.97e01, -7.81e01,  9.72e-01, -7.23e01, -2.15e01,  8.13e01,  6.37e01,  5.90e00]
    ])
    
    calcolata_2d_loops = dct2d_loops(block_8x8)
    calcolata_2d_matrix = dct2d_matrix(block_8x8)
    
    # Calcolo degli errori massimi
    err_1d = np.max(np.abs(calcolata_1d - attesa_1d))
    # Consideriamo tolleranze piu' ampie dovute all'approssimazione del testo (es. 1.11e03 puo' deviare da 1111.3)
    err_2d_loops = np.max(np.abs(calcolata_2d_loops - attesa_2d))
    err_2d_matrix = np.max(np.abs(calcolata_2d_matrix - attesa_2d))
    
    diff_interne = np.max(np.abs(calcolata_2d_loops - calcolata_2d_matrix))
    
    out = []
    out.append("="*60)
    out.append("VERIFICA DEL CASO TEST 8x8")
    out.append("="*60)
    out.append("\n1. Consegna vs DCT 1D Naive (Prima riga del blocco):")
    out.append(f"  Vettore originale: {first_row.tolist()}")
    out.append(f"  Atteso (testo):    {[float(f'{x:.2f}') for x in attesa_1d]}")
    out.append(f"  Calcolato (mio):   {[float(f'{x:.2f}') for x in calcolata_1d]}")
    out.append(f"  Errore max vs testo (dovuto ad approssimazione): {err_1d:.4f}")
    
    out.append("\n2. Consegna vs DCT 2D (Valori d'angolo [0,0]):")
    out.append(f"  Atteso [0,0]:                   1110.0 (1.11e+03)")
    out.append(f"  Calcolato (cicli) [0,0]:        {calcolata_2d_loops[0,0]:.2f}")
    out.append(f"  Calcolato (matrici) [0,0]:      {calcolata_2d_matrix[0,0]:.2f}")
    
    out.append(f"\n3. Differenza massima interna tra dct2d a cicli e matriciale: {diff_interne:.2e}")
    
    # Soglia ragionevole per il confronto con i dati arrotondati del testo (massimo errore atteso < 15.0 per via dell'arrotondamento)
    if err_1d < 2.0 and err_2d_matrix < 15.0 and diff_interne < 1e-10:
        out.append("\nRISULTATO VERIFICA: SUPERATO (OK)")
    else:
        out.append("\nRISULTATO VERIFICA: ANOMALIA NELLO SCALING")
    out.append("="*60)
    
    return "\n".join(out)
