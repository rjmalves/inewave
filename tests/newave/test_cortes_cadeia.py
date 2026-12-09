"""
Testes da leitura da lista ligada dos cortes (`cortes.dat` e
`cortes-<estagio>.dat`) em arquivos sintéticos: aritmética de offsets acima
de 2 GiB, partição sem registro final, leitura além da cadeia e cadeias com
mais de 10000 cortes.

Os arquivos grandes são esparsos: ``truncate`` estende o arquivo sem gravar
os zeros, e só os registros da cadeia ocupam disco. Os testes que dependem
disso são pulados onde o sistema de arquivos não mantém o arquivo esparso.
"""

import io
import os
import struct
import sys
import tracemalloc
import warnings
from pathlib import Path
from typing import Any, Dict, Optional

import numpy as np
import pytest
from cfinterface.components.defaultsection import DefaultSection

from inewave.newave import Cortes, Cortese
from inewave.newave.modelos.cortes import SecaoDadosCortes

# Registro individualizado mínimo: 1 UHE, 1 submercado, 1 patamar, lag GNL 1
# e PAR(p) de ordem 1. n_coef = 2 + G + U * (2 + P) = 6, e o registro tem
# 16 B (int32[4]) + 6 * 8 B = 64 B.
RS = 64
DIMS: Dict[str, Any] = dict(
    codigos_uhes=[1],
    codigos_submercados=[1],
    ordem_maxima_parp=1,
    numero_patamares=1,
    lag_maximo_gnl=1,
)
DIMS_SECAO: Dict[str, Any] = dict(
    codigos_uhes=[1],
    codigos_submercados=[1],
    ordem_maxima_parp=1,
    numero_patamares_carga=1,
    lag_maximo_gnl=1,
)
# Registro final de uma partição: as datas no lugar dos inteiros e RHS nulo.
REGISTRO_FINAL = struct.pack("<4i", 1, 2020, 2, 2020) + bytes(RS - 16)
# O registro final é lido para reconhecer a partição: 16 B de inteiros e
# 8 B de RHS.
BYTES_REGISTRO_FINAL = 16 + 8
# A primeira passada conta os cortes lendo só o cabeçalho int32[4].
BYTES_CABECALHO = 16
# O pico de alocação da leitura de uma partição, em número de tabelas do
# tamanho da cadeia: as tabelas lidas e as cópias feitas ao montar o
# DataFrame somam 2,8. Antes, o restante do arquivo também era carregado e o
# pico chegava a 3,6.
LIMITE_PICO_TABELAS = 3


def registro(anterior: int, rhs: float, iteracao: int = 1) -> bytes:
    return struct.pack("<4i6d", anterior, iteracao, 1, 0, rhs, 0, 0, 0, 0, 0)


def escreve(path: Path, n_registros: int, registros: Dict[int, bytes]) -> None:
    """Arquivo de n_registros posições; registros = {índice 1-based: bytes}."""
    with open(path, "wb") as f:
        f.truncate(n_registros * RS)
        for i, r in registros.items():
            f.seek((i - 1) * RS)
            f.write(r)


def particao(n: int) -> bytes:
    """Partição com n cortes em cadeia sequencial e o registro final."""
    rng = np.random.default_rng(0)
    cortes = b"".join(
        struct.pack("<4i", j - 1, 1, 1, 0) + rng.standard_normal(6).tobytes()
        for j in range(1, n + 1)
    )
    return cortes + REGISTRO_FINAL


def consolidado(n: int) -> bytes:
    """Cadeia sequencial de n cortes, com iteracao_construcao = posição."""
    return b"".join(
        registro(j - 1, float(j), iteracao=j) for j in range(1, n + 1)
    )


def le(path: Path, **kwargs: Any) -> Cortes:
    return Cortes.read(str(path), tamanho_registro=RS, **DIMS, **kwargs)


