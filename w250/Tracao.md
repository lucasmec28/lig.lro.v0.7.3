# Concreto em tração na ancoragem • R11

Na [R27](../docs/BASE_W250_R27.md), a rotina acrescenta uma triagem para as hastes com tração residual. O texto abaixo registra a referência da R11.

## O que o índice mede

No modelo de quatro chumbadores, a placa pode continuar apoiada parcialmente no graute mesmo sob tração externa. A resultante nas hastes inclui essa reação. Para a ruptura do cone de concreto, a rotina usa a soma das trações positivas do grupo solicitado. Para a pressão sob a porca embutida, considera a maior tração individual. A verificação lateral depende da posição de cada haste e do espaçamento ao longo da face.

Os cálculos usam as disposições do ACI 318-19, capítulo 17, com a aplicação ilustrada pelo AISC Design Guide 1, 3ª edição. São verificações complementares de resistência local. A adoção no Brasil exige conferir a compatibilidade entre as combinações de cálculo do projeto e os fatores de resistência. Nenhum fator de ponderação da NBR é aplicado uma segunda vez aos resultados com ϕ do ACI.

## Dados necessários e premissas

- Fuste retangular maciço de seção constante, largura bx, comprimento by e altura útil de concreto h. Quatro chumbadores paralelos nos cantos de um retângulo alinhado com o fuste. As excentricidades geométricas ex e ey são somadas às coordenadas de cada haste.
- Trações calculadas em kN, comprimentos em mm, áreas em mm² e tensões em MPa. Números não finitos, sobreposições de hastes e eixos fora da seção invalidam a entrada.
- Concreto de peso normal, fissurado, com f′c tomado numericamente igual ao fck informado como hipótese de comparação. O cálculo limita f′c a 10 000 psi (68,95 MPa) e sinaliza a extrapolação. O aço da haste é verificado separadamente.
- Hastes moldadas no local com porca sextavada pesada na extremidade enterrada, rosca plenamente engajada e posição da porca assegurada durante a montagem e a concretagem. A cabeça deve satisfazer 17.1.2. O embutimento efetivo hef vai do topo do concreto à face da porca que transmite a compressão ao concreto. Exclui graute, chapa, porca, sobra de rosca e arruelas externas.
- Diâmetro até 4 pol. e instalação sem torque de protensão. A triagem exige espaçamento de eixos pelo menos igual a 4db, conforme tabela 17.9.2(a). Em caso de torque, rever a hipótese e os limites de 6db entre eixos e até a borda. Não se usou diâmetro equivalente menor para contornar o fendilhamento.
- A triagem reserva 50 mm para o cobrimento nas faces livres e 10 mm de ponta de haste além da porca inferior. Confere h − hef − espessura da porca − 10 mm e a menor distância lateral do eixo à face menos metade da dimensão entre vértices da porca. São reservas de estudo sujeitas a ajuste por ambiente, tolerâncias, normas de concreto e desenho da peça fornecida. O atendimento dessas reservas não demonstra o cobrimento efetivo da obra.
- A área líquida de apoio é a da porca inferior, sem somar a projeção da haste nem a área de uma arruela na face superior da placa. A R11 usa a Tabela 4-2 do DG1. A verificação de montagem usa as dimensões máximas de porca pesada indicadas na referência [5]. Confirmar as dimensões, o material e a resistência da rosca real antes da execução.

| Diâmetro UNC | Área líquida de apoio (pol²) | Dimensão entre vértices (pol.) | Espessura (pol.) |
|---|---:|---:|---:|
| 1¼″ | 2,24 | 2,309 | 1,251 |
| 1½″ | 3,12 | 2,742 | 1,505 |
| 1¾″ | 4,14 | 3,175 | 1,759 |

## Como se forma a resistência do cone

O procedimento segue o método CCD, que representa a projeção da ruptura por quadrados de lado 3hef. A sequência evita somar áreas comuns e repetir a penalização por sobreposição.

