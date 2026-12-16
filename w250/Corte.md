# Resistência local do concreto ao corte

## Objeto e domínio

O módulo `modelo/corte.py` compara o esforço cortante aplicado pelas hastes ao concreto com dois mecanismos de ruptura local. O primeiro é o destacamento de uma cunha na face lateral (*concrete breakout in shear*). O segundo é o destacamento por alavanca da cabeça embutida (*pryout*). A ruptura lateral provocada por **tração** de uma haste profunda perto da borda pertence ao módulo de tração.

O modo original da R11 conserva as verificações por subconjuntos. O modo `vetor=True` acrescenta uma verificação da resultante para as hipóteses de repartição da R29. Em ambas, a eventual solda une a arruela à placa. A haste continua sem solda direta à placa e a resistência do concreto não recebe acréscimo por essa união.

Consideram-se quatro hastes iguais pré-instaladas com porca de ancoragem, sem solda à chapa, em dois pares ortogonais alinhados a um fuste retangular. A concretagem envolve as hastes. A porca deve desenvolver a ação de cabeça. Valem ações estáticas majoradas, concreto de peso normal, fissurado, sem crédito de armadura, sem transferência por atrito ou chave. Não há força sismicamente amplificada. Hastes coladas, instaladas após a cura, encaixadas em bainha ou junto de juntas e aberturas requerem outra avaliação. A análise termina na ancoragem local.

A rotina é uma contraprova segundo o capítulo 17 do ACI 318-19 em unidades usuais americanas, com conversão de entradas e saídas. O uso de solicitações de combinações brasileiras e de resistência cilíndrica informada como equivalente numérico a f′c é uma hipótese do estudo. Cabe ao responsável verificar a compatibilidade dos critérios de segurança. O campo `fck` usa MPa, limitado a 10.000 psi no cálculo. O limite de diâmetro de 17.3.2 é 4 pol.

Os deslocamentos ex e ey, positivos no sentido dos eixos, levam o centro da placa para (ex, ey) em relação ao centro do fuste. A altura h abrange somente a região de concreto contínuo a partir da face superior. Não se acrescentam graute, placa ou contribuições da fundação. O valor hef mede o embutimento até a face de apoio da porca. A área da porca entra no arrancamento local em tração e não é multiplicada novamente no corte.

## Ruptura de borda

Para cada uma das quatro faces, a rotina examina a parcela normal voltada para a borda e as duas direções paralelas. Componentes de sinal contrário não se anulam. Em cantos, as direções são conferidas separadamente conforme o comentário R17.7.2.1. O índice da borda é o máximo das verificações. Esta decomposição não foi calibrada para torção pura, carregamento cíclico ou distribuição complexa com grandes reações opostas.

Cada linha é avaliada com as forças recebidas do modelo. Também se fazem verificações das superfícies alternativas da Figura R17.7.2.1b. Seja s a distância entre as duas linhas medida normalmente à borda e c₁ a distância da frente à borda. Os cenários adicionais preservam a distribuição transversal de forças. Para cada posição transversal soma-se o cortante de mesmo sentido das duas linhas.

| Identificador | Superfície | Ação aplicada |
|---|---|---|
| frente_real e fundo_real | Respectiva linha | Forças calculadas em cada haste |
| frente_metade | Frente se s ≥ c₁ | Metade da soma, caso 1 |
| fundo_total | Fundo | Soma integral, caso 2 |
| frente_total | Frente se s < c₁ | Soma integral, caso 3 |

O emprego do caso 2 também para s < c₁ na superfície de concreto é uma cautela adicional. O MEF conserva a sua distribuição original. Na [R30](../docs/BASE_W250_R30.md), a ancoragem confere também o corte no aço do par mobilizado, conforme a hipótese de borda. Para a arruela soldada, a dupla dianteira recebe a componente integral quando s < c₁, como no exemplo 4.7-4 do DG1 para hastes sem solda direta. Nas demais situações confere-se a dupla posterior. A outra componente permanece dividida por quatro. Com arruelas soltas, o corte por dupla já está coberto na haste comum às duas fileiras. As reações paralelas adicionais servem à triagem local. Os resultados de cenários diferentes não se somam.

### Geometria e resistência

Avaliam-se a haste isolada e, quando o espaçamento transversal sₜ é inferior a 3c, o par com projeções sobrepostas. O símbolo c representa a distância real da linha à face avaliada. As distâncias laterais a e b partem das hastes extremas do conjunto até as faces adjacentes. Para uma haste, sₜ = 0. Aplicam-se 17.7.2.1.1 a 17.7.2.1.3, inclusive a limitação em elemento estreito de altura reduzida.

