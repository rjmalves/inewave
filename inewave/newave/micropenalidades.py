from typing import Optional, Type

from cfinterface.components.block import Block
from cfinterface.components.defaultblock import DefaultBlock
from cfinterface.files.blockfile import BlockFile

from inewave.newave.modelos.micropenalidades import (
    BlocoIntercambio,
    BlocoVertimentoFioDagua,
    BlocoVertimentoControlavel,
    BlocoVertimentoPeriodosIndividualizados,
    BlocoTurbinamentoPeriodosIndividualizados,
    BlocoCorteGeracaoEolica,
    BlocoExcessoEnergia,
    BlocoVolumeDesviadoCanalDesvio,
    BlocoMicropenalidade,
)

_CABECALHO = "MICRO-PENALIDADES ($/MWh)       XX.XXXX\n"


def _termina_linha(bloco: Block) -> None:
    if isinstance(bloco, BlocoMicropenalidade):
        bloco.termina_linha()
    elif (
        isinstance(bloco, DefaultBlock)
        and bloco.data
        and not bloco.data.endswith("\n")
    ):
        bloco.data += "\n"


class Micropenalidades(BlockFile):
    """
    Armazena os dados de entrada do NEWAVE referentes às micropenalidades,
    em $/MWh, do arquivo `micropenalidades.dat`.

    O NEWAVE procura o arquivo por esse nome fixo no diretório do caso,
    sem que ele seja listado no `arquivos.dat`, a partir da versão
    31.2.1_ft. Na falta do arquivo, o NEWAVE avisa no `pmo.dat` que não
    o encontrou e usa valores padrão, que também ecoa no `pmo.dat`.

    O formato vem de um arquivo de exemplo, sem a definição do manual do
    NEWAVE: uma linha de cabeçalho e uma linha por micropenalidade, com o
    rótulo nas colunas 1 a 32 e o valor nas 7 colunas seguintes, a
    largura do `XX.XXXX` do cabeçalho. As linhas são identificadas pelo
    rótulo, e não pela posição. Uma linha com rótulo desconhecido é
    mantida na escrita, e o arquivo lido é escrito com os mesmos bytes
    enquanto nenhum valor muda.

    Um valor alterado é escrito sem o zero antes do ponto, como no
    exemplo, com o maior número de casas decimais que couber nas 7
    colunas. Alterar o valor de uma linha que não existe acrescenta a
    linha na ordem do exemplo.
    """

    BLOCKS = [
        BlocoIntercambio,
        BlocoVertimentoFioDagua,
        BlocoVertimentoControlavel,
        BlocoVertimentoPeriodosIndividualizados,
        BlocoTurbinamentoPeriodosIndividualizados,
        BlocoCorteGeracaoEolica,
        BlocoExcessoEnergia,
        BlocoVolumeDesviadoCanalDesvio,
    ]
    ENCODING = "iso-8859-1"

    def __valor(self, tipo: Type[BlocoMicropenalidade]) -> Optional[float]:
        bloco = next(self.data.of_type(tipo), None)
        return None if bloco is None else bloco.valor

    def __altera_valor(
        self, tipo: Type[BlocoMicropenalidade], valor: float
    ) -> None:
        bloco = next(self.data.of_type(tipo), None)
        if bloco is not None:
            bloco.valor = valor
            return
        novo = tipo()
        novo.valor = valor
        self.__insere(novo)

    def __insere(self, novo: BlocoMicropenalidade) -> None:
        ordem = self.BLOCKS.index(type(novo))
        anteriores = [b for b in self.data if type(b) in self.BLOCKS[:ordem]]
        if anteriores:
            ancora = anteriores[-1]
        else:
            seguinte = next(
                (b for b in self.data if type(b) in self.BLOCKS[ordem + 1 :]),
                None,
            )
            if seguinte is not None:
                self.data.add_before(seguinte, novo)
                return
            if len(self.data) == 1:
                self.data.append(DefaultBlock(data=_CABECALHO))
            ancora = self.data.last
        _termina_linha(ancora)
        self.data.add_after(ancora, novo)

    @property
    def intercambio(self) -> Optional[float]:
        """
        Micropenalidade de intercâmbio, em $/MWh (linha `INTERCAMBIO`).

        :return: O valor, ou None quando a linha não existe ou o campo
            não tem um número
        :rtype: float | None
        """
        return self.__valor(BlocoIntercambio)

    @intercambio.setter
    def intercambio(self, valor: float) -> None:
        self.__altera_valor(BlocoIntercambio, valor)

    @property
    def vertimento_fio_dagua(self) -> Optional[float]:
        """
        Micropenalidade de vertimento das usinas a fio d'água, em $/MWh (linha `VERTIMENTO FIO DAGUA`).

        :return: O valor, ou None quando a linha não existe ou o campo
            não tem um número
        :rtype: float | None
        """
        return self.__valor(BlocoVertimentoFioDagua)

    @vertimento_fio_dagua.setter
    def vertimento_fio_dagua(self, valor: float) -> None:
        self.__altera_valor(BlocoVertimentoFioDagua, valor)

    @property
    def vertimento_controlavel(self) -> Optional[float]:
        """
        Micropenalidade de vertimento das usinas com reservatório, em $/MWh (linha `VERTIMENTO CONTROLAVEL`).

        :return: O valor, ou None quando a linha não existe ou o campo
            não tem um número
        :rtype: float | None
        """
        return self.__valor(BlocoVertimentoControlavel)

    @vertimento_controlavel.setter
    def vertimento_controlavel(self, valor: float) -> None:
        self.__altera_valor(BlocoVertimentoControlavel, valor)

    @property
    def vertimento_periodos_individualizados(self) -> Optional[float]:
        """
        Micropenalidade de vertimento nos períodos individualizados, em $/MWh (linha `VERTIMENTO EM PERIODOS INDIV.`).

        :return: O valor, ou None quando a linha não existe ou o campo
            não tem um número
        :rtype: float | None
        """
        return self.__valor(BlocoVertimentoPeriodosIndividualizados)

    @vertimento_periodos_individualizados.setter
    def vertimento_periodos_individualizados(self, valor: float) -> None:
        self.__altera_valor(BlocoVertimentoPeriodosIndividualizados, valor)

    @property
    def turbinamento_periodos_individualizados(self) -> Optional[float]:
        """
        Micropenalidade de turbinamento nos períodos individualizados, em $/MWh (linha `TURBINMENTO EM PERIODOS INDIV.`).

        :return: O valor, ou None quando a linha não existe ou o campo
            não tem um número
        :rtype: float | None
        """
        return self.__valor(BlocoTurbinamentoPeriodosIndividualizados)

    @turbinamento_periodos_individualizados.setter
    def turbinamento_periodos_individualizados(self, valor: float) -> None:
        self.__altera_valor(BlocoTurbinamentoPeriodosIndividualizados, valor)

    @property
    def corte_geracao_eolica(self) -> Optional[float]:
        """
        Micropenalidade de corte de geração eólica, em $/MWh (linha `CORTE DE GERACAO EOLICA`).

        :return: O valor, ou None quando a linha não existe ou o campo
            não tem um número
        :rtype: float | None
        """
        return self.__valor(BlocoCorteGeracaoEolica)

    @corte_geracao_eolica.setter
    def corte_geracao_eolica(self, valor: float) -> None:
        self.__altera_valor(BlocoCorteGeracaoEolica, valor)

    @property
    def excesso_energia(self) -> Optional[float]:
        """
        Micropenalidade de excesso de energia, em $/MWh (linha `EXCESSO DE ENERGIA`).

        :return: O valor, ou None quando a linha não existe ou o campo
            não tem um número
        :rtype: float | None
        """
        return self.__valor(BlocoExcessoEnergia)

    @excesso_energia.setter
    def excesso_energia(self, valor: float) -> None:
        self.__altera_valor(BlocoExcessoEnergia, valor)

    @property
    def volume_desviado_canal_desvio(self) -> Optional[float]:
        """
        Micropenalidade do volume desviado pelos canais de desvio, em $/MWh (linha `VOLUME DESV. CANAL DE DESVIO`).

        :return: O valor, ou None quando a linha não existe ou o campo
            não tem um número
        :rtype: float | None
        """
        return self.__valor(BlocoVolumeDesviadoCanalDesvio)

    @volume_desviado_canal_desvio.setter
    def volume_desviado_canal_desvio(self, valor: float) -> None:
        self.__altera_valor(BlocoVolumeDesviadoCanalDesvio, valor)
