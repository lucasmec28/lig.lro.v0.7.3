# Placa de base W rotulada · Tipo 2 · R03

O cartão analítico trata um pilar W centrado, placa retangular, quatro chumbadores internos em malha quadrada, ação axial e cortante no plano da alma na face superior da placa. N positivo comprime. V pode ter ambos os sinais. O momento externo é nulo. A configuração avançada anterior continua disponível.

## O que conferir ao lançar a ligação

1. Selecione o perfil, a placa, a bitola e o detalhe de fabricação. O detalhe atual supõe contato integral, soldas de penetração total na alma e nas mesas, porcas pesadas e arruelas especiais. O arquivo antigo em versão 1 conserva a geometria anterior, com confirmação de montagem pendente.
2. Escolha um caminho para V. O atrito só mobiliza resistência com compressão de contato. As arruelas soldadas requerem filetes nas quatro bordas. A faixa apresentada para a perna considera a chapa, a arruela, o comprimento dos filetes e a folga estimada até a concordância do perfil. Verifique o raio do perfil fornecido e o acesso para soldar.
3. Informe o bloco e o embutimento efetivo medido do topo do concreto à face superior da porca enterrada. O comprimento até a ponta inclui a altura da porca e uma ponta de uma bitola. A altura mínima da porca controla o alcance de h₁ e a máxima controla o cobrimento e a folga para montagem. Confira essas medidas em fabricação. O cobrimento livre adotado é de 76,2 mm nas laterais e no fundo.
4. Leia a conclusão e as condições de montagem junto com o maior índice resistente. Uma interferência ou dimensão insuficiente pode reprovar o detalhe mesmo com índice resistente inferior a 1. As memórias simplificada e completa incluem essas condições.

## Referências e limites

A ABNT NBR 8800:2024, com a Errata 1:2025, trata do encaminhamento de esforços no item 6.7. Para o bloco, aplica-se o maior valor entre as dimensões de referência da Tabela 18 corrigida e as necessárias para a placa e a saia de graute. A altura considera também o comprimento real do bloco. Assim, um comprimento de 1.100 mm requer altura de pelo menos 1.100 mm nesse critério, mesmo quando o comprimento mínimo calculado é 900 mm.

O detalhe atual adota o maior entre o passo da tabela e quatro diâmetros arredondados para cima em milímetros. A montagem de 1 pol. fica com 102 mm de passo, enquanto a tabela traz 100 mm. O aplicativo compara as dimensões e calcula a ancoragem com a geometria informada pelo ACI 318-19, capítulo 17, para concreto normal fissurado, sem crédito de armadura suplementar. O cálculo de ancoragem abrange embutimentos efetivos até 635 mm. Soluções diferentes da tabela exigem justificativa própria, conforme o item 6.7.1.1. O aplicativo não atribui a elas atendimento prescritivo automático pelo item 6.7.1.5. O dimensionamento civil do bloco e de sua armadura segue separado.

