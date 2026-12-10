from Codigo import buscar_combinacao

arquivos = {
    "sem ruído": "musicas/In The End - Linkin Park.ogg",
    "com ruído": "busca/In The End - Linkin Park com ruído.ogg",
}

for nome, caminho in arquivos.items():
    print(f"\n##### {nome}")
    for c in ["A", "B", "C", "D"]:
        res = buscar_combinacao(caminho, c)
        pos = [r[0] for r in res].index("In The End") + 1
        print(f"--> {c}: 'In The End' ficou em {pos}º\n")