- cₐ = mín[c, máx(a/1,5, b/1,5, h/1,5, sₜ/3)]. A restrição só atua quando ambas as distâncias laterais e h são inferiores a 1,5c.
- r = 1,5cₐ. Aᵥ₀ = 4,5cₐ². Aᵥ = mín{nAᵥ₀, [mín(a,r) + sₜ + mín(b,r)] mín(h,r)}.
- A excentricidade eᵥ é o afastamento transversal entre o centro geométrico das posições ativas e a resultante calculada com os cortantes do ensaio. Para corte paralelo, usa-se a mesma distribuição girada para o cálculo de referência.
- ψec = 1/(1 + eᵥ/r). ψed = mín[1, 0,7 + 0,3 mín(a,b)/r]. ψh = máx[1, √(r/h)]. ψc = 1. Para corte paralelo usa-se ψed = 1 e dobra-se a resistência de referência conforme 17.7.2.1(c).
- Em polegadas, psi e lbf, ℓe = mín(hef, 8d). Vb = mín[7(ℓe/d)^0,2 √d, 9] √f′c cₐ^1,5, conforme 17.7.2.2.1. A haste tem rigidez uniforme ao longo da região inserida em concreto.
- Resistência de cálculo perpendicular = 0,70 (Aᵥ/Aᵥ₀) ψec ψed ψc ψh Vb. O fator 0,70 segue a Tabela 17.5.3(b). Os valores no JSON já estão em kN.

## Destacamento por alavanca

A seção 17.7.3 fornece a resistência de cálculo 0,70 kcp Ncp. O fator kcp vale 1 para hef < 2,5 pol. e 2 a partir dessa profundidade. O fator 0,70 vem da Tabela 17.5.3(c). Ncp é a **resistência nominal** do cone de tração conforme 17.6.2, antes da aplicação de qualquer fator de redução. A rotina `tracao.cone` calcula essa resistência com a geometria efetiva, as bordas e as sobreposições do conjunto mobilizado. A força de tração real participa da verificação combinada separadamente.

Adotou-se como demanda de cada subconjunto a soma dos módulos √(Vx² + Vy²) das forças individuais. Esses módulos também ponderam o centro de forças equivalente usado para os fatores de excentricidade do cone. A soma evita cancelar forças opostas e iguala o módulo da resultante quando os vetores são paralelos no mesmo sentido. A verificação inclui cada haste e cada subconjunto conectado por sobreposição das projeções quadradas de lado 3hef. O uso de todos os subconjuntos e dos módulos é uma envoltória de engenharia da R11. Evita contar como disponível uma haste pouco solicitada. Não corresponde a uma expressão específica de interação biaxial do ACI.

### R29 • Resultante e excentricidade das fileiras

Em corte oblíquo, a soma dos módulos pode aumentar a demanda e, ao mesmo tempo, reduzir a excentricidade. Por isso, para cada grupo físico conectado de hastes que transmitem corte, a R29 compara o resultado anterior com uma segunda verificação. Esta adota V = √[(ΣVx)² + (ΣVy)²] e a interseção das linhas de ação das componentes. Com as coordenadas medidas em relação ao centro do fuste, xR = Σ(xᵢ Vyᵢ)/ΣVy e yR = Σ(yᵢ Vxᵢ)/ΣVx. Essas coordenadas preservam o momento do grupo em planta. Se uma componente é nula, a coordenada livre recebe o valor do centroide geométrico do grupo. O modo vetorial recusa reações de sentidos opostos no mesmo eixo.

Os afastamentos absolutos de xR e yR em relação a esse centroide entram nos fatores de excentricidade do cone. A geometria projetada e a resistência básica são as mesmas da triagem anterior. A distribuição por duas fileiras com três hastes ativas também confere cada fileira conectada para sua respectiva componente. As demais combinações de hastes, inclusive pares diagonais dentro de grupos maiores, permanecem como controles pela soma dos módulos. A envoltória dos controles é uma escolha do modelo. Ela pode mudar abruptamente ao entrar uma haste com corte muito pequeno.

No JSON, `metodo` identifica `modulos` ou `vetorial`. Neste último, `caso` identifica `grupo`, `fileira_X` ou `fileira_Y`. O índice de *pryout* é o máximo dos controles. A checagem das bordas permanece separada por componente e por face, conforme o comentário R17.7.2.1 para ações junto ao canto. A interação tração–corte é tratada em `modelo/ancoragem.py`.