Para a porca de 1 pol., a altura varia de 0,956 a 1,012 pol. Com uma bitola de ponta abaixo da porca, o menor hef inteiro que garante h₁ de 465 mm é 416 mm. Um hef de 415 mm poderia parecer suficiente se fosse usada apenas a altura máxima da porca. Quando as hastes são solicitadas à tração ou ao corte, o comprimento inferior insuficiente condiciona a conclusão. Sem solicitação nas hastes, a comparação geométrica continua disponível. O detalhamento de roscas usa o maior entre a referência da tabela e a dimensão para acomodar a montagem. A rosca inferior de 1 pol. resulta em 52 mm após arredondamento para cima. A tolerância de altura foi conferida na [tabela de porcas hexagonais pesadas](https://www.aftfasteners.com/heavy-hex-nuts-dimensions-technical-information/).

A tela e a memória indicam o diâmetro e o passo S da armadura mínima da Tabela 18. A nota h requer o recálculo da armadura mínima se a distância dₐ entre os eixos do chumbador e da armadura vertical exceder o limite. A estimativa exibida usa o menor comprimento entre h₁ e a ponta efetiva mínima, desconta metade da soma da rosca inferior adotada e da bitola, e divide o resultado por dois. A disposição real da armadura e o dimensionamento pela NBR 6118 permanecem com o projetista civil.

Em tração, o cálculo inclui a flexão e a punção da arruela superior também quando a transferência de corte selecionada é por atrito e V é nulo. Se a faixa de tração exceder a alma reta, a verificação de interação da união pilar–placa fica sem resultado até se definir a distribuição.

### Corte pelas hastes

O programa compara a divisão entre quatro hastes com a mobilização da linha dianteira ou da linha oposta. A força individual máxima é Q = |V|/2. O cálculo da solda da arruela conserva a força resistente de corte sem redução da haste, conforme o item 6.7.2.5. Os modelos complementares usam as ações efetivas.

- **Haste.** O braço em curvatura reversa é er = (tp + ta/2)/2, com tp e ta iguais às espessuras da placa e da arruela. A verificação suplementar emprega Mr = Q er, área bruta πdb²/4, módulo plástico db³/6 e interação quadrática de tensão normal e cisalhamento. Referências no AISC Design Guide 1, 3ª edição, §4.3.3, e no comentário C-J3-4a da AISC 360.
- **Alma e solda.** A transferência até a face superior da placa inclui o binário |V| (er + ta/2). Na alma reta, a tensão de flexão se soma em módulo à parcela axial no envelope linear com cisalhamento.
- **Placa perfurada.** A faixa longitudinal por lado recebe |V|/2. As verificações das seções bruta e líquida e dos caminhos de rasgamento com um e dois furos usam os itens 6.5.5 e 6.5.6 da NBR 8800. A abertura descontada é o diâmetro do furo mais 2 mm. A largura transversal líquida bn desconta duas aberturas. A verificação elástica complementar usa An = bn tp, Wn = bn tp²/6 e Mloc = |V| (er + ta/2 + tp/2). O momento local é transportado entre seções e não é somado como ação externa.
- **Contato local.** Com V nas hastes e N de compressão, compara-se N/(L B − π df²) ao limite de contato. Em tração, a pressão Ti/(s² − π df²/4) em cada arruela é comparada ao menor fy/γa1 dos aços em contato. df é o diâmetro físico do furo na placa e s é o lado da arruela. A conferência analítica permanece disponível se o painel numérico ficar indisponível.

### Painel local sob N e V

No detalhe atual com corte pelas hastes, o aplicativo resolve também uma placa de Mindlin com membrana elástica e aberturas. Esse complemento avalia a interação da flexão devida a N com a transmissão do corte. A conclusão favorável para essa rota identifica o modelo complementar. O método e os limites de tolerância são escolhas de engenharia do aplicativo. A NBR 8800 não prescreve essa discretização.

1. A origem fica no centro da placa, com x paralelo à alma e z positivo para cima. O cálculo usa meia placa por simetria em y. O contorno externo fica livre. Os nós sob a seção W são rigidamente vinculados ao pilar, admitindo solda de penetração total. As concordâncias ficam fora da área rígida. Os furos são polígonos regulares circunscritos, com 32 e 48 lados. O refinamento aproxima a abertura física e preserva o equilíbrio das forças.
2. Em compressão, a reação do graute é uniforme na área sem furos. Em tração, cada arruela carrega a placa em sua projeção quadrada, descontado o furo da placa. As duas malhas usam a área de contato efetivamente discretizada. O programa combina essa pressão com cada uma das três distribuições de V, mantendo o sinal do corte.
3. Os quatro filetes de cada arruela recebem carregamento de linha com qx = −Q/(4s), qz = Q (er + ta/2) ξ/(2s³/3) e my = qx tp/2. Q representa a parcela assinada de V da haste e ξ a abscissa relativa ao centro da arruela. Integram-se as ações de linha com as funções de forma. A resultante vertical do binário é nula. O seu momento e a translação ao plano médio recuperam o mesmo Mloc das seções analíticas.
4. O elemento de quatro nós tem cinco graus de liberdade por nó. A membrana é bilinear, com interpolação de corte transversal MITC4 nas arestas e quadratura 2 × 2. Adotam-se E de 200.000 MPa, ν de 0,30 e fator de corte de 5/6. A formulação de referência é a de Bathe e Dvorkin (1985), *International Journal for Numerical Methods in Engineering*, 21, 367–383, disponível nas [referências do MIT](https://ocw.mit.edu/courses/res-2-002-finite-element-procedures-for-solids-and-structures-spring-2010/88005034d8e87475fde6594c6c8335d0_MITRES2_002S10_lec20.pdf). O braço de curvatura reversa vem do [AISC Design Guide 1, 3ª edição, §4.3.3](https://welovesteelconstruction.ssi-steel.com/wp-content/uploads/2024/10/Design_Guide_01__Base_Plate_and_Anchor_Rod_Design_3rd-Edition.pdf#page=44).
5. Em cada ponto de integração, as tensões no plano são calculadas nas duas faces com membrana e flexão simultâneas. A envoltória inclui o pico de corte transversal τt = 1,5 √(Qx² + Qy²)/tp. O valor √[σx² − σx σy + σy² + 3(τxy² + τt²)] é comparado a fy/1,10. Combinar picos de face e de meia espessura é uma triagem elástica. Uma ultrapassagem exige revisão do detalhe ou análise mais refinada.
6. O programa compara as reações a N, V e ao momento local com tolerância de 10⁻⁷. Em cada distribuição, a variação do pico entre 8 e 12 divisões por filete deve ser de até 10% do valor da malha fina. Vale o maior pico das malhas e das distribuições. Sensibilidade excessiva, falta de equilíbrio, painel indisponível ou geometria fora da faixa impedem uma conclusão favorável. A memória detalha os valores de cada distribuição e preserva os resultados analíticos.

A comparação entre duas malhas detecta sensibilidade numérica e não garante convergência de tensões singulares nas quinas dos vínculos. A análise pressupõe seção W rígida, arruelas centradas, sem calços, apoio contínuo, solicitação estática e mobilização simétrica de ao menos um par de hastes. Folgas assimétricas, ação de uma única haste, efeito de alavanca, contato não linear, plastificação e tensões tridimensionais localizadas exigem avaliação própria. O detalhe e essas hipóteses precisam ser confirmados antes do uso.

## Casos de referência e regressão

Os casos abaixo partem da placa A36 de 3/4 pol., hastes de 1 pol., bloco 900 × 650 × 950 mm, concreto de 30 MPa e graute de 60 MPa. O embutimento é 300 mm, salvo indicação em contrário.

| Perfil | N / V em kN | Resultado esperado |
| --- | --- | --- |
| W 250 × 44,8 | +150 / +22 por atrito | Atende no domínio da ligação. Índice resistente 0,663. |
| W 250 × 44,8 | +150 / +22 pelas hastes | Painel com 161,77 MPa e variação de 2,15%. Resultado condicionado ao comprimento enterrado. |
| W 250 × 44,8 | −100 / 0 | Cone com índice 0,719. O comprimento de 349,7 a 351,1 mm fica abaixo do h₁ de referência de 465 mm. |
| W 250 × 44,8 | −100 / 0 com hef de 420 mm | Atende no domínio da ligação. Verificam-se ambas as condições da arruela superior. |
| W 250 × 44,8 | −100 / ±22 pelas hastes | Interação de ancoragem 0,950. Seção perfurada 0,435. Conclusão condicionada. |
| W 250 × 44,8 | −100 / ±22 pelas hastes, hef de 420 mm | Atende no modelo complementar. Painel com 172,36 MPa e variação de 4,45%. Interação da ancoragem com índice de 0,950. |
| W 200 × 15,0 | +30 / +4, haste de 7/8 pol., hef de 440 mm | Variação dos picos acima de 10%. Painel sem crédito de resistência e conclusão condicionada. |
| W 200 × 31,3 | +30 / +4 pelas hastes | Folga estimada de 4,13 mm junto à concordância, insuficiente para filete de 5 mm. |
| W 310 × 52,0 | +700 / +125 pelas hastes | Excedem o limite a placa, a haste, a união e a resistência do concreto ao corte. |

A suíte `tests/test_rotulada_analitica.py` confere valores de referência, sinais opostos de V, ações nulas, interferências, tolerâncias da porca, bloco alongado, navegação, persistência e geração de DOCX e PDF. Os testes numéricos incluem campo afim e movimento rígido em elemento distorcido, comparação com solução independente de placa em balanço sob momento e força de extremidade, proporcionalidade das tensões, reações e integração das áreas dos furos. Há regressões para malha sensível e indisponibilidade da rotina numérica.

Na varredura da R03, os 99 perfis W e as sete bitolas foram combinados com N = +30 kN e V = +4 kN pelas hastes. O bloco tinha 2.200 × 1.400 × 2.400 mm e hef de 440 mm. A perna era de 5 mm para arruelas até 12,5 mm, 6 mm até 19 mm e 8 mm acima de 19 mm. Das 693 configurações, 31 foram barradas na entrada, 473 reprovaram, 163 ficaram condicionadas e 26 atenderam no domínio do cálculo. Dos 230 painéis executados, 133 ficaram sem crédito automático por sensibilidade à malha. A varredura avalia robustez e coerência de estados. Os casos de referência verificam valores numéricos.
