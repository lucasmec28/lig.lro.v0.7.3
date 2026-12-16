# Arruela superior da base W 250 × 44,8 · R29

A rotina calcula uma arruela por haste e por cenário de apoio. A tração de cálculo T e o módulo do corte V entram em N. As dimensões estão em mm e as tensões em MPa. A contribuição axial da arruela permanece por apoio direto sob a porca. Não há crédito do engaste periférico na flexão local, mesmo com o contorno soldado.

O resultado é uma **triagem de resistência e geometria**, sujeita à confirmação da posição, das tolerâncias, do assentamento e do processo de montagem. A distribuição local de pressão e a deformação da arruela real exigem avaliação específica se houver calços, falta de contato, desalinhamento ou contato concentrado. A verificação da porca e da rosca em si e a arruela de nivelamento inferior ficam fora da rotina.

## Geometria e materiais

A arruela é quadrada de lado s e espessura ta, em A572 Gr. 50, com fy = 345 e fu = 450. A placa é A36 com fy = 250 e fu = 400. Os quatro filetes iguais e contínuos, quando previstos, usam E70 com fw = 485. A haste F1554 Gr. 55 tem fub = 517 e rosca no plano de corte. Os coeficientes adotados são γa1 = 1,10 e γa2 = γw2 = 1,35.

| Detalhe | db | Furo da placa df | Furo da arruela dfa | s × ta | Faces da porca pesada, mín. e máx. em pol. |
|---|---:|---:|---:|---:|---:|
| D32 | 31,75 | 50 | 33,25 | 75 × 9,5 | 1,938 a 2,000 |
| D38 | 38,10 | 50 | 39,60 | 75 × 12,5 | 2,300 a 2,375 |
| D44 | 44,45 | 60 | 45,95 | 100 × 12,5 | 2,662 a 2,750 |

A Tabela 18 da ABNT NBR 8800:2024, com a Errata 1 de 2025, trata de chumbadores A36 na solução padronizada. A R29 adota o furo dfa = db + 1,5 das arruelas especiais como referência da nota c para o estudo com aço Gr. 55. Os três detalhes conservam as dimensões das respectivas malhas. A interface compara essas medidas com as tabeladas.

### O que muda com a montagem

- **Solta.** A arruela acompanha a haste e pode ter mais 0,75 mm de deslocamento por folga própria. Para examinar a cobertura da abertura, adota-se o deslocamento radial extremo δ = (df − db)/2 + 0,75. A arruela fica sem parcela de V. O controle horizontal ocorre na parede do furo da placa e depende da justificativa de projeto do caminho de corte.
- **Soldada.** O detalhe exige arruela centrada no furo da placa, furo próprio circular ajustado à bitola, soldagem contínua das quatro bordas à placa após o ajuste e garantia de mobilização das hastes. Toma-se δ = 0 para essa posição. Se a arruela precisar ser deslocada para encaixar a haste, o modelo centrado perde a validade. Deve-se rever a geometria de montagem antes de aproveitar o resultado. Soldar a porca ou o chumbador à placa não está previsto.

A abertura da placa deve ficar inteiramente sob a arruela em qualquer direção admitida, com s/2 > df/2 + δ. Confere-se também a margem à borda livre. A projeção do perfil tem semilargura de 74 e meia altura de 133. As coordenadas positivas das hastes são (120, 185) ou (140, 210) na D44. O cálculo compara a menor distância em planta ao perfil e ao filete externo da mesa com o deslocamento da arruela solta. Para a soldada, exige espaço para o pé da solda inclusive no canto, usando o retângulo envolvente. Acesso da ferramenta e tolerâncias reais permanecem condições de fabricação.

## Tração

### Flexão local

Emprega-se uma coroa circular inscrita na arruela quadrada, com raio interno a = dfa/2 e externo c = s/2. A reação circular equivalente da placa atua em b = df/2 + δ. O acréscimo de δ aplica em toda a volta o maior vão radial até a abertura da placa. Esse é um cenário de sensibilidade geométrica. Não se atribui a ele a reprodução do contato assimétrico real.

A solução elástica segue Young e Budynas, *Roark’s Formulas for Stress and Strain*, 7ª edição, Tabela 11.2, caso 1k, p. 462. A força total T na borda interna equilibra a reação T em b. A borda externa é livre e o momento radial na borda interna é nulo. Fixar a origem dos deslocamentos verticais na borda interna permite usar o caso de apoio simples interno com carga anular em b. A translação de corpo rígido conserva os esforços.

Para ν = 0,30, por unidade de comprimento, usam-se as expressões

```text
gₐ = [2(1 + ν) ln(b/a) + (1 − ν)(b² − a²)/c²] / [1 − (a/c)²]
gᵦ = gₐ(a/b)² + (1 − ν)[1 − (a/b)²]
g = máx(gₐ, gᵦ)
mSd = T g/(4π)
mRd = fy ta²/(6 γa1)
Tflex = 4π mRd/g
```

A envoltória elástica de Tresca na face compara os módulos de Mr, Mθ e Mr − Mθ. Na borda interna o momento circunferencial tem módulo T gₐ/(4π). A diferença dos momentos, em unidades de T/(4π), vale gₐ(a/r)² + (1 − ν)[1 − (a/r)²] entre a e b, e gᵦ(b/r)² entre b e c. O maior desses valores ocorre em a ou b. Mθ é negativo na convenção adotada e cresce até a borda externa. Assim, a mesma envoltória cobre os módulos dos dois momentos. Nas seis geometrias o ponto crítico é a borda interna.

