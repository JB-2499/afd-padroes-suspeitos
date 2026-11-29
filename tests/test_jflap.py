"""Valida o arquivo do JFLAP contra o AFD do codigo (issue #9, T09).

Le diagramas/afd_exemplo.jff como o JFLAP leria (estados, estado inicial,
estados finais, transicoes) e simula o automato. O resultado precisa ser o
mesmo do DFA do projeto: mesmo estado final e mesma aceitacao.
"""
import importlib.util
import itertools
import random
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

DIAGRAMAS = Path(__file__).resolve().parent.parent / "diagramas"
ARQUIVO_JFF = DIAGRAMAS / "afd_exemplo.jff"
ARQUIVO_TABELA = DIAGRAMAS / "entradas_jflap.md"

_spec = importlib.util.spec_from_file_location("gerar_jflap", DIAGRAMAS / "gerar_jflap.py")
gerador = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gerador)

LETRAS = [chr(b) for b in gerador.alfabeto()]


class SimuladorJFF:
    """Simulador minimo de um AFD salvo pelo JFLAP (.jff)."""

    def __init__(self, texto: str):
        auto = ET.fromstring(texto).find("automaton")
        self.inicial = None
        self.finais = set()
        self.delta = {}
        for est in auto.findall("state"):
            id_ = int(est.get("id"))
            if est.find("initial") is not None:
                self.inicial = id_
            if est.find("final") is not None:
                self.finais.add(id_)
        for tr in auto.findall("transition"):
            chave = (int(tr.find("from").text), tr.find("read").text)
            assert chave not in self.delta, f"transicao repetida: {chave}"
            self.delta[chave] = int(tr.find("to").text)

    def executar(self, texto: str) -> int:
        """Retorna o estado em que a entrada termina."""
        q = self.inicial
        for c in texto:
            q = self.delta[(q, c)]
        return q


@pytest.fixture(scope="module")
def dfa():
    return gerador.montar_dfa()


@pytest.fixture(scope="module")
def jff():
    return SimuladorJFF(ARQUIVO_JFF.read_text(encoding="utf-8"))


def test_arquivos_gerados_estao_atualizados(dfa):
    """O .jff e a tabela versionados devem ser exatamente o que o gerador produz."""
    assert ARQUIVO_JFF.read_text(encoding="utf-8") == gerador.gerar_jff(dfa)
    assert ARQUIVO_TABELA.read_text(encoding="utf-8") == gerador.tabela_entradas(dfa)


def test_estrutura_do_jff(dfa, jff):
    assert jff.inicial == 0
    assert jff.finais == set(gerador.finais(dfa))
    # AFD total sobre o alfabeto reduzido: uma transicao por (estado, simbolo)
    assert len(jff.delta) == dfa.num_states * len(LETRAS)


def test_entradas_da_tabela(dfa, jff):
    for texto in gerador.ENTRADAS:
        assert jff.executar(texto) == _estado_final(dfa, texto)


def test_todas_as_entradas_ate_tamanho_6(dfa, jff):
    for n in range(0, 7):
        for tupla in itertools.product(LETRAS, repeat=n):
            texto = "".join(tupla)
            q = jff.executar(texto)
            assert q == _estado_final(dfa, texto), texto
            assert (q in jff.finais) == bool(dfa.out[_estado_final(dfa, texto)]), texto


def test_aceitacao_equivale_a_terminar_com_padrao(dfa, jff):
    """JFLAP aceita exatamente as entradas que terminam com algum padrao."""
    padroes = [p.decode() for p in gerador.PADROES.values()]
    rng = random.Random(9)
    for _ in range(2000):
        texto = "".join(rng.choice(LETRAS) for _ in range(rng.randint(0, 15)))
        esperado = any(texto.endswith(p) for p in padroes)
        assert (jff.executar(texto) in jff.finais) == esperado, texto


def _estado_final(dfa, texto: str) -> int:
    q = 0
    for b in texto.encode():
        q = dfa.delta[q][b]
    return q
