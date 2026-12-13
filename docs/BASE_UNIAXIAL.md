# Base W engastada sem enrijecedores · Tipo 1

O cartão **Base W sem enrijecedores · momento no eixo forte** trata de um pilar W centrado, placa retangular e duas linhas externas de chumbadores. A verificação segue a ABNT NBR 8800:2024, com a Errata 1:2025, em especial os itens 6.6.5 e 6.7, a Figura 21 e a Tabela 18 corrigidas. Cada cálculo corresponde a uma combinação normal de ELU sob ações estáticas.

## Como conferir a ligação

1. Informe os esforços simultâneos de cálculo no topo da placa. N positivo comprime e N negativo traciona. M positivo comprime à direita no desenho. V positivo aponta à direita, paralelo à alma. Os valores entram em kN e kN·m, sem nova ponderação. Para momento no eixo fraco ou em dois eixos, use a análise biaxial.
2. Selecione o perfil W, o aço e a espessura da placa, a bitola e 4, 6 ou 8 hastes. A geometria acompanha o detalhe tabulado. Se faltar largura para a mesa, reveja a bitola ou a quantidade de hastes. Qualquer alteração exige novo cálculo, inclusive quando o diâmetro ou a espessura supera o mínimo anterior.
3. Defina como o cortante chega à fundação. O modelo computa um único mecanismo por vez. Sem faixa comprimida, qualquer cortante exige um dispositivo específico. A chave introduz um momento adicional que pode trocar o lado tracionado.
4. Confira as dimensões reais do bloco centrado, o concreto e o graute. Em **Desenho e verificações**, compare a posição das reações com os sinais lançados, examine as verificações e leia as condições de aplicação. A memória detalhada registra expressões, substituições e referências. Repita o processo para todas as combinações, inclusive as de inversão do momento.

## Modelo e limites

A placa tem comprimento L paralelo à alma e largura B paralela às mesas. Na Tabela 18, a₁ define a distância longitudinal da linha de hastes à mesa e à borda, a₂ é o espaçamento transversal e a₃ controla a margem do bloco. Assim, L = d + 4a₁, B = (nb/2 − 1)a₂ + 2a₁ e a = L/2 − a₁. Exige-se B ≥ bf + 25 mm. As bitolas nominais em polegadas são convertidas para milímetros sem arredondar o diâmetro antes do cálculo.

O programa adota concreto de densidade normal entre 20 e 50 MPa e verifica o mínimo da bitola escolhida. O graute expansivo deve preencher toda a superfície, atingir a resistência prevista e ter resistência característica de pelo menos 2 fck. No contato horizontal adota-se A₂/A₁ = 1, sem ganho por confinamento. Aplicam-se γa₁ = 1,10, γa₂ = 1,35 e γc = 1,40.

| Caso | Condição de equilíbrio | Reações |
| --- | --- | --- |
| C1 | Compressão centrada | Toda a área comprimida |
| C2 | Compressão com 0 < e ≤ [L − N/(σc,Rd B)]/2 | Faixa de comprimento L − 2e, sem tração nas hastes |
| C3 | Compressão acima desse limite | Faixa comprimida à pressão resistente e uma linha de hastes tracionada |
| T1 | Tração centrada | Tração uniforme em todas as hastes |
| T2 | Tração com 0 < e ≤ a | Trações diferentes nas duas linhas, sem pressão na base |
| T3 | Tração com e > a | Uma linha tracionada e contato na borda oposta |
| M0 | N nulo e M efetivo diferente de zero | Limite analítico comum de C3 e T3 |
| V | N e M efetivo nulos | Sem reação normal. O corte exige dispositivo próprio |

Para N diferente de zero, e é o módulo do quociente entre o momento efetivo e N, em unidades compatíveis. M0 e V identificam extensões de equilíbrio do aplicativo. A seção 6.7 nomeia apenas C1 a C3 e T1 a T3.

Com ℓc menor que a projeção m, usa-se o maior entre n e √[ℓc(2m − ℓc)]. Para contato longo, a parcela λn₀ só participa em compressão. Quando há tração nas hastes, considera-se também a flexão da placa junto à linha mais tracionada. A pressão em C3 e T3 vale σc,Rd por definição. O índice unitário nesse item deve ser lido em conjunto com a largura do contato, a espessura requerida e a tração nas hastes.

O algoritmo resolve o equilíbrio com os sinais originais e confere os resíduos de força e momento pelas coordenadas de cada haste. Um radicando negativo, compressão acima da capacidade da área inteira ou X > 1 bloqueia o resultado. **Fora do domínio** indica que as reações não foram determinadas. **Não atende à combinação** indica limite excedido ou incompatibilidade do detalhe. **Atende no escopo verificado** vale para a combinação, a geometria e as hipóteses adotadas.

## Transferência do corte