A solução clássica representa a flexão de placa com momento por unidade de largura. É uma aproximação para vãos curtos frente à espessura. Os índices de flexão, punção e apoio são controles separados. Não há redistribuição plástica ou representação do campo tridimensional junto à porca. A dimensão externa do quadrado, a não uniformidade de pressão e a folga sob a porca podem influenciar o comportamento. A solda altera a condição geométrica admitida e o caminho de corte. A variação de Tflex decorre de δ.

### Passagem da porca e pressão de apoio

A punção é estimada no perímetro menor π dfa. A resistência por cisalhamento é Tpunc = π dfa ta mín(0,60 fy/γa1, 0,60 fu/γa2). O [RISAConnection](https://help.risa.com/risahelp/risaconnection/Content/Design%20Checks/Base%20Plate%20Connections.htm) também separa punção e flexão de arruelas. Seu modelo por setores considera a borda soldada engastada. A R29 usa a solução anular sem esse crédito.

Para estimar a área útil sob a porca, adotam-se as dimensões de [porcas sextavadas pesadas](https://www.aftfasteners.com/heavy-hex-nuts-dimensions-technical-information/) e os limites da ASME B18.2.2-2010, itens 3.3.2, 3.4, 3.6 e 3.8.1. Com Fmín e Fmáx convertidos a mm, toma-se k = 0,04 para D32 e D38 ou 0,06 para D44. O diâmetro externo útil é 0,95 Fmín − k Fmáx. A abertura excluída tem diâmetro igual ao maior entre 1,08 db e dfa + 1,5. Confere-se a contenção dos vértices na arruela incluindo a tolerância do eixo da porca e a folga radial. A área Aporca é a diferença entre os círculos útil e excluído. Na placa, Aplaca = π(c² − b²) dentro da coroa comum. O limite de pressão média de estudo fornece Tapoio = mín(345 Aporca, 250 Aplaca)/1,10.

## Corte e solda superior

O item 6.7.2.5 da ABNT NBR 8800:2024 exige que a solda da arruela superior resista à capacidade de corte da haste. Mantém-se Fv = 0,45 (π db²/4) fub/γa2 integral inclusive quando V for menor. Para o furo da arruela usa-se o corte **atuante** V pela referência de 6.3.3.3 com a deformação em serviço como limitação. Usa-se em qualquer direção o menor ligamento livre até uma borda. As resistências são 2,4 db ta fu/γa2 para contato e 1,2 (s − dfa) ta fu/(2 γa2) para rasgamento. O quociente informativo entre Fv integral e a menor das duas resistências indica se o furo limita a capacidade. O resultado da arruela não incorpora essa reserva informativa.

A verificação dos quatro filetes de perna w considera duas situações. A primeira cobre Fv em corte direto. A segunda cobre o corte V simultâneo com o momento de braço e = tp/2 + 0,75 ta. Esse braço, adotado na rotina analítica tipo 1, soma a referência local de curvatura reversa do DG1 à distância ta/2 até a raiz da solda. É uma verificação suplementar da ligação local, sem adição de momento externo ao MEF. A quina do contorno quadrado está a s/√2 do centro. Esse raio envolve qualquer direção de corte biaxial.

```text
I = 2 s³/3
qSd = máx{Fv/(4s), √[(V/(4s))² + (V e s/(√2 I))²]}
qRd = 0,60 fw w/(√2 γw2)
qMB = mín{ta τarruela, tp τplaca}
τ = mín{0,60 fy/γa1, 0,60 fu/γa2} para cada aço
```

A referência de qMB limita a resultante linear pelo cisalhamento local dos dois aços. Trata-se de uma triagem suplementar. O cálculo verifica ainda perna mínima pela menor espessura da junta, perna máxima na borda sem reforço indicado, comprimento mínimo de 40 mm e quatro pernas por lado, sobreposição mínima de 25 mm e cinco vezes a espessura mais fina e espaço geométrico disponível. Ver itens 6.2.5, 6.2.6.2, Tabelas 9 e 11 e item 6.5 da NBR. Exige-se detalhe contínuo dos quatro lados, passe e procedimento compatíveis com o mínimo adotado, além de acesso para execução e inspeção. O índice geométrico pode governar mesmo sem força na haste.

## Conferências reproduzíveis

Execute `python -m pytest -q tests/test_w250_arruela29.py`. A conferência de flexão calcula a inclinação na borda interna diretamente pelos coeficientes C7, C9 e L9 de Roark e recupera Mθ. Os valores a seguir são limites locais de flexão em kN. Não representam a capacidade da ligação.

| Detalhe | Solta na hipótese de δ extremo | Soldada centrada |
|---|---:|---:|
| D32 | 19,90 | 38,59 |
| D38 | 48,42 | 102,49 |
| D44 | 50,24 | 101,48 |

O exemplo 4.7-6 do *AISC Design Guide 1*, 3ª edição, pp. 95–96, usa arruela com largura de 4 pol., espessura de 3/8 pol., abertura de 1 5/8 pol., haste de 1 1/2 pol. e Fu = 65 ksi. O guia dispensa o limite de deformação em serviço, com coeficientes 3,0 e 1,5. O teste separa essa diferença dos coeficientes 2,4 e 1,2 utilizados no aplicativo. Sem arredondamentos intermediários, as resistências LRFD de contato e rasgamento são 82,27 e 32,56 kip para a solicitação de 9,50 kip. As diferenças para 82,5 e 32,6 kip publicados ficam abaixo de 0,3%.

Os testes verificam expressões e integração numérica de esforços no contorno. A validação experimental da arruela quadrada com a folga real, a soldagem e as tolerâncias da obra permanece fora dessa comparação.
