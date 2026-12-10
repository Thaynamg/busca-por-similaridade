from Codigo import conectar

K = 10
COMBO = "A"

SQL_MATRIZ = f"""
    SELECT q.genero AS consulta, viz.genero AS vizinha, COUNT(*) AS n
    FROM vetores_teste q
    CROSS JOIN LATERAL (
        SELECT v.genero
        FROM vetores_teste v
        WHERE v.combo = q.combo AND v.idx <> q.idx
        ORDER BY v.zscore <=> q.zscore
        LIMIT {K}
    ) viz
    WHERE q.combo = %s
    GROUP BY q.genero, viz.genero
    ORDER BY q.genero, viz.genero
"""

# cada música vota o gênero pela maioria das K vizinhas; em empate, vale o gênero da vizinha mais próxima
SQL_VOTACAO = f"""
    WITH viz AS (
        SELECT q.idx, q.genero AS genero_real, v.genero AS genero_viz, v.rk
        FROM vetores_teste q
        CROSS JOIN LATERAL (
            SELECT v2.genero,
                   ROW_NUMBER() OVER (ORDER BY v2.zscore <=> q.zscore) AS rk
            FROM vetores_teste v2
            WHERE v2.combo = q.combo AND v2.idx <> q.idx
            ORDER BY v2.zscore <=> q.zscore
            LIMIT {K}
        ) v
        WHERE q.combo = %s
    ),
    votos AS (
        SELECT idx, genero_real, genero_viz,
               ROW_NUMBER() OVER (PARTITION BY idx ORDER BY COUNT(*) DESC, MIN(rk)) AS pos
        FROM viz
        GROUP BY idx, genero_real, genero_viz
    )
    SELECT genero_real,
           SUM((genero_viz = genero_real)::int) AS acertos,
           COUNT(*) AS total
    FROM votos
    WHERE pos = 1
    GROUP BY genero_real
    ORDER BY genero_real
"""

conn = conectar()
cur = conn.cursor()

cur.execute(SQL_MATRIZ, (COMBO,))
linhas = cur.fetchall()
generos = sorted({r[0] for r in linhas})
mat = {g: {h: 0 for h in generos} for g in generos}
for consulta, vizinha, n in linhas:
    mat[consulta][vizinha] = n

print(f"Matriz por gênero (combinação {COMBO}, cosseno, z-score, k = {K}) - calculada no SGBD\n")
print(f"{'consulta':<10}" + "".join(f"{g:>8}" for g in generos) + "   precisão")
for g in generos:
    tot = sum(mat[g].values())
    print(f"{g:<10}" + "".join(f"{mat[g][h]:>8}" for h in generos) + f"   {mat[g][g] / tot:.2f}")

cur.execute(SQL_VOTACAO, (COMBO,))
print("\nGênero estimado por votação das vizinhas (calculado no SGBD)\n")
total_ac = total = 0
for genero, acertos, n in cur.fetchall():
    print(f"{genero:<6} {acertos}/{n}  {acertos / n:.2f}")
    total_ac += acertos
    total += n
print(f"TOTAL  {total_ac}/{total}  {total_ac / total:.2f}")

cur.close()
conn.close()