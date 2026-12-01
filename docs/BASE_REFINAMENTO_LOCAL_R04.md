# Placa de base com nervuras — refinamento local e esforços nas soldas

## Resultado do caso sintético

Entre as malhas locais A e B, 18 das 22 combinações de seção e componente atenderam ao limite de 5%. Entre as 16 estáveis na passagem final da R03, 13 continuaram dentro do limite. Das seis que ficaram acima naquela revisão, 5 atenderam agora. A maior variação de A para B foi 9,71% no corte y=6.25, x=[-90,-40], em torção (−100,89 a −111,74 N·mm/mm). Nos dois balanços da placa, as quatro diferenças acima de 5% coincidiram com a projeção da borda das nervuras centrais. No balanço do lado positivo de x, a torção passou de −462,17 para −505,16 N·mm/mm (8,51%).

O engrossamento distante reduziu a contagem em 7,70% (9.827 nós) e manteve 19/22 resultados de placa dentro de 5%. A malha C ainda altera resultados de placa além da tolerância. As três diferenças ocorreram nas faces das mesas x = ±40 mm, na faixa de y entre 6,25 e 30 mm. A malha B é a referência desta revisão para avaliar as interfaces.

No equilíbrio individual das seis nervuras da malha B, os maiores resíduos da recuperação por forças nodais foram 0,00020 N e 0,0109 N·mm. As diferenças com a integração direta das tensões e os dados de junta em aberto limitam a qualificação das soldas. A aprovação resistente da ligação completa permanece pendente.

Revisão R04, 1º de dezembro de 2026. Placa de 180 × 140 × 25 mm, quatro chumbadores e seis nervuras. O furo ajustado à haste de 17 mm vale no modelo elástico. O furo físico é de 22 mm. A porca niveladora encosta diretamente na placa e o graute com saia a 45° também recebe compressão. Foram mantidos os materiais, N = 40 kN de compressão, M = 3 kN·m, V = 2 kN e os 13 pares de contato da R03 no meio modelo. A comparação inicial usa a malha da R03 de fator 1, com os mesmos tamanhos de fundo. A faixa de estudo abrange toda a espessura da placa, as faces externas das mesas e as raízes das nervuras. A especificação é um campo de tamanho contínuo no Gmsh. O crescimento com a distância foi de 0,28 mm/mm fora da região local.

| Caso | Alvo local (mm) | Fator distante | Nós | C3D10 | Mediana na placa perto das mesas (mm) | Mediana na coluna distante (mm) | Erro global normalizado |
|---|---:|---:|---:|---:|---:|---:|---:|
| A | 3,50 | 1,00 | 99.356 | 56.765 | 4,61 | 7,50 | 4.88e-08 |
| B | 2,75 | 1,00 | 127.603 | 75.550 | 3,62 | 7,49 | 4.84e-08 |
| C | 2,75 | 1,65 | 117.776 | 70.327 | 3,63 | 10,10 | 5e-08 |

Cada mediana usa a média das seis arestas entre vértices de cada tetraedro do recorte. Na placa, a distância ao plano da mesa é de até 5 mm. Na coluna, o recorte está a mais de 2,5 alturas do perfil acima da placa. Em C, o espaçamento nominal aumenta gradualmente somente na coluna acima de uma altura do perfil e no concreto abaixo da ponta de ancoragem. Os três casos usam os mesmos controles das hastes. A remalhagem permite que as posições dos nós livres mudem entre casos.

![Seções da malha A e B na raiz e das malhas B e C no modelo inteiro](BASE_MALHA_LOCAL_R04.png)

O corte passa pela nervura central. A imagem usa os vértices dos tetraedros para desenhar a interseção. As linhas tracejadas indicam as cotas a partir das quais se permite o engrossamento distante.

## Flexão e torção nos cortes

