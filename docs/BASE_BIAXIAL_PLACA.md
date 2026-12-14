# Placa de base W sem enrijecedores · contato e flexão

**Histórico R03.** Para o modelo principal de placa flexível e as seis ações simultâneas, consulte a [R04](BASE_BIAXIAL_R04.md).

A placa é retangular. O perfil e a malha retangular de quatro chumbadores iguais estão centrados. As duas linhas externas em y ultrapassam as mesas. A rotina usa N, mm e MPa. Na face da placa, a força axial P é positiva em compressão. As reações verticais R satisfazem P = ΣR, Mx = ΣyR e My = −ΣxR. O eixo x é paralelo às mesas. A soma inclui as forças de contato positivas e as trações das hastes com sinal negativo.

## O que mudou e quando recalcular

Recalcular os casos de flexão anteriores que tenham usado a interação parcial do guia. A versão anterior reduzia a pressão de apoio por uma projeção integral da placa e admitia tração nas hastes com essa pressão reduzida. Isso podia elevar a resistência aparente quando a chapa escoava antes da transição entre os regimes de contato.

No caso de regressão com placa de 450 × 320 × 19 mm, perfil com d = 250 mm, bf = 180 mm e tf = 12 mm, bordas de 40 mm nos dois eixos, fy = 250 MPa, concreto de 30 MPa, graute de 60 MPa, A₂/A₁ = 4 e limite de 60 kN por haste, usam-se P = 100 kN, Mx = 22 kN·m, My = 15 kN·m e corte nulo. O índice parcial passou de 0,419 para **2,502**. A chapa alcança o limite de flexão sob pressão de contato antes de mobilizar as hastes. As capacidades parciais para o mesmo P são 18,373 e 14,513 kN·m.

## Distribuição simultânea das reações

- **P ≥ 0, com momento.** O modelo de Hassan et al. usa β = 1. O eixo instantâneo coincide com a borda do bloco uniforme. Primeiro se busca uma área de contato cujo centroide reproduza ambos os momentos sem tracionar as hastes. A inversão do centroide considera triângulo, trapézio ou retângulo com um canto removido. Em compressão centrada usa-se a área total.
- **Grande excentricidade.** A pressão calibrada é mantida constante e as trações variam linearmente com as distâncias positivas das hastes à borda do bloco no lado levantado. No caso uniaxial com bloco mais curto que a distância à primeira fila, as quatro hastes podem ser mobilizadas. No caso biaxial, a direção e a posição do corte são resolvidas numericamente. As integrais sobre o polígono usam triangulação exata para funções de grau até dois.
- **P < 0.** A solução complementar considera placa globalmente rígida, apoio elástico unilateral e quatro molas axiais sem protensão que só trabalham em tração. As rigidezes de contato e das hastes são dados do modelo. A solução preserva Mx e My simultâneos e permite tanto a perda total de contato quanto o apoio parcial.
- **Ausência de solução física pelo bloco calibrado.** A interface identifica a mudança de modelo. A resposta elástica é uma comparação condicionada às rigidezes informadas. Rever geometria e solicitações antes de adotar resultados. A rotina recusa resultados fora da tolerância de equilíbrio.

Na expressão 3.10 do pós-print, A = BL, Sx = BL²/6 e Sy = LB²/6 são grandezas em planta da placa. A pressão equivalente é o menor valor entre a resistência do graute e 0,85 f′c √(A₂/A₁), limitado o fator de ampliação a 2, multiplicado por

    0,3084 × (P/A + |Mx|/Sx + |My|/Sy)/f′c + 0,0225.

Essa regressão estima a distribuição de forças. A resistência de apoio é conferida separadamente. O estudo empregou quatro hastes, L/B de 1 a 2, força axial entre zero e 30% da resistência de apoio LRFD e 0,2 ≤ |Mx|/Mpx + |My|/Mpy ≤ 0,7. Mpx e Mpy são momentos plásticos da coluna. A rotina sinaliza extrapolações identificáveis e pede conferência se os dois momentos plásticos não estiverem disponíveis.

## Verificações da placa

