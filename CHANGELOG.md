# Changelog

Todas as mudancas notaveis neste projeto serao documentadas neste arquivo.

O formato e baseado em [Keep a Changelog](https://keepachangelog.com/pt-BR/1.0.0/),
e este projeto adere ao [Versionamento Semantico](https://semver.org/lang/pt-BR/).

## [Não lançado]

## [1.18.3] - 2026-12-22

### Corrigido

- `modif.dat`: desde a v1.16.0, `VOLCOTA` e `COTAREA` eram reescritos em colunas fixas com notação D, e o quinto coeficiente ia até a coluna 84. O NEWAVE lê o registro por uma janela de no máximo 72 colunas, encontrava só 4 valores e abortava com `end-of-file during read`. Os dois registros passam a ser escritos em formato livre até a coluna 72: com 2 casas quando o valor é exato com 2 casas e cabe nos 14 caracteres que a leitura usa para cada coeficiente, como no deck original (por exemplo, `476.18 0.00 0.00 0.00 0.00`), e, nos demais, na forma mais curta com até 7 algarismos significativos, reduzida a 6 ou 5 com aviso quando a linha não cabe. A leitura não muda.

## [1.18.2] - 2026-12-22

### Corrigido

- `vazpast.dat`: cada vazão mensal é lida e escrita nas 9 colunas que o cabeçalho do arquivo marca. O campo tinha 10 colunas e incluía a coluna separadora anterior, então um valor deslocado uma coluna à direita fazia o mês seguinte ser lido como `NaN`.

## [1.18.1] - 2026-12-09

### Modificado

- `cortes.dat`: `numero_total_cortes` passa a ter `None` como padrão em `Cortes.read`, `Cortes.from_cortesh` e na seção `SecaoDadosCortes`, e todos os cortes da cadeia são lidos. Antes, o padrão era 10000 e a leitura parava nesse número sem aviso: numa cadeia maior, os cortes das primeiras iterações eram descartados e `indice_corte` era renumerado a partir de 1. Um limite informado continua lendo só os cortes mais novos, sem seguir os ponteiros além deles, e emite um `UserWarning` quando a cadeia continua além do limite. Um limite menor que 1 é recusado com `ValueError`.

- `cortesh.dat`: as propriedades de `Cortesh` retornam `int` e `float` do Python em vez de `np.int32` e `np.float64`, e as colunas inteiras de `dados_uhes` e de `ultimo_registro_cortes_estagio` passam de `int32` a `int64`. Em `np.int32`, o tamanho do registro (`tamanho_registro_individualizado`) fazia estourar a aritmética de offsets dos arquivos de cortes acima de 2 GiB.

### Corrigido

- `cortes.dat`: `Cortes.from_cortesh` levantava `OverflowError` em um arquivo de cortes acima de 2 GiB antes de ler um único corte, porque o tamanho do registro vinha do `Cortesh` em `np.int32`. Com o tamanho em `int`, os ponteiros lidos do arquivo continuavam em `np.int32`, e o offset calculado a partir deles estourava com apenas um `RuntimeWarning`: entre 2 e 4 GiB o arquivo era recusado com a mensagem de usar `por_estagio=True`, e entre 4 e 6 GiB a leitura seguia, sem erro, a partir de outro registro. Os tamanhos, os índices e os offsets passam a ser calculados em `int`.

- `cortes.dat`: com `por_estagio=True`, um arquivo sem o registro final de uma partição, como o consolidado, era lido a partir do seu último registro, e a tabela era alocada com o número de registros do arquivo inteiro, que no consolidado chega a dezenas de GB. O resultado era a cadeia de um estágio que não foi pedido, sem erro. Esse arquivo passa a ser recusado com `ValueError`, cuja mensagem indica `por_estagio=False` com o índice global de `Cortesh.ultimo_registro_cortes_estagio`.

- `cortes.dat`: depois da cadeia, o restante do arquivo era lido de novo e mantido em `Cortes.data` como seções sem interpretação, uma a cada byte `0x0A`: numa partição, quase o arquivo inteiro. A leitura passa a terminar posicionada no fim do arquivo, e nada além da cadeia é lido.

- `cortes.dat`: as tabelas dos cortes eram alocadas com `numero_total_cortes` linhas antes de seguir a cadeia. Uma primeira passada passa a contar os cortes lendo só os quatro inteiros do início de cada registro, e as tabelas são alocadas com esse número de linhas. Um ciclo nos ponteiros, que antes só parava no limite de cortes, é recusado com `ValueError`.

- `cortese.dat`: `Cortese.read` com `tamanho_estado` em `np.int32` levantava `OverflowError` em um arquivo acima de 2 GiB. O tamanho passa a ser convertido para `int`.

## [1.18.0] - 2026-12-06

### Adicionado

- `micropenalidades.dat`: classe `Micropenalidades` para o arquivo de nome fixo que o NEWAVE lê do diretório do caso a partir da versão 31.2.1_ft, sem que ele seja listado no `arquivos.dat`. As propriedades `intercambio`, `vertimento_fio_dagua`, `vertimento_controlavel`, `vertimento_periodos_individualizados`, `turbinamento_periodos_individualizados`, `corte_geracao_eolica`, `excesso_energia` e `volume_desviado_canal_desvio` dão as micropenalidades em $/MWh e são `None` quando a linha não existe ou o valor não pode ser lido. As linhas são identificadas pelo rótulo, e uma linha de rótulo desconhecido é mantida na escrita. O arquivo lido é escrito com os mesmos bytes enquanto nenhum valor muda. Um valor alterado é escrito nas 7 colunas do campo, sem o zero antes do ponto, como no arquivo de exemplo, e um valor que não cabe nelas é recusado com `ValueError`. Alterar uma micropenalidade cuja linha não existe acrescenta a linha na ordem do exemplo. O formato vem de um arquivo de exemplo, sem a definição do manual do NEWAVE.

- `dger.dat`: linhas 105 (`SAZ. GTMIN E GTMAX`) e 106 (`SOLVER`), lidas pelas propriedades `Dger.sazonaliza_gtmin_gtmax` (0 para os períodos pré e pós estudo não sazonais, 1 para sazonais) e `Dger.solver` (1 para COIN-OR, 2 para CPLEX e 3 para GUROBI). As duas são `None` nos decks que não têm essas linhas.

- `dger.dat`: propriedade `Dger.impressao_desvios_fpha`, com o segundo campo da linha 96 (`FUNCAO DE PROD. UHE`), a impressão dos desvios da FPHA (0 para não imprimir, 1 para imprimir). No leiaute antigo da linha, com um único campo, o valor lido vem do comentário.

- `newave.tim`: propriedades do cabeçalho em `Newavetim`: `biblioteca_pl`, `caso`, `data_hora_inicio`, `data_hora_inicio_politica`, `numero_processos`, `numero_nos`, `tipo_execucao`, `iteracoes_minimo` e `iteracoes_maximo`, cada uma `None` quando a linha não existe no arquivo ou não pode ser lida, como os valores ilegíveis dos demais arquivos. As datas são lidas como escritas, sem fuso. `data_hora_inicio_politica` só existe nas versões que escrevem o início do processo iterativo, como a 31.5. Os testes leem arquivos completos das versões 30.0.4, 31.0.2 e 31.5. [#136](https://github.com/rjmalves/inewave/pull/136) (@renanmaciel-84).

### Corrigido

- `dger.dat`: `Dger.write` cortava os comentários das linhas 67 (`REAMOST. CENARIOS`), 86 (`GERACAO EOLICA`) e 96 (`FUNCAO DE PROD. UHE`), e trocava o comentário da linha 70 (`IMPRESSAO AFL/VENTO`) pelos seus últimos 29 caracteres a partir da coluna 140. Na linha 96, o segundo campo era lido como parte do comentário e escrito uma coluna à esquerda, na coluna 29 em vez da 30. Os campos de comentário dessas linhas passam a começar na coluna do comentário dos decks e a caber o comentário inteiro, e o segundo campo da linha 96 passa a ser lido como valor. Os valores das demais propriedades não mudam.

- `dger.dat`: `Dger.write` escrevia todas as linhas conhecidas, mesmo as que não existiam no arquivo lido, e um deck da versão 30, que termina na linha 102, ganhava duas linhas em branco no fim. As linhas finais que não existiam no arquivo lido deixam de ser escritas, a não ser que recebam valor por um setter; nesse caso, as linhas anteriores a ela também são escritas, em branco. Uma linha final em branco no arquivo lido, que é lida da mesma forma que uma linha ausente, também deixa de ser escrita.

- `newave.tim`: `Newavetim.versao_modelo` lia 16 colunas a partir da coluna 78 e cortava uma versão mais longa. Passa a ler a versão inteira, até o primeiro espaço. As versões vistas até hoje, com até 13 caracteres, como `31.0.2_centos`, são lidas como antes. [#136](https://github.com/rjmalves/inewave/pull/136).

## [1.17.2] - 2026-11-14

### Modificado

- Atualização da dependência mínima para `cfinterface >= 1.10.4`, versão em que a leitura dos arquivos de seções e de blocos descarta os dados da leitura anterior antes de ler. Um arquivo Latin-1 cujo primeiro byte fora do ASCII vinha depois dos primeiros 8 KiB era lido em parte antes do erro de decodificação e relido inteiro em Latin-1, e as seções ou os blocos lidos antes do erro apareciam duas vezes. No `dger.dat` com os registros completados até 500 colunas, como o dos decks do NEWAVE da CCEE, isso fazia `Dger.ano_inicio_estudo` retornar `None`.

### Corrigido

- `curva.dat`: a leitura de `Curva.curva_seguranca` separava as linhas de código do REE das linhas de ano pelo tamanho bruto da linha. Nos decks oficiais recentes, que completam as linhas com espaços até a largura fixa, as linhas de REE eram lidas como anos, e a tabela inteira vinha com `codigo_ree = 0` e datas a partir de 0001-01-01. A linha passa a ser classificada pelo conteúdo: até 3 caracteres além dos espaços é o código do REE, e a partir de 4 é o ano. Os arquivos sem espaços à direita são lidos como antes, exceto uma linha de ano sem nenhum mês preenchido, como `2027`, que era tomada pelo REE 27 e passa a ser lida como um ano de valores `NaN`.

## [1.17.1] - 2026-10-30

### Modificado

- Atualização da dependência mínima para `cfinterface >= 1.10.3`, versão em que os campos que faltam no fim de uma linha delimitada por `;` são lidos como `None`.

- Documentação: a docstring de `Restricoes` passa a registrar que os identificadores das LIBS só são reconhecidos em maiúsculas, como o manual os escreve: uma linha com o identificador em minúsculas é mantida como texto e reescrita sem alterações. O comportamento fica coberto por teste.

- Documentação: a docstring de `Pmo.convergencia` passa a descrever os leiautes do relatório de convergência pelo número de linhas por iteração, já que a versão 30 também imprime o leiaute de três linhas. A leitura já reconhecia os dois leiautes em qualquer versão.

- Documentação: a docstring de `Modif` passa a registrar que as palavras-chave do `modif.dat` só são reconhecidas em maiúsculas: uma linha em minúsculas, que o manual também aceita, é mantida como texto e reescrita sem alterações. Também registra que um valor que não pode ser lido como número é lido como `None`, da mesma forma que um valor opcional não informado, como a vazão máxima do `CDESVIO`. Os dois comportamentos ficam cobertos por teste.

- Documentação: a FAQ explica por que um arquivo com os valores fora das colunas fixas, como um `mercl001.out` editado à mão, é lido sem erro, com valores `None`, truncados ou na coluna vizinha.

### Corrigido

- LIBS: uma linha com menos campos que o seu registro recebia, nos campos que faltavam, os valores da linha anterior do mesmo registro. No `indices.csv`, uma linha como `RESTRICAO-ELETRICA-ESPECIAL;Restricoes`, sem o arquivo, apontava para o arquivo da linha anterior, e uma linha `RE-LIM-FORM-PER-PAT` sem o limite superior ficava com o limite da linha anterior. Esses campos passam a ser lidos como `None`.

- `MEDIAS-*.CSV` (NWLISTOP): a leitura descartava sempre a última coluna, supondo uma vírgula no fim de cada linha, e um arquivo sem essa vírgula perdia o último estágio. A última coluna passa a ser descartada só quando vem vazia. A docstring também passa a dizer que as linhas de código 0 do `MEDIAS-MERC.CSV`, que continuam descartadas, repetem os custos do sistema (`COPER`, `CUSTO_FUTURO`) lidos por `Mediassin`.

- LIBS (`restricao-eletrica.csv`): os registros de `Restricoes` casavam com qualquer linha que começasse pelo seu identificador, de modo que uma linha como `RESTRICAO-ELETRICA-FORMULA;1;...` era lida como um registro `RE`, com o código e a fórmula tirados dos campos dessa linha. Uma linha só passa a ser lida como registro quando o seu primeiro campo é exatamente o identificador; as demais são mantidas como texto e reescritas sem alterações. Os arquivos que só têm os registros conhecidos são lidos como antes.

## [1.17.0] - 2026-10-29

### Adicionado

- `modif.dat`: registros para as palavras-chave do manual do NEWAVE (seção 3.12) que eram lidas como linhas não interpretadas: `PRODESP` (`produtibilidade`), `TEIF` (`teif`), `IP` (`ip`), `PERDHIDR` (`perdas`), `COEFEVAP` (`coeficiente` e `mes`), `NUMBAS` (`numero`) e `CDESVIO` (`codigo_usina_jusante` e `limite_vazao`, este `None` quando o arquivo não informa a vazão máxima do canal de desvio). `Modif` ganha os métodos `prodesp`, `teif`, `ip`, `perdhidr`, `coefevap`, `numbas` e `cdesvio`, com filtros por propriedade e `df=True`. As palavras-chave em minúsculas, que o manual também aceita, continuam sem suporte em todos os registros do arquivo.

- `MEDIAS-*.CSV` (NWLISTOP): a propriedade `valores` de `Mediasmerc`, `Mediasree`, `Mediasrep`, `Mediasrhq`, `Mediasrhv`, `Mediassin`, `Mediasusie`, `Mediasusih` e `Mediasusit` ganha a coluna `indice_mes`, logo após `estagio`, com o número do estágio como o arquivo o escreve (os meses contados a partir de janeiro do primeiro ano do estudo; um estudo que começa em setembro tem estágios de 9 em diante). A coluna `estagio` continua numerada a partir de 1, e o `indice_mes` permite alinhar os valores ao calendário.

- `cortes.dat`: propriedade `Cortes.datas_particao` com as datas que uma partição por estágio (`cortes-<estagio>.dat`) grava no seu registro final, que não é um corte: `(mes_inicio_estudo, ano_inicio_estudo, mes_estagio, ano_estagio)`. O registro final é reconhecido pelo RHS nulo em qualquer modo de leitura, e a propriedade retorna `None` quando o arquivo termina em um corte real, como no consolidado (`cortes.dat`).

- `cortesh.dat`: propriedades `duracoes_patamares`, `usa_cvar`, `alfa_cvar` e `lambda_cvar` em `Cortesh`, que antes só existiam na seção interna `SecaoDadosCortesh`.

- LIBS (`tratamento-fpha.csv`): registros `HidreletricaFphaMetodoReducaoCortesAnguloPadrao` (`angulo_tolerancia`, em graus) e `HidreletricaFphaMetodoReducaoCortesDistanciaPadrao` (`distancia_tolerancia`, em %) para os cards que escolhem o método de redução dos cortes da FPHA, com os métodos `hidreletrica_fpha_metodo_reducao_cortes_angulo_padrao` e `hidreletrica_fpha_metodo_reducao_cortes_distancia_padrao` em `UsinasHidreletricas`. Uma linha comentada com `&`, como o arquivo desativa o método que não está em uso, não é lida como card.

- `newave.tim`: propriedade `Newavetim.tempos_iteracoes`, com uma linha por iteração do cálculo da política e as colunas `iteracao`, `backward`, `forward` e `total` (`timedelta`). Os tempos são os escritos pelo NEWAVE, inclusive os valores sem sentido que ele às vezes escreve na primeira iteração.

- `vazpast.dat`: colunas `codigo_posto` e `nome_posto` em `Vazpast.tendencia`, com o número e o nome do posto, que é o que o arquivo informa (manual do NEWAVE, seção 3.22.3). Elas ocupam as posições das antigas `codigo_usina` e `nome_usina`, e a escrita passa a usá-las.

- LIBS (`indices.csv`): classe `Indices` em `inewave.libs`, que lê e escreve o arquivo de índices das LIBS (manual do NEWAVE, seção 3.4), que associa cada card das LIBS ao arquivo com os seus registros. Cada linha é um `RegistroIndice` (`identificador`, `descricao` e `arquivo`), e o método `Indices.indices` filtra por `identificador` e `arquivo` ou retorna um `DataFrame` com `df=True`. As linhas comentadas com `&` são reescritas sem alterações, um campo vazio é lido como `""` e identificadores repetidos são mantidos na ordem do arquivo. A API é a mesma de `idecomp.libs.Indices`.

- NWLISTOP: protocolo `ArquivoComValores`, exportado por `inewave.nwlistop`, com a propriedade `valores -> Optional[pd.DataFrame]`. Todos os arquivos do módulo, exceto o `Nwlistopdat`, o satisfazem, inclusive os `MEDIAS-*.CSV`, o que permite anotar o código que trata esses arquivos da mesma forma sem depender das classes base privadas.

### Modificado

- `modif.dat`: a documentação de `Modif.modificacoes_usina` passa a registrar a regra do manual do NEWAVE (seção 3.12) de no máximo um bloco de modificações por usina. Em um arquivo com mais de um bloco para a mesma usina, apenas o primeiro bloco é retornado, comportamento agora coberto por teste.

- `MEDIAS-*.CSV` (NWLISTOP): as nove tabelas passam a compartilhar a leitura em `inewave.nwlistop.modelos.blocos.tabela_medias.TabelaMedias`, e a anotação de `valores` passa a ser `Optional[pd.DataFrame]`, já que a propriedade retorna `None` quando não há tabela. Um valor não numérico no arquivo passa a ser lido como `NaN` em todas as tabelas, como já acontecia no `MEDIAS-USIH.CSV`.

- **Quebra de compatibilidade** — `sistema.dat`: a coluna `sentido` de `Sistema.limites_intercambio` passa a ser a direção do intercâmbio, dada pela posição no arquivo: `0` no grupo de `submercado_de` para `submercado_para` (registros tipo 2) e `1` no grupo inverso (registros tipo 3), qualquer que seja o `flag`. Antes ela guardava `flag XOR direção`, de modo que, em um registro de intercâmbio mínimo obrigatório (`flag = 1`), o grupo A->B tinha `sentido = 1`. Nos registros de limite (`flag = 0`), os únicos dos decks conhecidos, nada muda na leitura nem na escrita. Quem calculava a direção como `sentido ^ flag` deve passar a usar `sentido`. Resolve o item 1 da issue #124; ver `MIGRATION.md`.

- `agrint.dat`: o bloco de limites dos agrupamentos lê de 1 a 5 colunas de limite, uma por patamar de carga, como admite o manual do NEWAVE (seção 3.26), em vez de exatamente 3. O número de colunas é contado na linha de template do cabeçalho; sem colunas no template, vale o argumento `numero_patamares` de `Agrint.read` (por padrão, 3). O comentário é lido a partir do fim dos limites e escrito 4 colunas depois deles, como nos arquivos de 3 patamares, e a escrita ajusta o cabeçalho quando o DataFrame ganha ou perde patamares. Os arquivos de 3 patamares são lidos e escritos como antes.

- Tipagem: os acessores com o parâmetro `df` em `Modif`, `Restricoes`, `UsinasHidreletricas` e `Eolica` ganham `@overload`, como o novo `Indices` e os acessores do `idecomp`. Com `df=True`, passado por nome, o tipo de retorno é `pd.DataFrame`, que é vazio quando o arquivo não tem registros do tipo. Sem `df`, ou com `df=False`, o tipo é o registro, a lista de registros ou `None`. O comportamento em tempo de execução não muda.

- Tipagem: `inewave.newave` e `inewave.nwlistop` passam a importar as suas classes em um bloco `if TYPE_CHECKING:`, e os verificadores de tipo passam a ver as classes reais em `from inewave.newave import Dger`, em vez de `Any`. Os imports continuam sob demanda em tempo de execução. Projetos que verificam tipos podem ver erros novos nas chamadas a essas classes, que antes não eram verificadas.

### Descontinuado

- `vazpast.dat`: as colunas `codigo_usina` e `nome_usina` de `Vazpast.tendencia`, que sempre guardaram o número e o nome do posto, ficam ao fim da tabela, como cópias de `codigo_posto` e `nome_posto`, e serão removidas em uma versão futura. Na escrita, um DataFrame só com as colunas antigas ainda é aceito, com um `DeprecationWarning`, e um DataFrame com as duas versões de uma coluna e valores diferentes é recusado com `ValueError`, para que a edição feita só em uma delas não se perca.

### Corrigido

- `pmo.dat`: `Pmo.convergencia` lia o relatório de convergência da versão 30 com colunas fixas que não correspondem ao leiaute dessa versão, cortando os números nas fronteiras das colunas (o `zinf` recebia parte do `LIM.INF.`, a maior parte dos valores virava `NaN`) e deixando `tempo` sempre vazio. Agora o leiaute da versão 30 (duas linhas por iteração) é lido separando cada linha por espaços e retorna uma linha por iteração, com os valores da linha de `DZINF`/`ZSUP ITER.` e o `tempo` da outra linha. O leiaute das versões anteriores (três linhas por iteração, com valores diferentes) continua sendo lido como antes.

- `modif.dat`: a propriedade `unidade` dos registros `VOLMIN`, `VOLMAX`, `VMAXT`, `VMINT` e `VMINP` retornava o texto com as aspas do arquivo (`"'%'"`). Agora retorna a unidade sem aspas (`"%"`, `"h"`), também nos `DataFrame` obtidos com `df=True` e nos filtros por `unidade`. A escrita continua emitindo a unidade entre aspas, e uma unidade atribuída sem aspas passa a ser escrita entre aspas.

- `modif.dat`: depois de qualquer escrita de um registro, a leitura de uma linha do mesmo tipo que omitia um campo opcional (por exemplo, `VOLMIN` sem a unidade) retornava nesse campo o valor da escrita anterior, em vez de `None`. A leitura agora sempre parte de campos vazios.

- `sistema.dat`: o bloco de limites de intercâmbio volta a ler os arquivos em que o registro tipo 1 do par se repete, com o campo 3 igual a 1, no lugar do registro em branco que separa os grupos A->B e B->A, leiaute dos arquivos escritos pelo inewave até a v1.14 e do deck de exemplo. Desde a v1.15.0 esse registro repetido era lido como `flag = 1` (intercâmbio mínimo obrigatório) no grupo B->A, e a escrita misturava os valores dos dois grupos nas mesmas linhas. A escrita também passa a tratar como registros distintos os dois registros que um par pode ter, um de limite e outro de intercâmbio mínimo obrigatório, antes misturados da mesma forma. A coluna `sentido` não muda em nenhum dos casos.

- LIBS (`restricao-eletrica.csv`): os filtros `limite_inferior` e `limite_superior` de `Restricoes.re_lim_form_per` passam a ser anotados como `Optional[str]`, o tipo dos valores comparados. Com a anotação anterior, `float`, o filtro nunca encontrava um registro. A documentação de `RegistroRELimFormPer.limite_inferior` e `limite_superior` passa a explicar por que os limites são texto: o manual do NEWAVE (seção 3.45.2) admite limites condicionais, como `se(demanda(1) < 1000, 10000, 8500)`, e um campo em branco, lido como `""`, vale -infinito ou +infinito.

- LIBS (`eolica-*.csv`): os filtros de `Eolica.pee_pot_inst_per` e `Eolica.vento_hist` passam a ter os nomes das propriedades dos registros, que são também as colunas do `DataFrame`: `periodo_inicial` e `periodo_final` no lugar de `data_inicio` e `data_fim` em `pee_pot_inst_per`, e `codigo_posto` (o posto de medição do vento, como diz o manual das LIBS) no lugar de `codigo_eolica` em `vento_hist`. Os nomes antigos levantavam `AttributeError` sempre que recebiam um valor, já que os registros não têm essas propriedades. Quem os passava por nome com `None` precisa removê-los ou trocar pelo nome novo. Os filtros `codigo_pee` e `codigo_posto` de `Eolica.pee_posto` passam a ser anotados como `int`, e não `datetime`.

- `from inewave.nwlistop import GhFphexat` passa a funcionar: a classe do `gh_fphexat.out` faltava na tabela de imports do `inewave.nwlistop`.

## [1.16.2] - 2026-10-19

### Corrigido

- `modif.dat`: `Modif.modificacoes_usina` descartava o último registro do arquivo, de modo que a última usina listada perdia sua modificação final (por exemplo, o `CMONT` de dezembro do último ano), e retornava `None` para arquivos com um único registro `USINA`. Agora todos os registros até o próximo `USINA` ou o fim do arquivo são retornados, e um arquivo com uma única usina retorna sua lista de modificações (#131).
- `modif.dat`: os acessores `volmin`, `volmax`, `numcnj`, `nummaq`, `vazmin`, `cfuga`, `cmont`, `vmaxt`, `vmint`, `vminp`, `vazmint`, `vazmaxt`, `turbmaxt` e `turbmint` retornavam a tabela de registros `USINA` quando chamados com `df=True`. Cada acessor passa a retornar o `DataFrame` do próprio tipo de registro.

### Modificado

- Atualização da dependência mínima para `cfinterface >= 1.10.2`, versão em que `read()` passa a retornar o tipo da própria subclasse. Com isso, as supressões de tipo em `Cortes.read` e `Cortese.read` deixam de ser necessárias e foram removidas.

## [1.16.1] - 2026-09-30

### Corrigido

- `modif.dat`: o registro `VAZMINT` (vazão mínima com data) passa a aceitar os marcadores `PRE` (período pré-estudo) e `POS` (período pós-estudo) no campo do ano — o único registro do modif.dat em que o modelo NEWAVE admite esses marcadores. Antes eram decodificados como ano nulo e faziam `data_inicio` levantar erro ao construir a data. O campo do ano agora é lido como texto e normalizado para inteiro quando numérico; `data_inicio` devolve `Optional[datetime]` (`None` para `PRE`/`POS`) e o marcador fica exposto na nova propriedade `periodo` (`"PRE"`/`"POS"`/`None`), com a propriedade auxiliar `mes`. Anos numéricos mantêm o comportamento anterior (@anadcruz).

## [1.16.0] - 2026-09-29

### Corrigido

- `modif.dat`: o registro `VAZMIN` (vazão mínima permanente por usina) passa a ser lido como campo de ponto flutuante (`FloatField`) em vez de inteiro. Com o campo inteiro, qualquer valor com casa decimal (por exemplo `34.00`, `12.71`, escritos por decks no formato `.eas`) era decodificado como `None`, descartando silenciosamente a modificação (@anadcruz).

### Adicionado

- Parâmetro `postos` no `Vazoes.read`, para informar a quantidade de postos do `vazoes.dat` (@jhuliamacedo).

- Leitura dos registros `POTEFE`, `VOLCOTA` e `COTAREA` do `modif.dat`, antes lidos como `DefaultRegister` e descartados silenciosamente (@jhuliamacedo).

## [1.15.1] - 2026-08-11

### Adicionado

- Mapeamento do bloco `PIMX_SAR` por REE (colunas `pi_mx_sar_reeX`) nos cortes agregados em REE, completando a leitura do registro agregado (`rhs · PIEARM · PIH · PIGTAD · reservado · PIMX_SAR`), antes truncada após o bloco `PIGTAD`. Validado byte a byte contra o `nwlistcf.rel` de um caso híbrido real (estágios agregados).

### Corrigido

- `Cortes.from_cortesh`: os `codigos_uhes` passam a ser derivados apenas das UHEs **não-fictícias** (`dados_uhes.ficticia == 0`), na ordem de `indice_usina`. O registro individualizado carrega somente essas usinas, de modo que contar também as fictícias inflava o número de coeficientes esperados e levantava `ValueError` de layout inconsistente em casos híbridos (individualizado + agregado) — a configuração comum de um PMO. A leitura de casos sem usinas fictícias não é afetada.
- Leitura do bloco `PIMX_SAR` (individualizado e agregado) ancorada pelo **fim** do registro (`n_coef - U` / `n_coef - R`) em vez de logo após `PIAFL`/`PIGTAD`. Assim o bloco permanece corretamente alinhado mesmo quando o registro traz coeficientes extras não-nomeados antes da cauda. Em decks padrão (sem esses extras) o comportamento é idêntico ao anterior.

### Observações

- Alguns registros individualizados híbridos exportados podem conter um bloco extra de largura `numero_rees`, entre `PIAFL` e `PIMX_SAR`, com valores estritamente não-negativos (característicos de multiplicadores de restrição por REE). Esse bloco **não** é exposto no `nwlistcf.rel`, é descartado pelo próprio DECOMP (`fcfnwi.rv2`) e não aparece em execuções limpas do NEWAVE da mesma versão. Como sua semântica não pôde ser confirmada contra uma fonte oficial, o leitor o **descarta** (sem desalinhar os blocos nomeados) em vez de rotulá-lo incorretamente. Todos os demais coeficientes (`rhs`, `pi_gnl`, `pi_varm`, `pi_qafl`, `pi_mx_sar`) foram conferidos contra o `nwlistcf.rel` e contra a leitura independente do DECOMP.

## [1.15.0] - 2026-08-02

### Adicionado

- Suporte à leitura dos arquivos de cortes particionados por estágio (`cortes-<estagio>.dat`) na classe `Cortes` através do parâmetro `por_estagio=True`, que deriva os índices locais e o número de cortes do próprio arquivo (descontando o registro sentinela final), ignorando o índice global do cabeçalho.
- Atalho `Cortes.from_cortesh`, que deriva automaticamente as dimensões de leitura (códigos das UHEs na ordem de `dados_uhes`, ordem máxima do PAR(p), patamares e lag GNL) a partir de um `Cortesh`.
- Mapeamento do bloco `PIMX_SAR` (multiplicadores da restrição de aversão a risco por UHE, colunas `pi_mx_sar_uheX`) nos cortes individualizados, antes descartado silenciosamente.
- Nova classe `Cortese` para leitura dos estados visitados que geraram os cortes (`cortese.dat` consolidado e `cortese-<estagio>.dat` particionado), o par binário do relatório `estados.rel`, com os blocos de função objetivo, EARM por REE, VARM por UHE e SGT (geração térmica antecipada).
- Método `Cortesh.ordem_maxima_parp` e constantes de dimensionamento (`constante_numero_maximo_uhes[_ordem_maxima_parp]`, `constante_numero_rees[_ordem_maxima_parp]`), robustos mesmo quando `ordens_modelos_parp` vem zerado.
- `sistema.dat`: a tabela de limites de intercâmbio (`Sistema.limites_intercambio`) passa a expor a coluna `flag` (campo 3 do registro tipo 1: `0` = limite, `1` = intercâmbio mínimo obrigatório). Antes essa informação era fundida na coluna `sentido` e se perdia na leitura; agora o par de submercados é representado sem perdas. A coluna `sentido` mantém exatamente os valores anteriores (`flag XOR direção`), então decks apenas com limites não sofrem alteração.

### Corrigido

- Validação explícita do layout de coeficientes dos cortes: o número de coeficientes nomeados é conferido contra `(tamanho_registro - 16) / 8`, levantando erro com mensagem acionável em vez de desalinhar silenciosamente os coeficientes quando `ordem_maxima_parp` / `lag_maximo_gnl` estão incorretos.
- Guardas na leitura de cortes contra `indice_ultimo_corte <= 0` e offsets fora do arquivo, que antes produziam `OSError`/`ValueError` crus de `seek`/`frombuffer` (por exemplo, ao usar índices globais do consolidado em uma partição).
- `sistema.dat`: a escrita do bloco de intercâmbio de decks com intercâmbio mínimo obrigatório (`flag` = 1) deixa de inverter os grupos A->B / B->A e de gravar o campo 3 errado. Com a direção derivada de `sentido XOR flag`, o round-trip volta a ser fiel para `flag` = 0 e = 1.
- `clast.dat`: a largura do campo `tipo_combustivel` foi corrigida de 12 para 10 caracteres. Com 12 o campo invadia a primeira coluna de custo e corrompia o combustível de usinas com CVU ≥ 1000 (o dano ficava restrito ao DataFrame, pois a escrita mascarava o defeito) [#123](https://github.com/rjmalves/inewave/pull/123) (@dcpirex).
- `clast.dat`: o número de colunas de custo passa a ser detectado da linha de template do próprio arquivo, em vez de fixo em 5, com fallback para o argumento `numero_anos_planejamento`. Suporta decks com 4 colunas e horizontes estendidos (6 anos), ajustando o cabeçalho na escrita quando o número de anos muda [#123](https://github.com/rjmalves/inewave/pull/123) (@dcpirex).
- `sistema.dat`: a escrita do bloco de intercâmbio passa a emitir o registro em branco obrigatório entre os grupos de sentido (registros tipo 2 e 3), conforme o manual do NEWAVE (seção 3.7, Bloco 3), em vez de repetir o cabeçalho tipo 1 [#123](https://github.com/rjmalves/inewave/pull/123) (@dcpirex).

### Modificado

- Fixada a versão do `ruff` (`ruff<0.16`) nas dependências de lint para estabilizar a CI, já que o `uv.lock` não é versionado e o lint era resolvido para a release mais recente a cada execução.

## [1.14.1] - 2026-07-01

### Corrigido

- Correção na leitura da geração térmica por submercado e patamar de carga na classe `Forward` (propriedade `geracao_termica`): os rótulos de usina e patamar agora respeitam o agrupamento das classes térmicas por submercado, corrigindo o desalinhamento que ocorria quando os submercados possuíam quantidades diferentes de classes térmicas [#121](https://github.com/rjmalves/inewave/pull/121) (@beralbdom).

### Modificado

- Detecção do formato do arquivo `hidr.dat` na classe `Hidr` por correspondência exata do tamanho do arquivo (320 ou 600 registros de 792 ou 832 bytes), em vez de divisibilidade pelo tamanho do registro. A mudança elimina a ambiguidade entre os formatos e passa a sinalizar com aviso os arquivos truncados ou de tamanho não padronizado, antes lidos silenciosamente com um número incorreto de registros.

## [1.14.0] - 2026-06-09

### Adicionado

- Suporte ao formato estendido do arquivo `hidr.dat`, com os coeficientes dos polinômios cota-volume e cota-área em precisão dupla (registros de 832 bytes), através do novo registro `RegistroUHEHidrF64`. A classe `Hidr` detecta o formato automaticamente pelo tamanho do arquivo (792 ou 832 bytes), com possibilidade de forçar via `version="f32"` ou `version="f64"`.
- Propriedade `tamanho_registro` e método `converte_tamanho_registro` na classe `Hidr`, permitindo inspecionar e converter entre os formatos de precisão simples e dupla.
- Coluna `fonte` na propriedade `usinas_nao_simuladas` da classe `Patamar`, preservando o rótulo textual do bloco de usinas não simuladas (consistente com `Sistema.geracao_usinas_nao_simuladas`).

### Corrigido

- Correção na leitura da classe `Patamar` para decks de PDE, em que os cabeçalhos do bloco de usinas não simuladas contêm um rótulo textual da fonte (p.ex. `1 1 SUDESTE BIO`), antes interpretados incorretamente como linhas de dados [#119](https://github.com/rjmalves/inewave/issues/119) (@saulo1305).

### Modificado

- Identificação de linhas de cabeçalho de subsistema/bloco por conteúdo (ausência de valores nas colunas mensais) em vez de tamanho da linha, nos blocos das classes `Patamar` e `Sistema`, tornando a leitura robusta a rótulos textuais opcionais nos cabeçalhos.
- Escrita determinística (ordenada pelas chaves de agrupamento) e comparação de blocos (`__eq__`) independente da ordem das linhas nas classes `Patamar` e `Sistema`.

## [1.13.2] - 2026-04-10

### Modificado

- Escrita explícita dos períodos na opção 4 do arquivo nwlistop.dat [#117](https://github.com/rjmalves/inewave/pull/117) (@saulo1305).

### Corrigido

- Correção na modelagem da classe `Modif` para processar corretamente campos livres com número de espaços variáveis [#116](https://github.com/rjmalves/inewave/issues/116)

## [1.13.1] - 2026-03-08

### Modificado

- Requisito mínimo de Python atualizado de `>= 3.10` para `>= 3.11`, acompanhando o fim de suporte do pandas para Python 3.10.
- Requisito mínimo de pandas atualizado de `>= 2.2.3` para `>= 3.0.0`.

## [1.13.0] - 2026-03-08

### Adicionado

- Suporte ao argumento `version=` no método `read` das classes com múltiplos formatos (`Cmarg`, `Cmargmed`, `Pivarm`, `Pivarmincr`, `AvlCortesFpha`), eliminando a necessidade de chamar `set_version` separadamente.
- Novo método `validate(version=...)` para verificar se os blocos encontrados em um arquivo correspondem ao conjunto esperado para uma dada versão, retornando um `VersionMatchResult` com diagnóstico de tipos ausentes e inesperados.
- Introdução das classes base `TabelaSerieAnual` e `TabelaSeriePatamarAnual` para blocos de dados tabulares do NWLISTOP, substituindo a implementação manual linha a linha com uso de `TabularParser` do `cfinterface`.
- Introdução das classes base `_ArquivoSerieBase` e `_ArquivoSeriePatamarBase` para centralizar a lógica de montagem da propriedade `valores` em todos os arquivos de série do NWLISTOP.
- Ativação de `mypy --strict` para todos os submódulos do pacote (`inewave.newave`, `inewave.nwlistop`, `inewave.nwlistcf`, `inewave._utils`, `inewave.libs`).
- Suíte de benchmarks em `benchmarks/` para medição de tempo de importação e leitura de arquivos representativos, com resultados registrados em `benchmarks/benchmark_results.md`.
- Suporte à execução paralela de testes com `pytest-xdist` (`pytest -n auto`).
- Total de 1140 testes cobrindo leitura, escrita, round-trip e validação de versão para todos os arquivos suportados.

### Modificado

- Adoção de importações lazy via `__getattr__` e `importlib` em `inewave.newave` e `inewave.nwlistop`, reduzindo o custo de importação inicial dos submódulos.
- Atualização das dependências mínimas: `cfinterface >= 1.9.0`, `numpy >= 2.2.1`, `pandas >= 2.2.3`.

### Descontinuado

- Classes `ValoresSerie` e `ValoresSeriePatamar` marcadas como descontinuadas com emissão de `DeprecationWarning` na instanciação.

## [1.12.1] - 2026-03-05

### Modificado

- Restrição da dependência `cfinterface` para versões `<=1.8.3`

### Corrigido

- Correção na leitura do arquivo `hidr.dat` com campos vazios (@beralbdom)

## [1.12.0] - 2026-02-02

### Modificado

- Atualização no processamento dos `parp.dat`, `parpeol.dat`, `parpvaz.dat` e `penalid.dat` para compatibilização com pandas `>=3.0.0`.

## [1.11.2] - 2025-12-03

### Corrigido

- Correção no arquivo `dger.dat` em relação aos campos adicionados recentemente ao final do arquivo

## [1.11.1] - 2025-11-10

### Corrigido

- Correção no arquivo `dger.dat` em relação ao número de aberturas variável por estágio

## [1.11.0] - 2025-11-05

### Adicionado

- Suporte ao processamento do arquivo `eliminacao_cortes.dat`
- Adicionados mais exemplos para a documentação

### Modificado

- Atualização do arquivo `arquivos.dat` com as linhas adicionais relativas ao `volref_saz.dat` e `eliminacao_cortes.dat`

### Corrigido

- Correção de tipagem estática para mypy

## [1.10.4] - 2025-09-20

### Adicionado

- Suporte a processar um número variável de etapas no arquivo newave.tim (@rdlobato)

### Modificado

- Melhor processamento de variáveis ausentes ao caso no arquivo MEDIAS-USIH.CSV (@rdlobato)

### Corrigido

- Correção na escrita do arquivo `ghmin.dat` em linhas relativas aos anos "POS" [#106](https://github.com/rjmalves/inewave/issues/106) (@joaoCalmon).
- Correção de tipagem estática para mypy

## [1.10.3] - 2025-08-04

### Corrigido

- Correção na leitura do arquivo `sistema.dat` em arquivos gerados com espaços adicionais nas linhas dos blocos [#104](https://github.com/rjmalves/inewave/issues/106).

## [1.10.2] - 2025-07-14

### Corrigido

- Correção na escrita do arquivo `nwlistop.dat` para suportar o numero de variaveis totais da opção 2 do programa NWLISTOP [#104](https://github.com/rjmalves/inewave/issues/104).

## [1.10.1] - 2025-07-09

### Corrigido

- Correção na leitura dos arquivos `c_adic.dat` e `sistema.dat` para considerar nomes completos de submercados [#101](https://github.com/rjmalves/inewave/issues/101).
- Correção no nome da coluna `codigo_usina` para `codigo_posto` no arquivo `vazpast.dat`

## [1.10.0] - 2025-01-02

### Adicionado

- Suporte aos campos de restrições elétricas especiais existentes na versão 30 do modelo NEWAVE
- Suporte a obter a versão do modelo NEWAVE utilizada a partir do arquivo newave.tim (@eduardomdc)

### Modificado

- Gestão do projeto através de arquivo `pyproject.toml` em substituição ao par `setup.py` + `requirements.txt`
- Melhorias na documentação, incluindo exemplos de arquivos das LIBS [#94](https://github.com/rjmalves/inewave/issues/94)
- Requisito de versão de Python atualizado para `>=3.10`

### Corrigido

- Correção no processamento da energia armazenada inicial por subsistema do `dger.dat` [#97](https://github.com/rjmalves/inewave/issues/97).

## [1.9.2] - 2024-09-19

### Adicionado

- Versionamento dos arquivos `cmargXXX.out` e `cmargXXX-med.out` do NWLISTOP devido o aumento de dígitos impressos.

## [1.9.1] - 2024-07-18

### Corrigido

- Correção nos tamanhos dos campos de vazão desviada do arquivo `dsvagua.dat`

## [1.9.0] - 2024-07-18

### Adicionado

- Suporte ao arquivo do NWLISTOP com informação do Custo Futuro por cenário (`custo_futuro.out`)
- Suporte a arquivos do NWLISTOP renomeados: `viol_eletrica.out`, `cviol_eletrica.out`, `viol_pos_vretiruh.out`, `viol_neg_vretiruh.out`.

### Modificado

- Descontinuado o uso do `pylama` como linter para garantir padrões PEP de código devido à falta de suporte em Python >= 3.12. Adoção do [ruff](https://github.com/astral-sh/ruff) em substituição.

## [1.8.1] - 2024-05-08

### Corrigido

- Correção da leitura dos arquivos `pivarm.out` e `pivarmincr.out` do NWLISTOP [#87](https://github.com/rjmalves/inewave/issues/87).

## [1.8.0] - 2024-04-24

### Adicionado

- Suporte à obtenção da versão do modelo utilizada, impressa no arquivo `pmo.dat`.

### Modificado

- Arquivos do modelo NEWAVE renomeados: `nwv_avl_evap.csv` (`evap_avl_desv.csv`), `nwv_cortes_evap.csv` (`evap_cortes.csv`), `nwv_eco_evap.csv` (`evap_eco.csv`), `avl_cortesfpha_nwv.csv` (`fpha_cortes.csv`), `eco_fpha.csv` (`fpha_eco_.csv`), `avl_desvfpha_v_q.csv` (`fpha_avl_desv_v_q.csv`) e `avl_desvfpha_s.csv` (`fpha_avl_desv_s.csv`)
- Arquivos do NWLISTOP renomeados: `dlpptbmax.out` (`viol_lpp_tbmax.out`), `dlpptbmaxm.out` (`viol_lpp_tbmaxm.out`), `dlpptbmaxsin.out` (`viol_lpp_tbmaxsin.out`), `dlppdfmax.out` (`viol_lpp_dfmax.out`), `dlppdfmaxm.out` (`viol_lpp_dfmaxm.out`), `dlppdfmaxsin.out` (`viol_lpp_dfmaxsin.out`), `vevmin.out` (`viol_evmin.out`), `vevminm.out` (`viol_evminm.out`), `vevminsin.out` (`viol_evminsin.out`), `deletricasin.out` (`viol_eletricasin.out`), `celetricasin.out` (`cviol_eletricasin.out`), `c_v_rhq.out` (`cviol_rhq.out`), `c_v_rhq_s.out` (`cviol_rhq_sin.out`), `c_v_rhv.out` (`cviol_rhv.out`), `c_v_rhv_s.out` (`cviol_rhv_sin.out`), `vghmin.out` (`viol_ghmin.out`), `vghminm.out` (`viol_ghminm.out`), `vghminsin.out` (`viol_ghminsin.out`), `vghminuh.out` (`viol_ghminuh.out`), `vagua.out` (`valor_agua.out`), `depminuh.out` (`viol_vazmin.out`), `dvazmax.out` (`viol_vazmax.out`), `desvuh.out` (`vretiradauh.out`), `vturuh.out` (`qturuh.out`), `vertuh.out` (`qvertuh.out`), `vdesviouh.out` (`qdesviouh.out`), `dfphauh.out` (`viol_fpha.out`), `dtbmax.out` (`viol_turbmax.out`), `dtbmin.out` (`viol_turbmin.out`), `dpos_evap.out` (`viol_pos_evap.out`), `dneg_evap.out` (`viol_neg_evap.out`).

### Descontinuado

- Nomes de arquivos e formatos atualizados para compatibilidade com a versão 29.3 do modelo NEWAVE. Classes que implementam os arquivos antigos foram marcadas como `deprecated`, mas ainda existem no módulo.

## [1.7.5] - 2024-04-12

### Modificado

- Dependência da cfinterface atualizada para [v1.6.0](https://github.com/rjmalves/cfi/releases/tag/v1.6.0)
- Uso de `__slots__` nas definições de componentes

## [1.7.4] - 2024-04-12

### Corrigido

- Fix na leitura dos blocos de geração mínima e máxima de usinas térmicas do `pmo.dat` [#83](https://github.com/rjmalves/inewave/issues/83)
- Fix na leitura do arquivo `energias.dat` [#82](https://github.com/rjmalves/inewave/issues/82)

## [1.7.3] - 2024-03-01

### Modificado

- Atualização do formato da leitura do arquivo `vevapuhXXX.out` do nwlistop para maior precisão.

## [1.7.2] - 2024-03-01

### Modificado

- Atualização do formato da leitura dos arquivos `dpos_evapXXX.out` e `dneg_evapXXX.out` do nwlistop para notação científica.

### Corrigido

- Fix na leitura dos blocos de valores de penalidades do `pmo.dat` em casos com períodos pós-estudo

## [1.7.1] - 2024-02-26

### Corrigido

- Fix na leitura do bloco de configurações por estágio do `pmo.dat` no caso do relatório conter apenas um bloco [#79](https://github.com/rjmalves/inewave/issues/79)

## [1.7.0] - 2024-02-23

### Adicionado

- Suporte aos blocos de energia armazenada máxima por REE, geração térmica mínima e máxima por UTE no `pmo.dat` [#77](https://github.com/rjmalves/inewave/issues/77), [#76](https://github.com/rjmalves/inewave/issues/76)
- Suporte ao arquivo `vazinat.dat` [#74](https://github.com/rjmalves/inewave/issues/74)

### Modificado

- Refactor da leitura dos arquivos `MEDIAS-*` do NWLISTOP, com novo suporte aos `MEDIAS-REE`, `MEDIAS-USIH`, `MEDIAS-USIT`, `MEDIAS-USIE`, `MEDIAS-REP`, `MEDIAS-RHQ` e `MEDIAS-RHV` [#78](https://github.com/rjmalves/inewave/issues/78)
- Atualizaçao da documentação das propriedades do modelo do `sistema.dat` [#70](https://github.com/rjmalves/inewave/issues/70)

## [1.6.0] - 2024-02-19

### Adicionado

- Suporte aos blocos com valores de penalidades por tipo de violação no arquivo `pmo.dat`
- Suporte aos novos arquivos do `NWLISTOP` associados à evaporação: `vevapuhXXX.out`, `dpos_evapXXX.out`, `dneg_evapXXX.out` e ao arquivo `gh_fphexatXXX.out`.

## [1.5.7] - 2024-01-17

### Adicionado

- Suporte à leitura do arquivo `avl_cortesfpha_nwv.csv`, que mudou de sintaxe na versão `28.16` do NEWAVE

## [1.5.6] - 2024-01-05

### Corrigido

- Fix na modelagem do arquivo `dger.dat`, na posição do campo de agregação da simulação final.

## [1.5.5] - 2024-01-04

### Corrigido

- Fix na construção dos registros específicos do `modif.dat`, que não permitiam atribuir valores a propriedades de registros criados fora do contexto de leitura.

## [1.5.4] - 2024-01-04

### Corrigido

- Fix na modelagem do arquivo `modif.dat` para modelar de maneira "exata" os demais registros suportados, exceto o registro USINA, devido ao campo de comentário com nome da usina permitir espaços.

## [1.5.3] - 2024-01-02

### Corrigido

- Fix na modelagem do arquivo `modif.dat` para modelar de maneira "exata" os registros VOLMIN e VOLMAX, que possuem posição livre dos campos de dados, separados por espaços.

## [1.5.2] - 2024-01-02

### Corrigido

- Fix na modelagem do arquivo `modif.dat` para listar as modificações de uma usina

## [1.5.1] - 2023-12-22

### Corrigido

- Fix nas colunas do DataFrame das restrições do arquivo `re.dat`

## [1.5.0] - 2023-10-11

### Adicionado

- Suporte aos arquivos e mnemônicos faltantes para ter suporte total à versão `28.16.1` do modelo NEWAVE
- Novo arquivo de entrada suportados: `volref_saz.dat`
- Novos dados das LIBS: restrições RHV e RHQ, produtibilidade e perdas variáveis, FPHA, polinjus.
- Novos arquivos do NWLISTOP suportados: `c_v_rhqXXX.out`, `c_v_rhvXXX.out`, `cbombXXX.out`, `cbombsin.out`, `celetricas.out`, `deletricas.out`, `form_rhqXXX.out`, `form_rhvXXX.out`, `ghmax_fphaXXX.out`, `ghmax_fphcXXX.out`, `pivarmincrXXX.out`, `vbombXXX.out`, `viol_rhqXXX.out`, `viol_rhvXXX.out`.

### Modificado

- Refactor da modelagem utilizada para dados provenientes das LIBS: criado o submódulo `libs`, de forma que o usuário possa realizar a importação com `from inewave.libs import ...`.
- Modelagem de entidades das LIBS não é feita baseada nos arquivos fornecidos nos casos de exemplo das versões do modelo, mas sim baseado nas entidades envolvidas na informação, semelhante à divisão feita no site da documentação oficial [LIBS](https://see.cepel.br/manual/libs/latest/index.html)

## [1.4.0] - 2023-09-29

### Adicionado

- Suporte a arquivos do NWLISTOP necessários para fechamento de balanço hídrico de REE: `ghidrXXX.out`, `ghidrmXXX.out`, `ghidrsin.out`, `edesvcXXX.out`, `edesvcmXXX.out`, `edesvcsin.out`, `evapoXXX.out`, `evapomXXX.out`, `evaporsin.out`, `vmortXXX.out`, `vmortmXXX.out`, `vmortsin.out`, `mevminXXX.out`, `mevminmXXX.out`, `mevminsin.out`.

## [1.3.0] - 2023-09-15

### Adicionado

- Suporte a novos arquivos do NWLISTOP presentes da versão 28.15.3 do NEWAVE: cotas de montante e jusante por UHE e altura de queda líquida por UHE.
- Suporte aos arquivos de retirada de água e desvio de água por UHE do NWLISTOP

## [1.2.2] - 2023-09-15

### Modificado

- Otimizada a formatação do dataframes do NWLISTOP.

### Corrigido

- Fix no processamento de arquivos por patamar do NWLISTOP: alguns arquivos possuíam desalinhamento nos campos das séries.

## [1.2.1] - 2023-09-14

### Corrigido

- Fix na leitura do bloco de energia armazenada do `pmo.dat`: remoção de caracteres especiais do nome do último REE.

## [1.2.0] - 2023-09-14

### Adicionado

- Suporte à leitura do arquivo `eco_fpha.dat`
- Suporte à leitura do arquivo `pivarmXXX.out` do NWLISTOP
- Suporte à leitura dos campos de energia armazenada inicial e volume armazenado inicial do `pmo.dat`

### Modificado

- Campos do `dger.dat` atualizados para versão 28.15.2 do NEWAVE.

### Corrigido

- Fix na leitura do `dger.dat`: o modelo esperava a linha de "COMP. CORR. CRUZ.", que não está presente em todas as versões do modelo. Foi compatibilizado para esperar o formato das versões oficiais.

## [1.1.2] - 2023-08-28

### Corrigido

- Hotfix na leitura do `pmo.dat`: o bloco de configurações para cada estágio não suportava casos com mais de 100 configurações devido a um erro no modelo da linha.

## [1.1.1] - 2023-08-25

### Corrigido

- Hotfix na leitura do `pmo.dat`: o bloco de custos passou a ter mais de 30 linhas, que era o limite do array alocado. Passado para 100.

## [1.1.0] - 2023-08-24

### Modificado

- Conversão dos campos dos arquivos de entrada que representavam informações de datas como `int` para `datetime`
- Padronização de todos os arquivos de entrada que possuíam informações como `DataFrame` para formato normal
- Padronização de blocos do `pmo.dat`, `parp.dat`, `parpeol.dat` e `parpvaz.dat` para serem modelados como `DataFrame` em formatos normais.

## [1.0.0] - 2023-08-02

### Adicionado

- Primeira major release
- Suporte à leitura e escrita todos os arquivos de entrada utilizados oficialmente no modelo NEWAVE
- Suporte à leitura da maioria dos arquivos de saída do modelo NEWAVE, NWLISTCF e NWLISTOP

### Descontinuado

- Métodos le_arquivo e escreve_arquivo deprecados

## [0.0.98] - 2023-08-01

### Adicionado

- rc0 da primeira major release (v1.0.0)
- Suporte à leitura e escrita todos os arquivos de entrada utilizados oficialmente no modelo NEWAVE
- Suporte à leitura da vasta maioria dos arquivos de saída do modelo NEWAVE, NWLISTCF e NWLISTOP
- Métodos le_arquivo e escreve_arquivo ainda não deprecados

### Modificado

- Nomes das colunas dos dataframes padronizados para `snake_case`
- Nomes das classes padronizados para `PascalCase`
- Arquivos do NWLISTOP processados para formato normal de séries temporais
- Dependência da cfinterface atualizada para [v1.5.2](https://github.com/rjmalves/cfi/releases/tag/v1.5.2)

[1.18.3]: https://github.com/rjmalves/inewave/compare/v1.18.2...v1.18.3
[1.18.2]: https://github.com/rjmalves/inewave/compare/v1.18.1...v1.18.2
[1.18.1]: https://github.com/rjmalves/inewave/compare/v1.18.0...v1.18.1
[1.18.0]: https://github.com/rjmalves/inewave/compare/v1.17.2...v1.18.0
[1.17.2]: https://github.com/rjmalves/inewave/compare/v1.17.1...v1.17.2
[1.17.1]: https://github.com/rjmalves/inewave/compare/v1.17.0...v1.17.1
[1.17.0]: https://github.com/rjmalves/inewave/compare/v1.16.2...v1.17.0
[1.16.2]: https://github.com/rjmalves/inewave/compare/v1.16.1...v1.16.2
[1.16.1]: https://github.com/rjmalves/inewave/compare/v1.16.0...v1.16.1
[1.16.0]: https://github.com/rjmalves/inewave/compare/v1.15.1...v1.16.0
[1.15.1]: https://github.com/rjmalves/inewave/compare/v1.15.0...v1.15.1
[1.15.0]: https://github.com/rjmalves/inewave/compare/v1.14.1...v1.15.0
[1.14.1]: https://github.com/rjmalves/inewave/compare/v1.14.0...v1.14.1
[1.14.0]: https://github.com/rjmalves/inewave/compare/v1.13.2...v1.14.0
[1.13.2]: https://github.com/rjmalves/inewave/compare/v1.13.1...v1.13.2
[1.13.1]: https://github.com/rjmalves/inewave/compare/v1.13.0...v1.13.1
[1.13.0]: https://github.com/rjmalves/inewave/compare/v1.12.1...v1.13.0
[1.12.1]: https://github.com/rjmalves/inewave/compare/v1.12.0...v1.12.1
[1.12.0]: https://github.com/rjmalves/inewave/compare/v1.11.2...v1.12.0
[1.11.2]: https://github.com/rjmalves/inewave/compare/v1.11.1...v1.11.2
[1.11.1]: https://github.com/rjmalves/inewave/compare/v1.11.0...v1.11.1
[1.11.0]: https://github.com/rjmalves/inewave/compare/v1.10.4...v1.11.0
[1.10.4]: https://github.com/rjmalves/inewave/compare/v1.10.3...v1.10.4
[1.10.3]: https://github.com/rjmalves/inewave/compare/v1.10.2...v1.10.3
[1.10.2]: https://github.com/rjmalves/inewave/compare/v1.10.1...v1.10.2
[1.10.1]: https://github.com/rjmalves/inewave/compare/v1.10.0...v1.10.1
[1.10.0]: https://github.com/rjmalves/inewave/compare/v1.9.2...v1.10.0
[1.9.2]: https://github.com/rjmalves/inewave/compare/v1.9.1...v1.9.2
[1.9.1]: https://github.com/rjmalves/inewave/compare/v1.9.0...v1.9.1
[1.9.0]: https://github.com/rjmalves/inewave/compare/v1.8.1...v1.9.0
[1.8.1]: https://github.com/rjmalves/inewave/compare/v1.8.0...v1.8.1
[1.8.0]: https://github.com/rjmalves/inewave/compare/v1.7.5...v1.8.0
[1.7.5]: https://github.com/rjmalves/inewave/compare/v1.7.4...v1.7.5
[1.7.4]: https://github.com/rjmalves/inewave/compare/v1.7.3...v1.7.4
[1.7.3]: https://github.com/rjmalves/inewave/compare/v1.7.2...v1.7.3
[1.7.2]: https://github.com/rjmalves/inewave/compare/v1.7.1...v1.7.2
[1.7.1]: https://github.com/rjmalves/inewave/compare/v1.7.0...v1.7.1
[1.7.0]: https://github.com/rjmalves/inewave/compare/v1.6.0...v1.7.0
[1.6.0]: https://github.com/rjmalves/inewave/compare/v1.5.7...v1.6.0
[1.5.7]: https://github.com/rjmalves/inewave/compare/v1.5.6...v1.5.7
[1.5.6]: https://github.com/rjmalves/inewave/compare/v1.5.5...v1.5.6
[1.5.5]: https://github.com/rjmalves/inewave/compare/v1.5.4...v1.5.5
[1.5.4]: https://github.com/rjmalves/inewave/compare/v1.5.3...v1.5.4
[1.5.3]: https://github.com/rjmalves/inewave/compare/v1.5.2...v1.5.3
[1.5.2]: https://github.com/rjmalves/inewave/compare/v1.5.1...v1.5.2
[1.5.1]: https://github.com/rjmalves/inewave/compare/v1.5.0...v1.5.1
[1.5.0]: https://github.com/rjmalves/inewave/compare/v1.4.0...v1.5.0
[1.4.0]: https://github.com/rjmalves/inewave/compare/v1.3.0...v1.4.0
[1.3.0]: https://github.com/rjmalves/inewave/compare/v1.2.2...v1.3.0
[1.2.2]: https://github.com/rjmalves/inewave/compare/v1.2.1...v1.2.2
[1.2.1]: https://github.com/rjmalves/inewave/compare/v1.2.0...v1.2.1
[1.2.0]: https://github.com/rjmalves/inewave/compare/v1.1.2...v1.2.0
[1.1.2]: https://github.com/rjmalves/inewave/compare/v1.1.1...v1.1.2
[1.1.1]: https://github.com/rjmalves/inewave/compare/v1.1.0...v1.1.1
[1.1.0]: https://github.com/rjmalves/inewave/compare/v1.0.0...v1.1.0
[1.0.0]: https://github.com/rjmalves/inewave/compare/v0.0.98...v1.0.0
[0.0.98]: https://github.com/rjmalves/inewave/releases/tag/v0.0.98
