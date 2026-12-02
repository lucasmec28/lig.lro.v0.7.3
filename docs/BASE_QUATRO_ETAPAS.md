# Placa de base engastada W · acompanhamento em quatro etapas

## Situação em 02/12/2026

| Etapa | Situação | Evidência e condição de conclusão |
|---|---|---|
| 1. Esforços na placa e no chumbador | Em verificação | Nos três globais E/A/B, os 11 fletores atenderam. Na última comparação, 21 de 22 leituras de torção atenderam; a janela 5 chegou a 5,47% em um lado. Os dois últimos refinamentos locais com contorno E atenderam na janela 5. O A4 foi conferido por equilíbrio. |
| 2. Detalhamento construtivo | Concluída a definição do detalhe | Quatro juntas laterais de topo de penetração total quando a família de nervuras de mesa está ativa. Demais juntas em T com dois filetes contínuos de perna informada. A tela e as memórias usam as dimensões ativas da arruela e dos cordões. O exemplo de montagem tem 7,75 mm de folga. |
| 3. Dimensionamento do conjunto | Em desenvolvimento | O cálculo por milímetro identifica as solicitações no metal dos filetes e no metal-base das juntas laterais. A ponta da NM4 ultrapassa a referência elástica para o aço de 250 MPa assumido no ensaio. Falta a envoltória para as configurações oferecidas. |
| 4. Integração e publicação | Em desenvolvimento | A tela de revisão importou um cálculo independente com quatro hastes externas e outro com quatro externas e duas internas. É possível editar o gabarito, as nervuras, a perna, as ações e o apoio e exportar a montagem. Os resultados exibem as reações, as hastes, as soldas e a chapa. A liberação do dimensionamento global depende das etapas 1 e 3. |

A [verificação R10](BASE_REFERENCIAS_CONTATO_R10.md) registra o ensaio de contato no CalculiX, o equilíbrio de forças e momentos nas interfaces da R09 e a comparação com o espécime físico nº 1. A idealização de placa rígida superestimou a rigidez medida em 72,7%.

A [revisão R11](BASE_ETAPA1_R11.md) confere o momento total dos dois balanços da placa por equilíbrio e por corte dos sólidos. O estudo registra esforços de garganta por milímetro e compara o apoio do espécime experimental pelo grout e pelas porcas.

### 1 · Placa e A4

A [verificação R09](BASE_ETAPA1_R09.md) acompanha onze seções da placa sob compressão de 40 kN, momento de 3 kN·m e cortante de 2 kN. No confronto das malhas globais F e E, os onze fletores atendem ao critério de 5%. Os torsores das janelas 0, 3 e 5 excedem esse limite. Na janela 5, o controle com contorno idêntico e alvo de 0,28 e 0,20 mm também excede 5% nos dois lados. No A4, as forças axiais nodais e pelo corpo inferior na malha E foram 69,1403 e 69,1395 N, respectivamente.

Das oito gargantas em T, sete atendem em ambos os lados entre as malhas globais F e E. Na oitava, junto à mesa e à nervura central NA2, a média foi de 32,64 e 34,05 MPa nos dois últimos refinamentos locais, com variação de 4,16%. A revisão registra o efeito do contorno, o equilíbrio com a nervura inteira e as comparações com a força resistente unitária das juntas laterais de penetração total.

Na R11, o equilíbrio dos dois balanços fecha em 0,70% e 2,36% no global E. O corte 5 tem grande cancelamento do torsor entre parcelas da seção. O refinamento local na aresta superior passou no par 0,10/0,065 mm com margem de 9 mm e contorno E. A comparação dos modelos globais e o efeito da posição do contorno também fazem parte da verificação. Na garganta vertical NA2, o trecho crítico de 39 a 40 mm chegou a 91,03 MPa para perna de 6 mm e contorno E. No metal-base da ponta NM4 a tensão equivalente do tensor médio atingiu 232,16 MPa no alvo de 0,065 mm e margem de 14 mm. Para o material de ensaio assumido, de 250 MPa, o valor de referência é 227,27 MPa.

#### Histórico das revisões anteriores