1. Os quatro cortes brutos integram as forças de contato e das hastes situadas além de cada linha, com os respectivos braços. Quando a haste se alinha com a largura da mesa, o modelo acrescenta uma faixa de tração a 45° limitada à meia mesa tributária. O centro fora dessa largura exige outra avaliação do caminho das forças.
2. A faixa unitária mais solicitada sob pressão é calculada separadamente nos quatro balanços. Para m = (L − 0,95d)/2 e n = (B − 0,80bf)/2, o cálculo integra q(a) a ao longo do trecho realmente comprimido. Em cada direção a pressão é monótona na coordenada transversal, de modo que as duas bordas abrangem o máximo. O limite LRFD por unidade de largura é 0,90 fy t²/4. Esta verificação complementar unidirecional conserva a pressão simultânea de Mx e My.
3. Para momento em apenas um eixo, há ainda uma comparação independente com o DG1. A conta segue as seções 4.3.6 a 4.3.8 para flexão pura e flexão com compressão ou tração. Na tração com e ≤ f, a resultante é equilibrada pelas hastes. Para e > f há também contato. Descarta-se a raiz com pressão inadmissível, comprimento impossível ou reação de compressão na haste.
4. Para compressão e corte independente das hastes, a interação parcial da equação 4-69 usa o mesmo P para ambas as resistências uniaxiais. Em cada eixo, D é a dimensão no sentido da flexão, b é a dimensão transversal, f é a distância do centro da placa à fileira extrema, Y é o comprimento comprimido e p é a pressão. Sem tração nas hastes, Y = D − 2|M|/P e p = P/(bY). Quando p alcança a resistência de apoio, C = pbY, T = C − P e |M| = C(D − Y)/2 + Tf. A inversão segue o primeiro limite modelado. Com a maior projeção ℓ entre m e n, o momento de faixa vale pℓ²/2 para Y ≥ ℓ e pY(ℓ − Y/2) para Y < ℓ. O painel central em compressão centrada usa λ = 1 como limite superior. A capacidade da fileira considera aço, flexão da placa na interface tracionada e a faixa local quando aplicável.

A interação permanece **parcial**. A equação 4-69 exige que todas as formas de falha pertinentes estejam incluídas nas duas capacidades uniaxiais. A estimativa de reações de Hassan não fornece um mecanismo de linhas de plastificação biaxiais. Os cortes e as faixas não demonstram a distribuição bidimensional de tensões junto aos furos, soldas e arruelas, nem quantificam o possível efeito de alavanca. Confirmar o comportamento desses detalhes, especialmente sob tração axial, além da ancoragem, das soldas e do caminho do corte.

## Análise opcional da placa flexível

O item 6.7.1.3 da ABNT NBR 8800:2024 limita os casos de momento ali previstos à flexão em torno do eixo de maior inércia. Para a flexão simultânea, a rotina mantém as referências do DG1 e de Hassan descritas acima. O DG1, §4.3.2, discute as condições usuais para desprezar o efeito de alavanca na tração. Hassan et al., §3.6 do pós-print, delimitam o estudo da distribuição das forças e deixam os mecanismos de linhas de plastificação fora do escopo.

A opção **placa flexível** acrescenta uma análise elástica de sensibilidade à flexibilidade da chapa. Ela considera P, Mx e My simultaneamente, inclusive com P de tração. O projeto deve justificar as rigidezes axial da haste e normal do apoio. Recomenda-se recalcular com valores plausíveis inferiores e superiores quando houver incerteza sobre deformação do conjunto graute, pedestal e ancoragem.

### Modelo mecânico

1. A placa tem bordas externas e furos livres, com quatro furos poligonais inscritos nos círculos de diâmetro df. Os nós na projeção da alma e das duas mesas seguem o plano rígido do pilar. Com w positivo na compressão, o plano vale w₀ + 2y u₁/L − 2x u₂/B. As ações generalizadas correspondentes são P, 2Mx/L e 2My/B. As rotações da placa na projeção do W acompanham as inclinações desse plano.
2. Cada elemento quadrilateral MITC4 tem deslocamento transversal e duas rotações por nó, com interpolação bilinear e integração de Gauss 2 × 2. As distorções transversais covariantes são interpoladas a partir dos meios dos lados. Usam-se E = 200 000 MPa, ν = 0,30, D = Et³/[12(1 − ν²)] e rigidez ao corte por largura S = (5/6)Gt.
3. O apoio é um conjunto de molas normais independentes. Com área tributária Aⱼ, um nó recebe força Aⱼ kc máx(wⱼ, 0). A área de contato é a soma das áreas tributárias dos nós comprimidos. A pressão pode superar a resistência de referência, o que gera alerta. Não se admite automaticamente redistribuição por esmagamento.
4. Cada haste recebe Tᵢ = ka máx(−w̄ᵢ, 0). O deslocamento w̄ᵢ é a média ponderada na área de apoio da arruela quadrada centrada, descontado o furo. Os pesos de integração têm correção afim para conservar a resultante no eixo da haste. Os mesmos pesos distribuem a reação na placa, sem momento transmitido pela haste. A arruela é idealizada sem afastamento local entre suas bordas e a chapa. A eventual excentricidade de montagem estudada nas verificações de ferragens fica fora desse modelo.
5. A energia reúne a flexão e o corte transversal da placa, as energias ½ kc Aⱼ máx(wⱼ, 0)² e ½ ka máx(−w̄ᵢ, 0)² e o negativo do trabalho das forças aplicadas. A solução itera os conjuntos de molas ativas com busca no segmento entre passos. Em cada malha, o resíduo global de equilíbrio em P, 2Mx/L e 2My/B deve ter norma até 2 × 10⁻⁶ vezes a maior entre 1 N e a norma das ações generalizadas. Falha de convergência ou malha degenerada impede o uso do resultado.

