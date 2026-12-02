# Placa de base W enrijecida · esforços por equilíbrio e por unidade de comprimento

## Caso e critério

A montagem de referência recebe 40 kN de compressão, 3 kN·m e 2 kN de cortante. A placa tem 180 × 140 × 25 mm, o pilar tem 80 mm de altura de seção e as faces externas das mesas estão em x = ±40 mm. O conjunto contém seis nervuras, porcas inferiores em contato direto com a placa, grout e arruelas superiores. O furo ajustado à haste pertence ao modelo elástico. O detalhe construtivo mantém a folga real. A verificação numérica do projeto exige variação de até 5% em cada componente e em cada lado do mesmo corte físico.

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

## Leitura dos esforços e das soldas

A montagem E foi reconstruída com os tamanhos nominais da R09 e resolvida por fatoração direta PARDISO com a lei de contato original. O erro de equilíbrio global foi 6,63 × 10⁻⁷. As malhas históricas e a reconstruída têm identificadores distintos. Entre essas duas soluções, as maiores diferenças nos onze cortes foram 0,07% para o fletor e 0,55% para o torsor. Na montagem reconstruída, o axial do A4 em z = 0 foi 68,8524 N pela seção e 68,8524 N pelo corpo superior.

Na janela 5, dois recortes com os mesmos nós e deslocamentos impostos, alvo de 1,25 mm e margem de 9 mm, deram 8,151 e 5,751 N·mm/mm nos lados − e +, tanto por fatoração direta como por Cholesky iterativo, na precisão dos arquivos de deslocamento. A comparação com o ensaio matemático da R10 permite distinguir os casos. O erro iterativo demonstrado no sólido de solução conhecida não explica, sozinho, a variação observada na base real.

Os oito cordões representados no semimodelo foram integrados em intervalos físicos de 1 mm ao longo das gargantas. A soma vetorial dos intervalos reproduz a força do cordão inteiro. Na garganta vertical da nervura central NA2 junto à mesa, a média do cordão no global E foi 30,88 MPa. O trecho de 39 a 40 mm atingiu 89,31 MPa e 378,90 N/mm, com filete de perna 6 mm. Para o metal da solda, isso exige f_w/γ_w2 de 148,84 MPa pela expressão básica da Tabela 9 da ABNT NBR 8800:2024. A nota d da tabela trata das solicitações não uniformes por comprimento unitário. A convergência dessa solicitação local, o metal-base e os demais estados-limites integram o dimensionamento.

## Comparação com o ensaio independente nº 1

O ensaio de Behboud, Zareian e Rezaeian mediu 9.756 kN·m/rad de rigidez inicial e primeiro escoamento em +85,19 e −89,01 kN·m. Os autores identificaram fissuração precoce, danos no grout cimentício e punção sob um chumbador na inspeção final. Descreveram um losango central íntegro após o ensaio. A geometria interna desse losango durante os ciclos iniciais é desconhecida. [Artigo, seção de observações e Tabela 7](https://doi.org/10.1177/87552930231165322).

| Hipótese de apoio para o mesmo espécime | Rigidez (kN·m/rad) | Fração da compressão recebida pelo grout | Momento para escoamento puramente axial da primeira haste (kN·m) |
|---|---:|---:|---:|
| Grout íntegro | 16.852 | 100,0% | 134,59 |
| Grout ativo apenas em losango com vértices nos meios dos lados | 13.292 | 83,8% | 123,94 |
| Apoio apenas nas porcas | 7.558 | 0,0% | 121,26 |

O losango é uma hipótese geométrica de sensibilidade. Para o apoio apenas nas porcas há uma solução fechada independente, K = 4 k_h x², com duas hastes por linha e x = 140 mm. Os valores de escoamento da tabela extrapolam a distribuição elástica até 885 MPa na área roscada medida. Todas as hipóteses superestimaram os momentos de primeiro escoamento. A rigidez experimental está entre dois casos calculados. Esses resultados não identificam univocamente o estado do grout, a flexão das hastes ou a flexibilidade da ancoragem.

## Reprodução

Os modelos e os recortes mantêm o detalhe elástico da R09. O adaptador registra o método linear e verifica no log a fatoração PARDISO quando ela é solicitada. A compilação usada nesta revisão foi feita com a distribuição CalculiX 2.24, GNU Fortran 14 e oneMKL 2025.3.0 LP64, com a camada GNU de threads. O [patch do driver](../tools/base_cfe/calculix224_pardiso_ooc.patch) expõe a opção de fatoração em disco pela variável LRO_OOC e interrompe a execução se PARDISO comunicar erro. Os hashes dos binários e das soluções constam do arquivo numérico.

```sh
python -m tools.base_cfe.plate_nodal E --output E/nodal.json
python -m tools.base_cfe.wing_moment E --output E/wing.json
python -m tools.base_cfe.unit_welds E --output E/unit_welds.json
python -m tools.base_cfe.lateral_cjp E --output E/unit_cjp.json
python -m tools.base_cfe.anchor_nodal E --output E/a4.json
python -m tools.base_cfe.stiffened_test1 ensaio_1.json
```

[Resultados, ações concorrentes e identificação dos modelos](BASE_ESFORCOS_R11.json) · [Quatro etapas da ligação](BASE_QUATRO_ETAPAS.md)
