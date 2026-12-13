# Placa sem enrijecedores · ancoragem sob cortante oblíquo

O cálculo considera quatro hastes iguais, moldadas no concreto com porca enterrada, dispostas nos vértices de um retângulo. O concreto é normal e fissurado. As ações devem pertencer à mesma combinação e não incluem torção em torno do eixo vertical.

## Caminho do cortante

A hipótese de contato simultâneo reparte cada componente de corte por quatro. Na hipótese de fileira dianteira, cada haste da fileira voltada para o sentido de Vx recebe Vx/2. A mesma regra é aplicada a Vy na outra direção. Com ambas as componentes, três hastes recebem corte, uma delas nos dois eixos. A hipótese de contato deve ser compatível com o detalhamento das arruelas, os furos e a execução.

Para cada grupo de projeções conectadas, a solicitação é o módulo da soma dos vetores de corte. O cálculo conserva os momentos dessas forças ao obter a linha de ação de cada componente. As coordenadas da interseção são xR = Σ(xi Vyi)/ΣVyi e yR = Σ(yi Vxi)/ΣVxi. Quando uma componente é nula, a coordenada livre coincide com a do centroide. As excentricidades são os afastamentos absolutos em relação ao centroide das hastes **que transmitem cortante**. A distribuição das trações é calculada separadamente.

A área projetada é a união dos quadrados com lado 3h'ef, limitada pelas faces livres do bloco. O canto que pertenceria unicamente à haste inativa fica de fora. A divisão entre grupos distintos usa o embutimento físico. Se o bloco for estreito, as projeções de um mesmo grupo podem se tocar exatamente no limite h'ef = smax/3. A implementação trata o arredondamento numérico nessa fronteira.

## Resistência ao pryout e escopo

O ACI 318-19, itens 17.5.1.3.1, 17.6.2 e 17.7.3.1, fornece as expressões para grupos, geometria e resistência. A Tabela 17.5.3(c) fornece φ = 0,70. Para hastes moldadas, φVcp(g) = φ kcp Ncp(g). O fator kcp vale 1 para hef físico menor que 63,5 mm e 2 a partir desse valor. O termo Ncp(g) emprega a área projetada, o efeito da borda e o produto dos fatores de excentricidade nos dois eixos. A resistência básica conserva a expressão com expoente 1,5 e coeficiente 24 no sistema de polegadas e libras, com conversões de unidade.

A escolha das fileiras e a aplicação das ações simultâneas ao grupo em L são hipóteses de distribuição do modelo. Para o caso oblíquo com três hastes, o programa compara também as fileiras por componente e as hastes isoladas como verificações suplementares. O maior índice entra na envoltória de cortante. As resistências dos modos não se somam. O resultado de interação aço–concreto permanece parcial. O cálculo da flexão da haste, a retenção da porca e o dimensionamento do bloco exigem verificações próprias.

## Contato direto no furo da placa

O contato é considerado já mobilizado. Para cada haste ativa, verifica-se a parede do furo da placa por analogia à ABNT NBR 8800:2024, 6.3.3.3(a), com deformação no furo limitada em serviço. Para combinações normais, Fc,Rd = mín(1,2 ℓf t fu, 2,4 db t fu)/1,35. O primeiro termo representa o rasgamento e o segundo, o esmagamento. A resistência fu e a espessura t são da placa. A solicitação é a resultante da haste.

O ligamento ℓf é o menor segmento livre paralelo à reação da haste sobre a placa, oposta ao cortante transmitido à haste. Mede-se da parede do furo até a primeira borda livre ou outro furo, mesmo que este não transmita corte. Para um furo vizinho com projeção longitudinal p positiva e afastamento transversal q ≤ df, esse segmento mede p − √(df² − q²). Para uma borda livre, divide-se a distância normal livre pelo módulo da componente da direção unitária voltada para essa borda.

A arruela quadrada solta não contribui para a resistência lateral. Com a arruela centrada na haste, paralela à placa em planta e deslocamento radial δ = (df − db)/2, a menor cobertura possível do furo é (lado − df)/2 − δ. A margem mínima até a borda é a menor distância de centro de furo à borda menos lado/2 e menos δ. Esses limites geométricos desconsideram tolerâncias na arruela, rotação e deformação.

**O índice local não qualifica o mecanismo de transmissão do corte.** O item 6.3.3.3 restringe furos alargados nas ligações parafusadas a ligações por atrito. O item 6.7.2.5 trata de arruelas soldadas à placa. O AISC Design Guide 1, 3ª edição, p. 33, alerta para o deslocamento até o contato e a influência das tolerâncias na distribuição das forças. Confirmar o detalhe executado, o apoio e a resistência da arruela, a flexão da haste e a compatibilidade do deslocamento.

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

Para t = 25 mm, fu = 400 MPa, db = 19,05 mm, df = 33 mm e arruela de lado 50 mm, na fileira dianteira o furo H4 sem corte limita ℓf de H1 a 440 − √(33² − 30²) = 426,252 mm. Governa o esmagamento com 338,667 kN e índice 0,0738 para 25 kN. Com as quatro hastes em contato, a reação em H4 encontra a borda +y, com ℓf = 23,5/0,8 = 29,375 mm. Governa o rasgamento com 261,111 kN e índice 0,0479 para 12,5 kN. As folgas mínimas de cobertura e de margem da arruela são 1,525 mm e 8,025 mm.

Os ensaios em `tests/test_base_biaxial_componentes.py` abrangem os quatro quadrantes, as margens desiguais, os grupos separados, a transição para corte uniaxial, o limite do embutimento físico, o ligamento oblíquo, a reversão do corte e as folgas da arruela.

## Referências de consulta

- ABNT NBR 8800:2024, itens 6.3.3.3 e 6.7.2.5, pp. 84–85 e 108–109 da edição fornecida ao projeto.
- [ACI 318-19, capítulo 17, incluindo a equação 17.7.3.1b](https://www.ocf.berkeley.edu/~chiep/wp-content/uploads/2024/01/CE-123-ACI-318-19.pdf#page=271)
- [AISC Design Guide 1, 3ª edição, itens 4.3.2 a 4.3.4](https://welovesteelconstruction.ssi-steel.com/wp-content/uploads/2024/10/Design_Guide_01__Base_Plate_and_Anchor_Rod_Design_3rd-Edition.pdf#page=47)
- [Hilti, North American PROFIS Engineering Anchoring to Concrete Design Guide, ACI 318-19, p. 211, excentricidade do cortante em relação às hastes ativas](https://viewer.joomag.com/profis-design-guide-ac-318-19-july-2022/0546853001659024142/p211)
