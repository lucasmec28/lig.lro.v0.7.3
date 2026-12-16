# Base W biaxial sem enrijecedores · R30

No cartão **Base W sem enrijecedores · flexão biaxial**, selecione **Modelo 3D · W 250 × 44,8 · R30**. O caso **Bt44_5** oferece os dois detalhes de arruela com campo de elementos finitos próprio. Para ver apenas a influência de Mx, abra **Mx15**.

O cálculo mantém o [modelo da R29](BASE_W250_R29.md) para a chapa, o contato unilateral, as hastes e a transferência integral pelas soldas. A R30 separa os esforços do mapa e uma verificação complementar de distribuição do corte. O apoio rígido é referência isolada. Quando disponíveis, as quatro rigidezes deformáveis são verificadas individualmente, incluindo as alternativas de corte de cada uma.

## Decisão e limites

| Situação | Como interpretar |
|---|---|
| Vx e Vy nulos | A folga não governa. Conferir tração, chapa, soldas, metal-base, arruelas, pressões e ancoragem. |
| Corte com arruela solta | Somente triagem. A fileira dianteira por eixo e os contatos paralelos são possibilidades de equilíbrio. Conferir separadamente a transferência, as tolerâncias de montagem e o deslocamento permitido. |
| Corte com arruela soldada | A divisão por quatro exige centragem, ajuste, mobilização das quatro hastes e solda perimetral verificada. Examinar as fileiras alternativas e reavaliar o detalhe quando um controle ultrapassar 1. |
| Acervo anterior com corte sem campo específico | A tela identifica a limitação. Editar uma cópia e recalcular o MEF para obter o caminho de corte do detalhe escolhido. |

**Moldura laranja.** A classificação do catálogo se aplica à família, incluindo a rotina por componentes e as alternativas de estudo. Um exemplo com índices inferiores à unidade não altera a validação do cartão. Para justificar o verde, a documentação da família deve delimitar os caminhos de força validados, manter as variantes de triagem fora do domínio liberado e demonstrar que os critérios de pressão local, articulação dos grupos de ancoragem e transferência executável não ocultam mudança de decisão. A penetração total segue em estudo. Não há liberação automática, verificação da rigidez global do engaste ou dimensionamento do fuste, fundação e solo.

## Cálculo por eixo

Para cada eixo com corte externo, s é a distância entre as duas fileiras e c₁ é a distância geométrica da fileira mais próxima à borda no sentido da força. Para o retângulo centrado na placa, c₁ = B/2 − sinal(V) e − s/2. B é a dimensão do fuste e e é a excentricidade da placa nesse eixo. Consideram-se os sinais de Vx e Vy separadamente. Não se usa a distância reduzida da projeção de concreto na seleção da fileira.

- Quando s ≥ c₁, verifica-se também a dupla posterior recebendo a componente integral do eixo, metade em cada haste. O corte da frente na distribuição original permanece verificado.
- Quando s < c₁, a dupla dianteira recebe a componente integral na hipótese adicional. A igualdade entra na condição anterior. Se as tolerâncias puderem trocar a fileira, verificar as posições extremas e reter a situação desfavorável.
- Na configuração soldada, a outra componente permanece distribuída por quatro. Cada hipótese preserva Vx, Vy e momento nulo em torno de Z. As componentes concentradas em hipóteses distintas não são somadas.
- O aço ao corte para a ancoragem considera o maior módulo por haste entre as hipóteses de fileira e a original, dividido por φVsa. Esta parcela entra em UV, na interação, nos cenários de transição do cone e na alternativa de armadura. Na configuração solta, a haste comum às duas fileiras dianteiras já tem o maior módulo possível da repartição por duplas, com Vx/2 e Vy/2.

