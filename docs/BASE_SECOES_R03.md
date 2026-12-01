# Placa de base engastada com nervuras — verificação por seções físicas

Revisão R03, 1º de dezembro de 2026. Caso de referência sintético no ramo de desenvolvimento. Placa de 180 × 140 × 25 mm, quatro chumbadores, seis nervuras, N = 40 kN de compressão, M = 3 kN·m e V = 2 kN. Foram mantidos o graute a 45°, as porcas de nivelamento diretamente sob a placa, o contato sem atrito e o furo de 17 mm ajustado à haste somente na malha. O diâmetro físico do furo é 22 mm. Os cortes e as ações foram avaliados no meio modelo simétrico.

## Placa

Na face externa da mesa, no corte x = +40 mm, a faixa entre y = 6,25 e 30 mm abrange a região entre a borda do prolongamento da alma e a extremidade da mesa. O momento normal é a integral de σxx vezes a distância ao plano médio. O de torção é a integral correspondente de τxy. Dividir pela largura da faixa fornece as médias seccionais a seguir. A grade de picos da revisão R02 permanece um diagnóstico distinto.

| Fator | Nós | Elementos C3D10 | Momento fletor médio (N·mm/mm) | Momento de torção médio (N·mm/mm) | Erro global normalizado |
|---:|---:|---:|---:|---:|---:|
| 2,00 | 35.524 | 18.554 | -1.874,51 | -217,43 | 1.32e-07 |
| 1,00 | 64.912 | 34.981 | -2.210,01 | -363,98 | 4.33e-08 |
| 0,80 | 102.342 | 56.704 | -2.109,46 | -322,55 | 1.78e-08 |
| 0,65 | 154.798 | 87.952 | -2.134,81 | -340,96 | 1.91e-08 |

Na última passagem de malha, a variação nessa faixa foi 1,19% em flexão e 5,40% em torção. O comparador usa o maior módulo do par como denominador e preserva o sinal no numerador. O limite de 5% provém da entrada do caso sintético. Ele avalia a variação entre malhas. A resistência da ligação requer as verificações dos materiais e detalhes correspondentes.

| Corte físico na placa (mm) | Flexão mais fina (N·mm/mm) | Variação (%) | Torção mais fina (N·mm/mm) | Variação (%) |
|---|---:|---:|---:|---:|
| x=-40, y=[0,6.25] | 623,81 | 2,24 | 14,73 | 9,69 |
| x=-40, y=[6.25,30] | 873,02 | 2,72 | -89,31 | 7,14 |
| x=-40, y=[30,70] | 757,93 | 3,50 | -59,93 | 5,97 |
| x=40, y=[0,6.25] | -1.768,16 | 0,42 | -95,85 | 0,15 |
| x=40, y=[6.25,30] | -2.134,81 | 1,19 | -340,96 | 5,40 |
| x=40, y=[30,70] | -1.874,73 | 1,76 | -361,67 | 8,68 |
| y=30, x=[-40,-30] | 239,99 | 0,03 | -93,86 | 3,48 |
| y=30, x=[-30,30] | -285,79 | 0,72 | -91,16 | 0,10 |
| y=30, x=[30,40] | -950,93 | 0,29 | -144,74 | 3,83 |
| y=6.25, x=[-90,-40] | 301,32 | 5,30 | -88,66 | 2,02 |
| y=6.25, x=[40,90] | -1.295,95 | 2,08 | -425,81 | 4,45 |

Entre as duas malhas finais, 6 das 22 combinações de corte e componente ultrapassaram o limite em pelo menos um dos dois lados da seção. O JSON contém os dois limites unilaterais. O maior valor tabulado não é um limite garantido para uma tensão pontual ou para direções de corte não examinadas.

Das seis combinações acima de 5%, cinco são de torção e uma é de flexão. A maior variação relativa, 9,69%, correspondeu a uma diferença absoluta de 1,43 N·mm/mm em uma faixa com torção baixa. Na porção externa da face x = +40 mm, a torção de maior magnitude passou de −330,27 para −361,67 N·mm/mm, uma variação de 8,68%.

As faixas completas de 5 mm de extensão em x, centradas nas faces das mesas e abrangendo toda a meia largura, receberam uma conferência por trabalho virtual. A primeira recuperação integra a tensão calculada pelos deslocamentos. A segunda usa as forças nodais equivalentes obtidas das tensões impressas nos pontos de Gauss e o mesmo campo de deslocamento virtual. As duas recuperações usam a mesma solução de elementos finitos. Comparação do momento em torno de y na última malha:

| Centro da faixa | Integração direta (N·mm) | Trabalho virtual (N·mm) | Diferença em relação ao trabalho virtual |
|---|---:|---:|---:|
| x=-40 mm | 56.885,83 | 57.060,45 | 0,31% |
| x=40 mm | -141.897,19 | -142.228,01 | 0,23% |

## Coluna, nervuras e interface soldada

