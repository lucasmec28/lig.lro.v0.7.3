# Base W biaxial sem enrijecedores

**Histórico R03.** Para o modelo principal de placa flexível e as seis ações simultâneas, consulte a [R04](BASE_BIAXIAL_R04.md).

A revisão cobre quatro hastes externas em malha retangular, esforços simultâneos no plano de referência da placa e ações estáticas sem torção em torno do pilar. O resultado permanece parcial. A ABNT NBR 8800:2024, corrigida em 2025, fornece referências de resistência e de detalhe. A combinação biaxial e as adaptações abaixo exigem a avaliação do engenheiro responsável pelo projeto.

## Caminho do corte

Com atrito ou chave dimensionados separadamente, Vx e Vy participam do grupo de soldas do pilar e o corte nas hastes é zero. Se o corte vai às hastes, o modelo pressupõe deslizamento até o contato direto com a parede do furo alargado. A arruela solta transmite somente a força axial. O cálculo não soma a resistência do atrito, da chave ou de soldas da arruela.

**Esse contato direto é uma hipótese adicional.** Os itens 6.7.2.3 e 6.7.2.5 e a nota d da Tabela 18 tratam de dispositivo específico, como arruela soldada com furo padrão. O item 6.3.3.3 restringe o emprego de furos alargados em ligações parafusadas. Sua expressão de esmagamento e rasgamento é usada por analogia para estimar a pressão local após o contato. Confirmar tolerâncias, deslocamento admissível, sequência de contato e contenção da haste pelo graute curado.

Cada hipótese de repartição mantém a própria distribuição de trações. Para quatro hastes em contato, cada uma recebe o vetor de corte dividido por quatro. Para fileiras dianteiras, cada componente é dividida pelas duas hastes da respectiva frente. Em corte oblíquo a haste do canto recebe ambas, outras duas recebem uma componente cada e a quarta permanece sem corte. Verificam-se a soma das forças e o momento dos vetores em planta. Aço, pressão na placa e flexão usam a resultante de cada haste. A ruptura de borda do concreto é verificada por componente e por face, inclusive faces paralelas, conforme ACI 318-19, comentário R17.7.2.1. Para o arrancamento por alavanca do concreto (*pryout*), o grupo ativo usa a resultante vetorial e a união das projeções. As verificações adicionais por fileira e por haste são alternativas.

A mobilização desigual de folgas pode concentrar carga antes que as hipóteses de grupo sejam atingidas. Um único contato fora da linha de ação também exige um mecanismo que equilibre a torção. Esses cenários dependem do detalhe executado.

## Geometria da ancoragem em concreto normal fissurado

Para cada grupo de projeções conectadas, a solicitação é o módulo da soma dos vetores de corte. O cálculo conserva os momentos dessas forças ao obter a linha de ação de cada componente. As coordenadas da interseção são xR = Σ(xi Vyi)/ΣVyi e yR = Σ(yi Vxi)/ΣVxi. Quando uma componente é nula, a coordenada livre coincide com a do centroide. As excentricidades são os afastamentos absolutos em relação ao centroide das hastes **que transmitem cortante**. A distribuição das trações é calculada separadamente.

A área projetada é a união dos quadrados com lado 3h'ef, limitada pelas faces livres do bloco. O canto que pertenceria unicamente à haste inativa fica de fora. A divisão entre grupos distintos usa o embutimento físico. Se o bloco for estreito, as projeções de um mesmo grupo podem se tocar exatamente no limite h'ef = smax/3. A implementação trata o arredondamento numérico nessa fronteira.

## Resistência ao pryout e escopo

O ACI 318-19, itens 17.5.1.3.1, 17.6.2 e 17.7.3.1, fornece as expressões para grupos, geometria e resistência. A Tabela 17.5.3(c) fornece φ = 0,70. Para hastes moldadas, φVcp(g) = φ kcp Ncp(g). O fator kcp vale 1 para hef físico menor que 63,5 mm e 2 a partir desse valor. O termo Ncp(g) emprega a área projetada, o efeito da borda e o produto dos fatores de excentricidade nos dois eixos. A resistência básica conserva a expressão com expoente 1,5 e coeficiente 24 no sistema de polegadas e libras, com conversões de unidade.

A escolha das fileiras e a aplicação das ações simultâneas ao grupo em L são hipóteses de distribuição do modelo. Para o caso oblíquo com três hastes, o programa compara também as fileiras por componente e as hastes isoladas como verificações suplementares. O maior índice entra na envoltória de cortante. As resistências dos modos não se somam. O resultado de interação aço–concreto permanece parcial.

## Contato direto no furo da placa