1. Separar as hastes com tração positiva. Formar os grupos com projeções sobrepostas na profundidade física hef. Se os quadrados apenas se tocam, tratá-los como independentes. Cada grupo isolado recebe a sua solicitação.
2. Medir, em cada uma das quatro direções, a distância da linha externa do grupo à face livre do fuste. Se ao menos três dessas distâncias forem inferiores a 1,5hef, usar h′ = máx(ca,máx/1,5, s/3). O valor ca,máx é o maior entre os afastamentos que influenciam a ruptura e s é o maior espaçamento das linhas nos eixos do retângulo. Para os demais casos, h′ = hef. A profundidade corrigida vale para o cone. A porca continua fisicamente na profundidade hef.
3. Projetar quadrados de lado 3h′ centrados nos eixos ativos. Calcular a união por faixas verticais disjuntas. Recortar cada projeção nas quatro faces do fuste, obtendo ANc ≤ nANco, com ANco = 9h′². Em grupos incompletos em L ou em diagonal, a R11 preserva o vazio entre as projeções alinhadas aos eixos da seção, escolha conservadora em relação ao retângulo envolvente.
4. Determinar a distância entre o centro geométrico das hastes tracionadas e a posição da resultante de tração em cada direção. Calcular ψec = 1/[(1 + |eNx|/(1,5h′))(1 + |eNy|/(1,5h′))] e ψed = mín(1, 0,70 + 0,30ca,mín/(1,5h′)). Os fatores de fissuração, de instalação e de peso normal aqui adotados valem 1,0.
5. Nas unidades originais do ACI 318-19, com f′c em psi e h′ em polegadas, usar Nb = 24√f′c × h′^(3/2) em lbf. Para 11 ≤ h′ ≤ 25 polegadas, a expressão para cabeça concretada passa a Nb = 16√f′c × h′^(5/3). A R11 limita o intervalo de simulação do conjunto a 635 mm. O teste matemático da fórmula também confere a transição acima de 25 polegadas.
6. Obter Ncbg = (ANc/ANco) ψec ψed Nb. A resistência de cálculo é 0,70Ncbg, com o mesmo procedimento para uma única haste, quando ψec = 1. O índice é a soma das trações do grupo dividida por essa resistência.

Na tração, a Tabela 17.5.2 trata o cone das hastes do mesmo grupo em conjunto. Além dessa verificação, a R11 confere cada subconjunto conexo, inclusive hastes isoladas, para sinalizar concentrações em poucas hastes. Essa segunda verificação é uma triagem conservadora adicional, sem prescrição de varrer todos os subconjuntos na Tabela 17.5.2. Quando a triagem sozinha governa, conferir o mecanismo de ruptura e a excentricidade antes de concluir pelo redimensionamento.

### Como ler os dados exportados

- `detalhes.grupos` contém os grupos principais. `U_cone_grupos` é o maior índice desses grupos. `subconjuntos` contém os controles adicionais. `cone_critico` identifica a verificação mais severa e `modos.cone` inclui a triagem. Se não houver tração, os índices de tração são zero e o grupo crítico é nulo.
- `red_sobreposicao` é a fração de área mantida após a união dos quadrados livres, isto é, Au/(nANco). `red_bordas` é a parcela restante após o recorte no fuste, ANc/Au. Seu produto é `red_area`. Os três valores consideram h′. Para visualizar a geometria física antes da limitação, há os campos `red_sobreposicao_real` e `red_bordas_real` em hef.
- `fracao_isoladas` compara Ncbg com n × Nb(hef), mesma profundidade física e sem efeito de bordas nas hastes isoladas de referência. A redução percentual total é 100 × (1 − fracao_isoladas). As frações anteriores são diagnósticas. Multiplicá-las de novo por Ncbg descontaria efeitos já considerados.
- `projecoes_mm` contém os intervalos [x mínimo, x máximo, y mínimo, y máximo] já recortados no fuste. As coordenadas usam a origem no centro do fuste.

## Outros mecanismos de tração

**Arrancamento sob a cabeça.** O índice de `arrancamento` usa a área líquida Abrg e a maior força individual. A resistência nominal à pressão local no concreto sob a porca é Np = 8Abrg f′c, em N com mm² e MPa. Para o concreto fissurado, a resistência de cálculo é 0,70Np. Aumentar o embutimento por si só não aumenta essa resistência local.

**Ruptura lateral.** Conferir as faces em que hef > 2,5ca1. Para uma haste, a fórmula em polegadas, psi e lbf dá Nsb = 160ca1√Abrg √f′c. Em canto, multiplicar por mín[1, (1 + ca2/ca1)/4] tomando a menor distância como ca1. Em uma linha com duas hastes de espaçamento s < 6ca1, verificar também (1 + s/(6ca1))Nsb contra a soma das trações da linha, usando Nsb sem redução de canto, conforme 17.6.4.2. O fator de resistência é 0,70. O índice de `lateral` inclui a triagem individual e as linhas em cada face. Dois alinhamentos simultaneamente suscetíveis na mesma face geram pendência e uma triagem severa baseada na força total e em uma haste de canto. É necessária análise específica nessa situação.

