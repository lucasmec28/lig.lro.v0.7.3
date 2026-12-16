# Metal-base junto à solda do W 250 × 44,8

Um índice acima de 1 indica que o detalhe exige revisão. Se o aço do perfil ou da chapa governar, aumentar apenas o filete pode ser insuficiente. Uma alteração na junta exige novo cálculo.

## Origem dos critérios

A Tabela 9 da ABNT NBR 8800:2024 remete o metal-base de filetes à seção 6.5. A nota d trata das solicitações não uniformes. Aplicam-se as resistências de 6.5.3 e 6.5.5 para tração e cisalhamento dos trechos íntegros. Para a compressão local, a referência é o escoamento. A verificação de estabilidade depende do comprimento destravado e das condições de contorno, conforme 6.5.4 e Errata 1 de 2025.

Na escolha do plano resistente, a referência de comparação é o esclarecimento do AISC em [Fillet Weld Design](https://www.aisc.org/globalassets/modern-steel/steel-interchange/2012/012012_si.pdf#page=2). O corte atravessa a espessura da peça ligada. O artigo [Base Metal Shear Plane Checks](https://www.aisc.org/globalassets/modern-steel/archives/2016/07/keeping.pdf#page=2) discute o uso direto da solicitação quando se conhece o caminho das forças. Na R29, a perna do filete entra no cálculo da garganta da solda. Para o metal-base, usam-se as espessuras das peças e as ações do mesmo cenário do MEF.

## Como reproduzir o índice

O modelo considera seções locais sem furo ou recorte. Em área unitária, assume área efetiva integral para tração e área líquida igual à bruta para cisalhamento. Adota combinações normais e γa1 = 1,10 e γa2 = 1,35.

| Componente | fy (MPa) | fu (MPa) | fy/γa1 (MPa) | fu/γa2 (MPa) | 0,60 fy/γa1 (MPa) | 0,60 fu/γa2 (MPa) |
|---|---:|---:|---:|---:|---:|---:|
| Perfil | 345 | 450 | 313,64 | 333,33 | 188,18 | 200,00 |
| Chapa | 250 | 400 | 227,27 | 296,30 | 136,36 | 177,78 |

Nos dois aços, o escoamento governa para essas áreas. O programa usa os valores sem arredondamento.

- **Un** compara o módulo da tensão normal σ ao menor valor entre fy/γa1 e fu/γa2. À compressão usa-se o mesmo limite de escoamento, sem crédito de resistência à ruptura por compressão.
- **Uv** compara a resultante tangencial τ ao menor valor entre 0,60 fy/γa1 e 0,60 fu/γa2.
- **Uvm** é o controle elástico adicional √(σ² + 3τ²) / (fy/γa1), com uma normal e duas componentes tangenciais no corte. Trata-se de uma aproximação local do modelo. A Tabela 9 não prescreve essa interação. A análise separada da chapa mantém a tensão equivalente no plano das faces e o controle de cisalhamento transversal médio.
- **Umetal** é o maior dos três índices entre todos os controles do mesmo apoio. A envoltória dos apoios usa os máximos de cada solução, sem combinar tensões de cenários distintos.

## Onde se medem os esforços

| Controle | Solicitação |
|---|---|
| Faixa do perfil | Na primeira camada após o pé do filete ou na região de continuidade da junta, a tensão normal inclui membrana e flexão linearizada. A tensão tangencial é a resultante das médias na espessura. |
| Faixa da chapa | Mesmo tratamento em oito cortes paralelos aos cordões ou às bordas da região fundida. |
| Filete no perfil | Em cada estação, usa-se σ = 1 000 qz/t e τ = 1 000 √(qx² + qy²)/t. As forças lineares estão em kN/mm e a espessura em mm, com 13 mm nas mesas e 7,6 mm na alma. |
| Duas faces do perfil | Somam-se vetorialmente as forças lineares das faces opostas na mesma coordenada, antes de calcular σ e τ com uma única espessura. A coordenada é x na mesa e y na alma. |
| Filete na chapa | Cada cordão é verificado em um corte vertical paralelo ao seu eixo pela espessura total da chapa. Usa-se a componente normal ao corte, qy junto às mesas e qx junto à alma. As outras duas componentes formam o cisalhamento. Cada força linear é multiplicada por 1 000/t. |
| Penetração total | Cada ponto da distribuição afim da seção fundida conserva as tensões normal e tangencial já calculadas pela rotina de penetração. Avaliam-se os dois aços. Na junta mista, esse controle vale apenas para as mesas. |

As faixas utilizam os máximos de σ e τ da mesma faixa, que podem ocorrer em posições diferentes. A envoltória é um limite superior da interação para essas grandezas linearizadas. O relatório numérico registra as duas coordenadas. Os máximos de faixas diferentes permanecem independentes.

O controle por força linear é uma hipótese de membrana. Verifica-se também cada face isoladamente para evitar que a soma de dois esforços opostos esconda a solicitação individual. Na mesa, o cordão interno termina em |x| = 14,8 mm. O trecho sem par usa somente o cordão externo. Em uma extremidade interna, o controle das duas faces cobre o lado com sobreposição e o individual cobre o lado sem ela. O cálculo não transfere força de uma estação para a vizinha, nem reduz o esforço devido ao contato direto do perfil. A flexão local é avaliada nas faixas do MEF.

## Exemplo reproduzível

No caso histórico Bt32 com apoio rígido, a estação x = 74 mm da mesa sul recebe, em kN/mm, as forças do filete externo (−0,440640, 0,669918, 2,128644) e interno direito (−0,294476, −0,554905, 1,795362). A soma por componente e a divisão pelos 13 mm da mesa fornecem |σ| = 301,85 MPa e τ = 57,24 MPa. Un = 0,962 e Uv = 0,304 ficam abaixo da unidade. A interação adicional resulta em **Uvm = 1,013**. O caso já apresentava excesso nos filetes. A malha I do caso BI fornece 1,012 nesse mesmo controle.

O exemplo confere a leitura dos resultados da campanha anterior. Para estudar outra transferência de cisalhamento é necessário recalcular o MEF. Na regressão com as 98 soluções rígidas de transferência integral e 40 cenários de apoio deformável, oito referências rígidas passam de índice local abaixo da unidade para índice acima dela. Todos esses casos já excediam algum controle de solda. Para reproduzir os testes, execute `python -m pytest -q tests/test_w250_metal29.py` na raiz do projeto.

## Limites

O índice local não contempla estabilidade de barra ou chapa, rasgamento em bloco por trajetórias fora dos cortes, redução da área efetiva de um detalhe diferente, fratura lamelar, fadiga, descontinuidades ou defeitos de execução. Em juntas em T, avaliar as precauções para fratura lamelar de 6.1.10. A penetração total depende de continuidade, compatibilidade do consumível, acesso e inspeção. A resistência do filete, os picos elásticos e os demais controles da placa seguem independentes. A comparação numérica local, por si só, não libera o conjunto.
