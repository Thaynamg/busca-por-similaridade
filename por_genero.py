import numpy as np
from avaliar import carregar, COMBOS, montar_vetor, K

musicas = carregar()
generos = sorted({m["genero"] for m in musicas})
X = np.array([montar_vetor(m, COMBOS["A"]) for m in musicas])
sd = X.std(axis=0)
X = (X - X.mean(axis=0)) / np.where(sd == 0, 1, sd)
g = [m["genero"] for m in musicas]

conf = {a: {b: 0 for b in generos} for a in generos}
for i in range(len(X)):
    d = 1 - (X @ X[i]) / (np.linalg.norm(X, axis=1) * np.linalg.norm(X[i]))
    d[i] = np.inf
    for j in np.argsort(d)[:K]:
        conf[g[i]][g[j]] += 1

print(f"{'consulta':<10}" + "".join(f"{b:>8}" for b in generos) + "   precisão")
for a in generos:
    tot = sum(conf[a].values())
    print(f"{a:<10}" + "".join(f"{conf[a][b]:>8}" for b in generos) + f"   {conf[a][a]/tot:.2f}")