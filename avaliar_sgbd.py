import numpy as np
from Codigo import conectar, COMBINACOES, montar_vetor

K = 10

COMBOS = dict(COMBINACOES)
COMBOS["MFCC"] = ["mfcc"]
COMBOS["TODAS"] = ["mfcc", "chroma", "spec_centroid", "rolloff", "zcr", "flux", "bandwidth"]


def carregar(conn):
    cur = conn.cursor()
    cur.execute("SELECT titulo, genero, mfcc, chroma, spec_centroid, rolloff, zcr, flux, bandwidth FROM musicas")
    rows = cur.fetchall()
    cur.close()
    musicas = []
    for r in rows:
        mfcc = list(map(float, r[2][1:-1].split(","))) if isinstance(r[2], str) else list(r[2])
        musicas.append({"titulo": r[0], "genero": r[1], "mfcc": mfcc, "chroma": r[3],
                        "spec_centroid": r[4], "rolloff": r[5], "zcr": r[6],
                        "flux": r[7], "bandwidth": r[8]})
    return musicas


def vetor_sql(v):
    return "[" + ",".join(repr(float(x)) for x in v) + "]"


def preparar_vetores(conn, musicas):
    """Cria a tabela vetores_teste: um vetor bruto e um com z-score por música e combinação."""
    cur = conn.cursor()
    cur.execute("DROP TABLE IF EXISTS vetores_teste")
    cur.execute("""
        CREATE TABLE vetores_teste (
            idx    INTEGER,
            genero TEXT,
            combo  TEXT,
            bruto  VECTOR,
            zscore VECTOR
        )
    """)
    for nome, cols in COMBOS.items():
        X = np.array([montar_vetor(m, cols) for m in musicas])
        sd = X.std(axis=0)
        Z = (X - X.mean(axis=0)) / np.where(sd == 0, 1, sd)
        for i, m in enumerate(musicas):
            cur.execute(
                "INSERT INTO vetores_teste (idx, genero, combo, bruto, zscore) VALUES (%s, %s, %s, %s::vector, %s::vector)",
                (i, m["genero"], nome, vetor_sql(X[i]), vetor_sql(Z[i])),
            )
    conn.commit()
    cur.close()


def precisao_sgbd(conn, combo, coluna, operador, k=K):
    """Precisão média calculada inteiramente em SQL (vizinhos pelo operador do pgvector)."""
    assert coluna in ("bruto", "zscore") and operador in ("<->", "<=>")
    sql = f"""
        SELECT AVG(acertos::float / {k}) FROM (
            SELECT (SELECT COUNT(*) FROM (
                        SELECT v.genero
                        FROM vetores_teste v
                        WHERE v.combo = q.combo AND v.idx <> q.idx
                        ORDER BY v.{coluna} {operador} q.{coluna}
                        LIMIT {k}
                    ) viz
                    WHERE viz.genero = q.genero) AS acertos
            FROM vetores_teste q
            WHERE q.combo = %s
        ) t
    """
    cur = conn.cursor()
    cur.execute(sql, (combo,))
    valor = cur.fetchone()[0]
    cur.close()
    return float(valor)


if __name__ == "__main__":
    conn = conectar()
    musicas = carregar(conn)
    preparar_vetores(conn, musicas)
    print(f"{len(musicas)} músicas carregadas (comparação feita no SGBD, k = {K})\n")
    print(f"{'Combo':<8}{'Eucl.bruta':>12}{'Eucl.z':>10}{'Cos.bruta':>12}{'Cos.z':>10}")
    for nome in COMBOS:
        print(f"{nome:<8}"
              f"{precisao_sgbd(conn, nome, 'bruto', '<->'):>12.2f}"
              f"{precisao_sgbd(conn, nome, 'zscore', '<->'):>10.2f}"
              f"{precisao_sgbd(conn, nome, 'bruto', '<=>'):>12.2f}"
              f"{precisao_sgbd(conn, nome, 'zscore', '<=>'):>10.2f}")
    conn.close()