| Comparação | Resultados dentro de 5% (em 22) | Maior diferença relativa |
|---|---:|---:|
| R03 fator 1 → A | 15 | 20,25% |
| A → B, refino local | 18 | 9,71% |
| B → C, engrossamento distante | 19 | 7,41% |

Variações calculadas separadamente para as duas faces de cada corte. Para cada combinação entre faixa e componente, vale a maior das duas diferenças relativas. O denominador é o maior módulo no par. Os 5% são o critério numérico já cadastrado para o caso.

| Seção (mm) | Flexão B (N·mm/mm) | A → B | B → C | Torção B (N·mm/mm) | A → B | B → C |
|---|---:|---:|---:|---:|---:|---:|
| x=-40, y=[0,6.25] | 629,99 | 0,25% | 0,21% | 13,97 | 1,83% | 1,75% |
| x=-40, y=[6.25,30] | 927,84 | 4,17% | 5,90% | -96,59 | 4,90% | 7,41% |
| x=-40, y=[30,70] | 783,44 | 1,16% | 0,21% | -63,98 | 0,83% | 1,14% |
| x=40, y=[0,6.25] | -1.755,17 | 0,47% | 0,12% | -99,10 | 0,42% | 1,22% |
| x=40, y=[6.25,30] | -2.195,49 | 3,84% | 4,89% | -365,64 | 3,67% | 5,50% |
| x=40, y=[30,70] | -1.933,08 | 1,28% | 0,33% | -374,43 | 0,44% | 0,35% |
| y=30, x=[-40,-30] | 252,25 | 2,05% | 1,73% | -93,22 | 1,37% | 0,34% |
| y=30, x=[-30,30] | -284,88 | 0,89% | 0,61% | -93,42 | 2,21% | 0,26% |
| y=30, x=[30,40] | -971,27 | 1,74% | 0,48% | -148,21 | 3,95% | 0,53% |
| y=6.25, x=[-90,-40] | 342,97 | 8,42% | 0,20% | -111,74 | 9,71% | 0,20% |
| y=6.25, x=[40,90] | -1.373,37 | 6,01% | 0,03% | -505,16 | 8,51% | 0,13% |

**Seções vizinhas às nervuras centrais**

Mantêm-se os mesmos intervalos em x e a espessura integral da placa. A seção original coincide com a projeção da face lateral da nervura em y = 6,25 mm. Cada célula da tabela traz a variação percentual A → B / B → C, tomando o maior valor entre os dois limites unilaterais. Essas seções medem a extensão espacial da sensibilidade e preservam o critério dos 22 resultados originais.

| y (mm) | Flexão, x negativo | Torção, x negativo | Flexão, x positivo | Torção, x positivo |
|---:|---:|---:|---:|---:|
| 4,25 | 1,59% / 0,21% | 0,15% / 0,19% | 1,03% / 0,07% | 0,64% / 0,16% |
| 5,25 | 1,62% / 0,21% | 0,57% / 0,23% | 1,78% / 0,08% | 1,76% / 0,18% |
| 6,25 | 8,42% / 0,20% | 9,71% / 0,20% | 6,01% / 0,03% | 8,51% / 0,13% |
| 7,25 | 3,07% / 0,20% | 2,88% / 0,19% | 2,70% / 0,10% | 2,39% / 0,20% |
| 8,25 | 2,84% / 0,20% | 3,24% / 0,17% | 1,47% / 0,03% | 2,98% / 0,09% |

Nas 16 combinações vizinhas (quatro cotas, dois lados da coluna e duas componentes), a maior diferença A → B foi 3,24% e a B → C foi 0,23%. A geometria atual une a nervura e a placa por faces coincidentes. O pé e a garganta da solda ficam fora da discretização dos sólidos.

As faixas de 5 mm de comprimento centradas nas faces das mesas, abrangendo toda a meia largura da placa, permitem conferir a flexão por trabalho virtual das forças nodais. A malha B forneceu os seguintes momentos, por integração direta e por trabalho virtual.