### Como interpretar as forças

Para isolar o efeito da flexibilidade, calcula-se também a mesma placa perfurada impedida de fletir, mantendo malha, contato, arruelas e rigidezes. Essa referência rígida elástica é distinta do bloco uniforme de Hassan e da solução analítica de contato elástico sobre a área bruta.

Para cada haste, ΔTᵢ = máx(0, Tᵢ,flexível − Tᵢ,rígida). Esse acréscimo pode reunir redistribuição entre hastes e efeito de alavanca. Em tração centrada com as quatro hastes igualmente solicitadas e sem contato na solução rígida, o contato C induzido pela flexão produz diretamente ΔTᵢ = C/4. Com excentricidade, nem todo aumento individual é efeito de alavanca.

Conferir o vetor completo de trações para cada modelo. **Não somar o acréscimo à solução de Hassan** nem reunir máximos individuais de modelos distintos numa mesma distribuição de tração. A referência rígida da malha serve para comparação. O caso flexível alimenta as verificações complementares das hastes e do concreto quando as forças se estabilizam entre as malhas. Os cortes e as faixas continuam associados à solução principal.

### Critérios numéricos e limites

O espaçamento geral inicial é o menor entre a maior dimensão em planta dividida por 16 e a menor dividida por 10. A segunda malha reduz esse espaçamento à metade e refina os contornos dos furos. A geometria do W, das arruelas e dos furos define linhas adicionais. As contagens nx × ny referem-se à grade antes de excluir os furos.

| Grandeza | Medida da mudança entre malhas | Tolerância |
|---|---|---|
| Trações | Maior diferença absoluta por haste dividida pela maior tração das duas malhas, com denominador mínimo de 1 N | 3% |
| Contato | Diferença absoluta da resultante C dividida pelo maior C, com denominador mínimo de 1 N | 3% |
| Pressão | Diferença absoluta dos picos nodais dividida pelo maior pico | 5% |
| Tensão | Diferença absoluta dos picos de flexão dividida pelo maior pico | 10% |

Para pressão e tensão, o denominador mínimo é 10⁻⁸ MPa. As tolerâncias são critérios numéricos internos. A estabilidade das forças exige os dois primeiros limites. A estabilidade local exige os quatro. Uma haste pouco solicitada pode variar proporcionalmente mais que o grupo. Duas malhas permitem detectar sensibilidade, sem certificar o erro da solução.

No ponto de Gauss crítico, os momentos por unidade de largura resultam das curvaturas de flexão e torção. A referência de tensão equivalente nas faces da chapa é

    σVM = (6/t²) √(mxx² + myy² − mxx myy + 3 mxy²).

O pico é extraído sem suavizar entre elementos, inclusive nos contornos dos furos. A comparação com fy/1,10 é um alerta elástico. As quinas do contorno rígido do W podem gerar tensões singulares. Se o pico crescer com o refinamento, estudar localmente a transferência por soldas e a geometria real. Superar a referência indica necessidade de investigação. Um pico inferior também não comprova o ELU plástico.

Os alertas de deslocamento relativo ao plano do pilar acima de t/5 ou componente de rotação acima de 0,10 rad sinalizam a necessidade de rever a hipótese de pequenos deslocamentos. O modelo desconsidera deformação do pilar e das soldas, membrana, plastificação, protensão, folgas, fissuração do pedestal, ruptura das ancoragens e acoplamento com o corte no plano. A verificação última do conjunto depende das demais verificações e da análise dos mecanismos locais.

## Conferências reproduzíveis

Execute `python -m pytest -q tests/test_base_biaxial.py tests/test_biaxial_placa.py` com as dependências do projeto instaladas.