A [verificação R08](BASE_ETAPA1_R08.md) aplicou a carga integral em quatro malhas globais e isolou o efeito do contorno nos mesmos recortes locais. Com a nervura completa no modelo global D, o torsor na janela 10 vale 334,75 N·mm/mm pelo assento e 321,82 a 331,01 pelo lado soldado. No recorte de raiz mais fino, com contorno C, o corte direto dá 235,51 e o controle pelo assento no mesmo recorte, 295,61 N·mm/mm. Das seis faixas críticas, somente a janela 4 atende ao critério do torsor entre H1 e F2. A comparação direta das malhas globais C e D também identifica o fletor da janela 6. No A4 global D, a força axial pelos corpos superior e inferior é de 69,2857 e 69,2858 N. A transferência das tensões do trecho livre dá 69,2855 N com peso uniforme. Esses resultados descrevem o ensaio de compressão de 40 kN, momento de 3 kN·m e cortante de 2 kN.

O critério de 5% é o adotado para a verificação numérica do projeto. São preservadas as coordenadas físicas dos cortes e as duas leituras de cada seção. O novo controle de tamanho local atua no primeiro milímetro sob as raízes, nas bordas das mesas e na haste, no nível da face inferior da placa. O campo de malha dos filetes e a geometria de referência permanecem os da malha C.

O equilíbrio do corpo superior do A4 usa os contatos da arruela superior e da haste no furo. O corpo inferior usa os contatos restantes e a reação da extremidade enterrada, recuperada separadamente das tensões de Gauss da haste. Os momentos são reduzidos ao mesmo eixo deslocado. A integração direta das tensões é feita a 0,0001 mm acima da face da placa, em três quadraturas.

| Malha R06 | Momento fletor pelo corpo superior (N·mm) | Pelo corpo inferior (N·mm) | Pela tensão na seção (N·mm, faixa das três quadraturas) |
|---|---:|---:|---:|
| A | 10.007,8 | 10.010,2 | 10.784,5 a 10.801,5 |
| B | 10.013,2 | 10.015,4 | 10.748,5 a 10.786,2 |
| C | 9.997,4 | 9.999,9 | 10.827,5 a 10.847,9 |

Na C, os módulos obtidos por equilíbrio diferem 0,026%. O maior resíduo de componente de momento é 3,84 N·mm. A quadratura varia menos de 0,2% no módulo da flexão. Na malha global C, a diferença com a integração direta da tensão é da ordem de 8%. Ver [forças e momentos com sinal](BASE_A4_R07.json) e [R06](BASE_FILETES_GLOBAIS_R06.md).

#### Refinamento local da haste e da placa

Os recortes recebem os deslocamentos quadráticos da malha global nas superfícies de corte. As faces livres, os contatos que abrem ou fecham e a simetria conservam suas condições físicas. O nível H0 utiliza os elementos do modelo original. H1 divide cada tetraedro em oito. No segundo nível focalizado, a faixa de interesse recebe nova subdivisão e as interfaces entre níveis transmitem deslocamentos quadráticos. A conferência das reações transfere as forças nodais dependentes para os respectivos nós independentes pelo princípio dos trabalhos virtuais.

| Raio do recorte A4 (mm) | Refinamento | Momento pela tensão (kN·mm) | Pelo equilíbrio do próprio recorte (kN·mm) | Diferença |
|---:|---|---:|---:|---:|
| 17 | H0 | 10,849 | 9,998 | 7,84% |
| 13 | H1 | 9,872 | 9,454 | 4,23% |
| 17 | H1 | 9,939 | 9,514 | 4,27% |
| 20 | H1 | 9,940 | 9,513 | 4,30% |
| 13 | Segundo nível focalizado | 9,541 | 9,193 | 3,64% |

Para o A4, o equilíbrio do próprio recorte inclui as reações da porção superior da haste no contorno artificial e o contato local com a placa. O refinamento altera a distribuição desse contato. No raio de 13 mm, a tensão integrada varia 3,35% entre H1 e o segundo nível focalizado. A diferença de 4,57% entre 9,541 e 9,997 kN·mm usa o equilíbrio **global** da malha C como referência. Esses controles descrevem o caso de ensaio.

Os onze recortes H0 da placa reproduzem os dois limites das 22 grandezas globais com diferença máxima de 0,060%. Com margem de 5 mm, as seis variações de torção acima de 5% entre H0 e H1 foram:

| Plano e trecho físico (mm) | Variação de Mnt |
|---|---:|
| x = −40, y de 0 a 6,25 | 13,81% |
| x = +40, y de 0 a 6,25 | 17,94% |
| x = +40, y de 6,25 a 30 | 5,65% |
| x = +40, y de 30 a 70 | 75,30% |
| y = 6,25, x de −90 a −40 | 20,16% |
| y = 6,25, x de +40 a +90 | 20,48% |

No primeiro trecho, a variação de Mnt cai para 6,61% no nível seguinte. No trecho x = +40 e y de 30 a 70 mm, a torção vai de 8,986 para 2,220 N·mm/mm, com flexão de aproximadamente −1.478 N·mm/mm. No mesmo H1, aproximar o contorno de 5 para 3 mm altera a torção para 1,333 N·mm/mm (39,97%). A comparação conserva o critério relativo também nas grandezas pequenas. Também repeti H1 com as condições de contorno da malha global B. Na faixa x = +40 e y de 30 a 70 mm, Mnt ficou em 1,732 N·mm/mm pela B e 2,220 N·mm/mm pela C, diferença de 21,99%. Na faixa x = −40 e y de 0 a 6,25 mm, a diferença foi 11,91%. Esses controles mostram que o refinamento apenas dentro do recorte não resolve a influência da solução global.

O refinamento global a 0,85 mm foi interrompido pelo sistema antes de concluir um incremento aceito. Também foram interrompidos o H2 uniforme da haste de raio 13 mm e o segundo nível focalizado da faixa x = +40, y de 30 a 70, margem 3 mm. Nenhuma dessas três tentativas fornece esforços finais. Os valores acima provêm de soluções concluídas, com 100% do carregamento representado pelos deslocamentos de contorno. [Resultados dos submodelos, equilíbrio e identificação das malhas](BASE_SUBMODELOS_R07.json).

#### Diagnóstico dos momentos torsores e fechamento da etapa 1

Reintegrei o corte x = +40, y de 30 a 70 mm em oito subfaixas de 5 mm da placa de 25 mm. A média ponderada recuperou a integral original em H0 e H1. Em H1, as médias locais de Mnt, em N·mm/mm, são −194,7, −57,2, +14,9, +44,3, +47,1, +43,0, +52,5 e +67,9. As parcelas de sinais opostos dão média de +2,220. Na faixa y = 6,25, x de +40 a +90 mm, as dez subfaixas têm sinal positivo nas duas malhas. Ali Mnt passou de +146,30 para +183,98 N·mm/mm. A variação da tensão tangencial de flexão linearizada na fibra extrema, calculada como 6 ΔMnt/t², foi de 0,362 MPa nessa faixa. A relação expressa apenas a contribuição do momento torsor daquele corte. A utilização da placa requer o estado de esforços completo e sua resistência.

