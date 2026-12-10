import numpy as np
from collections import Counter
from avaliar import carregar, COMBOS, montar_vetor, K

musicas = carregar()
X = np.array([montar_vetor(m, COMBOS["A"]) for m in musicas])
sd = X.std(axis=0)
X = (X - X.mean(axis=0)) / np.where(sd == 0, 1, sd)
g = [m["genero"] for m in musicas]

certos, total = {}, {}
for i in range(len(X)):
    d = 1 - (X @ X[i]) / (np.linalg.norm(X, axis=1) * np.linalg.norm(X[i]))
    d[i] = np.inf
    voto = Counter(g[j] for j in np.argsort(d)[:K]).most_common(1)[0][0]
    total[g[i]] = total.get(g[i], 0) + 1
    certos[g[i]] = certos.get(g[i], 0) + (voto == g[i])

for gen in sorted(total):
    print(f"{gen:<6} {certos[gen]}/{total[gen]}  {certos[gen]/total[gen]:.2f}")
print(f"TOTAL  {sum(certos.values())}/{len(X)}  {sum(certos.values())/len(X):.2f}")