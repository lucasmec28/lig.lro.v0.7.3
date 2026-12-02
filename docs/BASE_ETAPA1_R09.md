# Placa de base W com nervuras · verificação numérica R09

O ensaio aplica simultaneamente compressão de 40 kN, momento de 3 kN·m e cortante de 2 kN. A placa mede 180 × 140 × 25 mm. A montagem inclui contato unilateral com o grout, porcas de nivelamento apoiadas na placa, arruelas superiores e contato haste–furo. O semimodelo preserva a simetria em y = 0. A perna dos filetes em T vale 6 mm neste ensaio e é selecionável no aplicativo. As juntas coplanares laterais são de penetração total.

A etapa 1 continua em verificação. O novo procedimento recupera o axial do A4 na face inferior e aproxima as leituras da placa pelo assento e pelo lado soldado. A torção da faixa externa 5 ainda é sensível à malha e ao contorno. A revisão documenta os esforços do caso de ensaio e não atribui capacidade resistente à ligação de projeto.

## Placa

Os onze cortes atravessam toda a espessura. A geometria da placa foi particionada para que cada corte seja uma superfície de malha. Todos os triângulos quadráticos de cada faixa têm os mesmos seis nós nos dois lados. A soma das áreas deve ser igual à largura nominal multiplicada por 25 mm. A placa é contínua nesses planos. Qualquer deslocamento imposto por um contorno artificial sobre os nós do corte invalida a leitura local.

Em cada lado, as forças nodais de elemento realizam trabalho para um deslocamento virtual proporcional à distância ao plano médio da placa. São descontadas as ações nas extremidades da faixa, na simetria e sobre o aço conectado na face superior. A integração usa quatro pontos de Gauss por tetraedro. Nos modelos globais e nos recortes com saída de Gauss, o trabalho da placa usa as tensões impressas pelo CalculiX. Nos demais recortes, as tensões são recuperadas dos deslocamentos e das constantes elásticas. O arquivo de resultados também fornece a integração direta de tensões, as leituras alternativas nas extremidades da faixa e a sensibilidade à distribuição das ações de canto.