O contato é considerado já mobilizado. Para cada haste ativa, verifica-se a parede do furo da placa por analogia à ABNT NBR 8800:2024, 6.3.3.3(a), com deformação no furo limitada em serviço. Para combinações normais, Fc,Rd = mín(1,2 ℓf t fu, 2,4 db t fu)/1,35. O primeiro termo representa o rasgamento e o segundo, o esmagamento. A resistência fu e a espessura t são da placa. A solicitação é a resultante da haste.

O ligamento ℓf é o menor segmento livre paralelo à reação da haste sobre a placa, oposta ao cortante transmitido à haste. Mede-se da parede do furo até a primeira borda livre ou outro furo, mesmo que este não transmita corte. Para um furo vizinho com projeção longitudinal p positiva e afastamento transversal q ≤ df, esse segmento mede p − √(df² − q²). Para uma borda livre, divide-se a distância normal livre pelo módulo da componente da direção unitária voltada para essa borda.

## Haste sob tração, flexão e corte

Adota-se um balanço com apoio no topo do graute e reação no limite superior da espessura da placa, logo e = tp. Esse braço é uma escolha mecânica para o contato direto. A dupla curvatura sugerida no AISC Design Guide 1 para arruela solidária à placa depende da sua restrição lateral. Levantamento da placa, folga vertical, bainha ou graute danificado podem aumentar o braço e exigem recálculo.

Para cada haste em corte, V = √(Vx² + Vy²), M = Ve, Ab = πdb²/4 e Z = db³/6. As tensões são ft = T/Ab + M/Z e fv = V/Ab. Com a rosca no plano de corte, a = ft/(0,75 × 0,75fu) e b = fv/(0,75 × 0,45fu). O índice proporcional é o maior entre √(a²+b²) e (a+b)/1,3. O primeiro termo também limita a e b individualmente. São aplicadas, em separado, a interação do comentário C-J3-4a e a verificação linear do exemplo 4.7-6 do DG1, 3ª edição. O uso da seção nominal com esses redutores evita descontar a rosca duas vezes.

A resistência axial de referência da NBR, item 6.7.2.2, é 0,75 Ab fu / 1,35. O aço da haste também é verificado pelo ACI 318-19, com a área efetiva informada, sem crédito adicional de ductilidade e com a redução de 0,8 no corte através do graute. A referência UNC usa os passos da Tabela 4-1 do DG1. Uma diferença superior a 1% gera aviso de consistência. Esse limiar serve à comparação com tabelas arredondadas. Conferir no certificado a área e a resistência adotadas.

## Arruelas e ancoragem

Consideram-se arruelas quadradas ASTM A572 Gr.50 superior e inferior, lados paralelos à placa, furo dfa = db + 1,5 mm, e porcas pesadas ASTM A563 Gr. A UNC galvanizadas com engate integral. A compatibilidade da porca é comparada à tensão de prova mínima de 75 ksi. Conferir o acabamento do conjunto. A porca imediatamente inferior e sua arruela servem ao nivelamento. A fase de montagem antes da cura do graute exige verificação própria.

O deslocamento radial possível da haste no furo da placa é δp = (df − db)/2. A arruela pode deslocar-se mais δa = 0,75 mm em relação à haste. A verificação de montagem acumula as duas folgas e considera cobertura, bordas, vizinhas, mesa e filete. O quadro de contato local apresenta também a posição com a arruela centrada na haste.

Para a maior tração do caso, o modelo utiliza apenas os anéis de aço completos e concêntricos com a haste. A área sob a porca desconta seu rebaixo e toda a posição possível do furo da arruela. Na placa, o raio interno garantido do apoio é Ri = df/2 + δp e o externo é o menor entre lado/2 − δa, borda − δp e passo/2 − δp. A pressão média de apoio usa a área π(Re² − Ri²) e o menor fy/1,10. Sem anel completo fica pendente o cálculo da arruela.