O corpo livre inclui as duas mesas, a alma e as nervuras presentes na meia geometria. As forças nodais dos elementos sólidos da parte superior fornecem a resultante transmitida à placa. Na última malha, os resíduos em Fx, Fz e My foram, respectivamente, 0,00006 / 0,00003 / 0,00341 (N, N e N·mm). A referência de equilíbrio no topo da placa é +1 kN, −20 kN e +1,5 kN·m.

A tabela compara a força vertical integrada diretamente na face inferior do membro com a força obtida pela projeção equilibrada no mesmo trecho. A projeção reproduz o trabalho virtual das forças nodais com funções quadráticas contínuas na superfície. A continuidade nas bordas comuns é uma hipótese dessa reconstrução. As duas colunas representam demandas no modelo elástico de união perfeita. O pé e a garganta dos filetes não estão discretizados.

| Componente na meia geometria | Fz direto (kN) | Fz equilibrado (kN) | Diferença relativa ao equilibrado |
|---|---:|---:|---:|
| FLANGE1 | 4,108 | 3,880 | 5,89% |
| FLANGE2 | -10,064 | -9,568 | 5,18% |
| WEB | -3,038 | -2,926 | 3,83% |
| NA1 | 1,760 | 1,630 | 7,98% |
| NA2 | -7,039 | -6,581 | 6,96% |
| NM2 | 3,534 | 3,188 | 10,87% |
| NM4 | -10,541 | -9,624 | 9,53% |

## Chumbadores e graute

As forças e os momentos em cada seção da haste foram obtidos pelo equilíbrio de todo o conjunto acima do corte. Entram a arruela superior, o contato haste–furo, a porca inferior e o graute conforme a posição do corte. Não há repartição presumida da reação entre porca e graute. A integração direta usa as tensões em uma seção da malha da haste. Nas interfaces ela fica a 0,0001 mm do plano, do lado especificado. A referência de contato abaixo usa o eixo deslocado. O JSON também conserva as resultantes no eixo nominal. São valores do último refinamento.

| Barra e seção | Força axial por equilíbrio / tensões (kN; tração positiva) | Flexão resultante por equilíbrio / tensões (N·mm) |
|---|---:|---:|
| A2, dentro da arruela | 3,779 / 3,785 | 1.118,7 / 1.151,4 |
| A2, face inferior da placa | 3,779 / 3,895 | 7.486,2 / 7.458,9 |
| A2, abaixo da porca inferior | 3,779 / 3,837 | 1.912,1 / 2.014,5 |
| A2, topo do concreto | 3,779 / 3,779 | 77,9 / 66,5 |
| A4, dentro da arruela | 0,064 / 0,062 | 1.550,7 / 1.562,8 |
| A4, face inferior da placa | 0,064 / 0,154 | 9.769,5 / 10.679,1 |
| A4, abaixo da porca inferior | -2,463 / -2,529 | 6.831,0 / 7.196,3 |
| A4, topo do concreto | -2,463 / -2,463 | 400,6 / 392,7 |

Na interface placa–graute da meia geometria, o solver registrou 4.625,0 mm² de contato e 18,555 kN de compressão. A pressão média correspondente é 4,012 MPa. Essa grandeza exclui as porcas inferiores e não representa o pico de pressão local.

A integração de controle das hastes na malha final também foi repetida com ordem radial 48 (192 direções), além da ordem 32 (128 direções) do JSON. A maior diferença absoluta por componente, entre as oito seções, foi 3,40 N para as forças e 72,57 N·mm para os momentos. Na face inferior da placa do A4, a diferença de cerca de 910 N·mm entre o momento resultante por contato e por tensões merece tratamento próprio.

## Decisão e reprodução

A verificação de equilíbrio global e a recuperação das resultantes no conjunto coluna–nervuras estão concluídas para este caso. O motor local não atingiu o critério de convergência do caso nas seis combinações identificadas. O resultado resistente global da placa de base permanece pendente. A diferença entre as recuperações locais precisa ser resolvida ou coberta por uma envoltória demonstrada para o dimensionamento. Para a solda, também é necessário aplicar a resistência à geometria de garganta efetivamente especificada. Os sete ensaios disponíveis no pacote de referência têm geometrias próprias. A leitura das suas 15 curvas foi testada e o caso sintético desta revisão não foi confrontado como se reproduzisse esses ensaios. A revisão R03 integra o ramo experimental.

Para reproduzir, gerar os casos com o comando de BASE_FURO_ELASTICO_20261130.md, variando apenas o fator de malha em 2, 1, 0.8 e 0.65. Em seguida:

~~~sh
python -m tools.base_cfe.section_review CASO_2 CASO_1 CASO_08 CASO_065 --output secoes.json
~~~

O arquivo BASE_SECOES_R03.json registra as seções, as forças de contato completas, as comparações e os hashes das entradas e saídas do solver. O procedimento rejeita um conjunto de dados incompleto, alterado ou diferente entre refinamentos. Os 195 testes da família de placa de base passaram nesta revisão, incluindo os que leem o conjunto experimental recebido. Os testes incluem um sólido com solução analítica de flexão e cisalhamento e uma tração conhecida aplicada em duas superfícies adjacentes.