A reconstrução adicional das trações nas faces impõe ação e reação entre elementos e informa o resíduo das equações nodais. O acordo entre os dois lados nessa reconstrução é uma identidade do método. As comparações abaixo usam as leituras independentes de cada lado e os equilíbrios de corpos livres. O comando NFORCE do Ansys documenta a recuperação de resultantes por seleção de elementos, inclusive os cuidados com as contribuições de contato. Os ensaios da R09 foram resolvidos no CalculiX 2.24. [Ansys Mechanical APDL, NFORCE](https://ansyshelp.ansys.com/public/Views/Secured/corp/v252/en/ans_cmd/Hlp_C_NFORCE.html).

### Duas malhas globais com a carga integral

| Malha | Nós | Tetraedros C3D10 | Pares de contato | Alvo na região da junta (mm) | Alvo no filete (mm) | Carga atingida | Resíduo global normalizado |
|---|---|---|---|---|---|---|---|
| F | 111.189 | 65.407 | 19 | 4,25 | 2,00 | 100% | 0,00000064 |
| E | 200.102 | 124.146 | 19 | 2,75 | 1,20 | 100% | 0,00000066 |

Entre F e E, 11 das 11 janelas atendem ao limite individual para flexão e 8 atendem para torção. As seções 0, 3, 5 excedem o limite em torção. A carga, o material, a montagem e os pares de contato são idênticos.

![Onze seções da placa e posição dos chumbadores no semimodelo](BASE_JANELAS_R09.svg)

As forças verticais a seguir são as resultantes de contato na primeira superfície listada em cada par do modelo, no semimodelo. A porca inferior e a arruela superior do A4 atuam em faces distintas da placa. As forças internas entre componentes não devem ser somadas como se fossem reações externas.

| Interface no semimodelo | Fz em F (kN) | Fz em E (kN) | Variação (%) |
|---|---|---|---|
| Grout sob a placa | 18,4106 | 18,4267 | 0,09 |
| Porca inferior A4 | 5,3893 | 5,3790 | 0,19 |
| Arruela superior A2 | 3,7285 | 3,7365 | 0,21 |
| Arruela superior A4 | 0,0693 | 0,0692 | 0,14 |
| Contato nervura lateral NM4–placa | 5,0985 | 5,1327 | 0,67 |

### Refinamento local no mesmo caso de carga

A variação é calculada por `100 × |b − a| / máx(|a|, |b|)`, com zero quando as duas leituras são zero. O limite de 5% é um critério numérico do projeto para cada grandeza e para cada lado. A tabela registra a maior das duas variações entre H0 e H1. Nos dois modelos locais, os deslocamentos impostos vêm da solução global D da R08. Há duas discretizações locais independentes, F e E. Em cada uma, H1 subdivide em oito os tetraedros de H0 sobre o mesmo domínio. As janelas 9 e 10 usam margem de 5 mm e todas as células que interceptam a caixa que delimita o recorte. Na janela 7 essa margem é de 8 mm. Os demais recortes desta tabela usam seleção por centroide e margem de 5 mm.

| Janela | Corte (mm) | H0→H1 em F · fletor (%) | H0→H1 em F · torsor (%) | H0→H1 em E · fletor (%) | H0→H1 em E · torsor (%) | Globais F→E · fletor (%) | Globais F→E · torsor (%) |
|---|---|---|---|---|---|---|---|
| 0 | x = −40 / 0 ≤ y ≤ 6,25 | 0,67 | 4,52 | 0,59 | 1,38 | 1,12 | 9,65 |
| 1 | x = −40 / 6,25 ≤ y ≤ 30 | 0,88 | 1,63 | 0,65 | 1,23 | 0,39 | 2,54 |
| 2 | x = −40 / 30 ≤ y ≤ 70 | 0,13 | 6,52 | 0,09 | 4,16 | 0,26 | 1,45 |
| 3 | x = 40 / 0 ≤ y ≤ 6,25 | 0,66 | 21,63 | 0,56 | 12,82 | 0,66 | 16,77 |
| 4 | x = 40 / 6,25 ≤ y ≤ 30 | 1,11 | 2,11 | 0,79 | 1,37 | 0,14 | 0,87 |
| 5 | x = 40 / 30 ≤ y ≤ 70 | 0,38 | 76,57 | 0,27 | 89,28 | 0,44 | 22,65 |
| 6 | y = 30 / −40 ≤ x ≤ −30 | 3,86 | 1,22 | 2,88 | 1,63 | 0,46 | 1,68 |
| 7 | y = 30 / −30 ≤ x ≤ 30 | 0,31 | 0,75 | 0,20 | 0,46 | 0,15 | 0,36 |
| 8 | y = 30 / 30 ≤ x ≤ 40 | 1,76 | 0,87 | 1,60 | 0,59 | 0,60 | 0,61 |
| 9 | y = 6,25 / −90 ≤ x ≤ −40 | 1,32 | 2,81 | 0,64 | 1,81 | 0,99 | 1,22 |
| 10 | y = 6,25 / 40 ≤ x ≤ 90 | 0,19 | 3,01 | 0,15 | 1,91 | 0,27 | 1,71 |

Nas grandezas acima de 5% entre as malhas globais, a tabela seguinte discrimina o valor com sinal no lado de maior variação. Os resultados dos dois lados estão no registro numérico.

| Janela | Grandeza | Lado de maior variação | F (N·mm/mm) | E (N·mm/mm) | Variação (%) |
|---|---|---|---|---|---|
| 0 | Torsor | − | 15,96 | 17,67 | 9,65 |
| 3 | Torsor | + | 23,49 | 19,55 | 16,77 |
| 5 | Torsor | − | 11,70 | 9,05 | 22,65 |

Na janela 3 (x = +40 mm, entre a simetria e y = 6,25 mm), o refinamento adicional atravessou os 25 mm da placa, com transições fora dos nós do corte. H2 e H3 deram 15,73/15,73 e 15,33/15,36 N·mm/mm, respectivamente. A maior variação por lado foi de 2,51%. Os 4.544 pares de faces cobrem os mesmos 156,25 mm². Nos tetraedros que contêm a seção, nenhuma equação de transição restringe os nós da função de trabalho. Na janela 0 da malha local F, a variação máxima do torsor entre H1 e H2 valeu 2,36%, com diferença de 2,30% entre os lados em H2. Na janela 2 da malha local F, a variação máxima do torsor entre H1 e H2 valeu 1,90%, com diferença de 0,45% entre os lados em H2.

### Faixa externa da mesa do lado positivo

Em x = +40 mm e 30 ≤ y ≤ 70 mm, a torção média resulta de parcelas de sinais opostos ao longo dos 40 mm. O corte e seu plano de redução são conservados em todas as comparações. A verificação independente isola volumes de controle através de toda a espessura, em ambos os lados do corte. Uma função linear vale um no corte e zero na face afastada. O balanço inclui a tensão tangencial no volume e a tração na face transversal y = 30 mm. A face externa y = 70 mm é livre. A auditoria confere o volume e a área das faces, verifica a ausência de solda na superfície superior do volume integrado e compara as trações nos dois limites da face transversal. O programa rejeita células curvas nesse controle. O balanço usa normais de contato verticais na geometria de referência. As resultantes de contato do solver, inclusive suas componentes horizontais, são preservadas nos dados das malhas globais.

| Recorte de margem 5 mm, contorno D | Fletor − | Fletor + | Torsor − | Torsor + | Torsor pelos volumes independentes |
|---|---|---|---|---|---|
| H0 | −1.474,84 | −1.475,91 | 8,16 | 4,98 | 6,23 a 10,06 |
| H1 | −1.478,80 | −1.479,23 | 1,81 | 0,53 | 0,92 a 3,50 |
| H2 | −1.479,92 | −1.480,10 | −0,34 | −0,84 | −1,06 a 1,19 |

As unidades da tabela são N·mm/mm. O controle de volume usa profundidades de −1, +0,5 e +1 mm. A variação de sinal aparece também nesse equilíbrio independente. Na janela 5, ampliar e fixar geometricamente o domínio do recorte permite comparar condições equivalentes sem deslocar o corte de dimensionamento.

| Malha do recorte a 8 mm | Contorno global | Alvo (mm) | Pares de faces | Fletor − | Fletor + | Torsor − | Torsor + |
|---|---|---|---|---|---|---|---|
| K | D | 0,65 | 5.532 | −1.475,91 | −1.476,23 | 5,20 | 4,09 |
| L | D | 0,40 | 14.444 | −1.476,65 | −1.476,85 | 3,96 | 3,38 |
| M | D | 0,28 | 29.504 | −1.476,97 | −1.477,10 | 3,52 | 3,15 |
| M | E | 0,28 | 29.504 | −1.476,97 | −1.477,08 | 4,23 | 3,86 |
| M | F | 0,28 | 29.504 | −1.470,87 | −1.470,99 | 1,84 | 1,48 |
| N | D | 0,20 | 57.796 | −1.477,46 | −1.477,54 | 2,91 | 2,67 |

A maior distância de um nó imposto aos planos especificados no último recorte foi 0,0000000 mm. Nas duas últimas malhas com contorno D, as variações de Mnt foram 17,24% no lado − e 15,26% no lado +. Para a placa de 25 mm, a diferença absoluta de 0,607 N·mm/mm equivale a 0,0058 MPa na parcela tangencial linearizada da fibra extrema, pela expressão 6 ΔMnt/t². A comparação relativa continua registrada sem dispensa para resultantes pequenas. A decomposição do corte direto em oito subfaixas de 5 mm deu contribuições de −31,22 e +34,00 N·mm/mm para os grupos de sinal oposto no lado −.

Para isolar a influência da posição do contorno, três caixas concêntricas foram inscritas na mesma malha P (alvo de 0,28 mm). Todas receberam os deslocamentos globais de D nos respectivos planos. Os 232.286 tetraedros do volume comum são idênticos nos três recortes. A conferência abrange as coordenadas dos dez nós de cada elemento e a sua peça de origem.

| Margem (mm) | Pares de faces na seção | Torsor − (N·mm/mm) | Torsor + (N·mm/mm) |
|---|---|---|---|
| 6 | 29.504 | 2,90 | 2,53 |
| 8 | 29.504 | 3,39 | 3,02 |
| 9 | 29.504 | 3,53 | 3,17 |

Afastar o contorno de 6 para 8 mm alterou o torsor em 14,42% e 16,22% nos lados −/+. De 8 para 9 mm, as variações foram 4,05% e 4,67%.

Nos recortes seguintes foi mantida exatamente a mesma malha local H1 e a mesma lista de nós de contorno para cada janela. A última coluna mostra o torsor pelos lados −/+ da seção.

| Janela | Fonte dos deslocamentos | Torsor −/+ (N·mm/mm) |
|---|---|---|
| 5 | C | 3,57/2,29 |
| 3 | C | 16,27/16,15 |
| 5 | D | 3,51/2,22 |
| 3 | D | 16,19/16,06 |
| 5 | F | 1,92/0,64 |
| 3 | F | 16,35/16,22 |
| 5 | E | 4,21/2,91 |
| 3 | E | 17,22/17,13 |

Com o mesmo recorte M de 0,28 mm e 8 mm de margem, trocar apenas os deslocamentos globais de F pelos de E alterou o torsor em 56,44% e 61,62% nos lados −/+. Esse teste separa a sensibilidade à solução global da sensibilidade à posição do contorno medida na malha P. No recorte focalizado H2 com margem de 5 mm, a mesma troca de deslocamentos globais levou o torsor de −2,66/−3,16 para 0,68/0,17 N·mm/mm, com inversão de sinal nos dois lados.

O afastamento do contorno é uma variável da verificação. A comparação de tensões local/global nos contornos usa três faixas ao longo da espessura. [Ansys Mechanical APDL, verificação da distância dos contornos de submodelos, item 7.2.5](https://ansyshelp.ansys.com/public/Views/Secured/corp/v252/en/ans_adv/Hlp_G_ADV4_2.html).

### Conferência com a nervura inteira

A janela 10 fica em y = 6,25 mm, entre x = +40 e +90 mm. O controle pelo assento integra até a simetria. O controle pelo lado soldado inclui a nervura inteira e as reações de simetria, com quatro comprimentos de integração de 2 a 8 mm. Cada cálculo transporta os esforços ao mesmo corte. A janela 9 é a correspondente no lado negativo. Os valores da tabela são torsores em N·mm/mm.

| Janela | Modelo | Trabalho nodal −/+ | Equilíbrio do assento | Equilíbrio do lado soldado | Maior diferença assento/soldado (%) |
|---|---|---|---|---|---|
| 9 | Global F | 52,16 / 52,13 | 50,10 | 55,79 a 56,43 | 11,21 |
| 9 | Global E | 51,52 / 51,52 | 49,96 | 53,62 a 54,60 | 8,50 |
| 9 | Recorte E/D H0 | 51,51 / 51,51 | 49,93 | 53,63 a 54,65 | 8,62 |
| 9 | Recorte E/D H1 | 50,56 / 50,55 | 49,89 | 51,68 a 52,01 | 4,09 |
| 10 | Global F | 320,55 / 320,20 | 314,12 | 325,86 a 335,91 | 6,49 |
| 10 | Global E | 315,09 / 314,81 | 307,70 | 316,76 a 325,02 | 5,33 |
| 10 | Recorte E/D H0 | 314,85 / 314,58 | 307,44 | 316,50 a 324,75 | 5,33 |
| 10 | Recorte E/D H1 | 308,99 / 308,91 | 304,92 | 307,70 a 313,00 | 2,58 |

A última coluna compara o assento com cada um dos quatro comprimentos do controle soldado. Uma diferença acima de 5% permanece identificada, mesmo quando os dois lados do trabalho nodal dão valores mais próximos.

## Chumbador A4

O plano z = 0 coincide com faces de elemento da haste e com a face inferior da placa. A leitura nodal utiliza o corpo acima do plano. O deslocamento virtual vale um na seção e em toda a superfície de contato haste–furo, e vale zero no contato da arruela superior. Isso permite descontar a ação de contato publicada pelo solver para todo o furo. A força da arruela não é usada nessa determinação. A comparação pelo corpo inferior emprega as ações de contato inferiores e a reação na ponta enterrada. Uma terceira leitura transfere a resultante do trecho livre da haste. As três usam a mesma convenção de sinais e os momentos da revisão usam o mesmo eixo deslocado.

| Malha | Axial nodal (N) | Corpo superior (N) | Corpo inferior (N) | Transferência da haste livre (N) | Flexão nodal (kN·mm) |
|---|---|---|---|---|---|
| A | 69,4943 | 69,4943 | 69,4938 | 69,5030 | 10,0078 |
| B | 69,3676 | 69,3676 | 69,3675 | 69,3745 | 10,0132 |
| C | 69,3392 | 69,3391 | 69,3389 | 69,3355 | 9,9974 |
| D | 69,2857 | 69,2857 | 69,2858 | 69,2855 | 9,9982 |
| F | 69,2029 | 69,2030 | 69,2035 | 69,1998 | 10,0179 |
| E | 69,1403 | 69,1403 | 69,1395 | 69,1412 | 10,0035 |

A integração direta das tensões de Cauchy imediatamente acima da face também consta do registro de resultados. As diferenças de recuperação junto à borda de contato seguem identificadas. A conferência axial tem por objeto a resultante na seção. O JSON preserva as seis componentes, inclusive os valores pequenos de torção da haste e seus resíduos.

## Gargantas dos filetes contínuos em T

A tensão média resulta do módulo da força transmitida pela seção dividido pela área da garganta. Foram comparadas as leituras pelos dois lados de cada uma das oito gargantas do semimodelo, com perna de 6 mm. Das 16 comparações entre F e E, 14 atendem a 5%. A maior variação foi 5,34% em W_NA2_P/mesa, lado −, de 29,24 para 30,89 MPa. A maior tensão média obtida na malha E foi 30,89 MPa. No par anterior C/D, a variação máxima havia sido 0,53%. O campo de perna no app continua vinculado ao detalhe escolhido pelo usuário.

| Garganta | F (MPa) | E (MPa) | C (MPa) | D (MPa) | F/E (%) | C/D (%) | D/E (%) |
|---|---|---|---|---|---|---|---|
| W_NA1_M/placa | 7,20 | 7,51 | 7,47 | 7,43 | 4,07 | 0,53 | 1,04 |
| W_NA1_M/mesa | 8,73 | 9,07 | 9,05 | 9,04 | 3,80 | 0,12 | 0,41 |
| W_NA2_P/placa | 24,03 | 24,78 | 24,58 | 24,59 | 3,05 | 0,03 | 0,78 |
| W_NA2_P/mesa | 29,24 | 30,89 | 30,93 | 30,97 | 5,34 | 0,13 | 0,27 |
| W_NM2_M/placa | 10,41 | 10,58 | 10,54 | 10,55 | 1,59 | 0,09 | 0,34 |
| W_NM2_P/placa | 9,00 | 9,16 | 9,09 | 9,13 | 1,82 | 0,43 | 0,33 |
| W_NM4_M/placa | 24,63 | 24,91 | 24,87 | 24,88 | 1,10 | 0,06 | 0,09 |
| W_NM4_P/placa | 20,55 | 20,83 | 20,78 | 20,74 | 1,33 | 0,19 | 0,41 |

As duas leituras correspondem aos limites geométricos do mesmo plano da garganta. Quando o plano corta o interior do mesmo elemento, o campo de tensão é compartilhado pelos dois limites. A tabela registra o maior valor entre eles. Para verificar a garganta acima de 5% no par F/E, também foi isolada a nervura inteira. Nenhuma condição de deslocamento do contorno artificial atua na nervura ou no seu cordão. H1 divide cada tetraedro de H0 em oito, conservando toda a seção real da garganta e o comprimento do cordão.

| Interface | Contorno global | Área (mm²) | H0 (MPa) | H1 (MPa) | Maior variação por lado (%) |
|---|---|---|---|---|---|
| Nervura central NA1–mesa | D | 169,71 | 9,06 | 9,46 | 4,26 |
| Nervura central NA1–placa | D | 212,13 | 7,50 | 7,86 | 4,54 |
| Nervura central NA2–mesa | D | 169,71 | 30,89 | 32,64 | 5,35 |
| Nervura central NA2–placa | D | 212,13 | 24,79 | 25,52 | 2,87 |
| Nervura central NA2–mesa | E | 169,71 | 30,89 | 32,64 | 5,35 |
| Nervura central NA2–placa | E | 212,13 | 24,78 | 25,51 | 2,87 |

No mesmo recorte da nervura NA2 com deslocamentos da malha E, H2 subdivide novamente os tetraedros do filete vertical e os elementos adjacentes, mantendo o restante em H1. Na garganta junto à mesa, as médias de H0, H1 e H2 foram 30,89, 32,64 e 34,05 MPa no lado +. A maior variação entre H1 e H2 nos dois limites foi 4,16%. O limite de 5% é avaliado separadamente no par global F/E e nesta série local.

## Extremidade das soldas laterais de penetração total

O trecho verificado é o último milímetro da junta entre a mesa e cada nervura lateral representada no semimodelo, NM2 e NM4. A área comum desse trecho é 10 mm². A norma prevê a verificação de solicitações e resistências por comprimento efetivo unitário para tensões não uniformes (ABNT NBR 8800:2024, Tabela 9, nota d). A normal apresentada é positiva em tração. O cortante é a resultante das duas componentes tangenciais.

A ação na interface vem das forças nodais da mesa e da nervura. Uma correção integra a diferença entre o comprimento físico de 1 mm e a faixa de transição da função nodal na borda inferior do trecho. Foram adotadas transições de 0, 0,4 e 0,8 mm. A seção e o comprimento efetivo de verificação são os mesmos nas três leituras. Para conferir o resultado por outra via, integra-se a tensão em um corte horizontal que isola a ponta livre da nervura. A tabela usa a faixa de transição de 0,4 mm e o contorno da malha global D.

| Junta | Alvo (mm) | Margem (mm) | Normal mesa/nervura (N/mm) | Normal pelo equilíbrio (N/mm) | Cortante mesa/nervura (N/mm) | Cortante pelo equilíbrio (N/mm) | Maior diferença (%) |
|---|---|---|---|---|---|---|---|
| NM2 | 0,10 | 14 | 461,7 / 461,7 | 472,8 | 412,8 / 412,8 | 421,8 | 2,36 |
| NM2 | 0,20 | 10 | 460,3 / 460,4 | 469,3 | 413,8 / 413,9 | 426,8 | 3,05 |
| NM4 | 0,10 | 14 | −1.383,7 / −1.383,9 | −1.415,1 | 1.114,7 / 1.114,8 | 1.145,0 | 2,65 |
| NM4 | 0,20 | 10 | −1.379,0 / −1.379,0 | −1.400,1 | 1.118,3 / 1.118,4 | 1.158,8 | 3,49 |

Com contorno C, a série de alvos de 0,20, 0,10 e 0,065 mm na NM4 reduziu a variação de cisalhamento de 1,17% para 0,38% no lado da nervura. A conferência descreve os esforços do milímetro terminal nas duas juntas do semimodelo. A resistência por unidade de comprimento e a envoltória de configurações do aplicativo pertencem à etapa 3. Na NM4 com contorno D, margem de 14 mm e alvo de 0,10 mm, os esforços pela nervura correspondem a 138,39 MPa de compressão normal e 111,48 MPa de cisalhamento médio na seção comum de 10 mm². As tensões pontuais na quina idealizada e os valores brutos de cada elemento continuam disponíveis como diagnóstico. O valor médio foi recuperado sem refinar a aresta para 0,008 mm. [Ansys Knowledge, singularidades de tensão e convergência](https://innovationspace.ansys.com/knowledge/forums/topic/in-a-structural-finite-element-model-why-doesnt-the-calculated-maximum-stress-always-converge-with-mesh-refinement-is-it-caused-by-a-stress-singularity-if-so-how-do-i-minimize-the-singula/).

### Solicitação do metal-base por componente

Para o trecho terminal de 1 mm, foram tomadas as maiores solicitações em módulo entre as duas recuperações nodais e os dois limites do corte de equilíbrio com alvo de 0,10 mm e margem de 14 mm. Com área de metal-base de 10 mm², as resistências da Tabela 9 para essas componentes da junta de penetração total são $A_{MB} f_y / \gamma_{a1}$ para a normal e $0{,}6 A_{MB} f_y / \gamma_{a1}$ para o cisalhamento. Na tabela, cada solicitação fornece o valor mínimo exigido de $f_y/\gamma_{a1}$ por aquela componente. O $f_y$ de projeto é o menor entre os metais-base da mesa e da nervura.

| Trecho de 1 mm | Normal em módulo (N/mm) | Cortante (N/mm) | fy/γa1 exigido pela normal (MPa) | fy/γa1 exigido pelo cortante (MPa) |
|---|---|---|---|---|
| NM2 | 472,8 | 421,8 | 47,28 | 70,30 |
| NM4 | 1.415,1 | 1.145,0 | 141,51 | 190,83 |

A tabela quantifica duas exigências individuais do caso de ensaio. Para obter um índice final ainda é preciso especificar os materiais e a compatibilidade do consumível, verificar as solicitações simultâneas e avaliar os demais trechos e configurações do conjunto.

## Reprodução

Exemplo para a malha E e um recorte com contorno D. A F usa os mesmos dados físicos, com `--joint-size 4.25` e `--fillet-size 2`. É necessário indicar o executável CalculiX 2.24 e, quando aplicável, o diretório de suas bibliotecas.

```sh
python -m tools.base_cfe.current --case nmv --shear-path anchor_bearing \
  --washer-side 35 --solid-fillet-leg 6 --mesh-factor 1 --far-scale 2.5 \
  --joint-size 2.75 --fillet-size 1.2 --align-plate-sections \
  --contact-method penalty --normal-penalty 1000000 --output-dir E
python -m tools.base_cfe.run --mesh-json E/mesh.json --output-dir E \
  --linear-solver 'ITERATIVE CHOLESKY' --contact-method penalty \
  --normal-penalty 1000000 --executable /caminho/ccx --timeout 18000
python -m tools.base_cfe.plate_nodal E --output E/nodal.json
python -m tools.base_cfe.anchor_nodal E --output E/a4.json
python -m tools.base_cfe.section_patch D faixa --section-mesh E/mesh.json \
  --window 5 --radius 5 --height 5 --level 2 --focused --section-collar \
  --match-cylinder-traces --linear-solver 'ITERATIVE CHOLESKY' --executable /caminho/ccx
python -m tools.base_cfe.plate_nodal faixa --output faixa/nodal.json
python -m tools.base_cfe.plate_band faixa --depths -1 0.5 1 --output faixa/controle.json
python -m tools.base_cfe.cjp_tip D ponta --joint NM4 --margin 14 --target 0.1 --executable /caminho/ccx
python -m tools.base_cfe.cjp_nodal ponta --output ponta/nodal.json
```

Para reproduzir o controle da garganta vertical da nervura NA2, executar o recorte com `--window 10 --radius 9 --height 9 --complete-web-rib`. Em H0 e H1, usar `--level 0` e `--level 1`. Em H2, usar `--level 2 --refine-vertical-fillet`. Aplicar a recuperação `python -m tools.base_cfe.global_weld_review recorte --whole-rib-mesh E/mesh.json --output gargantas.json`.

Para repetir o estudo da janela 5 com contornos coincidentes entre diferentes malhas, acrescentar `--section-window 5 --section-size 0.4 --section-margin 8` à geração da malha. Selecionar a janela 5, margem e altura de 8 mm no recorte com `--level 0`. A ferramenta verifica a distância de cada nó imposto às faces da caixa de controle. Para o estudo com três contornos aninhados, usar alvo de 0,28 mm e repetir a opção na mesma geração com `--section-margin 9 --section-margin 8 --section-margin 6`. Resolver um recorte de cada margem sobre a malha gerada.

[Dados, comparações por lado e identificação das soluções](BASE_SECOES_ALINHADAS_R09.json) · [Acompanhamento das quatro etapas](BASE_QUATRO_ETAPAS.md)
