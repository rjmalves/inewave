import math
import re
from typing import IO, Any, Optional

from cfinterface.components.block import Block

COLUNA_VALOR = 32
LARGURA_VALOR = 7


def le_valor(linha: str) -> Optional[float]:
    """
    Lê o valor de uma linha de micropenalidade, ou None quando o campo
    não tem um número finito.
    """
    try:
        valor = float(linha[COLUNA_VALOR : COLUNA_VALOR + LARGURA_VALOR])
    except ValueError:
        return None
    return valor if math.isfinite(valor) else None


def formata_valor(valor: float) -> str:
    """
    Formata um valor nas 7 colunas do campo, sem o zero antes do ponto,
    como no arquivo de exemplo, com o maior número de casas decimais que
    couber.
    """
    if math.isfinite(valor):
        for casas in range(LARGURA_VALOR - 1, -1, -1):
            texto = f"{valor:.{casas}f}" + ("." if casas == 0 else "")
            texto = re.sub(r"^(-?)0\.", r"\1.", texto)
            if len(texto) <= LARGURA_VALOR:
                return texto.rjust(LARGURA_VALOR)
    raise ValueError(
        f"O valor {valor} não cabe nas {LARGURA_VALOR} colunas do campo"
    )


class BlocoMicropenalidade(Block):
    """
    Bloco base de uma linha do arquivo `micropenalidades.dat`, com o
    rótulo nas colunas 1 a 32 e o valor, em $/MWh, nas colunas 33 a 39.

    A linha lida é guardada e escrita como foi lida enquanto o valor não
    muda. Quando o valor muda, só as colunas do valor são reescritas.
    """

    __slots__ = ["__linha"]

    ROTULO = ""
    END_PATTERN = ""

    def __init__(
        self,
        previous: Optional[Any] = None,
        next: Optional[Any] = None,
        data: Optional[Any] = None,
    ) -> None:
        super().__init__(previous, next, data)
        self.__linha = ""

    def __eq__(self, o: object) -> bool:
        if type(o) is not type(self):
            return False
        return bool(self.data == o.data)

    def read(self, file: IO[Any], *args: Any, **kwargs: Any) -> bool:
        self.__linha = file.readline()
        self.data = le_valor(self.__linha)
        return True

    def write(self, file: IO[Any], *args: Any, **kwargs: Any) -> bool:
        file.write(self.__linha_escrita())
        return True

    def termina_linha(self) -> None:
        """
        Acrescenta a quebra de linha que falta quando a linha lida era a
        última do arquivo, para que outra linha possa ser escrita depois
        dela.
        """
        if self.__linha and not self.__linha.endswith("\n"):
            self.__linha += "\n"

    def __linha_escrita(self) -> str:
        valor: Optional[float] = self.data
        if valor is None or valor == le_valor(self.__linha):
            return self.__linha
        if not self.__linha:
            return self.ROTULO.ljust(COLUNA_VALOR) + formata_valor(valor) + "\n"
        corpo = self.__linha.rstrip("\r\n")
        fim = self.__linha[len(corpo) :]
        return (
            corpo[:COLUNA_VALOR].ljust(COLUNA_VALOR)
            + formata_valor(valor)
            + corpo[COLUNA_VALOR + LARGURA_VALOR :]
            + fim
        )

    @property
    def valor(self) -> Optional[float]:
        """
        O valor da micropenalidade, em $/MWh.

        :return: O valor lido, ou None quando o campo não tem um número
        :rtype: float | None
        """
        return self.data

    @valor.setter
    def valor(self, v: float) -> None:
        formata_valor(v)
        self.data = v


class BlocoIntercambio(BlocoMicropenalidade):
    """
    Micropenalidade de intercâmbio.
    """

    __slots__: list[str] = []

    ROTULO = "INTERCAMBIO"
    BEGIN_PATTERN = "^" + re.escape(ROTULO)


class BlocoVertimentoFioDagua(BlocoMicropenalidade):
    """
    Micropenalidade de vertimento das usinas a fio d'água.
    """

    __slots__: list[str] = []

    ROTULO = "VERTIMENTO FIO DAGUA"
    BEGIN_PATTERN = "^" + re.escape(ROTULO)


class BlocoVertimentoControlavel(BlocoMicropenalidade):
    """
    Micropenalidade de vertimento das usinas com reservatório.
    """

    __slots__: list[str] = []

    ROTULO = "VERTIMENTO CONTROLAVEL"
    BEGIN_PATTERN = "^" + re.escape(ROTULO)


class BlocoVertimentoPeriodosIndividualizados(BlocoMicropenalidade):
    """
    Micropenalidade de vertimento nos períodos individualizados.
    """

    __slots__: list[str] = []

    ROTULO = "VERTIMENTO EM PERIODOS INDIV."
    BEGIN_PATTERN = "^" + re.escape(ROTULO)


class BlocoTurbinamentoPeriodosIndividualizados(BlocoMicropenalidade):
    """
    Micropenalidade de turbinamento nos períodos individualizados.

    O rótulo é escrito `TURBINMENTO` no arquivo de exemplo; a grafia
    `TURBINAMENTO` também é reconhecida.
    """

    __slots__: list[str] = []

    ROTULO = "TURBINMENTO EM PERIODOS INDIV."
    BEGIN_PATTERN = r"^TURBINA?MENTO EM PERIODOS INDIV\."


class BlocoCorteGeracaoEolica(BlocoMicropenalidade):
    """
    Micropenalidade de corte de geração eólica.
    """

    __slots__: list[str] = []

    ROTULO = "CORTE DE GERACAO EOLICA"
    BEGIN_PATTERN = "^" + re.escape(ROTULO)


class BlocoExcessoEnergia(BlocoMicropenalidade):
    """
    Micropenalidade de excesso de energia.
    """

    __slots__: list[str] = []

    ROTULO = "EXCESSO DE ENERGIA"
    BEGIN_PATTERN = "^" + re.escape(ROTULO)


class BlocoVolumeDesviadoCanalDesvio(BlocoMicropenalidade):
    """
    Micropenalidade do volume desviado pelos canais de desvio.
    """

    __slots__: list[str] = []

    ROTULO = "VOLUME DESV. CANAL DE DESVIO"
    BEGIN_PATTERN = "^" + re.escape(ROTULO)