- Em x=-40 mm, obtiveram-se 57.830,5 e 57.823,5 N·mm, com diferença de 0,012%.
- Em x=40 mm, obtiveram-se -143.470,6 e -143.478,2 N·mm, com diferença de 0,005%.

Como referência independente de distribuição de malha, a R03 de fator global 0,65 tinha 154.798 nós e a B tem 127.603. No trecho x = +40 mm, y = 6,25 a 30 mm, a diferença máxima de flexão entre elas foi 60,68 N·mm/mm. A diferença relativa máxima de torção foi 6,75%. Essa comparação combina tamanhos de fundo e refinamentos diferentes.

## Equilíbrio individual das nervuras

Os dois corpos receptores são a placa e a coluna. Foram recuperadas as seis componentes em cada interface, no sentido das ações sobre a nervura. Um método integra diretamente a tensão elástica sobre as faces triangulares efetivamente compartilhadas. O outro projeta as forças nodais internas da própria nervura sobre o conjunto das duas interfaces. A projeção admite continuidade do campo na aresta comum. O corpo livre completo é recomposto por reflexão nas nervuras centrais. Para as laterais, a reflexão reproduz as peças do lado oposto. Os momentos têm origem em (0, 0, 25 mm), no encontro dos eixos da coluna com a face superior da placa. O eixo x acompanha a alma, y acompanha as mesas e z aponta para cima. Para obter a ação no elemento receptor, invertem-se os seis sinais.

| Nervura, caso B | Fz na placa por equilíbrio (kN) | Fz na coluna por equilíbrio (kN) | Resíduo de força equilibrado (N) | Resíduo de momento equilibrado (N·mm) | Resíduo direto de força / momento (%) |
|---|---:|---:|---:|---:|---:|
| NA1 | -3,282 | 3,282 | 0,00007 | 0,0041 | 4,71 / 0,75 |
| NA2 | 13,145 | -13,145 | 0,00008 | 0,0033 | 1,63 / 0,49 |
| NM1 | -3,147 | 3,147 | 0,00004 | 0,0019 | 12,08 / 10,95 |
| NM2 | -3,147 | 3,147 | 0,00004 | 0,0019 | 12,08 / 10,95 |
| NM3 | 9,540 | -9,540 | 0,00020 | 0,0109 | 11,78 / 11,64 |
| NM4 | 9,540 | -9,540 | 0,00020 | 0,0109 | 11,78 / 11,64 |

O campo projetado fecha o equilíbrio por construção, sujeito à precisão das tensões impressas. A recuperação direta é uma conferência separada no mesmo modelo. No resíduo direto, cada norma do somatório é dividida pela maior norma da respectiva força ou momento nas duas interfaces. Os resultados completos com sinal estão no [arquivo de resultados](BASE_REFINAMENTO_LOCAL_R04.json).

## Distribuição nos cordões

Para as juntas em T, o grupo elástico tem duas linhas distintas ao longo das faces da nervura. Os seis esforços são transportados para o centroide das linhas. A rigidez por unidade de área de garganta é uniforme e as componentes dos momentos são preservadas. Cada método de recuperação alimenta seu próprio grupo. O arquivo de resultados contém máximos, extremidades governantes, ações por linha e resíduos de equilíbrio. A junta vertical das nervuras NM com a extremidade da mesa é coplanar e transmite seus esforços em uma junta de topo. Os seis esforços dessa interface são fornecidos no centro da junta. A definição de preparação da junta de topo determina sua garganta resistente.

