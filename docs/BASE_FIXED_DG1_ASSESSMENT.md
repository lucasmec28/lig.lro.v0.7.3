# Base W engastada — leitura do DG1 enviado pelo usuário

Data: 27/11/2026. Documento de definição do método; não é uma memória de
cálculo de projeto nem aprovação da base enrijecida.

## Fonte recebida e conferida

AISC Design Guide 1, *Base Connection Design for Steel Structures*, terceira
edição (2024), 220 páginas PDF. Arquivo recebido:
`900064977-AISC-Design-Guide-01-Base-Connection-Design-for-Steel-Structures-3rd-Ed(1).pdf`.
SHA-256: `f9b94d541b2e89604b0dc9aeccfbee49b3db3651f52b0092f29ac87a4033774e`.

A numeração impressa começa dez páginas depois do início do PDF: página
impressa 12 corresponde à página PDF 22, por exemplo. Conferência visual
realizada nas páginas PDF 22, 107 e 108; leitura do texto de 36–38, 80–82,
113–114 e 207–212. Essas páginas confirmam o conteúdo da edição consultada
anteriormente; o novo arquivo passa a ser a fonte fornecida pelo usuário.

Errata oficial identificada na AISC: 23/05/2025, primeira impressão da
terceira edição. Lista afeta páginas impressas 28, 29, 36, 53, 56, 66, 77 e 80.
O índice oficial e o texto indexado foram consultados; download direto do PDF
retornou HTTP 403. Não confundir esta lista com a errata de 2016 da 2ª edição.
https://www.aisc.org/media/22mmv1en/design-guide-1-3rd-ed-revisions-and-errata-list-1.pdf
https://www.aisc.org/aisc/publications/revisions-and-errata/

## Aplicação ao detalhe solicitado

| Trecho do DG1 | Página impressa / PDF | O que sustenta | Limite para o aplicativo |
|---|---|---|---|
| 3.2.1, enrijecimento e Fig. 3-2 | 12 / 22 | Diversos arranjos de chumbadores; possibilidades de análise elástica com caminho de esforços estabelecido ou de linhas de plastificação | As fórmulas simplificadas não dimensionam genericamente bases com nervuras; os desenhos de chumbadores não são um método de distribuição |
| 4.3.2, tração | 26–28 / 36–38 | Coerência entre forças nos chumbadores, faixas de placa e comprimentos efetivos de solda; influência das rigidezes relativas | Não autoriza dividir N igualmente em qualquer arranjo nem atribuir toda a solda como efetiva |
| Exemplo 4.7-3 | 70–75 / 80–85 | Base sob tração centrada e faixas locais de transferência | Não é o caso geral de N/M com seis nervuras |
| Exemplo 4.7-7 e Figs. 4-28/29 | 97–104 / 107–114 | Oito chumbadores com tração e corte de um contraventamento, faixas a 45° e soldas locais | O detalhe tem gusset de contraventamento e chapa inferior de montagem; a repartição igual decorre da concentricidade descrita naquele exemplo. Não representa o arranjo de seis nervuras da base do usuário |
| Apêndice D | 197–202 / 207–212 | Análise local por elementos finitos para obter esforços nos componentes, contato, forças nas barras e momentos da placa | Orienta geometria, contato, rigidez, convergência e comparação com ensaios; não fornece uma fórmula fechada universal |

## Alternativa técnica concreta para cobrir todos os arranjos

A alternativa indicada para avaliação é uma análise elástica local por
elementos finitos, seguindo o Apêndice D. Ela permitiria representar as duas
nervuras alinhadas à alma, as quatro nos prolongamentos das mesas e as posições
reais de cada chumbador. Não equivale a assumir que a placa seja rígida.

Contrato do modelo proposto, antes da implementação:

1. Coluna com seção real; placa, nervuras, arruelas e chumbadores nas posições
   físicas. Dimensões do graute e bloco efetivamente informadas. Manter a
   distinção entre chapa de base, arruela superior e apoio enterrado.
