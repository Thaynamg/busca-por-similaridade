# Busca por similaridade de áudio

Código da minha Iniciação Científica na UFU (Engenharia da Computação), com orientação da Profa. Maria Camila Nardini Barioni.

A ideia é encontrar músicas parecidas com uma música de consulta. Eu extraio características do áudio com a librosa, guardo os vetores no PostgreSQL com a extensão pgvector e deixo o próprio banco calcular a distância, usando os operadores `<->` (euclidiana) e `<=>` (cosseno).

Os experimentos usam uma base de 90 músicas, 30 de POP, 30 de ROCK e 30 de JAZZ. Os áudios não estão no repositório.

## O que é extraído

Do áudio (30 segundos, mono) eu tiro MFCC (20 coeficientes), chroma, centroide espectral, rolloff, taxa de cruzamento por zero, fluxo espectral e largura de banda espectral. Cada um é calculado por quadro e depois eu uso a média. O fluxo espectral é aproximado com o `onset_strength` da librosa.

## Banco de dados

As músicas ficam na tabela `musicas`, com `id`, `titulo`, `artista`, `genero`, o vetor `features` (24 dimensões), o vetor `mfcc` (20 dimensões) e uma coluna para cada uma das outras características (`chroma`, `spec_centroid`, `rolloff`, `zcr`, `flux`, `bandwidth`).

## Para rodar

Precisa do PostgreSQL com o pgvector instalado. Depois:

```sql
CREATE DATABASE musicas;
\c musicas
CREATE EXTENSION vector;
```

```bash
pip install librosa numpy psycopg2-binary
export DB_PASSWORD="sua_senha"
```

A senha do banco não fica no código, o `conectar()` do `Codigo.py` lê ela da variável `DB_PASSWORD`. O resto da conexão (localhost, banco `musicas`, usuário `postgres`) está nessa mesma função.

## Arquivos

O `Codigo.py` tem a conexão, a extração das características, o cadastro das músicas e a busca. As músicas são cadastradas no `adicionar.py` e o `atualizar.py` e o `atualizar_todas.py` recalculam as características de quem já está no banco. O `buscar.py` faz a consulta.

Para avaliar, o `avaliar.py` calcula a precisão@10 com a similaridade feita em Python, e o `avaliar_sgbd.py` faz a mesma avaliação com a distância calculada dentro do PostgreSQL. O `por_genero.py` e o `por_genero_sgbd.py` fazem isso separado por gênero, e o `votacao.py` estima o gênero pelo voto dos 10 vizinhos mais próximos. O `teste_operadores.py` confere se os operadores do banco dão o mesmo resultado que o cálculo em Python.

Os outros são testes e scripts das primeiras etapas: `teste_ruido.py` (consulta com ruído), `teste_norm.py` (normalização), `diag_rock.py` (por que o ROCK ia pior), `criar.py`, `criar2.py` e `teste.py`.

## Limitações

O teste de ruído foi feito só em Python e com 15 músicas. A avaliação com 90 músicas eu repeti dentro do SGBD. Nos resultados, o que mais melhorou a precisão foi normalizar as características com z-score.
