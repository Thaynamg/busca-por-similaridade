import numpy as np
from Codigo import conectar, COMBINACOES, montar_vetor

K = 10  # quantas vizinhas mais próximas olhar

COMBOS = dict(COMBINACOES)
COMBOS["MFCC"] = ["mfcc"]
COMBOS["TODAS"] = ["mfcc", "chroma", "spec_centroid", "rolloff", "zcr", "flux", "bandwidth"]

def carregar():
    conn = conectar()
    cur = conn.cursor()
    cur.execute("SELECT titulo, genero, mfcc, chroma, spec_centroid, rolloff, zcr, flux, bandwidth FROM musicas")
    rows = cur.fetchall()
    cur.close()
    conn.close()
    musicas = []
    for r in rows:
        mfcc = list(map(float, r[2][1:-1].split(","))) if isinstance(r[2], str) else list(r[2])
        musicas.append({"titulo": r[0], "genero": r[1], "mfcc": mfcc, "chroma": r[3],
                        "spec_centroid": r[4], "rolloff": r[5], "zcr": r[6],
                        "flux": r[7], "bandwidth": r[8]})
    return musicas

def precisao(musicas, colunas, normalizar, metrica, k=K):
    X = np.array([montar_vetor(m, colunas) for m in musicas])
    if normalizar:
        sd = X.std(axis=0)
        X = (X - X.mean(axis=0)) / np.where(sd == 0, 1, sd)
    generos = [m["genero"] for m in musicas]
    acertos = 0
    for i in range(len(X)):
        if metrica == "euclidiana":
            d = np.linalg.norm(X - X[i], axis=1)
        else:
            d = 1 - (X @ X[i]) / (np.linalg.norm(X, axis=1) * np.linalg.norm(X[i]))
        d[i] = np.inf  # ignora a própria música
        vizinhos = np.argsort(d)[:k]
        acertos += sum(generos[j] == generos[i] for j in vizinhos)
    return acertos / (len(X) * k)

if __name__ == "__main__":
    musicas = carregar()
    print(f"{len(musicas)} músicas carregadas (k = {K}, chute aleatório ≈ 0.33)\n")
    print(f"{'Combo':<8}{'Eucl.bruta':>12}{'Eucl.z':>10}{'Cos.bruta':>12}{'Cos.z':>10}")
    for nome, cols in COMBOS.items():
        print(f"{nome:<8}"
              f"{precisao(musicas, cols, False, 'euclidiana'):>12.2f}"
              f"{precisao(musicas, cols, True, 'euclidiana'):>10.2f}"
              f"{precisao(musicas, cols, False, 'cosseno'):>12.2f}"
              f"{precisao(musicas, cols, True, 'cosseno'):>10.2f}")