@pytest.fixture(scope="module")
def esparso(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """
    Um diretório em que ``truncate`` gera arquivos esparsos. Uma sonda de
    64 MiB é conferida antes, para nunca gravar gigabytes de zeros.
    """
    if sys.platform == "win32" or not hasattr(os.stat_result, "st_blocks"):
        pytest.skip("o sistema não informa os blocos ocupados (st_blocks)")
    diretorio = tmp_path_factory.mktemp("esparso")
    sonda = diretorio / "sonda"
    with open(sonda, "wb") as f:
        f.truncate(64 * 2**20)
    blocos = os.stat(sonda).st_blocks
    sonda.unlink()
    if blocos * 512 >= 2**20:
        pytest.skip("o sistema de arquivos não mantém truncate esparso")
    return diretorio


def le_sem_avisos(path: Path, **kwargs: Any) -> Cortes:
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        return Cortes.read(str(path), **DIMS, **kwargs)


# --- 1. Aritmética de offsets acima de 2 GiB ---


@pytest.mark.parametrize(
    "tamanho_registro", [RS, np.int32(RS)], ids=["int", "int32"]
)
def test_arquivo_acima_de_2_gib_le_a_cadeia_sem_aviso(
    esparso: Path, tamanho_registro: int
) -> None:
    """
    2 GiB + 128 B: o tamanho do arquivo e os offsets dos últimos registros
    passam do int32. O ``np.int32`` é o que ``Cortesh`` retornava.
    """
    n = 2**31 // RS + 2
    path = esparso / "cortes.dat"
    escreve(path, n, {n: registro(n - 1, 1.0), n - 1: registro(0, 2.0)})
    try:
        df = le_sem_avisos(
            path, tamanho_registro=tamanho_registro, indice_ultimo_corte=n
        ).cortes
    finally:
        path.unlink()
    assert df["rhs"].tolist() == [1.0, 2.0]
    assert df["indice_corte"].tolist() == [2, 1]


def test_arquivo_entre_4_e_6_gib_le_os_registros_certos(esparso: Path) -> None:
    """
    Entre 4 e 6 GiB o offset do penúltimo registro calculado em int32 volta a
    ser positivo e aponta, sem erro, para o registro ``isca``.
    """
    n = 2**32 // RS + 11
    isca = ((n - 2) * RS) % 2**32 // RS + 1
    path = esparso / "cortes.dat"
    escreve(
        path,
        n,
        {
            n: registro(n - 1, 1.0),
            n - 1: registro(0, 2.0),
            isca: registro(0, 99.0),
        },
    )
    try:
        df = le_sem_avisos(
            path, tamanho_registro=RS, indice_ultimo_corte=n
        ).cortes
    finally:
        path.unlink()
    assert df["rhs"].tolist() == [1.0, 2.0]


def test_cortese_acima_de_2_gib_com_tamanho_estado_int32_valida_o_tamanho(
    esparso: Path,
) -> None:
    """O resto da divisão do tamanho do arquivo não estoura em int32."""
    path = esparso / "cortese.dat"
    with open(path, "wb") as f:
        f.truncate(2**31 + 1)
    try:
        with pytest.raises(ValueError, match="não é múltiplo"):
            Cortese.read(str(path), tamanho_estado=np.int32(76))
    finally:
        path.unlink()


# --- 2. por_estagio=True em arquivo sem registro final ---


def test_por_estagio_em_arquivo_sem_registro_final_levanta(
    tmp_path: Path,
) -> None:
    n = 1_000_000  # 64 MB aparentes; o último registro é um corte
    path = tmp_path / "cortes.dat"
    escreve(path, n, {n: registro(n - 1, 1.0), n - 1: registro(0, 2.0)})
    with pytest.raises(
        ValueError,
        match=(
            "não é uma partição por estágio.*por_estagio=False.*"
            "ultimo_registro_cortes_estagio"
        ),
    ):
        le(path, por_estagio=True)


# --- 3. Nada além da cadeia é lido ---


class ArquivoContado(io.BytesIO):
    """``BytesIO`` que conta os bytes entregues por ``read``."""

    def __init__(self, conteudo: bytes) -> None:
        super().__init__(conteudo)
        self.bytes_lidos = 0

    def read(self, n: Optional[int] = -1) -> bytes:
        dados = super().read(n)
        self.bytes_lidos += len(dados)
        return dados


# Consolidado com dois estágios intercalados: 6 -> 4 -> 2 e 5 -> 3 -> 1.
CONSOLIDADO_DOIS_ESTAGIOS = b"".join(
    registro(max(j - 2, 0), float(j)) for j in range(1, 7)
)


@pytest.mark.parametrize(
    "conteudo,kwargs,n_cortes",
    [
        (particao(10_000), dict(por_estagio=True), 10_000),
        (CONSOLIDADO_DOIS_ESTAGIOS, dict(indice_ultimo_corte=6), 3),
    ],
    ids=["particao", "consolidado"],
)
def test_le_so_os_registros_da_cadeia_e_termina_no_fim_do_arquivo(
    conteudo: bytes, kwargs: Dict[str, Any], n_cortes: int
) -> None:
    arquivo = ArquivoContado(conteudo)
    secao = SecaoDadosCortes()
    secao.read(arquivo, tamanho_registro=RS, **DIMS_SECAO, **kwargs)
    assert len(secao.data) == n_cortes
    assert arquivo.bytes_lidos == (
        n_cortes * RS + n_cortes * BYTES_CABECALHO + BYTES_REGISTRO_FINAL
    )
    assert arquivo.tell() == len(conteudo)


@pytest.mark.parametrize(
    "conteudo,kwargs,n_cortes",
    [
        (particao(10_000), dict(por_estagio=True), 10_000),
        (CONSOLIDADO_DOIS_ESTAGIOS, dict(indice_ultimo_corte=6), 3),
    ],
    ids=["particao", "consolidado"],
)
def test_restante_do_arquivo_nao_vira_defaultsection(
    tmp_path: Path,
    conteudo: bytes,
    kwargs: Dict[str, Any],
    n_cortes: int,
) -> None:
    path = tmp_path / "cortes.dat"
    path.write_bytes(conteudo)
    cortes = le(path, **kwargs)
    assert len(cortes.cortes) == n_cortes
    # O SectionData do cfinterface sempre começa por uma DefaultSection vazia.
    assert [s.data for s in cortes.data if isinstance(s, DefaultSection)] == [
        ""
    ]


# --- 4. Sem truncamento silencioso; tabela do tamanho da cadeia ---


def test_cadeia_com_mais_de_10000_cortes_e_lida_inteira(tmp_path: Path) -> None:
    n = 10_050
    path = tmp_path / "cortes.dat"
    path.write_bytes(consolidado(n))
    df = le_sem_avisos(path, tamanho_registro=RS, indice_ultimo_corte=n).cortes
    assert len(df) == n
    assert df["iteracao_construcao"].min() == 1
    assert df["indice_corte"].tolist() == list(range(n, 0, -1))


def test_limite_explicito_avisa_e_le_os_cortes_mais_novos(
    tmp_path: Path,
) -> None:
    n = 10_050
    path = tmp_path / "cortes.dat"
    path.write_bytes(consolidado(n))
    with pytest.warns(
        UserWarning, match="continua além de numero_total_cortes=10000"
    ):
        df = le(path, indice_ultimo_corte=n, numero_total_cortes=10_000).cortes
    assert len(df) == 10_000
    assert df["iteracao_construcao"].min() == 51
    assert df["indice_corte"].tolist() == list(range(10_000, 0, -1))


def test_limite_nao_segue_os_ponteiros_alem_dele(tmp_path: Path) -> None:
    """Um trecho de arquivo com o ponteiro do último corte fora dele."""
    path = tmp_path / "cortes.dat"
    path.write_bytes(registro(0, 1.0) + registro(999, 2.0))
    with pytest.warns(UserWarning, match="continua além"):
        df = le(path, indice_ultimo_corte=2, numero_total_cortes=1).cortes
    assert df["rhs"].tolist() == [2.0]
    with pytest.raises(ValueError, match="fora do arquivo"):
        le(path, indice_ultimo_corte=2)


def test_limite_igual_a_cadeia_nao_avisa(tmp_path: Path) -> None:
    path = tmp_path / "cortes.dat"
    path.write_bytes(consolidado(5))
    df = le_sem_avisos(
        path, tamanho_registro=RS, indice_ultimo_corte=5, numero_total_cortes=5
    ).cortes
    assert len(df) == 5


def test_limite_nao_positivo_levanta(tmp_path: Path) -> None:
    path = tmp_path / "cortes.dat"
    path.write_bytes(consolidado(5))
    with pytest.raises(ValueError, match="numero_total_cortes deve ser"):
        le(path, indice_ultimo_corte=5, numero_total_cortes=0)


def test_tamanho_registro_menor_que_o_cabecalho_levanta(
    tmp_path: Path,
) -> None:
    path = tmp_path / "cortes.dat"
    path.write_bytes(consolidado(1))
    with pytest.raises(ValueError, match="tamanho_registro inválido"):
        Cortes.read(
            str(path), tamanho_registro=16, indice_ultimo_corte=1, **DIMS
        )


def test_ciclo_de_ponteiros_levanta(tmp_path: Path) -> None:
    # 3 -> 2 -> 1 -> 2: os registros 1 e 2 apontam um para o outro.
    path = tmp_path / "cortes.dat"
    path.write_bytes(registro(2, 1.0) + registro(1, 2.0) + registro(2, 3.0))
    with pytest.raises(ValueError, match="Ciclo.*registro 3.*registro 2"):
        le(path, indice_ultimo_corte=3)


def test_pico_de_alocacao_na_particao_e_o_da_tabela_da_cadeia(
    tmp_path: Path,
) -> None:
    n = 10_000
    path = tmp_path / "cortes-002.dat"
    path.write_bytes(particao(n))
    tabela = n * RS  # int32[4] + float64[6] por corte
    tracemalloc.start()
    try:
        le(path, por_estagio=True)
        _, pico = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    assert pico < LIMITE_PICO_TABELAS * tabela
