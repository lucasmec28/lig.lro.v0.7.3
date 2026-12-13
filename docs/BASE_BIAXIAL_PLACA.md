# Placa de base W sem enrijecedores · contato e flexão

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

## Conferências reproduzíveis

Execute `python -m pytest -q tests/test_base_biaxial.py` com as dependências do projeto instaladas.

- O exemplo 4.7-12 do DG1 usa P de tração de 100 kip e M de 1.000 kip·in. A equação 4-65 sem arredondar o radical fornece Y = 0,274324 in e T total = 111,519 kip. O guia arredonda a raiz antes da subtração, adota Y = 0,300 in e mostra 113 kip. O ensaio confere as duas etapas e o equilíbrio sem arredondamento.
- No exemplo 4.7-13, com o mesmo P e M de 100 kip·in, a maior tração vale 28,125 kip por haste, sem contato. No exemplo 4.7-14, as capacidades de referência são 837 kip·in em cada direção, com interação publicada de 0,988. O teste usa tolerâncias para os arredondamentos editoriais.
- Ensaios adicionais cobrem reversão dos momentos, centroide nos três tipos de contato parcial, quatro hastes no lado levantado, contato triangular elástico, perda total de contato, transição e = f, raiz não física e placas nas quais o escoamento precede ou sucede a mobilização das hastes.

## Referências

- [AISC, Design Guide 1, 3ª edição](https://www.aisc.org/aisc/publications/design-guides/design-guides-for-download/), §§ 4.3.1, 4.3.2, 4.3.6 a 4.3.8 e 4.3.11, exemplos 4.7-12 a 4.7-14 e [errata de 23/05/2025](https://www.aisc.org/media/22mmv1en/design-guide-1-3rd-ed-revisions-and-errata-list-1.pdf).
- Hassan, A. S., Torres-Rodas, P., Giulietti, L. e Kanvinde, A. M. [Strength characterization of exposed column base plates subjected to axial force and biaxial bending](https://doi.org/10.1016/j.engstruct.2021.112165). Engineering Structures 237, 112165, 2021. [Pós-print no capítulo 3 da tese do primeiro autor](https://escholarship.org/uc/item/3fz0b8mh), equações 3.6–3.10, figuras 3.8–3.12 e limitações da seção 3.6.
