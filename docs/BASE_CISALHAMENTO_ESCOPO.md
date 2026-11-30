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

Geometria dos furos de fabricação, condições das hastes e detalhe da barra
devem vir das entradas e fontes declaradas. A simplificação de folga de
contato está definida abaixo. Não inventar valores, distribuição igual
entre hastes, pré-tração ou condições de apoio para completar o modelo.

## Montagem confirmada e retomada — 30/11/2026

Após o reboot e a conferência da emenda no app, o usuário retomou a base e
definiu:

- Porca de nivelamento sob a placa.
- Grout envolvendo os chumbadores, sem trecho livre em bainha na camada de
  grout. Faces externas descendo a 45° a partir das extremidades da placa.
- Folga inicial radial **zero apenas no contato da simulação**. O desenho
  conserva um furo maior que a haste, conforme a referência aplicável da
  NBR 8800 ou do livro de Ildony, a conferir para o diâmetro selecionado.

Com espessura de grout `e` e placa `L × B`, a interpretação geométrica
confirmada resulta no contorno superior `L × B` e inferior
`(L + 2e) × (B + 2e)`. Esse contorno não aumenta a área da placa nem define
automaticamente uma dispersão resistente da pressão a 45°.

Folga zero significa contato normal inicialmente fechado, com possibilidade
de separação; não significa solda, aderência ou vínculo rígido haste–placa.
Preservar o furo físico nas áreas líquidas, distâncias de borda, interferências
e desenho. O diâmetro de passo usado na haste também permanece distinto do
diâmetro nominal: trocar apenas o diâmetro do furo pelo nominal não elimina
a distância até uma haste modelada com diâmetro de passo.

A hipótese elimina a etapa de escorregamento até encostar no furo, mas não
justifica `V/n` nem garante resultados conservadores frente às tolerâncias
reais de montagem. Na alternativa por barra, manter apenas a barra como
caminho de V; as ações axiais nos chumbadores continuam presentes.

A porca inferior permite apoio compressivo local e pode alterar a rotação
relativa haste–placa. O contato com grout continua necessário: não atribuir
toda a compressão às porcas, não impor engaste perfeito e não inferir
aderência haste–grout apenas porque o grout envolve a haste.

**Dado ainda não declarado:** existência de arruela entre porca inferior e
placa. Registrar como pendente, sem acrescentar ou retirar a peça por
inferência. Suas dimensões e as da porca serão necessárias à geometria local.
O furo de fabricação ainda exige confirmação da referência aplicável; não
transferir automaticamente a expressão de arruelas soldadas da NBR 8800,
6.7.2.5, para contato direto no furo sem arruela soldada.

### Implementação desta etapa

`LocalBase.prepare_contact()` prepara a montagem declarada, preserva os
dados físicos, separa folga física da folga de contato, calcula os contornos
do grout e rejeita sua extrapolação para fora do bloco. Aceita somente as
duas alternativas de V, sem migração silenciosa das opções antigas. A
existência da arruela inferior tem três estados: sim, não e pendente.

Essa saída é identificada como **preparação**, com `solver_ready=false` e
`qualified_for_design=false`. O gerador histórico de entrada CalculiX
rejeita essa preparação explicitamente. Não foram implementados nesta
etapa o contato completo nem uma nova solução de equilíbrio da base.
Permanecem necessárias adaptação do solver, validação dos componentes,
convergência e integração resistente antes da liberação no app.

Referências conferidas para distinguir configuração e hipótese de análise:

- NBR 8800:2024 fornecida, 6.7.1, Figura 21 e 6.7.2.3–6.7.2.5
  (PDF, páginas 122–124 e 129–130). Não houve nova adoção de diâmetros de furo.
- [IDEA StatiCa — Anchoring plates options](https://www.ideastatica.com/support-center/support-center-knowledge-base/anchoring-plates-options):
  influência das porcas superior/inferior no comportamento axial e
  rotacional. As idealizações específicas do software não são regras NBR
  e não foram copiadas como engaste perfeito.

## Pesquisa e estado do trabalho

A falta de atrito em uma implementação externa deixa de ser motivo para
descartá-la. O `anchorplate` examinado continua sem um caminho de cisalhamento
no plano/chumbadores, conforme o README consultado; sua utilidade parcial
para flexão e contato normal não equivale a um modelo completo das opções.

Na primeira correção de escopo, somente os registros foram atualizados e a
base continuou pausada. A retomada posterior e a preparação implementada
estão registradas acima. Nenhuma nova simulação foi executada; o histórico
numérico foi preservado sem reinterpretá-lo como solução do escopo atual.
