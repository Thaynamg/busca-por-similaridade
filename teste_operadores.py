import numpy as np
from Codigo import conectar

TITULO = "In The End"   # música usada como consulta

conn = conectar()
cur = conn.cursor()


def vizinhos_sql(operador):
    cur.execute(f"""
        SELECT m.titulo, m.genero, m.features {operador} q.features AS distancia
        FROM musicas m, (SELECT features FROM musicas WHERE titulo = %s) q
        WHERE m.titulo <> %s
        ORDER BY distancia
        LIMIT 5
    """, (TITULO, TITULO))
    return cur.fetchall()


cur.execute("SELECT titulo, features FROM musicas")
dados = []
for titulo, f in cur.fetchall():
    v = f if not isinstance(f, str) else [float(x) for x in f[1:-1].split(",")]
    dados.append((titulo, np.array(v, dtype=float)))
q = next(v for t, v in dados if t == TITULO)


def vizinhos_numpy(metrica):
    saida = []
    for t, v in dados:
        if t == TITULO:
            continue
        if metrica == "euclidiana":
            d = np.linalg.norm(v - q)
        else:
            d = 1 - (v @ q) / (np.linalg.norm(v) * np.linalg.norm(q))
        saida.append((t, d))
    saida.sort(key=lambda x: x[1])
    return saida[:5]


for operador, metrica in (("<->", "euclidiana"), ("<=>", "cosseno")):
    sql = vizinhos_sql(operador)
    npy = vizinhos_numpy(metrica)
    print(f"\n=== Consulta: {TITULO} | operador {operador} ({metrica}) ===")
    print(f"{'SGBD (pgvector)':<46}{'Python (NumPy)':<46}")
    for (t1, g1, d1), (t2, d2) in zip(sql, npy):
        print(f"{t1[:28]:<28}{d1:>16.4f}  {t2[:28]:<28}{d2:>16.4f}")
    print("Mesmas 5 músicas, na mesma ordem?", [r[0] for r in sql] == [r[0] for r in npy])

cur.close()
conn.close()