- **Atrito placa–graute.** Usa-se μ = 0,45 sobre a resultante de compressão C. A capacidade fica limitada por τc,Rd L B, com τc,Rd = mín(0,2 fck/γc, 4 MPa).
- **Arruelas soldadas.** O item 6.7.2.5 indica a haste i no radical e a haste 1 no termo subtraído. O cálculo usa a tração própria no radical e a maior tração simultânea no segundo termo, escolha conservadora do aplicativo. A capacidade de cada barra também respeita o limite de pressão no concreto e a interação do item 6.3.3.4, com rosca no plano de corte. Se a haste mais tracionada falhar, o grupo perde o crédito de corte. O furo e os quatro filetes superiores são verificados para Fv,Rd integral. O braço suplementar tp/2 + 0,75ta na verificação dos filetes é hipótese local do aplicativo. Confirmar acesso, flexão da arruela e transferência local ao metal-base.
- **Chave de cisalhamento.** A chapa é centrada, do mesmo aço da base e unida por penetração total. A altura bv parte da face inferior da placa e inclui o graute de espessura en. Para V paralelo à alma, o programa soma a M o momento de V com braço tp + (bv + en)/2, admitindo reação uniforme na altura embutida. Evite contabilizar esse efeito duas vezes. A relação A₂/A₁ = 4 aplica-se ao contato lateral da chave. O programa verifica pressão lateral, espessura, corte no aço e tensões elásticas na raiz. Definir nicho, armadura, cobrimento e resistência à ruptura lateral do concreto no projeto civil.

## Premissas a confirmar no projeto

A união do pilar ASTM A572 Gr.50 à placa supõe soldas contínuas de penetração total, com consumível compatível E7018. O modelo local atribui N e M de entrada às mesas e V à parte reta da alma, com pico de corte de 1,5 vez a média. Conferir a distribuição real, comprimentos efetivos, tenacidade, procedimento, acesso e inspeção. A rigidez rotacional e a estabilidade pertencem à análise estrutural.

As barras ASTM A36 recebem porcas hexagonais pesadas ASTM A563 A, rosca UNC, e arruelas especiais ASTM A572 Gr.50 em ambas as faces. O programa verifica a disponibilidade de espaço para duas porcas superiores e para a porca inferior, considerando as alturas máximas da série. Conferir tolerâncias e engajamento na fabricação.

A verificação prescritiva do arrancamento pelo item 6.7.1.5 depende de cumprir o detalhe completo da Tabela 18 corrigida. O aplicativo fornece h₁, h₂, r₁, r₂, a armadura mínima de referência, o máximo de dₐ e os limites dimensionais do bloco. Uma distância dₐ acima do limite exige recalcular a armadura. A altura mínima do bloco considera o comprimento efetivamente adotado. O engenheiro responsável deve verificar o detalhamento da ancoragem, a armadura e o bloco conforme a NBR 6118. Esta ficha não calcula um cone de ruptura independente nem cobre chumbadores pós-instalados, bases enrijecidas, fogo, fadiga ou sismo.

## Exemplos reproduzíveis

Mantenha as entradas iniciais, com W 310 × 52,0, placa ASTM A572 Gr.50 de 517 × 300 × 38,1 mm, seis hastes de 1 pol., concreto de 30 MPa, graute de 60 MPa e bloco de 900 × 650 × 950 mm. Varie somente as ações e o dispositivo indicado. Na linha com arruelas, a perna é de 6 mm. A chave mede 150 × 180 × 25,4 mm.

| Caso | N (kN) | M (kN·m) | V (kN) | Caminho | ℓc (mm) | Ft,máx (kN) | tp,mín (mm) |
| --- | ---: | ---: | ---: | --- | ---: | ---: | ---: |
| C1 | 400 | 0 | 35 | Atrito | 517,000 | 0 | 13,840 |
| C2 | 400 | 55 | 35 | Atrito | 242,000 | 0 | 20,230 |
| C3 | 400 | 100 | 35 | Atrito | 78,461 | 9,579 | 35,384 |
| C3 | 400 | 100 | 35 | Chave | 81,077 | 14,342 | 35,625 |
| T1 | −170 | 0 | 0 | Sem corte | 0 | 28,333 | 14,468 |
| T2 | −250 | 40 | 35 | Arruelas | 0 | 73,641 | 23,324 |
| T3 | −250 | 60 | 0 | Sem corte | 3,096 | 88,973 | 28,355 |

Para reproduzir uma reprovação, mantenha as ações de T2 e selecione atrito. O cortante de 35 kN fica sem resistência porque a base perdeu o contato. Para reproduzir o bloqueio de domínio, use a geometria inicial e momento de 15.000 kN·m.

A suíte [test_base_uniaxial.py](../tests/test_base_uniaxial.py) resolve o exemplo C3 também por bisseção, verifica as fronteiras entre casos, a reversão de esforços, os três caminhos de corte e a coerência dos resultados em todo o catálogo. A regressão do domínio comum com quatro hastes compara os resultados com o motor anterior para sete bitolas e sete pares N/M por perfil. Os testes da [interface](../tests/test_interface_uniaxial.py) cobrem navegação, JSON, croqui e exportações.

Fontes auxiliares para conferência da edição e das dimensões das porcas incluem o [comunicado da ABECE](https://site.abece.com.br/nbr-8800-tem-versao-corrigida-publicada/) e a [tabela de porcas hexagonais pesadas](https://www.aftfasteners.com/heavy-hex-nuts-dimensions-technical-information/).
