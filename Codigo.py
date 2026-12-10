import librosa
import numpy as np
import psycopg2
import os


# CONEXÃO COM O BANCO

def conectar():
    conn = psycopg2.connect(
        host="localhost",
        database="musicas",
        user="postgres",
        password=os.environ["DB_PASSWORD"],
    )
    return conn


# CRIAR AS NOVAS COLUNAS NO BANCO

def criar_colunas():
    conn = conectar()
    cur = conn.cursor()
    query = """
        ALTER TABLE musicas
        ADD COLUMN IF NOT EXISTS flux FLOAT,
        ADD COLUMN IF NOT EXISTS bandwidth FLOAT;
    """
    cur.execute(query)
    conn.commit()
    cur.close()
    conn.close()
    print("Colunas criadas com sucesso!")

# EXTRAIR CARACTERÍSTICAS DE UM ÁUDIO
# Retorna cada característica separada

def extrair_features(audio_path):
    y, sr = librosa.load(audio_path, mono=True, duration=30)

    mfcc = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=20)
    mfcc_mean = np.mean(mfcc, axis=1)

    chroma = librosa.feature.chroma_stft(y=y, sr=sr)
    chroma_mean = float(np.mean(chroma))

    spec_cent = librosa.feature.spectral_centroid(y=y, sr=sr)
    spec_cent_mean = float(np.mean(spec_cent))

    rolloff = librosa.feature.spectral_rolloff(y=y, sr=sr)
    rolloff_mean = float(np.mean(rolloff))

    zcr = librosa.feature.zero_crossing_rate(y)
    zcr_mean = float(np.mean(zcr))

    # Flux: usa onset_strength do librosa (mede variação espectral entre frames)
    flux = librosa.onset.onset_strength(y=y, sr=sr)
    flux_mean = float(np.mean(flux))

    # Bandwidth: dispersão espectral em torno do centroide
    bandwidth = librosa.feature.spectral_bandwidth(y=y, sr=sr)
    bandwidth_mean = float(np.mean(bandwidth))

    features_completo = np.hstack([
        mfcc_mean, chroma_mean, spec_cent_mean, rolloff_mean, zcr_mean
    ])

    return {
        "features": features_completo,
        "mfcc": mfcc_mean,
        "chroma": chroma_mean,
        "spec_centroid": spec_cent_mean,
        "rolloff": rolloff_mean,
        "zcr": zcr_mean,
        "flux": flux_mean,
        "bandwidth": bandwidth_mean
    }


# SALVAR MÚSICA NO BANCO (novas inserções)

def salvar_musica(audio_path, titulo, artista, genero):
    f = extrair_features(audio_path)

    conn = conectar()
    cur = conn.cursor()

    vetor_features = "[" + ",".join(map(str, f["features"].tolist())) + "]"
    vetor_mfcc = "[" + ",".join(map(str, f["mfcc"].tolist())) + "]"

    query = """
        INSERT INTO musicas (titulo, artista, genero, features, mfcc, chroma, spec_centroid, rolloff, zcr, flux, bandwidth)
        VALUES (%s, %s, %s, %s::vector, %s::vector, %s, %s, %s, %s, %s, %s)
    """
    cur.execute(query, (
        titulo, artista, genero,
        vetor_features, vetor_mfcc,
        f["chroma"], f["spec_centroid"], f["rolloff"], f["zcr"],
        f["flux"], f["bandwidth"]
    ))
    conn.commit()
    cur.close()
    conn.close()
    print(f"{titulo} salva com sucesso!")

# ATUALIZAR MÚSICAS JÁ EXISTENTES NO BANCO
# Use para preencher as novas colunas das
# músicas que já foram inseridas antes

