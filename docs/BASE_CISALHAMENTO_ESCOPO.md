# Base W — caminhos de cisalhamento definidos pelo usuário

30/11/2026. Esta definição prevalece sobre as hipóteses dos protótipos e
sobre a pesquisa anterior de implementação reutilizável.

## Duas opções do aplicativo

1. **Cisalhamento pelos chumbadores.** Transferência por contato das hastes
   com as paredes dos furos da placa de base. Sem arruelas soldadas à placa.
2. **Cisalhamento pela barra de cisalhamento.** O caminho resistente ao
   cortante é a barra de cisalhamento.

São alternativas de transferência de V. Não somar resistência por atrito
placa–apoio a nenhuma delas; não repartir V entre barra e chumbadores sem
nova definição expressa do usuário. A opção de cisalhamento não apaga as
ações axiais nos chumbadores decorrentes de N/M.

O contato normal placa–apoio continua distinto desse caminho tangencial:
a formulação deve representar compressão e abertura, sem atribuir ao apoio
uma parcela de V por atrito ou por restrição tangencial artificial.

## Consequência para o protótipo existente

O protótipo em `tools/base_shell` possui casos históricos com atrito/aderência,
conectores axiais e arruelas vinculadas por sobreposição soldada. Essa
montagem não representa a opção agora explicitada pelo usuário. Seus
resultados de distribuição de esforços não qualificam essas duas opções.

Retirar o algoritmo de atrito não implementa automaticamente os caminhos
de V: a retomada deve representar o contato haste–furo ou a barra de
cisalhamento, conforme a opção selecionada. Não substituir o contato nos
furos por arruelas soldadas ou por vínculos rígidos sem justificativa.

Geometria/folgas dos furos, condições das hastes e detalhe da barra devem
vir das entradas e fontes declaradas. Não inventar valores, distribuição
igual entre hastes, pré-tração ou condições de apoio para completar o modelo.

## Pesquisa e estado do trabalho

A falta de atrito em uma implementação externa deixa de ser motivo para
descartá-la. O `anchorplate` examinado continua sem um caminho de cisalhamento
no plano/chumbadores, conforme o README consultado; sua utilidade parcial
para flexão e contato normal não equivale a um modelo completo das opções.

Nesta correção foram atualizados somente os registros de escopo; não foi
alterado ou executado o motor numérico. A base permanece pausada e sem
aprovação, com a end plate de momento como etapa corrente. Histórico
numérico preservado para rastreabilidade, sem reinterpretá-lo como solução
do escopo corrigido.