A flexão é uma triagem complementar baseada no equilíbrio de placa anular espessa de [Kuwamura (2023)](https://doi.org/10.3130/aijs.88.447), equações 8 e 17 a 21. Adotou-se um campo simples com momento radial nulo, momento circunferencial T/(2π) e corte por unidade de perímetro T/(2πr). O caso mais solicitado ocorre no menor raio carregado r0, metade do diâmetro excluído sob a porca. Substituindo esse campo na superfície inferior de plastificação do artigo, com M0 = fy ta²/(4 × 1,10), obtém-se

`TRd = 2π M0 / √[1 + 0,75(ta/(2r0))²]`.

A punção também é comparada a 2πr0 ta mín(0,60fy/1,10, 0,60fu/1,35). A representação circular despreza os cantos da arruela e dispensa engaste no contorno. É um critério suficiente dentro da idealização adotada. Exceder esse índice pede revisão do detalhe ou análise específica do contato. O artigo fundamenta o equilíbrio anular, sem validar a montagem quadrada excêntrica do projeto.

No bloco, o passo mínimo usado para as hastes moldadas sem torque de protensão é 4db, conforme a Tabela 17.9.2(a) do ACI 318-19. O detalhe reserva uma bitola abaixo da porca enterrada e 76,2 mm livres nas faces laterais e inferior. Trata-se de uma margem adotada para o detalhe. Confirmar exposição, condições de concretagem, cobrimento de projeto, armadura e resistência global do bloco conforme a NBR 6118.

## Metal-base junto aos filetes

Para cada trecho reto, toma-se a maior norma da força por milímetro nos dois extremos. Cada mesa tem um filete externo. Na alma, os picos dos dois lados são somados e comparados a uma única espessura, tanto no perfil quanto na placa. A comparação local adota a resultante como corte na faixa íntegra junto à raiz e usa t mín(0,60fy/1,10, 0,60fu/1,35), conforme Tabela 9 e item 6.5.5 da NBR 8800. A hipótese de perfil é ASTM A572 Gr.50. Confirmar excentricidades locais, eventuais trajetórias de rasgamento e transferência fora do plano no detalhe final.

## Conferência reproduzível

Na placa de 25 mm com hastes de 3/4 pol., furo de 33 mm e arruela 50 × 50 × 6,3 mm, as folgas radiais são 6,975 e 0,750 mm. A sobra no lado mais próximo é 0,775 mm. Os raios do anel de apoio são 23,475 e 24,250 mm se a borda e o passo permitirem. Para Vx = 30 kN e Vy = −40 kN, o corte por haste é 12,5 kN na hipótese uniforme. Na hipótese de fileiras, as resultantes são 25, 20, 15 e 0 kN. Na haste de canto o momento de cálculo é 625 kN·mm. A regressão em `tests/test_base_biaxial_componentes.py` cobre as sete bitolas, a reversão de sentidos, folgas, resistência e integração com o formulário.

## Exemplo de conferência

Adotam-se placa de 320 × 450 mm, centros em x = ±120 e y = ±185 mm, margens de 150 mm até o contorno do concreto, hef = 400 mm, f'c = 30 MPa, Vx = 30 kN e Vy = −40 kN.

| Grandeza da hipótese de fileira dianteira | Valor |
|---|---:|
| Módulos do corte em H1, H2, H3 e H4 | 25, 20, 15 e 0 kN |
| Resultante do grupo H1, H2 e H3 | 50 kN |
| Centroide ativo | (40,00, −61,67) mm |
| Interseção das linhas de ação | (0,00, 0,00) mm |
| h'ef governado por 190/1,5 | 126,667 mm |
| Área projetada de 620 × 750 − 240 × 370 | 376.200 mm² |
| Fator de excentricidade | 0,623668 |
| φVcpg | 178,392 kN |
| Índice do grupo para este modo | 0,2803 |

Para t = 25 mm, fu = 400 MPa, db = 19,05 mm, df = 33 mm e arruela de lado 50 mm, na fileira dianteira o furo H4 sem corte limita ℓf de H1 a 440 − √(33² − 30²) = 426,252 mm. Governa o esmagamento com 338,667 kN e índice 0,0738 para 25 kN. Com as quatro hastes em contato, a reação em H4 encontra a borda +y, com ℓf = 23,5/0,8 = 29,375 mm. Governa o rasgamento com 261,111 kN e índice 0,0479 para 12,5 kN. Com a arruela centrada na haste, as folgas mínimas de cobertura e de margem são 1,525 mm e 8,025 mm.

Os ensaios em `tests/test_base_biaxial_componentes.py` abrangem os quatro quadrantes, as margens desiguais, os grupos separados, a transição para corte uniaxial, o limite do embutimento físico, o ligamento oblíquo, a reversão do corte e as folgas da arruela.

## Referências de consulta

- ABNT NBR 8800:2024, itens 6.3.3.3 e 6.7.2.5, pp. 84–85 e 108–109 da edição fornecida ao projeto.
- [ACI 318-19, capítulo 17, incluindo a equação 17.7.3.1b](https://www.ocf.berkeley.edu/~chiep/wp-content/uploads/2024/01/CE-123-ACI-318-19.pdf#page=271)
- [AISC Design Guide 1, 3ª edição, itens 4.3.2 a 4.3.4](https://welovesteelconstruction.ssi-steel.com/wp-content/uploads/2024/10/Design_Guide_01__Base_Plate_and_Anchor_Rod_Design_3rd-Edition.pdf#page=47)
- [Hilti, North American PROFIS Engineering Anchoring to Concrete Design Guide, ACI 318-19, p. 211, excentricidade do cortante em relação às hastes ativas](https://viewer.joomag.com/profis-design-guide-ac-318-19-july-2022/0546853001659024142/p211)