| Caso B, interface | Comprimento efetivo adotado por lado (mm) | Perna (mm) | Esforço linear máximo equilibrado / direto (N/mm) | Variação A → B / B → C do equilibrado | Tensão elástica equilibrada (MPa) |
|---|---:|---:|---:|---:|---:|
| NA1, placa | 50,0 | em aberto | 48,3 / 50,6 | 0,14% / 0,22% | — |
| NA1, coluna | 40,0 | em aberto | 100,6 / 108,6 | 0,27% / 0,20% | — |
| NA2, placa | 50,0 | em aberto | 174,0 / 183,3 | 0,45% / 0,06% | — |
| NA2, coluna | 40,0 | em aberto | 388,0 / 409,8 | 0,20% / 0,09% | — |
| NM1, placa | 40,0 | em aberto | 82,5 / 87,7 | 0,45% / 0,04% | — |
| NM2, placa | 40,0 | em aberto | 82,5 / 87,7 | 0,45% / 0,04% | — |
| NM3, placa | 40,0 | em aberto | 200,6 / 213,1 | 0,44% / 0,04% | — |
| NM4, placa | 40,0 | em aberto | 200,6 / 213,1 | 0,44% / 0,04% | — |

As linhas ocupam o comprimento geometricamente disponível quando não houver comprimento efetivo informado. Uma perna em aberto fornece somente a demanda por milímetro para o par de filetes iguais. O cálculo se refere ao caso sintético. A resistência e o índice de utilização dependem do detalhe de obra, dos metais e da garganta efetiva. As pernas de 6 mm cadastradas para as soldas da coluna têm aplicação própria. A configuração das soldas das nervuras permanece em aberto.

O maior esforço linear pelo equilíbrio na malha B ocorreu na ligação da nervura NA2 com a coluna e atingiu 388,0 N/mm. Nesse mesmo grupo, a recuperação direta forneceu 409,8 N/mm. O esforço por milímetro refere-se a um único cordão no ponto governante, após a distribuição entre os dois cordões.

**Encontros de topo das nervuras laterais com as mesas**

Ações equilibradas do caso B no centro geométrico da face de topo de cada nervura. Os sinais seguem os eixos globais do modelo e o sentido da ação sobre a nervura.

| Nervura | Fx (kN) | Fy (kN) | Fz (kN) | Mx (kN·m) | My (kN·m) | Mz (kN·m) |
|---|---:|---:|---:|---:|---:|---:|
| NM1 | -0,067 | 1,219 | 3,147 | -0,0177 | 0,0001 | 0,0000 |
| NM2 | -0,067 | -1,219 | 3,147 | 0,0177 | 0,0001 | 0,0000 |
| NM3 | 0,104 | -5,150 | -9,540 | 0,0568 | 0,0039 | -0,0014 |
| NM4 | 0,104 | 5,150 | -9,540 | -0,0568 | 0,0039 | 0,0014 |

## Contatos e chumbadores

| Caso | Pressão média placa–graute (MPa) | Área ativa no meio modelo (mm²) | Momento resultante no A4 na face inferior da placa, por contato / tensões (N·mm) |
|---|---:|---:|---:|
| A | 3,994 | 4.640,1 | 9.890,8 / 10.709,6 |
| B | 3,979 | 4.658,9 | 9.871,1 / 10.685,2 |
| C | 3,980 | 4.654,8 | 9.878,0 / 10.689,7 |

## Sensibilidade das demandas governantes

Os máximos de placa e solda são tomados sobre os trechos avaliados. Nas hastes, o máximo é tomado sobre as quatro seções da barra, por equilíbrio de contato. As diferenças locais com a integração direta permanecem identificáveis mesmo quando o máximo entre malhas varia pouco.

| Grandeza (módulo) | B | C | Diferença B → C |
|---|---:|---:|---:|
| Flexão da placa (N·mm/mm) | 2.195,487 | 2.088,062 | 4,89% |
| Torção da placa (N·mm/mm) | 505,162 | 505,839 | 0,13% |
| Demanda linear de filete por equilíbrio (N/mm) | 388,046 | 388,402 | 0,09% |
| Pressão média placa–graute (MPa) | 3,979 | 3,980 | 0,04% |
| Força axial no A2 (kN) | 3,798 | 3,790 | 0,21% |
| Momento fletor no A2 (N·mm) | 7.459,301 | 7.496,636 | 0,50% |
| Força axial no A4 (kN) | 2,503 | 2,502 | 0,06% |
| Momento fletor no A4 (N·mm) | 9.871,095 | 9.877,961 | 0,07% |

