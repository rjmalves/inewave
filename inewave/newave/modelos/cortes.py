from cfinterface.components.section import Section
from typing import Any, IO, List, Optional, Tuple
import warnings
import numpy as np
import pandas as pd  # type: ignore[import-untyped]  # no pandas-stubs package

# Os quatro inteiros (int32) do início de cada registro.
_BYTES_CABECALHO = 4 * 4


class SecaoDadosCortes(Section):
    """
    Registro com os cortes da FCF.

    Suporta tanto o arquivo consolidado (`cortes.dat`, todos os estágios com
    índices GLOBAIS) quanto os arquivos particionados por estágio
    (`cortes-<estagio>.dat`, um estágio por arquivo com índices LOCAIS).

    Layout de um registro (``tamanho_registro`` bytes)::

        int32[4]   = [indice_proximo, iteracao_construcao,
                      indice_forward, iteracao_desativacao]
        float64[n] = [rhs, coeficientes...]  com n = (tamanho_registro - 16) / 8

    Onde ``indice_proximo`` é um ponteiro 1-based para o corte ANTERIOR na
    lista ligada (0 termina a cadeia) e ``n`` é o número de coeficientes.

    Para um estágio individualizado o bloco de coeficientes é::

        rhs · PIGTAD(G) · reservado(1, sempre 0.0) · PIVARM(U) · PIAFL(U·P) · PIMX_SAR(U)

    com ``G = n_submercados · n_patamares · lag_maximo_gnl``, ``U = n_uhes``
    (apenas UHEs NÃO-FICTÍCIAS — o registro não carrega as fictícias) e
    ``P = ordem_maxima_parp``, de forma que ``n == 2 + G + U · (2 + P)``.
    ``PIMX_SAR`` é sempre o último bloco (``U`` coeficientes); em casos híbridos
    o registro pode trazer coeficientes extras não-nomeados entre ``PIAFL`` e
    ``PIMX_SAR``, por isso o leitor ancora ``PIMX_SAR`` pelo FIM do registro.

    Para um estágio agregado em REE o bloco é (``R = n_rees``)::

        rhs · PIEARM(R) · PIH(R·P) · PIGTAD(G) · reservado(1) · PIMX_SAR(R)

    Sobre os arquivos particionados: o cabeçalho (`cortesh.dat`) descreve o
    estudo COMPLETO em índices globais; uma partição carrega seus próprios
    índices LOCAIS e termina em um registro final (``rhs == 0``), que não
    é um corte. Com ``por_estagio=True`` a cadeia parte do registro anterior
    ao final, e um arquivo que não termina nesse registro, como o
    consolidado, é recusado com ``ValueError``.

    Os quatro inteiros iniciais desse registro final não formam um corte:
    são o mês e o ano de início do estudo e o mês e o ano do estágio dos
    cortes, disponíveis em :attr:`datas_particao`.

    O número de cortes é o comprimento da cadeia. Uma primeira passada segue
    os ponteiros lendo só o cabeçalho ``int32[4]`` de cada registro, e as
    tabelas são alocadas com esse número de linhas antes da leitura dos
    coeficientes. Ao terminar, o arquivo fica posicionado no fim, de modo
    que nada além da cadeia é lido.
    """

    __slots__ = [
        "__tabela_int",
        "__numero_coeficientes",
        "__tabela_float",
        "__tamanho_registro",
        "__codigos_rees",
        "__codigos_uhes",
        "__codigos_submercados",
        "__ordem_maxima_parp",
        "__numero_patamares_carga",
        "__lag_maximo_gnl",
        "__datas_particao",
    ]

    def __eq__(self, o: object) -> bool:
        if not isinstance(o, SecaoDadosCortes):
            return False
        bloco: SecaoDadosCortes = o
        if not all(
            [
                isinstance(self.data, pd.DataFrame),
                isinstance(bloco.data, pd.DataFrame),
            ]
        ):
            return False
        else:
            return self.data.equals(bloco.data)

    def __le_e_atribui_int(
        self, file: IO[Any], destino: np.ndarray, tamanho: int, indice: int
    ) -> None:
        destino[indice, :] = np.frombuffer(
            file.read(tamanho * 4),
            dtype=np.int32,
            count=tamanho,
        )

    def __le_e_atribui_float(
        self, file: IO[Any], destino: np.ndarray, tamanho: int, indice: int
    ) -> None:
        destino[indice, :] = np.frombuffer(
            file.read(tamanho * 8),
            dtype=np.float64,
            count=tamanho,
        )

    def __inicializa_variaveis(self, numero_cortes: int) -> None:
        self.__tabela_int = np.zeros((numero_cortes, 4), dtype=np.int32)
        self.__tabela_float = np.zeros(
            (numero_cortes, self.__numero_coeficientes),
            dtype=np.float64,
        )

    @staticmethod
    def __tamanho_arquivo(file: IO[Any]) -> int:
        posicao_atual = file.tell()
        file.seek(0, 2)
        tamanho = file.tell()
        file.seek(posicao_atual)
        return tamanho

    def __indice_entrada_particao(self, tamanho_arquivo: int) -> int:
        """
        Deriva o índice local da entrada da lista ligada de um arquivo
        particionado por estágio.

        O arquivo contém ``file_size // tamanho_registro`` posições, sendo a
        ÚLTIMA o registro final (``rhs == 0``), que não é um corte. Os cortes
        ocupam as posições ``1 .. N-1``, com a entrada da lista ligada no
        último deles. Um arquivo sem o registro final não é uma partição.
        """
        if tamanho_arquivo % self.__tamanho_registro != 0:
            raise ValueError(
                "Arquivo de cortes particionado inconsistente: tamanho "
                f"{tamanho_arquivo} não é múltiplo de tamanho_registro "
                f"{self.__tamanho_registro}."
            )
        numero_posicoes = tamanho_arquivo // self.__tamanho_registro
        if numero_posicoes <= 0:
            raise ValueError(
                "Arquivo de cortes particionado vazio "
                f"(tamanho {tamanho_arquivo})."
            )
        if self.__datas_particao is None:
            raise ValueError(
                "O arquivo não é uma partição por estágio: o último registro "
                "é um corte, e não o registro final (RHS nulo) de uma "
                "partição. Para o arquivo consolidado (cortes.dat) use "
                "por_estagio=False com o índice global do estágio "
                "(Cortesh.ultimo_registro_cortes_estagio)."
            )
        if numero_posicoes == 1:
            raise ValueError(
                "Arquivo de cortes particionado sem cortes válidos "
                f"(posições {numero_posicoes})."
            )
        return numero_posicoes - 1

    def __le_registro_final(
        self, file: IO[Any], tamanho_arquivo: int
    ) -> Optional[Tuple[int, int, int, int]]:
        """
        Retorna os quatro inteiros do registro sentinela que a partição
        carrega na última posição (``rhs == 0.0``), ou ``None`` se a última
        posição é um corte real, que tem sempre RHS não-nulo, ou se o
        arquivo não tem um número inteiro e positivo de registros.
        """
        if (
            self.__tamanho_registro <= 0
            or tamanho_arquivo < self.__tamanho_registro
            or tamanho_arquivo % self.__tamanho_registro != 0
        ):
            return None
        numero_posicoes = tamanho_arquivo // self.__tamanho_registro
        file.seek((numero_posicoes - 1) * self.__tamanho_registro)
        inteiros = np.frombuffer(file.read(4 * 4), dtype=np.int32, count=4)
        rhs = np.frombuffer(file.read(8), dtype=np.float64, count=1)[0]
        if rhs != 0.0:
            return None
        mes_inicio, ano_inicio, mes_estagio, ano_estagio = (
            int(v) for v in inteiros
        )
        return mes_inicio, ano_inicio, mes_estagio, ano_estagio

    def __valida_indice_entrada(
        self, indice: int, tamanho_arquivo: int
    ) -> None:
        if indice <= 0:
            raise ValueError(
                "Índice de entrada dos cortes deve ser positivo, recebido "
                f"{indice}. Para uma partição use por_estagio=True; para o "
                "arquivo consolidado use o índice global do estágio "
                "(cortesh.ultimo_registro_cortes_estagio)."
            )
        self.__valida_offset(indice, tamanho_arquivo)

    def __valida_offset(self, indice: int, tamanho_arquivo: int) -> None:
        offset = (indice - 1) * self.__tamanho_registro
        if offset < 0 or offset + self.__tamanho_registro > tamanho_arquivo:
            raise ValueError(
                f"Corte de índice {indice} aponta para offset {offset} fora "
                f"do arquivo (tamanho {tamanho_arquivo}, tamanho_registro "
                f"{self.__tamanho_registro}). Índices globais do consolidado "
                "não podem ser usados em uma partição — use por_estagio=True."
            )

    def __valida_layout_coeficientes(self) -> None:
        """
        Confere que o número de coeficientes nomeados (derivado das dimensões)
        casa com ``(tamanho_registro - 16) / 8``. Uma divergência indica
        ``ordem_maxima_parp`` / ``lag_maximo_gnl`` / códigos incorretos e
        produziria desalinhamento silencioso dos coeficientes.
        """
        gnl = (
            len(self.__codigos_submercados)
            * self.__numero_patamares_carga
            * self.__lag_maximo_gnl
        )
        if len(self.__codigos_rees) > 0:
            # rhs · PIEARM(R) · PIH(R·P) · PIGTAD(G) · [tail PIMX_SAR/VMN]
            esperado = (
                1
                + len(self.__codigos_rees) * (1 + self.__ordem_maxima_parp)
                + gnl
            )
            if esperado > self.__numero_coeficientes:
                raise ValueError(self.__mensagem_layout(esperado, gnl))
        elif len(self.__codigos_uhes) > 0:
            # rhs · PIGTAD(G) · reservado(1) · PIVARM(U) · PIAFL(U·P) · PIMX_SAR(U)
            esperado = (
                2
                + gnl
                + len(self.__codigos_uhes) * (2 + self.__ordem_maxima_parp)
            )
            if esperado > self.__numero_coeficientes:
                raise ValueError(self.__mensagem_layout(esperado, gnl))

    def __mensagem_layout(self, esperado: int, gnl: int) -> str:
        return (
            "Layout de coeficientes inconsistente: esperados "
            f"{esperado} coeficientes nomeados (gnl={gnl}, "
            f"ordem_maxima_parp={self.__ordem_maxima_parp}, "
            f"lag_maximo_gnl={self.__lag_maximo_gnl}, "
            f"n_uhes={len(self.__codigos_uhes)}, "
            f"n_rees={len(self.__codigos_rees)}), mas o registro comporta "
            f"{self.__numero_coeficientes} = (tamanho_registro - 16) / 8. "
            "Verifique ordem_maxima_parp / lag_maximo_gnl e os códigos "
            "informados para a versão do NEWAVE."
        )

    def __le_registro(
        self,
        file: IO[Any],
        offset: int,
        indice: int,
    ) -> int:
        file.seek(offset)
        self.__le_e_atribui_int(file, self.__tabela_int, 4, indice)
        self.__le_e_atribui_float(
            file, self.__tabela_float, self.__numero_coeficientes, indice
        )
        indice_proximo_corte = int(self.__tabela_int[indice, 0])
        self.__tabela_int[indice, 0] = indice
        return indice_proximo_corte

    def __conta_cortes(
        self,
        file: IO[Any],
        indice_entrada: int,
        tamanho_arquivo: int,
        limite: Optional[int],
    ) -> Tuple[int, bool]:
        """
        Primeira passada: segue a lista ligada a partir de ``indice_entrada``
        lendo só o cabeçalho (``int32[4]``) de cada registro, até o fim da
        cadeia ou até ``limite`` cortes.

        Cada ponteiro seguido é validado contra o tamanho do arquivo. A cadeia
        não pode ter mais registros que o arquivo: passar desse número
        significa que os ponteiros formam um ciclo.

        :return: O número de cortes contados e se a cadeia continua além
            deles, o que só acontece quando o limite é atingido.
        """
        numero_registros = tamanho_arquivo // self.__tamanho_registro
        numero_cortes = 0
        indice = indice_entrada
        while indice != 0 and (limite is None or numero_cortes < limite):
            self.__valida_offset(indice, tamanho_arquivo)
            if numero_cortes == numero_registros:
                raise ValueError(
                    "Ciclo nos ponteiros dos cortes: a cadeia que parte do "
                    f"registro {indice_entrada} passa do número de registros "
                    f"do arquivo ({numero_registros}) e volta ao registro "
                    f"{indice}."
                )
            file.seek((indice - 1) * self.__tamanho_registro)
            cabecalho = np.frombuffer(
                file.read(_BYTES_CABECALHO), dtype=np.int32, count=4
            )
            indice = int(cabecalho[0])
            numero_cortes += 1
        return numero_cortes, indice != 0

    def __converte_array_ree(self) -> pd.DataFrame:
        df_int = pd.DataFrame(
            self.__tabela_int,
            columns=[
                "indice_corte",
                "iteracao_construcao",
                "indice_forward",
                "iteracao_desativacao",
            ],
        )
        # O índice guardado é o índice do corte anterior.
        # Para transformar no índice do corte em si, soma 1
        df_int["indice_corte"] += 1

        cols_earm = [f"pi_earm_ree{i}" for i in self.__codigos_rees]
        cols_ena = [
            f"pi_ena_ree{i}_lag{j}"
            for i in self.__codigos_rees
            for j in range(1, self.__ordem_maxima_parp + 1)
        ]
        cols_gnl = [
            f"pi_gnl_sbm{i}_pat{j}_lag{k}"
            for i in self.__codigos_submercados
            for j in range(1, self.__numero_patamares_carga + 1)
            for k in range(1, self.__lag_maximo_gnl + 1)
        ]
        cols_mx_sar = [f"pi_mx_sar_ree{i}" for i in self.__codigos_rees]

        # Layout físico: rhs[0] · earm · ena · gnl (contíguos) ·
        #                reservado(1) · mx_sar[tail]
        num_rees = len(self.__codigos_rees)
        num_cols_front = 1 + len(cols_earm) + len(cols_ena) + len(cols_gnl)
        # PIMX_SAR é o último bloco (R coeficientes); ancoramos pela cauda,
        # simétrico ao layout individualizado (o slot reservado após PIGTAD
        # e eventuais coeficientes extras ficam sem mapeamento).
        offset_inicio_cols_mx_sar = self.__numero_coeficientes - num_rees
        indices_cols_df_float = list(range(num_cols_front))
        colunas = ["rhs"] + cols_earm + cols_ena + cols_gnl
        # Só mapeia PIMX_SAR quando não invade o bloco front (evita ler além
        # do fim em registros de versões sem o bloco).
        if offset_inicio_cols_mx_sar >= num_cols_front:
            indices_cols_df_float += list(
                range(
                    offset_inicio_cols_mx_sar,
                    offset_inicio_cols_mx_sar + num_rees,
                )
            )
            colunas += cols_mx_sar

        df_float = pd.DataFrame(
            self.__tabela_float[:, indices_cols_df_float],
            columns=colunas,
        )
        return pd.concat([df_int, df_float], axis=1)

    def __converte_array_indiv(self) -> pd.DataFrame:
        df_int = pd.DataFrame(
            self.__tabela_int,
            columns=[
                "indice_corte",
                "iteracao_construcao",
                "indice_forward",
                "iteracao_desativacao",
            ],
        )
        # O índice guardado é o índice do corte anterior.
        # Para transformar no índice do corte em si, soma 1
        df_int["indice_corte"] += 1

        cols_varm = [f"pi_varm_uhe{i}" for i in self.__codigos_uhes]
        cols_qafl = [
            f"pi_qafl_uhe{i}_lag{j}"
            for i in self.__codigos_uhes
            for j in range(1, self.__ordem_maxima_parp + 1)
        ]
        cols_gnl = [
            f"pi_gnl_sbm{i}_pat{j}_lag{k}"
            for i in self.__codigos_submercados
            for j in range(1, self.__numero_patamares_carga + 1)
            for k in range(1, self.__lag_maximo_gnl + 1)
        ]
        cols_mx_sar = [f"pi_mx_sar_uhe{i}" for i in self.__codigos_uhes]

        num_uhes = len(self.__codigos_uhes)
        num_cols_gnl = len(cols_gnl)
        num_cols_varm_qafl = num_uhes * (self.__ordem_maxima_parp + 1)
        # Layout físico: rhs[0] · gnl[1..G] · reservado[G+1] ·
        #                varm+qafl[G+2 ..] · [reservado_hibrido] · mx_sar[tail]
        offset_inicio_cols_varm = num_cols_gnl + 2
        fim_cols_varm_qafl = offset_inicio_cols_varm + num_cols_varm_qafl
        # PIMX_SAR é sempre o ÚLTIMO bloco (U coeficientes) do registro, tanto
        # no layout individualizado quanto no agregado. Ancoramos pelo fim do
        # registro em vez de assumir que segue imediatamente PIAFL: alguns
        # registros híbridos trazem coeficientes extras não-nomeados entre
        # PIAFL e PIMX_SAR, que ficam sem mapeamento sem desalinhar o resto.
        offset_inicio_cols_mx_sar = self.__numero_coeficientes - num_uhes
        indices_cols_df_float = (
            [0]
            + list(range(1, num_cols_gnl + 1))
            + list(range(offset_inicio_cols_varm, fim_cols_varm_qafl))
        )
        colunas = ["rhs"] + cols_gnl + cols_varm + cols_qafl
        # O bloco PIMX_SAR só é mapeado quando não invade o bloco varm/qafl
        # (evita ler além do fim em registros com layout de outra versão do
        # NEWAVE, em que o bloco pode estar ausente).
        if offset_inicio_cols_mx_sar >= fim_cols_varm_qafl:
            indices_cols_df_float += list(
                range(
                    offset_inicio_cols_mx_sar,
                    offset_inicio_cols_mx_sar + num_uhes,
                )
            )
            colunas += cols_mx_sar

        df_float = pd.DataFrame(
            self.__tabela_float[:, indices_cols_df_float],
            columns=colunas,
        )
        return pd.concat([df_int, df_float], axis=1)

    def __converte_array_em_dataframe(self) -> Any:
        if len(self.__codigos_rees) > 0:
            df = self.__converte_array_ree()
        elif len(self.__codigos_uhes) > 0:
            df = self.__converte_array_indiv()
        else:
            df = pd.DataFrame(
                columns=[
                    "indice_corte",
                    "iteracao_construcao",
                    "indice_forward",
                    "iteracao_desativacao",
                ],
            )
        # Inverte a indexação
        df["indice_corte"] = df["indice_corte"].to_numpy()[::-1]
        self.data = df

    def read(  # type: ignore[override]  # signature extends base class
        self,
        file: IO[Any],
        tamanho_registro: int = 1664,
        indice_ultimo_corte: int = 1,
        numero_total_cortes: Optional[int] = None,
        codigos_rees: List[str] = [],
        codigos_uhes: List[str] = [],
        codigos_submercados: List[str] = [],
        ordem_maxima_parp: int = 12,
        numero_patamares_carga: int = 3,
        lag_maximo_gnl: int = 2,
        por_estagio: bool = False,
        *args: Any,
        **kwargs: Any,
    ) -> None:
        # Tamanhos e índices em int: em np.int32, como o Cortesh os
        # retornava, os offsets estouram nos arquivos acima de 2 GiB.
        self.__tamanho_registro = int(tamanho_registro)
        if self.__tamanho_registro <= _BYTES_CABECALHO:
            raise ValueError(
                f"tamanho_registro inválido ({self.__tamanho_registro}); deve "
                f"ser maior que {_BYTES_CABECALHO} (4 inteiros de cabeçalho)."
            )
        self.__codigos_rees = codigos_rees
        self.__codigos_uhes = codigos_uhes
        self.__codigos_submercados = codigos_submercados
        self.__ordem_maxima_parp = int(ordem_maxima_parp)
        self.__numero_patamares_carga = int(numero_patamares_carga)
        self.__lag_maximo_gnl = int(lag_maximo_gnl)
        self.__numero_coeficientes = (
            self.__tamanho_registro - _BYTES_CABECALHO
        ) // 8
        if numero_total_cortes is not None:
            numero_total_cortes = int(numero_total_cortes)
            if numero_total_cortes <= 0:
                raise ValueError(
                    "numero_total_cortes deve ser positivo, recebido "
                    f"{numero_total_cortes}. Use None para ler todos os "
                    "cortes da cadeia."
                )

        tamanho_arquivo = self.__tamanho_arquivo(file)
        self.__datas_particao = self.__le_registro_final(file, tamanho_arquivo)
        # Numa partição por estágio os índices locais são derivados do arquivo,
        # ignorando o índice global (do estudo completo) do cabeçalho.
        if por_estagio:
            indice_ultimo_corte = self.__indice_entrada_particao(
                tamanho_arquivo
            )
        indice_ultimo_corte = int(indice_ultimo_corte)

        self.__valida_layout_coeficientes()
        self.__valida_indice_entrada(indice_ultimo_corte, tamanho_arquivo)
        numero_cortes, cadeia_continua = self.__conta_cortes(
            file, indice_ultimo_corte, tamanho_arquivo, numero_total_cortes
        )
        if cadeia_continua:
            warnings.warn(
                "A cadeia de cortes continua além de "
                f"numero_total_cortes={numero_total_cortes}; os cortes mais "
                "antigos não foram lidos."
            )

        # Segunda passada: a cadeia já foi validada pela primeira.
        self.__inicializa_variaveis(numero_cortes)
        indice = indice_ultimo_corte
        for linha in range(numero_cortes):
            indice = self.__le_registro(
                file, (indice - 1) * self.__tamanho_registro, linha
            )
        self.__converte_array_em_dataframe()
        # Sem isso, o SectionReading do cfinterface lê o restante do arquivo
        # binário como DefaultSection, uma a cada byte 0x0A.
        file.seek(0, 2)

    @property
    def datas_particao(self) -> Optional[Tuple[int, int, int, int]]:
        """
        As datas do registro final de uma partição por estágio:
        ``(mes_inicio_estudo, ano_inicio_estudo, mes_estagio, ano_estagio)``.

        :return: As quatro datas, ou ``None`` se a última posição do arquivo
            é um corte real, como no arquivo consolidado.
        :rtype: tuple[int, int, int, int] | None
        """
        return self.__datas_particao