**Armadura.** A R11 mantém ϕ = 0,70 e crédito resistente nulo de armadura. Uma armadura suplementar apta a restringir a ruptura pode mudar ϕ para 0,75 no cone e na ruptura lateral, conforme Tabela 17.5.3(b). O fator de arrancamento sob a cabeça permanece 0,70. Outra alternativa em 17.5.2.1 é detalhar armadura de ancoragem dedicada para transferir a totalidade da ação através do plano de ruptura, desenvolvida dos dois lados de acordo com o capítulo 25. Nessa alternativa a resistência de cálculo do aço substitui a do cone. Somar as resistências ou aplicar esses benefícios com base apenas na quantidade de barras gerais do fuste não foi admitido. Continuam necessárias as demais verificações locais.

**Limites de uso.** O módulo se restringe às ações estáticas e ao concreto próximo à ligação. Não verifica fadiga, sismo, fendilhamento além da triagem geométrica, rosca da porca, detalhamento de armaduras, integridade global do fuste, interface com a fundação, fundação ou solo. A interação entre tração e corte deve ser verificada no conjunto dos módulos.

## Conferência numérica

Na pasta modelo, executar `python -m unittest -v test_tracao`. O programa reproduz cálculos publicados sem arredondar os resultados intermediários. A tabela compara as mesmas grandezas dos exemplos. O manual MNL-17(21) tem armadura suplementar. Para cone e ruptura lateral, a comparação refere-se às resistências nominais antes de ϕ.

| Referência e verificação | Publicado | Recálculo |
|---|---:|---:|
| DG1, exemplo 4.7-3, cone de quatro hastes sem borda, ϕNcbg | 76,3 kip | 76,624 kip |
| DG1, exemplo 4.7-3, porca pesada, ϕNp | 26,7 kip | 26,656 kip |
| DG1, exemplo 4.7-15, fuste de 20″, ϕNcbg | 20,4 kip | 20,448 kip |
| MNL-17(21), E21, fuste de 28″, Ncbg | 56,130 kip | 56,174 kip |
| MNL-17(21), E21, porca pesada, Np | 80,532 kip | 80,532 kip |
| MNL-17(21), E21, duas hastes na face, Nsbg | 139,100 kip | 139,127 kip |
| MNL-17(21), E21, fuste ampliado para 32″, Ncbg | 79,256 kip | 79,319 kip |

No exemplo 4.7-3, o guia arredonda as áreas para 2 400 e 2 030 pol² e a resistência nominal para 109 kip antes de aplicar 0,70. A rotina conserva 2 401 e 2 025 pol². O arredondamento explica a diferença da resistência de cálculo. O exemplo 4.7-15 ilustra por que uma profundidade física maior pode deixar de aumentar a resistência do cone em um fuste estreito. O exemplo E21 testa a limitação por s/3. O teste da Figura R17.6.2.1.2 confere a projeção de 200 pol² para duas hastes influenciadas por três bordas.

## Referências

1. [ACI 318-19, capítulo 17](https://www.ocf.berkeley.edu/~chiep/wp-content/uploads/2024/01/CE-123-ACI-318-19.pdf#page=235). Itens 17.1 a 17.6 e 17.9, com os respectivos comentários.
2. [AISC Design Guide 1, Base Connection Design, 3ª edição](https://welovesteelconstruction.ssi-steel.com/wp-content/uploads/2024/10/Design_Guide_01__Base_Plate_and_Anchor_Rod_Design_3rd-Edition.pdf#page=41). Tabela 4-2, exemplos 4.7-3 e 4.7-15.
3. [ACI Reinforced Concrete Design Handbook, MNL-17(21)](https://asp.civilbay.com/18-manual/03-tutorial/ACI-318-19-Concrete-Anchor-Tutorial.pdf). Capítulo 15, exemplo E21, pp. 442–449.
4. [IDEA StatiCa, Code-check of anchors (AISC)](https://www.ideastatica.com/support-center/support-center-knowledge-base/design-check-of-anchors-according-to-aisc). Comparação metodológica da soma das trações do grupo, dos fatores de excentricidade e de borda e da limitação da profundidade. Não houve execução desse produto.
5. [Heavy Hex Nut, dimensões e tolerâncias segundo ASME B18.2.2](https://www.nutbolt.org/Standards/Nut-HexHeavy-UNCoarse.pdf#page=2). Tabela 1, dimensões externas para a triagem de cobrimento.