A mediana das arestas no concreto profundo passou de 35,70 para 36,70 mm. Nas hastes A2, as medianas foram 4,89 e 4,89 mm. O fator distante de 1,65 se aplica ao alvo máximo do gerador e não representa crescimento uniforme da malha medida.

Foram executados os 201 testes da família de placa de base, inclusive a leitura dos dados experimentais e as verificações por soluções analíticas de corte e de distribuição nos cordões. Os ensaios têm geometrias próprias e a sua leitura pelo programa é uma verificação de software.

## Continuidade da verificação

1. Para isolar o efeito do engrossamento distante, conservar os mesmos nós e elementos na ligação e fazer a transição de tamanho além de uma interface compatível. No teste B → C, os alvos locais foram mantidos, mas o gerador também alterou a posição de nós livres na região da ligação. O resultado medido pertence à remalhagem completa.
2. Com o detalhe da solda nervura–placa definido, representar localmente a garganta e o pé dos filetes. Repetir os cortes da borda e os cortes vizinhos e confrontar a solicitação integrada com o equilíbrio da nervura. Para os encontros de topo das nervuras laterais, a resistência depende da preparação e da penetração especificadas.
3. Conferir o momento no chumbador A4 junto à face inferior da placa. Na malha B, a diferença entre o equilíbrio por contato e a integração das tensões foi de 814,1 N·mm. Entre B e C, o esforço obtido por equilíbrio nessa seção mudou 0,07%.

## Reprodução

Executar o comando de [BASE_FURO_ELASTICO_20261130.md](BASE_FURO_ELASTICO_20261130.md) com fator de malha 1. A chamada deve passar o executável do CalculiX 2.24, --case nmv, --shear-path anchor_bearing, --contact-method penalty, --normal-penalty 1000000, --mesh-factor 1 e um diretório próprio por caso. Para A, acrescentar --joint-size 3.5. Para B, usar --joint-size 2.75. Para C, usar --joint-size 2.75 --far-scale 1.65. Adotar um prazo suficiente para a solução, por exemplo `--timeout 7200`. Depois de cada solução concluída, executar o comando abaixo. O pós-processador exige saídas íntegras e equilíbrio global. A opção --fillet-details aceita um JSON com os grupos NA_plate, NA_column e NM_plate, cada um com leg_mm e effective_length_mm. O comprimento especificado é centrado na extensão geométrica.

~~~sh
python -m tools.base_cfe.local_refinement CASO --output caso.json
~~~

Para repetir as comparações dos 22 resultados a partir dos três arquivos de pós-processamento, executar na raiz do repositório:

~~~python
import json
from pathlib import Path
from tools.base_cfe.section_review import compare

a, b, c = [json.loads(Path(f"{tag}.json").read_text()) for tag in ("A","B","C")]
history = json.loads(Path("docs/BASE_SECOES_R03.json").read_text())
baseline = next(case for case in history["cases"] if case["mesh_factor"] == 1.0)
for left, right, mode in ((baseline,a,"local"), (a,b,"local"), (b,c,"far")):
    result = compare(left, right, mode=mode)
    outside = {(r["section"],r["component"]) for r in result["above_tolerance"]}
    print(len(left["plate_cuts"])*2-len(outside), "de", len(left["plate_cuts"])*2)
~~~

[Manual de malha do Ansys, controles locais](https://ansyshelp.ansys.com/public/Views/Secured/corp/v252/en/wb_msh/ds_Meshing_Sizing.html) · [Transição de tamanho](https://ansyshelp.ansys.com/public/Views/Secured/corp/v251/en/wb_msh/msh_sf_uniform_curv_prox.html)