- O exemplo 4.7-12 do DG1 usa P de tração de 100 kip e M de 1.000 kip·in. A equação 4-65 sem arredondar o radical fornece Y = 0,274324 in e T total = 111,519 kip. O guia arredonda a raiz antes da subtração, adota Y = 0,300 in e mostra 113 kip. O ensaio confere as duas etapas e o equilíbrio sem arredondamento.
- No exemplo 4.7-13, com o mesmo P e M de 100 kip·in, a maior tração vale 28,125 kip por haste, sem contato. No exemplo 4.7-14, as capacidades de referência são 837 kip·in em cada direção, com interação publicada de 0,988. O teste usa tolerâncias para os arredondamentos editoriais.
- Ensaios adicionais cobrem reversão dos momentos, centroide nos três tipos de contato parcial, quatro hastes no lado levantado, contato triangular elástico, perda total de contato, transição e = f, raiz não física e placas nas quais o escoamento precede ou sucede a mobilização das hastes.

### Validação da placa flexível

- O ensaio de referência usa uma placa simplesmente apoiada de 360 × 300 mm sob p₀ sen(πx/B) sen(πy/L), com p₀ = 0,10 MPa e origem no canto. Para α = (π/B)² + (π/L)², a solução fechada de Mindlin fornece wcentro = p₀/(Dα²) + p₀/(Sα). Com t = 5 e 30 mm, os valores são 1,266746 e 0,00613664 mm. A malha 24 × 20 fornece 1,265019 e 0,00612910 mm. A diferença fica abaixo de 0,14% em deslocamento e de 0,34% nos dois momentos no centro do elemento adjacente ao centro da placa. Os desvios diminuem em relação à malha 12 × 10.
- Os testes verificam também movimento rígido e curvatura constante em quadrilátero distorcido, área líquida dos furos, centragem das forças nas arruelas, mudança de sinal dos momentos, contato total, perda de contato e equilíbrio independente em tração biaxial sem apoio.
- Em tração centrada de 15 kN, usar placa de 600 × 320 × 18 mm, d = 250 mm, bf = 180 mm, tf = 12 mm, tw = 8 mm, bordas de 80 mm em y e 60 mm em x, furos de 33 mm, arruelas de 50 mm, ka = 215 000 N/mm e kc = 20 N/mm³. A solução rígida dá 3,750 kN por haste. Na flexível, C = 4,603 kN e Tᵢ = 4,901 kN. A diferença entre malhas é de 2,36% em forças, 4,43% em pressão e 25,32% em tensão. A tensão local exige investigação.
- Para placa de 450 × 320 × 25 mm, d = 266 mm, bf = 148 mm, tf = 13 mm, tw = 7,6 mm, bordas de 40 mm, mesmos furos e arruelas, ka = 107 500 N/mm, kc = 20 N/mm³, P = 100 kN, Mx = 22 kN·m e My = 15 kN·m, a tração em H1 passa de 31,614 para 32,810 kN e em H3 de 1,079 para 4,176 kN. A placa flexível mobiliza C = 139,259 kN e qmáx = 5,183 MPa. A mudança de forças entre malhas é 0,45%. O pico elástico de 379 MPa junto à quina do W varia 31,18% e permanece inconclusivo.

Os ensaios verificam a formulação do elemento e a consistência do equilíbrio. A ligação completa ainda requer validação física das rigidezes e das condições locais de apoio.

## Referências

- [AISC, Design Guide 1, 3ª edição](https://www.aisc.org/aisc/publications/design-guides/design-guides-for-download/), §§ 4.3.1, 4.3.2, 4.3.6 a 4.3.8 e 4.3.11, exemplos 4.7-12 a 4.7-14 e [errata de 23/05/2025](https://www.aisc.org/media/22mmv1en/design-guide-1-3rd-ed-revisions-and-errata-list-1.pdf).
- Hassan, A. S., Torres-Rodas, P., Giulietti, L. e Kanvinde, A. M. [Strength characterization of exposed column base plates subjected to axial force and biaxial bending](https://doi.org/10.1016/j.engstruct.2021.112165). Engineering Structures 237, 112165, 2021. [Pós-print no capítulo 3 da tese do primeiro autor](https://escholarship.org/uc/item/3fz0b8mh), equações 3.6–3.10, figuras 3.8–3.12 e limitações da seção 3.6.
- ABNT NBR 8800:2024, item 6.7.1.3, página 101. Escopo dos momentos no procedimento de bases de pilares.
- Bathe, K.-J. e Dvorkin, E. N. [A four-node plate bending element based on Mindlin/Reissner plate theory and a mixed interpolation](https://doi.org/10.1002/nme.1620210213). International Journal for Numerical Methods in Engineering 21, 367–383, 1985. Referência do elemento de placa. O contato e a idealização das hastes são hipóteses complementares desta rotina.
