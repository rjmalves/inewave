# Rotinas de testes associadas ao arquivo micropenalidades.dat do NEWAVE
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from inewave.newave import Micropenalidades
from tests.mocks.arquivos.micropenalidades import MockMicropenalidades
from tests.mocks.mock_open import mock_open

ARQ_TESTE = "./tests/mocks/arquivos/__init__.py"

AMOSTRA = "".join(MockMicropenalidades)
LINHAS = AMOSTRA.splitlines(keepends=True)

VALORES = {
    "intercambio": 0.000273,
    "vertimento_fio_dagua": 0.000300,
    "vertimento_controlavel": 0.000327,
    "vertimento_periodos_individualizados": 0.000300,
    "turbinamento_periodos_individualizados": 0.000333,
    "corte_geracao_eolica": 0.000344,
    "excesso_energia": 0.000355,
    "volume_desviado_canal_desvio": 0.0,
}


def _le(conteudo: str) -> Micropenalidades:
    m: MagicMock = mock_open(read_data=conteudo)
    with patch("builtins.open", m):
        return Micropenalidades.read(ARQ_TESTE)


def _escreve(arq: Micropenalidades) -> str:
    m: MagicMock = mock_open(read_data="")
    with patch("builtins.open", m):
        arq.write(ARQ_TESTE)
    return "".join(c.args[0] for c in m.return_value.write.mock_calls)


def test_atributos_encontrados_micropenalidades():
    arq = _le(AMOSTRA)
    for nome, valor in VALORES.items():
        assert getattr(arq, nome) == valor


def test_atributos_nao_encontrados_micropenalidades():
    arq = _le("")
    for nome in VALORES:
        assert getattr(arq, nome) is None


def test_leitura_escrita_micropenalidades_mantem_os_bytes():
    assert _escreve(_le(AMOSTRA)) == AMOSTRA


def test_linha_volume_desviado_ausente_le_none():
    conteudo = "".join(LINHAS[:-1])
    arq = _le(conteudo)
    assert arq.volume_desviado_canal_desvio is None
    assert arq.excesso_energia == 0.000355
    assert _escreve(arq) == conteudo


def test_turbinamento_com_a_grafia_correta():
    conteudo = AMOSTRA.replace(
        "TURBINMENTO EM PERIODOS INDIV. ", "TURBINAMENTO EM PERIODOS INDIV."
    )
    assert _le(conteudo).turbinamento_periodos_individualizados == 0.000333


@pytest.mark.parametrize("texto", ["       ", "   xxxx", "    nan"])
def test_valor_ilegivel_le_none(texto: str):
    conteudo = AMOSTRA.replace(".000273", texto)
    arq = _le(conteudo)
    assert arq.intercambio is None
    assert _escreve(arq) == conteudo


def test_linha_desconhecida_e_mantida_na_escrita():
    conteudo = "".join(
        LINHAS[:3] + ["LINHA DESCONHECIDA              .000999\n"] + LINHAS[3:]
    )
    arq = _le(conteudo)
    assert arq.vertimento_controlavel == 0.000327
    assert _escreve(arq) == conteudo


def test_linha_repetida_usa_a_primeira():
    conteudo = "".join(
        LINHAS[:2] + ["INTERCAMBIO                     .000999\n"] + LINHAS[2:]
    )
    assert _le(conteudo).intercambio == 0.000273


def test_arquivo_crlf_e_latin1_e_escrito_com_lf(tmp_path: Path):
    conteudo = AMOSTRA.replace("XX.XXXX", "XX.XXXX (pre\u00e7os)")
    entrada = tmp_path / "entrada.dat"
    entrada.write_bytes(conteudo.replace("\n", "\r\n").encode("latin-1"))
    arq = Micropenalidades.read(str(entrada))
    for nome, valor in VALORES.items():
        assert getattr(arq, nome) == valor
    saida = tmp_path / "saida.dat"
    arq.write(str(saida))
    assert saida.read_bytes() == conteudo.encode("latin-1")


def test_setter_altera_somente_o_valor():
    arq = _le(AMOSTRA)
    arq.intercambio = 0.0005
    assert arq.intercambio == 0.0005
    escrito = _escreve(arq)
    assert escrito == AMOSTRA.replace(".000273", ".000500")
    assert _le(escrito).intercambio == 0.0005


@pytest.mark.parametrize(
    "valor, texto",
    [
        (0.000273, ".000273"),
        (0.00012345, ".000123"),
        (0.0, ".000000"),
        (0.5, ".500000"),
        (1.25, "1.25000"),
        (123.0, "123.000"),
        (123456.0, "123456."),
        (-0.0003, "-.00030"),
    ],
)
def test_setter_escreve_o_valor_em_7_colunas(valor: float, texto: str):
    arq = _le(AMOSTRA)
    arq.excesso_energia = valor
    linha = _escreve(arq).splitlines()[7]
    assert linha == "EXCESSO DE ENERGIA".ljust(32) + texto


@pytest.mark.parametrize("valor", [12345678.0, float("nan"), float("inf")])
def test_setter_recusa_valor_que_nao_cabe_nas_7_colunas(valor: float):
    arq = _le(AMOSTRA)
    with pytest.raises(ValueError, match="7 colunas"):
        arq.intercambio = valor
    assert arq.intercambio == 0.000273


@pytest.mark.parametrize("ausente", range(1, 9))
def test_setter_de_linha_ausente_insere_na_ordem_do_arquivo(ausente: int):
    # A amostra não tem quebra de linha no fim; retirar a última linha
    # deixa a penúltima, que passa a ser a última, também sem quebra.
    linhas = list(LINHAS)
    del linhas[ausente]
    linhas[-1] = linhas[-1].rstrip("\n")
    arq = _le("".join(linhas))
    nome = list(VALORES)[ausente - 1]
    assert getattr(arq, nome) is None
    setattr(arq, nome, VALORES[nome])
    escrito = _escreve(arq)
    assert escrito.rstrip("\n") == AMOSTRA
    assert _le(escrito) == _le(AMOSTRA)


@pytest.mark.parametrize("conteudo", ["", LINHAS[0], LINHAS[0].rstrip("\n")])
def test_setter_em_arquivo_sem_linhas_de_valor_escreve_o_cabecalho(
    conteudo: str,
):
    arq = _le(conteudo)
    arq.intercambio = 0.000273
    assert _escreve(arq) == "".join(LINHAS[:2])


def test_eq_micropenalidades():
    assert _le(AMOSTRA) == _le(AMOSTRA)


def test_neq_micropenalidades():
    arq = _le(AMOSTRA)
    arq.intercambio = 0.0
    assert arq != _le(AMOSTRA)
