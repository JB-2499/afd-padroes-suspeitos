"""Gera os arquivos para validar o AFD no JFLAP (issue #9, T09).

Uso (na raiz do projeto):  python diagramas/gerar_jflap.py

O AFD completo do projeto tem centenas de estados, grande demais para conferir
no JFLAP. Por isso a validacao usa um AFD pequeno, construido pela MESMA classe
DFA do projeto: o exemplo classico de Aho-Corasick {he, she, his, hers}
(10 estados, o mesmo do teste test_classico_aho_corasick).

Alfabeto reduzido: o JFLAP nao tem "qualquer outro simbolo", entao o automato
exportado so tem transicoes para os simbolos que aparecem nos padroes
(e, h, i, r, s). Teste no JFLAP apenas entradas formadas por essas letras.

Gera, na pasta diagramas/:
  afd_exemplo.jff            abrir no JFLAP (File > Open)
  afd_exemplo_completo.dot   diagrama com TODAS as transicoes (igual ao JFLAP)
  afd_exemplo_trie.dot       diagrama do projeto (arestas da trie + links de falha)
  *.png                      figuras renderizadas pelo Graphviz (se `dot` existir)
  entradas_jflap.md          tabela de entradas e resultados esperados
"""
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Tuple
from xml.sax.saxutils import escape

PASTA = Path(__file__).resolve().parent
sys.path.insert(0, str(PASTA.parent))

from afd.dfa import DFA  # noqa: E402

PADROES: Dict[str, bytes] = {"he": b"he", "she": b"she", "his": b"his", "hers": b"hers"}

# Entradas sugeridas para testar no JFLAP (so letras do alfabeto reduzido)
ENTRADAS = ["", "h", "he", "she", "his", "hers", "shers", "hishe", "sh", "hi",
            "hh", "herss", "sheers", "ssshe"]

ESPACO_X = 150
ESPACO_Y = 120


def montar_dfa() -> DFA:
    return DFA(PADROES)


def alfabeto() -> List[int]:
    return sorted({b for p in PADROES.values() for b in p})


def nome_estado(q: int) -> str:
    return f"q{q}"


def finais(dfa: DFA) -> List[int]:
    return [q for q in range(dfa.num_states) if dfa.out[q]]


def transicoes(dfa: DFA) -> List[Tuple[int, int, str]]:
    """(origem, destino, simbolo) para todo estado e simbolo do alfabeto reduzido."""
    return [(s, dfa.delta[s][b], chr(b))
            for s in range(dfa.num_states) for b in alfabeto()]


def posicoes(dfa: DFA) -> Dict[int, Tuple[int, int]]:
    """Posicao (x, y) de cada estado: coluna = profundidade na trie."""
    por_nivel: Dict[int, int] = {}
    pos = {}
    for q in range(dfa.num_states):
        d = dfa.depth[q]
        linha = por_nivel.get(d, 0)
        por_nivel[d] = linha + 1
        pos[q] = (60 + d * ESPACO_X, 60 + linha * ESPACO_Y)
    return pos


def gerar_jff(dfa: DFA) -> str:
    pos = posicoes(dfa)
    fin = set(finais(dfa))
    linhas = ['<?xml version="1.0" encoding="UTF-8" standalone="no"?>',
              "<structure>", "\t<type>fa</type>", "\t<automaton>"]
    for q in range(dfa.num_states):
        x, y = pos[q]
        linhas.append(f'\t\t<state id="{q}" name="{nome_estado(q)}">')
        linhas.append(f"\t\t\t<x>{x}.0</x>")
        linhas.append(f"\t\t\t<y>{y}.0</y>")
        if q == 0:
            linhas.append("\t\t\t<initial/>")
        if q in fin:
            linhas.append("\t\t\t<final/>")
            rotulo = ",".join(sorted(dfa.out[q]))
            linhas.append(f"\t\t\t<label>{escape(rotulo)}</label>")
        linhas.append("\t\t</state>")
    for origem, destino, simbolo in transicoes(dfa):
        linhas.append("\t\t<transition>")
        linhas.append(f"\t\t\t<from>{origem}</from>")
        linhas.append(f"\t\t\t<to>{destino}</to>")
        linhas.append(f"\t\t\t<read>{escape(simbolo)}</read>")
        linhas.append("\t\t</transition>")
    linhas += ["\t</automaton>", "</structure>", ""]
    return "\n".join(linhas)


