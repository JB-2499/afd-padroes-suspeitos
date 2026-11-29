# AFD – Identificação de padrões suspeitos em arquivos

Ferramenta em linha de comando que usa um **Autômato Finito Determinístico** para
dizer se um arquivo é suspeito. Projeto da disciplina de Teoria da Computação.

## Uso

```bash
python -m afd arquivo.bat            # LIMPO (exit 0) / SUSPEITO (exit 1)
python -m afd arquivo.vbs -v         # lista os padrões encontrados
python -m afd --dot afd.dot --fail   # exporta o AFD p/ Graphviz
dot -Tpng afd.dot -o afd.png
pytest                               # roda os testes
```

## Como funciona

1. `signatures.py` define os padrões (bytes). Padrão **forte** (ex.: EICAR) basta
   sozinho; padrões **fracos** só marcam suspeito se ≥ 2 distintos aparecerem
   (reduz falsos positivos).
2. `dfa.py` constrói a trie de todos os padrões e, por BFS, completa a função de
   transição δ(q, a) para todo estado e símbolo (transições de retorno por
   sufixo). Resultado: AFD **total**, 1 transição por byte, tempo O(n).
   M = (Q, Σ={0..255}, δ, q0=0, F={q | out[q] ≠ ∅}).
3. `scanner.py` usa dois AFDs (case-sensitive e case-insensitive), lê o arquivo
   em blocos de 64 KB (o estado é mantido entre blocos) e dá o veredito.

## Estrutura

```
afd/            dfa.py  signatures.py  scanner.py  cli.py
tests/          test_afd.py
```

## Reprodução dos testes e medições (cada pessoa na sua máquina)

Os testes e as medições do artigo são feitos **por mais de uma pessoa, em máquinas
diferentes**, e depois cruzados. O procedimento é o mesmo para todos.

**1. Preparar o ambiente**

```bash
git clone https://github.com/caddu57/afd-padroes-suspeitos.git
cd afd-padroes-suspeitos
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

**2. Rodar testes e medições** (troque `seunome` pelo seu nome, em minúsculas)

```bash
git checkout develop && git pull
python bench.py --nome seunome --com-testes
```

O script (leva cerca de 10 a 30 segundos):
- roda a suíte `pytest` e registra quantos testes passaram;
- mede **estados × assinaturas** (assinaturas reais e 10 a 1000 padrões sintéticos);
- compara **AFN × AFD** (construção de subconjuntos × construção direta);
- mede **tempo × tamanho do arquivo** (1, 2, 4 e 8 MB), com a mediana de 5 repetições;
- registra os dados da máquina (SO, CPU, núcleos, RAM e versão do Python).

As entradas são geradas com **semente fixa** (`SEED = 2026`), então todo mundo mede
exatamente os mesmos dados. O resultado é salvo em `resultados/seunome.json`.

**3. Enviar o resultado**

```bash
git checkout -b resultados-seunome
git add resultados/seunome.json
git commit -m "Resultados de seunome"
git push -u origin resultados-seunome
```

Abra um PR para a `develop`.

**4. Cruzar os resultados** (com os arquivos de todos em `resultados/`)

```bash
python comparar.py
```

O comparador separa o que **deve ser igual** em todas as máquinas (número de estados,
deteccões e seus checksums) do que **varia com a máquina** (tempo e vazão). Se algo que
deveria ser igual divergir, o script avisa. Divergência costuma indicar versão de Python
diferente ou código desatualizado (`git pull` antes de rodar).

**5. Gerar os gráficos do artigo** (precisa do `matplotlib`: `pip install matplotlib`)

```bash
python graficos.py
```

Cria em `docs/graficos/`: estados × padrões, estados × assinaturas, tempo × tamanho
(uma linha por máquina), vazão, tempo de construção e AFN × AFD. Rode depois de
juntar os `resultados/*.json` de todos.

**Observação:** os tempos dependem da máquina e do Python; compare as tendências
(tempo cresce linearmente com o tamanho do arquivo), não os valores absolutos.

## Segurança

Não manipule malware real. Use o arquivo EICAR (inofensivo) e scripts simulados.
O antivírus pode apagar arquivos EICAR do disco; nos testes ele é montado em
memória.