def atualizar_musica(audio_path, titulo, genero):
    f = extrair_features(audio_path)
    conn = conectar()
    cur = conn.cursor()

    vetor_mfcc = "[" + ",".join(map(str, f["mfcc"].tolist())) + "]"

    query = """
        UPDATE musicas
        SET mfcc = %s::vector,
            chroma = %s,
            spec_centroid = %s,
            rolloff = %s,
            zcr = %s,
            genero = %s,
            flux = %s,
            bandwidth = %s
        WHERE titulo = %s
    """
    cur.execute(query, (
        vetor_mfcc, f["chroma"], f["spec_centroid"], f["rolloff"], f["zcr"],
        genero, f["flux"], f["bandwidth"],
        titulo
    ))
    conn.commit()
    cur.close()
    conn.close()
    print(f"{titulo} atualizada!")


# BUSCAR MÚSICAS SEMELHANTES

def buscar_musicas(audio_path):
    f = extrair_features(audio_path)

    conn = conectar()
    cur = conn.cursor()

    vetor = "[" + ",".join(map(str, f["features"].tolist())) + "]"

    query = """
        SELECT titulo, artista, (features <-> %s::vector) AS distancia
        FROM musicas
        ORDER BY distancia
        LIMIT 5;
    """
    cur.execute(query, (vetor,))
    resultados = cur.fetchall()

    print("\nMúsicas mais semelhantes:\n")
    for r in resultados:
        print(f"{r[0]} - {r[1]} (distância: {r[2]:.4f})")

    cur.close()
    conn.close()


# VISUALIZAR TODAS AS MÚSICAS E CARACTERÍSTICAS
def ver_musicas():
    conn = conectar()
    cur = conn.cursor()

    query = """
        SELECT titulo, artista, chroma, spec_centroid, rolloff, zcr
        FROM musicas;
    """
    cur.execute(query)
    resultados = cur.fetchall()

    print(f"\n{'Titulo':<15} {'Artista':<15} {'Chroma':<10} {'Spec.Cent':<12} {'Rolloff':<12} {'ZCR':<10}")
    print("-" * 75)
    for r in resultados:
        print(f"{r[0]:<15} {r[1]:<15} {r[2]:<10.4f} {r[3]:<12.2f} {r[4]:<12.2f} {r[5]:<10.6f}")

    cur.close()
    conn.close()

# BUSCA POR COMBINAÇÃO ESPECÍFICA DE FEATURES

COMBINACOES = {
    "A": ["mfcc", "chroma", "flux"],
    "B": ["mfcc", "chroma", "spec_centroid"],
    "C": ["mfcc", "flux"],
    "D": ["mfcc", "chroma", "flux", "spec_centroid", "bandwidth"],
}

def montar_vetor(row_dict, colunas):
    partes = []
    for c in colunas:
        valor = row_dict[c]
        if isinstance(valor, (list, np.ndarray)):
            partes.extend(valor)
        else:
            partes.append(valor)
    return np.array(partes, dtype=float)

def buscar_combinacao(audio_path, combinacao):
    colunas = COMBINACOES[combinacao]
    f_query = extrair_features(audio_path)
    vetor_query = montar_vetor(f_query, colunas)

    conn = conectar()
    cur = conn.cursor()
    cur.execute("""
        SELECT titulo, artista, genero, mfcc, chroma, spec_centroid, rolloff, zcr, flux, bandwidth
        FROM musicas
    """)
    linhas = cur.fetchall()
    cur.close()
    conn.close()

    resultados = []
    for r in linhas:
        row_dict = {
            "mfcc": list(map(float, r[3][1:-1].split(","))) if isinstance(r[3], str) else list(r[3]),
            "chroma": r[4], "spec_centroid": r[5], "rolloff": r[6],
            "zcr": r[7], "flux": r[8], "bandwidth": r[9]
        }
        vetor_musica = montar_vetor(row_dict, colunas)
        distancia = np.linalg.norm(vetor_query - vetor_musica)
        resultados.append((r[0], r[1], r[2], distancia))

    resultados.sort(key=lambda x: x[3])

    print(f"\nBuscando: {audio_path}")
    print(f"Combinação {combinacao} — Top 5:\n")
    for titulo, artista, genero, dist in resultados[:5]:
        print(f"{titulo} - {artista} ({genero}) | distância: {dist:.4f}")

    return resultados