def gerar_dot_completo(dfa: DFA) -> str:
    """Diagrama com todas as transicoes; arestas paralelas viram um rotulo 'a,b'."""
    juntas: Dict[Tuple[int, int], List[str]] = {}
    for origem, destino, simbolo in transicoes(dfa):
        juntas.setdefault((origem, destino), []).append(simbolo)
    linhas = ["digraph AFD_completo {", "  rankdir=LR;", "  node [shape=circle];",
              "  __start [shape=point];", "  __start -> q0;"]
    for q in finais(dfa):
        nomes = ",".join(sorted(dfa.out[q]))
        linhas.append(f'  q{q} [shape=doublecircle, xlabel="{nomes}"];')
    for (origem, destino), simbolos in sorted(juntas.items()):
        linhas.append(f'  q{origem} -> q{destino} [label="{",".join(simbolos)}"];')
    linhas.append("}")
    return "\n".join(linhas) + "\n"


def tabela_entradas(dfa: DFA) -> str:
    fin = set(finais(dfa))
    linhas = [
        "# Entradas para testar no JFLAP (issue #9, T09)",
        "",
        "Arquivo: `afd_exemplo.jff` (File > Open no JFLAP).",
        "Padrões: `he`, `she`, `his`, `hers`. Alfabeto reduzido: `e h i r s`.",
        "",
        "No JFLAP: *Input > Multiple Run* (ou *Step by State*) e compare com a tabela.",
        "Um estado é final quando algum padrão **termina** nele; por isso o JFLAP",
        "aceita a entrada se ela *termina* com um padrão. O `scanner` do projeto vai",
        "além e registra o achado sempre que o AFD **passa** por um estado final.",
        "",
        "| Entrada | Caminho | JFLAP deve | Padrões achados pelo código (offset do último byte) |",
        "|---|---|---|---|",
    ]
    for texto in ENTRADAS:
        q = 0
        caminho = [nome_estado(q)]
        for b in texto.encode():
            q = dfa.delta[q][b]
            caminho.append(nome_estado(q))
        resultado = "ACEITAR" if q in fin else "REJEITAR"
        achados = ", ".join(f"{n}@{o}" for n, o in dfa.scan_bytes(texto.encode())) or "-"
        mostrado = f"`{texto}`" if texto else "`ε` (vazia)"
        linhas.append(f"| {mostrado} | {' → '.join(caminho)} | {resultado} | {achados} |")
    return "\n".join(linhas) + "\n"


def renderizar(dot: Path) -> None:
    if not shutil.which("dot"):
        print(f"graphviz ausente: {dot.name} nao foi renderizado")
        return
    png = dot.with_suffix(".png")
    subprocess.run(["dot", "-Tpng", str(dot), "-o", str(png)], check=True)
    print(f"criado: {png.name}")


def main() -> None:
    dfa = montar_dfa()
    saidas = {
        "afd_exemplo.jff": gerar_jff(dfa),
        "afd_exemplo_completo.dot": gerar_dot_completo(dfa),
        "afd_exemplo_trie.dot": dfa.to_dot(show_fail=True) + "\n",
        "entradas_jflap.md": tabela_entradas(dfa),
    }
    for nome, conteudo in saidas.items():
        (PASTA / nome).write_text(conteudo, encoding="utf-8", newline="\n")
        print(f"criado: {nome}")
    renderizar(PASTA / "afd_exemplo_completo.dot")
    renderizar(PASTA / "afd_exemplo_trie.dot")
    print(f"AFD de exemplo: {dfa.num_states} estados, {len(finais(dfa))} finais")


if __name__ == "__main__":
    main()