A referência para o aço é o ACI 318-19, 17.7.1.1, comentário R17.7.2.1 e figura R17.7.2.1b. A solda une a arruela à placa. A haste permanece sem solda direta. O [exemplo E21, passo 16](https://asp.civilbay.com/18-manual/03-tutorial/ACI-318-19-Concrete-Anchor-Tutorial.pdf#page=18) ilustra a fileira posterior. O AISC Design Guide 1, 3ª ed., exemplo 4.7-4, pp. 76–77, ilustra a dupla dianteira. A [documentação do Tekla Structural Designer](https://help.trimble.com/doc/tekla-structural-designer/2026/ref_baseplatesaisc360) distingue as hipóteses com e sem arruelas soldadas, além de separar as verificações do concreto. A extensão biaxial e o controle elástico local são critérios do estudo LRO. A comparação é documental.

## Sensibilidade local das hastes

Para a arruela soldada, a repartição por dupla também é examinada na flexão da raiz, transferência, arruela e filete periférico. Para a arruela solta, a R30 testa contatos com forças paralelas à resultante horizontal V. Os pesos não negativos somam 1 e satisfazem Σ pᵢ (xᵢ Vy − yᵢ Vx) = 0. Os extremos dessa família correspondem a uma ou duas hastes. As combinações são alternativas locais, sem crédito de resistência ou recalibração de UV pelos contatos paralelos.

Em cada haste, com T e V em N, dimensões em mm e fy em MPa, o controle elástico usa σ = T/A + V e/W, τ = 4V/(3A) e Uel = 1,10 √(σ² + 3τ²)/fy. Aqui e representa o braço até a raiz. Mantêm-se as trações obtidas no MEF para a rigidez em exame. A extensão a Uel é uma cautela da LRO. As hipóteses não representam ordem efetiva de contato ou deslizamento, nem refazem a solução da chapa, da pressão ou dos cones. As forças e os mapas originais permanecem disponíveis.

## Resultados de referência

Bt44_5 usa N = −100 kN, Mx = My = 15/√2 kN·m, Vx = 12 kN e Vy = −16 kN. Os máximos originais e adicionais podem ocorrer em apoios diferentes.

| Fuste em mm | Arruela | Uel original máximo | Uel adicional máximo | Haste e apoio do adicional |
|---|---|---:|---:|---|
| 750 × 900 | Solta | 1,082 | 1,833 | H1, 0,5 k₀, contatos H1 e H3 |
| 750 × 900 | Soldada | 0,774 | 1,062 | H3, 4 k₀, posterior em Y |
| 1.100 × 1.200 | Soldada | 0,774 | 1,168 | H1, 0,5 k₀, dianteira em Y |

Para o fuste 750 × 900 com arruelas soldadas, o aço ao corte passa de 0,040 para 0,069. A borda ainda governa UV. A ancoragem chega a 1,096 e os filetes do perfil a Uq = 1,151 e Uloc = 1,600. Alterar apenas a solda não resolve a ligação.

A [contraprova](Comparacao_W250_R30.csv) com novas soluções de equilíbrio e redistribuição prescrita no próprio motor forneceu 1,06218 contra 1,06185 na posterior Y, 1,01977 contra 1,01975 na dianteira X e 1,16763 contra 1,16771 na dianteira Y. As três hipóteses podem ser recalculadas com `python estudos/r30_fileiras.py`. Os resultados não estabelecem um erro máximo para outras geometrias ou combinações.

## Saídas e rastreabilidade

A primeira página das duas memórias Word informa o controle de corte. Na tabela adicional, haste e V correspondem a Uel. Os máximos da transferência e da arruela são independentes. O JSON guarda o detalhe original em `r29`, os novos cenários em `ancoragem.r30.cenarios` e os máximos separados em `ancoragem.r30.envoltoria`. A soma de cenários distintos não representa uma combinação física.

Na API Python, a troca de fuste requer nova integração da série. Avaliar ou exportar uma série com parâmetros de fuste diferentes gera erro. A ancoragem deve corresponder à mesma combinação, rigidez e opção de arruela. Os testes de regressão em `tests/test_w250_*30.py` cobrem a troca de geometria e detalhe, os sinais das componentes, a fronteira geométrica, o controle sem corte e a integração com armadura.
