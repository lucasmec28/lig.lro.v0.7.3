# Placa de base W enrijecida · esforços por equilíbrio e por unidade de comprimento

## Caso e critério

A montagem de referência recebe 40 kN de compressão, 3 kN·m e 2 kN de cortante. A placa tem 180 × 140 × 25 mm, o pilar tem 80 mm de altura de seção e as faces externas das mesas estão em x = ±40 mm. O conjunto contém seis nervuras, porcas inferiores em contato direto com a placa, grout e arruelas superiores. O furo ajustado à haste pertence ao modelo elástico. O detalhe construtivo mantém a folga real. A verificação numérica do projeto exige variação de até 5% em cada componente e em cada lado do mesmo corte físico.

A ABNT NBR 8800:2024, item 6.7.1.1, delimita o método às bases da Figura 21 e admite outras configurações e métodos segundo 6.1.1.3. Para a geometria de seis nervuras, isso exige equilíbrio, resistência dos componentes, distribuição compatível com suas rigidezes e capacidade de deformação correspondente.

## Momento total do balanço da placa

A seção 9.4.1(b) do código de estruturas de aço de Hong Kong admite análise elástica para bases sujeitas a momento. A equação 9.38 relaciona a resistência à flexão da nervura com o momento devido à pressão de apoio ou à tração dos chumbadores. O guia australiano do ASI, *Design Guide 7*, trata de bases rotuladas e limita expressamente seu escopo quanto a placas enrijecidas. O guia europeu de pórticos do projeto Steel Buildings in Europe apresenta o uso de chapas de enrijecimento em bases sujeitas a grandes momentos. Essas referências sustentam uma conferência do momento total do balanço. A participação de cada uma das seis nervuras depende da ligação entre chapa, pilar, soldas e apoios. [Hong Kong Buildings Department, §9.4.1 e Fig. 9.14](https://www.bd.gov.hk/doc/en/resources/codes-and-references/code-and-design-manuals/SUOS2011.pdf#page=213) · [ASI DG7, p. 2](https://www.steel.org.au/resources/elibrary/resources/description-of-connections-in-design-guide-7-bk745/?view=download) · [Steel Buildings in Europe, Fig. 11.5](https://steelconstruction.info/upload/Wiki-Files/b/b8/SBE_SS4.pdf#page=67).

No ensaio analítico de placa rígida sem chumbadores da R10, a região comprimida ocupa x = 45 a 90 mm. A resultante de 40 kN atua em x = 75 mm. Logo, o momento que atravessa a face x = 40 mm é **40 × (75 − 40) / 1000 = 1,400 kN·m**. Essa conta se aplica à distribuição triangular desse ensaio.

Na ligação de seis nervuras, o equilíbrio externo usa o contato sobre cada conjunto de ferragens e a reação do grout. No corte do aço, o cálculo integra as trações impressas nos pontos de Gauss em todos os sólidos atravessados pelo plano, pelo lado do balanço. As duas avaliações usam a largura total e a origem na face inferior da placa. Momento positivo corresponde à ação vertical ascendente no balanço. Em cada peça, o arquivo numérico registra também a força axial e transporta o momento ao centroide da própria seção.

| Balanço no modelo global E por fatoração direta | Momento pelas reações (kN·m) | Momento pelo corte do aço (kN·m) | Diferença |
|---|---:|---:|---:|
| x ≥ +40 mm | +0,819 | +0,824 | 0,70% |
| x ≤ −40 mm | −0,202 | −0,207 | 2,36% |

A reação vertical integrada na superfície superior do grout foi 36.851,79 N. O solver imprimiu 36.851,82 N para o contato placa–grout. O primeiro momento foi 1.882.356 e 1.882.380 N·mm, respectivamente. A recuperação aplica às forças nodais consistentes o braço da parte situada além de cada mesa. Por isso, um nó compartilhado entre superfícies e um elemento atravessado pelo limite do balanço podem introduzir erro local. No lado negativo, a parcela do grout recuperada foi −0,17 N·mm. O JSON conserva esse pequeno resíduo com o sinal obtido.

Há ainda um limite independente da forma da distribuição de pressão. Para uma reação vertical comprimida de módulo C, coordenada orientada do centro de pressão c, semicomprimento a e corte a uma distância b do centro, o momento do grout no balanço está entre C máx(c−b, 0) e C(c+a)(a−b)/(2a). A primeira desigualdade decorre da convexidade do braço positivo. A segunda decorre da reta que une seus extremos em −a e +a. Somam-se os momentos das ferragens integralmente situadas no balanço. No lado negativo, o corte do aço fica cerca de 0,005 kN·m além do limite inferior idealizado. Essa diferença permanece contabilizada.

Na nervura central da mesa positiva, a seção de raiz tem 500 mm². O modelo E forneceu força axial de −6,676 kN e momento de −0,08085 kN·m em torno do centroide dessa nervura. As tensões normais médias linearizadas nas fibras inferior e superior foram +10,90 e −37,61 MPa. O momento total do balanço inclui também as forças axiais excêntricas das demais peças. São avaliadas separadamente a flexão local da placa, a torção e as ligações soldadas.

### Como a compressão se distribui entre grout e porcas

Na largura total do caso ensaiado, tanto o grout como as porcas de nivelamento comprimem a face inferior da placa. As arruelas superiores aplicam força vertical descendente à placa. A tabela mostra a ação **sobre a montagem superior**, positiva para cima. A soma equilibra os 40 kN de compressão aplicada.

| Reação vertical sobre a placa | Global E (kN) | Global A (kN) |
|---|---:|---:|
| Grout | +36,852 | +36,848 |
| Porcas de nivelamento | +10,759 | +10,750 |
| Arruelas superiores | −7,612 | −7,597 |
| Componente vertical do contato haste–furo | +0,00066 | −0,00016 |

No E, o grout respondeu por 77,4% do apoio vertical ascendente somado do grout e das porcas. Dividir a reação do grout diretamente por 40 kN dá 92,1% e usa outro denominador, a força axial externa líquida. A participação depende das ações e da montagem.

Os cortes de haste em z = 0 foram recuperados individualmente em ambas as linhas de chumbadores. A geometria é simétrica em y e as ações abaixo são por haste.

| Haste e coordenada x | Tração E / A (kN) | Cortante resultante E / A (kN) | Flexão resultante E / A (kN·m) |
|---|---:|---:|---:|
| A2, x = −65 mm | 3,737 / 3,730 | 0,613 / 0,616 | 0,00756 / 0,00760 |
| A4, x = +65 mm | 0,0689 / 0,0692 | 2,311 / 2,310 | 0,01000 / 0,01002 |

O arquivo numérico conserva as seis componentes com sinal, a origem e o equilíbrio do corpo superior de cada haste. A maior tração e o maior cortante ocorreram em hastes diferentes. Para os modelos completos, o equilíbrio da montagem confere Fx, Fy, Fz, Mx, My e Mz com os esforços realmente aplicados no arquivo de cálculo. Para a metade simétrica, confere Fx, Fz e My.

### Seção externa à solda da nervura lateral

DeWolf e Ricker, no primeiro *AISC Design Guide 1* (Fig. 8, p. 16), tratam de bases para grandes cargas com dois consoles soldados. O dimensionamento ali apresentado considera a participação conjunta de console e chapa na flexão e no cisalhamento. Na montagem aqui ensaiada, uma maneira de testar essa hipótese é comparar a curvatura comum de uma seção composta com as resultantes que cada peça efetivamente recebe. [DG1, primeira edição, página 16](https://itigalgamuwa.lk/wp-content/uploads/2022/01/24.Design-Guide-for-column-base-plates.pdf#page=21).

O novo corte em x = ±47,4 mm passa 7,4 mm além da mesa, após o filete da nervura lateral e antes da arruela. A seção é composta pela chapa, pela nervura central e pelos filetes horizontais que as unem. No balanço positivo da malha E, o momento de todas as peças foi +0,590 kN·m tanto pelo corte do aço como pelas reações. Para a malha A, os valores foram +0,593 e +0,591 kN·m. No lado negativo, os dois métodos deram aproximadamente −0,146 kN·m nas duas malhas.

Para a hipótese de seções planas, foram aplicados o momento obtido pelas reações e a força axial integrada no aço. Pela repartição elástica proporcional à inércia e ao braço de cada componente, a flexão da chapa em torno de seu próprio centroide na seção positiva E seria −0,137 kN·m. Na integração dos sólidos foi **−0,220 kN·m**. Na seção negativa, os valores foram +0,043 e +0,097 kN·m. O momento total satisfaz o equilíbrio. A hipótese simplificada subestima a parcela local da chapa nesse ponto e não deve ser usada isoladamente para dimensioná-la.

### Membrana e flexão na espessura da chapa

Em cada um dos 11 cortes, foram integradas as componentes em plano σx, σy e τxy e seus primeiros momentos em relação à meia espessura da chapa. Isso permite obter tensões linearizadas nas faces superior e inferior, com valores de membrana e de flexão na mesma posição. A integração usa as tensões nos pontos de Gauss. Um teste com campo biaxial linear conhecido confere o valor analítico nas duas faces.

Na malha E, a maior tensão equivalente em plano da seção linearizada foi **23,26 MPa**, na face inferior da faixa x = +40 mm, y = 0 a 6,25 mm, pela leitura do lado positivo do corte. Na malha A, foram **23,29 MPa**, na mesma posição. Entre E e A, as 44 comparações feitas na mesma janela, lado e face ficaram dentro de 1,16% para essa grandeza. As componentes simultâneas no E foram σx = 26,46 MPa, σy = 17,17 MPa e τxy = −0,34 MPa. Esses valores caracterizam as faixas físicas examinadas. O escoamento local nas juntas, a estabilidade das nervuras, as demais combinações e os demais estados-limites exigem verificações próprias.

## Leitura dos esforços e das soldas

A montagem E foi reconstruída com os tamanhos nominais da R09 e resolvida por fatoração direta PARDISO com a lei de contato original. O erro de equilíbrio global foi 6,63 × 10⁻⁷. As malhas históricas e a reconstruída têm identificadores distintos. Entre essas duas soluções, as maiores diferenças nos onze cortes foram 0,07% para o fletor e 0,55% para o torsor. Na montagem reconstruída, o axial do A4 em z = 0 foi 68,8524 N pela seção e 68,8524 N pelo corpo superior.

Na janela 5, dois recortes com os mesmos nós e deslocamentos impostos, alvo de 1,25 mm e margem de 9 mm, deram 8,151 e 5,751 N·mm/mm nos lados − e +, tanto por fatoração direta como por Cholesky iterativo, na precisão dos arquivos de deslocamento. A comparação com o ensaio matemático da R10 permite distinguir os casos. O erro iterativo demonstrado no sólido de solução conhecida não explica, sozinho, a variação observada na base real.

Os oito cordões representados no semimodelo foram integrados em intervalos físicos de 1 mm ao longo das gargantas. A soma vetorial dos intervalos reproduz a força do cordão inteiro. Na garganta vertical da nervura central NA2 junto à mesa, a média do cordão no global E foi 30,88 MPa. O trecho de 39 a 40 mm atingiu 89,31 MPa e 378,90 N/mm, com filete de perna 6 mm. Para o metal da solda, isso exige f_w/γ_w2 de 148,84 MPa pela expressão básica da Tabela 9 da ABNT NBR 8800:2024. A nota d da tabela trata das solicitações não uniformes por comprimento unitário. A convergência dessa solicitação local, o metal-base e os demais estados-limites integram o dimensionamento.

### Refinamento junto à extremidade da solda

O alvo de malha foi reduzido apenas na vizinhança do último milímetro das gargantas verticais. O modelo inclui a nervura central inteira, a solda em todo seu comprimento e os materiais vizinhos. As condições impostas provêm do global E, com contato na interface nervura–mesa. A seção e a perna de 6 mm são as mesmas nas quatro análises. Para a NA2, os resultados da garganta vertical são:

| Alvo junto à ponta (mm) | Média dos 40 mm (MPa) | Média de 39 a 40 mm (MPa) |
|---:|---:|---:|
| 0,80 | 30,98 | 89,29 |
| 0,45 | 31,17 | 89,67 |
| 0,25 | 31,35 | 90,04 |
| 0,16 | 31,38 | 91,03 |

A diferença entre os dois últimos alvos foi de 0,10% na média global do cordão e 1,08% no milímetro crítico. Esse trecho solicita 386,20 N/mm de comprimento; a resistência específica exigida, f_w/γ_w2, é 151,71 MPa. O resultado se refere ao metal da solda, à perna testada e ao contorno global indicado.

### Critério efetivo do solver iterativo

Alterar somente o argumento eps de 10⁻⁴ para 10⁻⁸ na rotina preiter manteve as mesmas 35 iterações e os valores 0,853 / 1,205 no ensaio cujo torsor exato é 3,000 N·mm/mm. A rotina pcgsolver.c do CalculiX 2.24 usa o critério ram ≤ c1 × qam. Aqui, ram é o máximo absoluto do resíduo e qam é a média dos módulos não desprezíveis do vetor do lado direito inicial, após a transformação realizada pelo solver. Com c1 = 10⁻⁷ em vez de 0,005, o mesmo problema deu 2,99926 / 3,00072. A solução direta deu 2,99921 / 3,00074. A alteração do solver é uma experiência de verificação do erro algébrico.

## Comparação com o ensaio independente nº 1

O ensaio de Behboud, Zareian e Rezaeian mediu 9.756 kN·m/rad de rigidez inicial e primeiro escoamento em +85,19 e −89,01 kN·m. Os autores identificaram fissuração precoce, danos no grout cimentício e punção sob um chumbador na inspeção final. Descreveram um losango central íntegro após o ensaio. A geometria interna desse losango durante os ciclos iniciais é desconhecida. [Artigo, seção de observações e Tabela 7](https://doi.org/10.1177/87552930231165322).

| Hipótese de apoio para o mesmo espécime | Rigidez (kN·m/rad) | Fração da compressão recebida pelo grout | Momento para escoamento puramente axial da primeira haste (kN·m) |
|---|---:|---:|---:|
| Grout íntegro | 16.852 | 100,0% | 134,59 |
| Grout ativo apenas em losango com vértices nos meios dos lados | 13.292 | 83,8% | 123,94 |
| Apoio apenas nas porcas | 7.558 | 0,0% | 121,26 |

O losango é uma hipótese geométrica de sensibilidade. Para o apoio apenas nas porcas há uma solução fechada independente, K = 4 k_h x², com duas hastes por linha e x = 140 mm. Os valores de escoamento da tabela extrapolam a distribuição elástica até 885 MPa na área roscada medida. Todas as hipóteses superestimaram os momentos de primeiro escoamento. A rigidez experimental está entre dois casos calculados. Esses resultados não identificam univocamente o estado do grout, a flexão das hastes ou a flexibilidade da ancoragem.

A comparação entre os ensaios 1 e 3 mantém quatro chumbadores e chapa de 15 mm, mas altera o grout e a montagem sob a placa. A rigidez inicial medida passa de 9.756 para 11.622 kN·m/rad. No ensaio 2, com oito hastes e arruelas inferiores nas internas, foram medidos 10.888 kN·m/rad. Esses três resultados não permitem prever a rigidez exclusivamente pelo número de hastes. [Matriz dos espécimes e rigidez inicial, Tabelas 1, 2 e 7](https://doi.org/10.1177/87552930231165322).

## Força de tração dos chumbadores nos ensaios de Gomez

O benchmark previamente fornecido contém sete ensaios de bases convencionais. Foram usados o ensaio monotônico M1, com chapa de 25,4 mm e axial nulo, e o M6, com chapa de 50,8 mm e compressão de 92,45 kip. As comparações usam as forças por haste inferidas pelos autores, preservando a ordem e as unidades originais das planilhas. O programa lê os arquivos originais por hash. Os casos têm porca e arruela de nivelamento e são distintos do espécime enrijecido acima. [Identificação dos dados e geometria da montagem](BASE_BENCHMARK_AUDIT.md).

O cálculo acopla a placa rígida às quatro hastes e ao grout unilateral sobre semiespaço. Usa a área da haste de 0,75 in no trecho liso e de 0,65 in no roscado, embutimento de 22 in e grout de 2 in. A área das arruelas inferiores quadradas é descontada do apoio do grout. O trecho ativo da haste varia entre os planos inferior e superior da placa conforme o sentido da força. Os módulos elásticos são os adotados por Gomez em sua modelagem. Adotou-se força inicial nula diante da ausência de protensão quantificada. A simplificação do bloco escalonado em semiespaço e a flexibilidade da placa influem na comparação.

| Caso e intervalo registrado | Pontos | Erro quadrático médio da tração por haste | Maior erro absoluto por haste |
|---|---:|---:|---:|
| M1, linhas 7 a 10 da aba Data | 4 | 2,16 kN | 2,39 kN |
| M6, linhas 7 a 13 da aba Data | 7 | 4,83 kN | 8,58 kN |

Os valores são da malha de 48 × 48 células. No último ponto selecionado, a força calculada ficou 3,64% acima da experimental no M1 e 10,85% abaixo no M6. Esses desvios são diferenças perante ensaio físico. O critério de 5% desta revisão é aplicado às comparações entre discretizações.

## Capacidade analítica de bases enrijecidas na literatura

Díaz, Nuñez e Oyarzo-Vera apresentam equações de linhas de plastificação específicas para três arranjos enrijecidos nas Tabelas 4, 5 e 6. A resistência à flexão decorre do menor momento entre cinco mecanismos que combinam a plastificação da chapa, a ruptura da haste e o esmagamento do apoio. A Figura 12 compara os resultados com seis simulações enrijecidas do próprio estudo. A Figura 1 usa um HEB 300, oito hastes, placa de 480 × 480 × 19 mm e nervuras de 10 mm nos casos SBP. Há diferenças na direção e na posição das nervuras em relação às do aplicativo. Os modelos do artigo também omitem grout e porcas de nivelamento e representam as soldas por união monolítica. As equações oferecem um controle independente do mecanismo último correspondente à sua geometria. As incógnitas locais da nossa ligação incluem a partilha da compressão entre grout e porcas e as ações unitárias nos cordões. [Artigo, Figuras 1 e 12, Tabelas 1 e 4 a 6](https://doi.org/10.3390/met10030396).

Como conferência numérica da expressão LS4 das Tabelas 2 e 4, adotou-se a hipótese de quatro hastes tracionadas com seção circular bruta de 22 mm e pressão retangular uniforme de 25 MPa. O artigo informa 50 toneladas-força de compressão, distância de 45 mm do eixo das hastes à borda e resistências últimas de haste de 408 ou 878 MPa. Nesta reprodução, 50 tf = 490,33 kN. Para o equilíbrio do mecanismo isolado, sejam T a tração somada das quatro hastes, C = P + T a compressão total, Y = C/(Bp) o comprimento de contato e e a distância da linha de hastes à borda tracionada. Tomando momentos no centro da placa, M = C(L − Y)/2 + T(L/2 − e).

| Resistência nominal usada na haste | Y calculado | Momento nominal do mecanismo LS4 |
|---|---:|---:|
| 408 MPa | 92,6 mm | 336,1 kN·m |
| 878 MPa | 152,1 mm | 559,6 kN·m |

O valor de p foi igualado à resistência característica informada para explicitar a hipótese. O uso de área roscada efetiva, confinamento ou coeficientes de cálculo altera os números. Os valores caracterizam um dos cinco mecanismos da geometria publicada. A resistência do conjunto depende da avaliação dos mecanismos concorrentes.

## Esforços e resistências unitárias no caso ensaiado numericamente

A tela de revisão permite especificar o aço das nervuras e o f_w dos cordões. Para a junta de topo, usa a mesma especificação de aço do pilar disponível no detalhe pilar–placa. Esses valores acompanham o JSON do projeto e a memória. Ao processar um projeto com os materiais preenchidos, a ferramenta de resistências lê essas propriedades automaticamente. Em ensaios numéricos, uma resistência informada explicitamente na linha de comando fica identificada como hipótese no resultado.

Para comparar com as rotinas resistentes já usadas no app, adotaram-se **somente neste exemplo** metal de solda com resistência mínima de 485 MPa e nervura e mesa com resistência ao escoamento de 250 MPa. A combinação é normal. Essas propriedades não estão confirmadas no projeto sintético. Pela Tabela 9 da ABNT NBR 8800:2024, a resistência por milímetro do metal do filete de perna 6 mm é 914,52 N/mm. Na garganta vertical NA2, a solicitação de 386,20 N/mm do recorte de 0,16 mm dá índice **0,422**.

As juntas laterais de topo têm espessura efetiva de 10 mm. A resistência por milímetro é 2.272,73 N/mm para força normal e 1.363,64 N/mm para cisalhamento. No global E, os maiores índices individuais da NM4 foram 0,520 (compressão) e 0,636 (cisalhamento), ambos entre 39 e 40 mm. Para NM2, os índices foram 0,173 e 0,233. O extrator conserva as componentes concorrentes e a indicação da face física. Esses índices cobrem os componentes indicados. No recorte terminal mais fino do que o modelo global, com alvo de 0,10 mm, margem de 14 mm e o contorno E, o equilíbrio da ponta elevou os índices individuais da NM4 a 0,623 na normal e 0,840 no cisalhamento. Na NM2, corresponderam a 0,208 e 0,310.

Para observar a ação simultânea no metal-base, foram integradas as seis componentes do tensor elástico na área física do último milímetro (10 mm²). Com a invariante de von Mises do tensor médio, obtiveram-se 233,19 MPa pela nervura NM4 e 198,32 MPa pela mesa. Com alvo de 0,065 mm e o mesmo contorno, 232,16 e 204,65 MPa. Com margem de 10 mm, 230,33 e 202,96 MPa nesse mesmo alvo. A comparação usa a média de uma área definida, com recuperação elástica direta em cada material. Para a hipótese de 250 MPa e γa1 = 1,10, a referência de escoamento é 227,27 MPa. A face da nervura ultrapassa essa referência nas três leituras. A comparação elástica é adicional aos limites individuais da Tabela 9. Para os dois contornos globais E e A, a maior leitura a 0,10 mm foi 233,31 MPa na nervura. Com γa1 = 1,10, ela corresponde a fy = 256,64 MPa nesse indicador. Mantidos a geometria e o mesmo módulo de elasticidade, os índices seriam 1,027 para fy = 250 MPa, 0,855 para 300 MPa e 0,744 para 345 MPa. A verificação resistente do conjunto inclui as demais ações, componentes e estados-limites.

Na comparação dos globais E/A das oito gargantas, a maior variação da média de um cordão foi 1,57% e a maior variação do esforço máximo por milímetro foi 2,10%. Comparando cada intervalo na sua própria posição, 678 de 680 leituras atenderam a 5%. As duas restantes são as duas faces da mesma unidade entre 3 e 4 mm na garganta vertical da NA2, que passaram de 56,73 a 60,02 N/mm (5,47%). O trecho de esforço máximo fica em outra posição. O extrator também identifica quando a unidade de máximo se desloca entre malhas.

## Origem da variação do torsor na janela 5

Dividiu-se a superfície do corte em oito faixas na largura e cinco na espessura. A soma com sinal das 40 parcelas recupera o torsor pela integração direta. Entre os alvos de 0,65/0,45, 0,45/0,36 e 0,36/0,28 mm, os 5 mm superiores da placa concentraram 91,6%, 95,3% e 89,0% da soma dos módulos das variações das parcelas nos dois lados. Esse diagnóstico mede variação entre malhas, não fração do torsor suportada pela camada. No método nodal equilibrado, o par 0,36/0,28 mm deu 4,589/4,316 N·mm/mm pelo lado negativo e 4,105/3,930 pelo lado positivo. As variações foram 5,96% e 4,26%. No refinamento restrito à aresta superior, a seção conservou alvo de 0,45 mm no restante da espessura. Os torsores para alvos de aresta de 0,10 e 0,065 mm foram 3,248/3,146 e 3,108/3,049 N·mm/mm nas faces negativa/positiva. A comparação atendeu aos 5% nos dois lados com o mesmo contorno E e margem física de 9 mm.

A malha global A emprega 242.933 nós e alvos de 2,40 mm nas juntas e 1,05 mm nos filetes. Em relação à malha E, as onze janelas atenderam ao critério do fletor (maior variação de 0,36%). Dez janelas atenderam ao torsor e a janela 5 chegou a 6,89%. O A4 deu 69,19994 N pelo corte nodal e 69,19993 N pelo equilíbrio do corpo superior. Nos balanços negativo e positivo, as diferenças entre equilíbrio externo e integração do aço foram 1,59% e 0,70%. Na malha local com contorno E, um terceiro alvo de aresta de 0,042 mm deu 3,030 e 2,990 N·mm/mm, com variações de 2,54% e 1,94% em relação a 0,065 mm.

![Torsor da janela 5 e distribuição do esforço ao longo do filete NA2](BASE_CONVERGENCIA_R11.svg)

O guia de análise avançada do Ansys recomenda conferir as tensões na região em que os deslocamentos globais são impostos ao submodelo. A comparação de contornos e as médias sobre intervalos físicos complementam a comparação de tamanhos de elemento. [Ansys Mechanical APDL, §7.2](https://ansyshelp.ansys.com/public/Views/Secured/corp/v252/en/ans_adv/Hlp_G_ADV4_2.html).

## Gabaritos de chumbadores e interferência da nervura central

Foram preparadas montagens completas, sem simetria imposta, derivadas do exemplo sintético da revisão. Mantiveram-se a porca inferior, arruela quadrada de 32 mm e filetes de perna 6 mm. As entradas alteradas para cada caso constam dos resultados numéricos. Esta conferência abrange a geometria e a geração da malha.

| Posição das hastes | Nervuras | Hastes | Nós da malha | Pares de contato |
|---|---|---:|---:|---:|
| Somente entre mesas | Seis | 2 | 86.200 | 21 |
| Externas e entre mesas | Seis | 6 | 139.564 | 45 |
| Três por linha externa | Quatro laterais | 6 | 130.488 | 41 |
| Quatro por linha externa | Seis | 8 | 189.023 | 57 |

No arranjo de três chumbadores por linha externa, a haste central de cada linha coincide em planta com a nervura que prolonga a alma até a borda da placa. O exemplo com as seis nervuras apresenta interferência em A2 e A5. Com os quatro enrijecedores laterais, a malha do mesmo gabarito foi gerada. A seleção do gabarito e das nervuras deve conservar a posição real das peças.

### Terceira malha global

A malha B de 306.204 nós alcançou o carregamento integral com fatoração PARDISO em disco, em 34,8 minutos. O erro normalizado de equilíbrio do modelo foi 7,92 × 10⁻⁷. Em relação à malha A (242.933 nós), os 22 valores de Mnn atenderam ao critério, com variação máxima de 0,263%. Em Mnt, 21 de 22 atenderam. A janela 5 variou 4,98% no lado negativo e 5,47% no positivo. Os valores de Mnt nessa janela diminuíram de 8,415 / 5,659 para 7,995 / 5,349 N·mm/mm nos lados negativo / positivo. Entre as malhas extremas E e B, as diferenças chegam a 11,53% e 8,21%. Na janela 3, o lado negativo difere 5,31% entre E e B.

Nos filetes, as **680 comparações** da solicitação por milímetro na mesma posição ficaram dentro de 5% entre A e B. O maior desvio foi 4,45%. As maiores variações nas médias de cordão e nos máximos por milímetro foram 1,47% e 3,08%, respectivamente. Na comparação das malhas extremas E e B, oito leituras de esforço por milímetro excederam 5%, com máximo de 5,36%. No A4, a tração em z = 0 foi 69,119165 N pelas forças nodais e 69,119164 N pelo corpo superior na malha B.

### Comparação local com os mesmos recortes nos três globais

Na janela 3, o último recorte de refinamento H3 deu 16,393 / 16,415 N·mm/mm com o global E, 16,221 / 16,242 com A e 16,377 / 16,404 com B. Na janela 5, o recorte com margem de 9 mm e alvo superior de 0,065 mm deu 3,108 / 3,049 com E, 2,811 / 2,751 com A e 3,214 / 3,156 com B. A última comparação da janela 5 ultrapassa o limite de 5% apesar de o tamanho da malha local ter sido mantido. A localização das arestas e o campo imposto pelo modelo global influenciam a diferença. Na junta lateral NM4, a tensão equivalente do tensor médio no último milímetro, no alvo local de 0,10 mm, foi 233,29 MPa na nervura e 198,40 MPa na mesa para o terceiro contorno B.

## Reprodução

Os modelos e os recortes mantêm o detalhe elástico da R09. O adaptador registra o método linear e verifica no log a fatoração PARDISO quando ela é solicitada. A compilação usada nesta revisão foi feita com a distribuição CalculiX 2.24, GNU Fortran 14 e oneMKL 2025.3.0 LP64, com a camada GNU de threads. O [patch do driver](../tools/base_cfe/calculix224_pardiso_ooc.patch) expõe a opção de fatoração em disco pela variável LRO_OOC e interrompe a execução se PARDISO comunicar erro. Os hashes dos binários e das soluções constam do arquivo numérico.

```sh
python -m tools.base_cfe.plate_nodal E --output E/nodal.json
python -m tools.base_cfe.wing_moment E --output E/wing.json
python -m tools.base_cfe.wing_moment E --offset 7.4 --output E/wing_offset7p4.json
python -m tools.base_cfe.plate_strength_field E --output E/plate_strength.json
python -m tools.base_cfe.unit_welds E --output E/unit_welds.json
python -m tools.base_cfe.lateral_cjp E --output E/unit_cjp.json
python -m tools.base_cfe.anchor_nodal E --all-anchors --output E/all_anchors.json
python -m tools.base_cfe.stiffened_test1 ensaio_1.json
python -m tools.base_cfe.anchor_benchmark_gomez "$GOMEZ_ZIP" --output hastes.json
python -m tools.base_cfe.plate_tiles recorte --output recorte/tiles.json
python -m tools.base_cfe.unit_convergence E A --output comparacao_gargantas.json
python -m tools.base_cfe.current --case nmv --shear-path anchor_bearing --washer-side 35 --solid-fillet-leg 6 --mesh-factor 1 --far-scale 2.5 --joint-size 2.75 --fillet-size 1.2 --align-plate-sections --vertical-fillet-tip-size 0.16 --contact-method penalty --normal-penalty 1000000 --output-dir ponta
python -m tools.base_cfe.section_patch E nervura --section-mesh ponta/mesh.json --window 10 --radius 9 --height 9 --level 0 --complete-web-rib --match-cylinder-traces --linear-solver PARDISO --executable "$CCX_PARDISO"
python -m tools.base_cfe.unit_welds nervura --whole-rib-mesh ponta/mesh.json --output nervura/unidades.json
python -m tools.base_cfe.cjp_tip E ponta_NM4 --joint NM4 --margin 14 --target 0.10 --executable "$CCX_PARDISO"
python -m tools.base_cfe.cjp_nodal ponta_NM4 --output ponta_NM4/nodal.json
python -m tools.base_cfe.unit_resistance E --fw 485 --rib-fy 250 --flange-fy 250 --local-fillet nervura/unidades.json --local-cjp ponta_NM4/nodal.json --output E/resistencias.json
```

O [patch do critério PCG](../tools/base_cfe/calculix224_pcg_tolerance.patch) altera a tolerância efetivamente usada em pcgsolver.c. Para usar nos recortes um binário diferente do global, informar também seu hash SHA-256 verificado mediante a opção --patch-executable-sha256.

[Resultados, ações concorrentes e identificação dos modelos](BASE_ESFORCOS_R11.json) · [Quatro etapas da ligação](BASE_QUATRO_ETAPAS.md)