2. Representar compatibilidade nas juntas soldadas e abertura/contato entre
   placa e graute. O modelo de transferência de cortante deve corresponder ao
   mecanismo escolhido; não somar automaticamente atrito, chave e barras.
3. Preservar os esforços majorados na face superior da placa. Se o trecho
   numérico da coluna for carregado no topo, transportar as ações sem duplicar
   V vezes a altura, nem alterar o momento solicitado na base.
4. Modelar a extensão resistente real dos chumbadores e as rigidezes dos
   materiais. Nenhum comprimento, vínculo ou mola de fundação será criado
   silenciosamente. Valores de exemplo não são dados de uma base real.
5. Obter forças por chumbador, esforços nas nervuras e soldas e momentos nos
   cortes da placa. O Apêndice D orienta integrar/interpretar esforços; uma
   comparação isolada do maior pico nodal de tensão com fy não demonstra
   o dimensionamento completo.
6. Verificar os componentes metálicos pelas regras aplicáveis da NBR 8800.
   A distribuição local complementar deve ser identificada como tal. Não
   converter automaticamente fatores LRFD/ASD em coeficientes NBR.
7. Validar equilíbrio, resposta a casos de referência e convergência da malha
   antes de liberar crédito resistente. O guia remete a dados experimentais
   de referência na AISC. Não adotar uma tolerância de validação sem definição.

A análise do bloco armado e a estabilidade global da estrutura continuam fora
deste módulo. O contato local integra o equilíbrio da ligação. O cone de
tração, se selecionado, conserva sua identificação como verificação complementar.

## Consequência para a etapa atual

O guia fornece respaldo para desenvolver um modelo local, mas não substitui
a definição/validação desse motor. Incluir análise por elementos finitos é uma
ampliação do motor do aplicativo, não uma alteração de fatores nas fórmulas
atuais. A alternativa exclusivamente analítica exige um caminho de esforços
por componentes demonstrado para cada arranjo; não foi demonstrado para o
conjunto completo solicitado.

A geometria e os 4/6/8 chumbadores externos já estão no ramo de revisão, sem
publicação. Nenhuma resistência de nervura ou distribuição de chumbadores
internos foi habilitada a partir da leitura do guia. A pergunta anterior sobre
a existência de uma referência foi respondida com este arquivo. A inclusão do motor local já foi autorizada pelo usuário. Falta implementá-lo
e validá-lo; não há nova autorização pendente sobre essa escolha.


## Complementação da leitura após o reboot

Apêndice D relido integralmente no PDF fornecido (páginas 207–212).
D.4.1/D.4.2 orientam coluna de pelo menos 5d no modelo e ações equivalentes
na face da placa. A relação de E do concreto em D.5 usa psi; converter f'c
e o resultado antes de usar MPa. A tolerância de malha é critério adotado,
não percentual prescrito automaticamente pelo guia.

Fonte complementar original: Ahmad S. Hassan (2022), *Seismic Performance
of Dissipative, Biaxially loaded and Embedded Column Base Connections*,
dissertação, University of California, Davis.
https://escholarship.org/uc/item/3fz0b8mh
Capítulo 3, páginas impressas 53–56 / PDF 61–64: modelo de cascas MITC4,
molas axiais e fundação equivalente calibrada; a expressão de rigidez depende
de unidades. Não foi substituída por mola arbitrária E/t nem implementada
como se fosse o modelo contínuo do Apêndice D. O texto separa a transferência
de cortante das forças axiais examinadas; preservar seu domínio.

AISC disponibiliza ensaios em “Benchmark Data” na página do DG1. O acesso
direto retornou HTTP 403 em 27/11/2026. Link identificado:
https://vpn2.modernsteel.com/globalassets/aisc/publications/design-guides/d801-24-bonus-material/benchmark-data.zip
Foi solicitado ao usuário o ZIP. Essa indisponibilidade não deve ser descrita
como proibição normativa de outras referências de validação.
