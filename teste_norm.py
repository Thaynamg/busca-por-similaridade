import numpy as np
from Codigo import conectar, extrair_features, montar_vetor, COMBINACOES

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
        musicas.append({"titulo": r[0], "mfcc": mfcc, "chroma": r[3],
                        "spec_centroid": r[4], "rolloff": r[5], "zcr": r[6],
                        "flux": r[7], "bandwidth": r[8]})
    return musicas

def posicao(consulta, musicas, colunas, normalizar, metrica):
    X = np.array([montar_vetor(m, colunas) for m in musicas])
    q = montar_vetor(consulta, colunas)
    if normalizar:
        mu = X.mean(axis=0)
        sd = np.where(X.std(axis=0) == 0, 1, X.std(axis=0))
        X = (X - mu) / sd
        q = (q - mu) / sd
    if metrica == "euclidiana":
        d = np.linalg.norm(X - q, axis=1)
    else:
        d = 1 - (X @ q) / (np.linalg.norm(X, axis=1) * np.linalg.norm(q))
    return [musicas[i]["titulo"] for i in np.argsort(d)]  # ranking completo

CONSULTAS = {
    "In The End": "busca/In The End - Linkin Park com ruído.ogg",
    "Take Five": "busca/Dave Brubeck - Take Five com ruído.ogg",
    "Starboy": "busca/The Weeknd - Starboy com ruído.ogg",
}

musicas = carregar()
for certo, caminho in CONSULTAS.items():
    consulta = extrair_features(caminho)
    print(f"\n### {certo}")
    print(f"{'Combo':<7}{'Eucl.bruta':>12}{'Eucl.z':>10}{'Cos.bruta':>12}{'Cos.z':>10}   1º (Eucl.z)")
    for nome, cols in COMBINACOES.items():
        def pos(norm, met):
            return posicao(consulta, musicas, cols, norm, met).index(certo) + 1
        primeiro = posicao(consulta, musicas, cols, True, "euclidiana")[0]
        print(f"{nome:<7}{pos(False, 'euclidiana'):>12}{pos(True, 'euclidiana'):>10}"
              f"{pos(False, 'cosseno'):>12}{pos(True, 'cosseno'):>10}   {primeiro}")