Para conferir o exemplo da [base biaxial analítica](../docs/BASE_BIAXIAL_ANCORAGEM.md), considere eixos em x = ±120 mm e y = ±185 mm, fuste centrado de 620 × 750 mm, hef = 400 mm, f′c = 30 MPa e componentes de 30 e −40 kN nas respectivas fileiras dianteiras. No trio ativo, V = 50 kN, centroide (40, −61,667) mm, resultante em (0, 0) mm, área de 376.200 mm² e ψec = 0,623668. A resistência de cálculo ao *pryout* é 178,392 kN. O índice sobe de 0,26741 na envoltória anterior para 0,28028. Os valores tratam somente desse mecanismo. Reproduza com `python -m pytest -q tests/test_w250_corte.py tests/test_w250_pryout29.py` na raiz do aplicativo.

## Conferências independentes

Os testes cobrem rotação e espelhamento, sinais, grupos excêntricos, seção estreita, limites geométricos, espessura, profundidade e exemplos de referência. Não houve execução dos programas comerciais.

| Controle | Publicação | Recálculo e alcance |
|---|---|---|
| DG1, exemplo 4.7-4 | 18,4 kip | 18,4035 kip para a linha da frente com corte integral e sem armadura |
| SkyCiv, verificações 5 e 6 | 0,79186 kip perpendicular e 1,7597 kip paralelo | 0,79186 e 1,75968 kip reproduzindo φ = 0,65 do relatório, para uma haste próxima ao canto |
| SkyCiv, verificação 7 | Ncbg = 13,415 kip, φVcpg = 17,44 kip | 13,4153 e 17,4399 kip para o grupo completo com o fator do relatório |
| Manual ACI MNL-17(21), E21 | Aᵥ de 384 e 1.152 pol² | Mesmos valores para frente e fundo. Vb difere cerca de 0,125% em ambas as linhas. Com os fatores da frente do manual armado o recálculo dá 14,754 kip e a publicação apresenta 14,7 kip |
| ACI, Figura R17.7.2.1.2 | c′ = 5,33 pol., Aᵥ = 168 e Aᵥ₀ = 128 pol² | Coincidem as três grandezas. A expressão de 17.7.2.4.1(b), com denominador 1,5c′, dá ψed = 0,8875. A cópia consultada da figura exemplificativa indica 0,98. Usou-se a equação |

**Atenção à comparação com o SkyCiv.** No relatório, a face de frente do bloco de 13 × 13 × 8 pol., com quatro chumbadores de ½ pol., espaçamento de 8 pol., hef = 5 pol., concreto de 3 ksi e cortes de 3 e 1 kip, tem índice publicado de 0,94714 para a direção principal. A rotina reproduz esse índice para aquela conta isolada. Na R11, a superfície de fundo com a carga integral alcança 3,00/2,285 = 1,313, já com φ = 0,70. O relatório de exemplo não exibe essa verificação adicional. A coincidência das parcelas individuais, portanto, não demonstra equivalência dos dois procedimentos completos.

## Limites e referências

A armadura não aumenta resistência nesta versão. ACI 17.7.2.5.1 distingue armadura de borda e seu confinamento. ACI 17.5.2.1 trata do detalhamento de armadura especificamente dimensionada para transferir ações ao concreto. Uma taxa genérica de aço do fuste não demonstra esses requisitos. O módulo sinaliza espaçamento inferior a 4d para hastes concretadas sem torque e diâmetro superior a 4 pol. Fora da rotina permanecem cobrimento, detalhamento de porcas e eventuais requisitos de torque e fendilhamento de 17.9, a integração com o aço e a interação tração–corte de 17.8. Não se verifica o fuste globalmente nem a fundação.

- [ACI 318-19, capítulo 17 e comentário, cópia da UC Berkeley](https://www.ocf.berkeley.edu/~chiep/wp-content/uploads/2024/01/CE-123-ACI-318-19.pdf#page=265). Conferir também as [erratas do ACI](https://www.concrete.org/publications/documenterrata.aspx).
- [AISC Design Guide 1, 3ª edição, capítulo 4, exemplo 4.7-4](https://studylib.net/doc/28282539/design-guide-24), páginas 76–78.
- [SkyCiv, Shear and Compression Design Example for AISC](https://skyciv.com/wp-content/uploads/2025/10/c-and-s-aisc.pdf#page=9), verificações 5 a 7.
- [ACI Reinforced Concrete Design Handbook, MNL-17(21), exemplo E21](https://asp.civilbay.com/18-manual/03-tutorial/ACI-318-19-Concrete-Anchor-Tutorial.pdf#page=19), páginas 452–457.