O plano registrado ao final da R07 foi comparar as condições de contorno de duas malhas globais **na mesma malha local**, com as mesmas faixas, contatos e carregamento. Os recortes H1 herdados de B e C também mudavam a discretização interna. Conferir os perfis de tensão no contorno entre os dois modelos e a sensibilidade ao afastá-lo. Nas regiões de transferência, refinar através da espessura da placa e nas transições de contato. Usar elementos maiores nos trechos uniformes. Conferir forças de contato, reações e os balanços por corpo livre, incluindo as ações das faces laterais ao isolar uma faixa. A verificação da haste A4 usa a mesma seção e o mesmo ponto de redução de momentos em cada comparação. O critério vigente permanece 5% por grandeza e por lado nos cortes físicos. Uma tolerância absoluta para uma resultante próxima de zero exige critério prévio, justificativa resistente e concordância do projetista. [Ansys Mechanical APDL, verificação dos contornos de submodelos, item 7.2.5](https://ansyshelp.ansys.com/public/Views/Secured/corp/v252/en/ans_adv/Hlp_G_ADV4_2.html).

### 2 · Juntas e montagem

A decisão de projeto é penetração total na ligação coplanar de cada nervura lateral com a mesa. A seção geométrica comum tem altura da nervura e espessura igual à menor das duas peças centradas. Cada lado da junta fornece uma leitura da mesma seção. A perna escolhida pelo usuário dimensiona geometricamente os filetes das juntas em T. A escolha de penetração total não define ângulo de chanfro, cobre-junta ou procedimento de execução.

O exemplo usa placa de 200 × 140 × 25 mm, quatro arruelas superiores de 40 × 40 × 8 mm e eixos em x = ±75 mm, y = ±40 mm. A folga mínima até o contorno da nervura com os filetes de 6 mm é 7,75 mm. Até as bordas da placa as folgas são 5 mm em x e 10 mm em y. A montagem foi malhada por inteiro com 193.901 nós, 115.603 elementos e 33 pares de contato. É um ensaio de geometria, distinto das malhas de comparação resistente da R06. Folgas de montagem e tolerâncias de fabricação são próprias de cada projeto. O aplicativo sinaliza sobreposição e permite ajustar as dimensões.

![Planta e perfis da montagem de 200 × 140 mm, com arruelas, filetes e juntas de penetração total.](BASE_MONTAGEM_CJP_R07.svg)

### 3 · Esforços nas juntas de penetração total

Na [R09](BASE_ETAPA1_R09.md), a recuperação por forças nodais nas duas peças foi comparada com o equilíbrio da ponta da nervura. Na NM4, com alvo de 0,10 mm e margem de 14 mm, a diferença máxima na força normal e no cortante do último milímetro foi de 2,64%. A R09 também registra a comparação na NM2. A aprovação resistente do conjunto depende das solicitações nos demais trechos e do dimensionamento de cada componente.

#### Histórico da integração direta das tensões

O ensaio R06 tem área geométrica de 400 mm² por junta, com 40 mm de altura e 10 mm de espessura comum. Foram integradas as trações dos elementos da mesa e da nervura com a mesma normal +y. As faixas físicas de 1 mm de altura recompõem as forças e os momentos do corte inteiro. Na NM4 da malha C, o último milímetro superior apresenta força normal de −1.183,8 N/mm pelo lado da nervura e −602,1 N/mm pelo lado da mesa. Há uma diferença local de recuperação na extremidade que impede usar essas leituras para aprovar a junta. A Tabela 9, nota d, da ABNT NBR 8800:2024 orienta a verificação por comprimento efetivo unitário quando as tensões são não uniformes. A análise em faixas oferece um diagnóstico da distribuição. [Resultados por lado e por faixa](BASE_CJP_R07.json).

#### Equilíbrio do último milímetro superior

Para conferir o esforço no trecho de 39 a 40 mm, isola-se a extremidade livre da nervura. Acima desse corte, as únicas faces que transmitem esforço são a seção horizontal da nervura e a junta com a mesa. As forças e os momentos são transportados ao mesmo ponto. Nos dois limites da seção horizontal, a área coberta no corpo da nervura é de 262,5 mm². A área correspondente na junta é de 10 mm².

A discretização independente usa a geometria real do ensaio, inclusive a diferença de espessura entre nervura de 12,5 mm e mesa de 10 mm. A malha cresce até 2,5 mm longe da junta. No ensaio com alvo de 0,10 mm na faixa terminal, afastar o contorno de 10 para 14 mm altera o esforço normal por equilíbrio da NM4 de 1,395 para 1,415 kN/mm em compressão (1,39%). Os cortantes correspondentes são 1,139 e 1,145 kN/mm.

Na tabela, o primeiro alvo é o da faixa superior de 1 mm. Quando há um segundo valor, ele se aplica às arestas livres da seção efetiva. Os esforços são por milímetro de solda, com a mesma convenção de sinais para os dois materiais e para o corpo livre.

| Alvos de malha da NM4 (mm) | Normal, nervura (N/mm) | Normal, mesa (N/mm) | Normal, equilíbrio (N/mm) | Cisalhamento, nervura (N/mm) | Cisalhamento, mesa (N/mm) | Cisalhamento, equilíbrio (N/mm) |
|---|---:|---:|---:|---:|---:|---:|
| 0,200 | -1448,5 | -1117,9 | -1399,9 | 1171,6 | 802,3 | 1159,0 |
| 0,100 | -1422,2 | -1196,5 | -1395,1 | 1142,5 | 891,5 | 1139,4 |
| 0,065 | -1406,2 | -1230,9 | -1393,4 | 1129,1 | 933,2 | 1127,5 |
| 0,200 / 0,040 | -1382,8 | -1231,5 | -1395,3 | 1170,1 | 957,4 | 1132,1 |
| 0,200 / 0,025 | -1372,5 | -1250,9 | -1396,3 | 1162,7 | 990,9 | 1122,7 |
| 0,200 / 0,012 | -1358,1 | -1275,4 | -1394,3 | 1152,9 | 1026,6 | 1122,2 |

Na malha mais fina, a diferença entre nervura e mesa é 6,09% na força normal e 10,96% na cortante. A tentativa com 0,008 mm nas arestas e 0,10 mm na faixa foi interrompida pelo sistema antes do resultado final e foi excluída da série.

A força normal tem sinal positivo à tração. O cisalhamento é a resultante das duas componentes tangentes à junta. A distribuição pela espessura e pelo comprimento permanece disponível para a verificação dos componentes. Estes resultados referem-se à faixa superior do ensaio sintético e mantêm a verificação resistente da ligação em aberto.

#### Pico de tensão no canto superior da junta NM4

Nas três malhas com alvo de 0,20 mm na faixa terminal, recuperei a tensão equivalente de von Mises a partir do campo elástico C3D10. A busca pelo máximo nos quatro pontos de Gauss de cada tetraedro usou a mesma região nas três malhas, x de 29,95 a 40,05 mm, y de 29,5 a 30,5 mm e z de 64,5 a 65,5 mm. O ponto de comparação fica a 1 mm do canto (40, 30, 65) na direção (−1, −1, −1)/√3, dentro da mesa. As coordenadas são do modelo global, em milímetros. Os arquivos de entrada e deslocamentos foram conferidos pelas assinaturas dos ensaios concluídos.

| Alvo na aresta (mm) | Pico elástico de von Mises na região (MPa) | Von Mises no ponto fixo na mesa (MPa) |
|---:|---:|---:|
| 0,040 | 3.768 | 162,2 |
| 0,025 | 5.342 | 165,6 |
| 0,012 | 8.946 | 160,9 |

O máximo se aproxima do mesmo canto de espessuras desiguais enquanto cresce com o refinamento. O ponto a 1 mm mantém valores próximos. Esse comportamento é compatível com singularidade do canto idealizado. A ligação transmite esforços finitos e a comparação das resultantes do último milímetro segue registrada acima. [Ansys Knowledge, singularidades de tensão e convergência](https://innovationspace.ansys.com/knowledge/forums/topic/in-a-structural-finite-element-model-why-doesnt-the-calculated-maximum-stress-always-converge-with-mesh-refinement-is-it-caused-by-a-stress-singularity-if-so-how-do-i-minimize-the-singula/).

### 4 · Aplicativo e reprodução

Na presença das nervuras, o índice abaixo do desenho e nas memórias identifica o caráter de referência do cálculo da base sem contribuição delas. O maior valor e a verificação governante vêm da avaliação atual das entradas. A entrada por projeto do adaptador numérico usa o modelo completo e exige a montagem explícita. O JSON baixado pela tela da base engastada com chumbadores externos também pode ser usado diretamente com um complemento de montagem. Nesse fluxo, as dimensões da placa, a posição e a quantidade das hastes, a perna, o furo físico e as ações vêm do projeto exibido. O complemento fornece as propriedades elásticas e as dimensões das porcas e do furo da arruela. O exemplo de complemento contém dimensões sintéticas. As dimensões e propriedades devem corresponder à montagem analisada.

```sh
python -m tools.base_cfe.current --project Placa_de_base_LRO.json \
  --app-assembly examples/base_W_complemento_MEF.json \
  --mesh-factor 1 --joint-size 7.5 --far-scale 2.5 --fillet-size 3 \
  --contact-method penalty --normal-penalty 1000000 --output-dir montagem_do_app
```

Na tela de revisão, abrir **Base Tipo 1 com linhas externas** para carregar o [projeto do exemplo com quatro hastes](../examples/base_W_tela_R11.json). Em **Resultado em elementos finitos do projeto**, carregar o [resultado correspondente](../examples/base_W_resultado_R11.json). Para o exemplo misto, escolher **Montagem MEF por gabarito**, abrir o [projeto de seis hastes](../examples/base_W_gabarito_misto_R11.json) ou o exemplo da tela, e carregar o [resultado da montagem mista](../examples/base_W_resultado_misto_R11.json). Alterar carga, geometria ou material invalida a associação do arquivo ao projeto. O arquivo é um registro de uma execução, sem assinatura de certificação. A tela de revisão pode ser executada com `streamlit run preview_base_fixed.py` no ramo de desenvolvimento.

| Montagem física do exemplo | Quatro hastes externas | Quatro externas e duas internas |
|---|---:|---:|
| Placa (mm) | 180 × 110 × 25 | 200 × 140 × 25 |
| Perna dos filetes (mm) | 5 | 6 |
| Nós / pares de contato | 126.309 / 33 | 139.514 / 45 |
| Grout / porcas inferiores / arruelas superiores, forças verticais sobre a placa (kN) | +35,913 / +12,002 / −7,915 | +35,980 / +12,502 / −8,483 |
| Tração em cada haste interna em z = 0 (kN) | — | 0,795 / 0,794 |
| Equilíbrio local do balanço, diferença corte / reação nos lados − e + | 10,64% / 6,92% | 8,03% / 7,62% |

Os dois exemplos receberam N = 40 kN de compressão, M = 3 kN·m e V = 2 kN, com contato unilateral e carga integral. Cada coluna da tabela corresponde a uma montagem diferente, com uma malha. A fonte do metal de solda e os aços de nervura e pilar estão nos respectivos projetos. As hastes têm diâmetro nominal de 19,05 mm, diâmetro elástico de 17 mm e furo real de 22 mm. O exemplo deixa em aberto a resistência da haste e a área roscada para cálculo de ruptura à tração. A tela conserva as solicitações calculadas.

No gabarito misto, cada uma das duas faixas atravessadas por um furo interno foi desdobrada nos seus dois ligamentos. A largura bruta de 60 mm fica com 19 mm de aço de cada lado do furo de 22 mm. A área de cada ligamento é de 475 mm². O cálculo das tensões usa o campo do modelo com contato ajustado e exclui da integração a região correspondente ao furo físico. Foram recuperadas 24 faixas ou ligamentos, com duas leituras por corte e duas faces em cada leitura. A variação máxima entre as duas últimas integrações dos elementos curvos foi inferior a 0,0001 MPa. O erro global de equilíbrio das montagens foi inferior a 2 × 10⁻⁶. Os erros locais da tabela são registrados separadamente.

Para recalcular o projeto de linhas externas com o CalculiX disponível:

```sh
python -m tools.base_cfe.current --project examples/base_W_tela_R11.json \
  --app-assembly examples/base_W_complemento_MEF.json --mesh-factor 1 --far-scale 2.5 \
  --joint-size 7.5 --fillet-size 3 --contact-method penalty --normal-penalty 1000000 \
  --linear-solver PARDISO --executable "$CCX_PARDISO" --timeout 7200 \
  --component-results --output-dir base_externa
```

Na montagem mista, usar `--project examples/base_W_gabarito_misto_R11.json` e `--mesh-factor 2`. O arquivo já contém os dados de montagem e dispensa o argumento `--app-assembly`. Os exemplos publicados foram executados com `--max-load-increment 1`; o controle usual mantém o máximo em 0,25. O arquivo `resultado_app.json` é produzido após a conferência da execução. Uma nova geração da malha pode mudar os identificadores dos nós e os hashes.

Para reproduzir o exemplo de geometria independente a partir da raiz do repositório:

```sh
python -m tools.base_cfe.current --project examples/base_W_CJP_montagem_R07.json \
  --mesh-factor 2 --joint-size 4 --fillet-size 2 --contact-method penalty \
  --normal-penalty 1000000 --output-dir montagem
```

Para uma saída global concluída da R06, as ferramentas `tools.base_cfe.anchor_free_body` e `tools.base_cfe.lateral_cjp` recebem o diretório da malha e `--output arquivo.json`.

Para repetir os recortes a partir do diretório da malha global concluída C, indicar o mesmo executável CalculiX 2.24 e, se necessário, o diretório das bibliotecas com `--library-dir`. Os números de janela 0 a 10 seguem a ordem de `plate_windows` em `tools/base_cfe/section_study.py`.

```sh
python -m tools.base_cfe.section_patch C placa_faixa --window 5 --radius 5 --height 5 --level 1 --executable /caminho/ccx
python -m tools.base_cfe.section_patch C haste_a4 --radius 13 --height 9 --level 2 --focused --executable /caminho/ccx
python -m tools.base_cfe.cjp_tip C topo_nm4 --joint NM4 --margin 10 --target 0.2 --edge-target 0.012 --executable /caminho/ccx
```
