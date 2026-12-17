# Base I/H sem enrijecedores com flexão biaxial

Em **Nova combinação**, pesquise uma bitola em **Seção do pilar** ou escolha **I/H · informar dimensões**. O botão **Editar dimensões desta seção** cria uma cópia editável da bitola atual. O perfil é centrado, com duas mesas iguais, paralelas e sem inclinação, e uma alma centrada. A rotina representa a seção em aço ASTM A572 Gr. 50 e a chapa em A36. Confira o aço efetivamente especificado.

## Geometria e ações

A altura total d, a largura de mesa bf, as espessuras tw da alma e tf das mesas e o raio interno r são dados em milímetros. O eixo X é paralelo às mesas e o eixo Y acompanha a alma. As ações se referem ao plano médio da placa. N positivo comprime. A referência de sinais e os limites de montagem seguem a [R31](BASE_W250_R31.md).

O catálogo interno oferece 99 perfis W, 8 HP, 174 VS, 144 CS e 135 CVS. Para o W e o HP, o raio de partida é a metade de d menos duas espessuras de mesa e o trecho reto da alma, arredondada ao milímetro. Confira o raio pela especificação do laminador e ajuste a cópia manual, se necessário. Perfis soldados usam r = 0 e continuidade ideal entre alma e mesas. As soldas longitudinais de fabricação e sua interferência com os cordões da base exigem verificação à parte. Tubos, canais, perfis assimétricos, seções com mesas inclinadas e ligações com enrijecedores estão fora deste modelo.

A malha utiliza quatro hastes externas em (±ax, ±ay). A tabela dá a regra geométrica usada para acomodar a seção. Todas as medidas são em mm. Arredonda-se cada coordenada positiva para cima ao múltiplo de 5 mm.

| Bitola | ax | ay | Borda e |
|---|---|---|---|
| 1¼″ e 1½″ | máx(120, bf/2 + 46) | máx(185, d/2 + 52) | 50 |
| 1¾″ | máx(140, bf/2 + 66) | máx(210, d/2 + 77) | 65 |

A chapa tem largura 2(ax + e) e comprimento 2(ay + e). Esta é uma escolha geométrica do modelo. As recomendações de detalhamento aparecem em quadro separado. Confira o fuste, as distâncias às bordas, o graute, a compatibilidade das arruelas, o acesso para soldagem e o desenho de fabricação. A posição das hastes altera o braço das reações e a ancoragem no concreto.

## Limites e verificações

O trecho do pilar tem comprimento igual ao maior entre 1.330 mm e 5d. A discretização preserva refinamentos locais. Em perfis profundos, confira a sensibilidade dos índices à malha e à condição de aplicação das cargas. Cada terminação junto à concordância reserva máx(r, 10 mm) + 1 mm, medidos desde a face adjacente. Em perfis pequenos o cordão interno pode exigir redução de comprimento efetivo ou revisão da junta. O modelo de penetração total exige chapa com espessura suficiente para a parte fundida.

A [campanha de referência](Comparacao_W250_R31.csv) abrange o W 250 × 44,8 original. As outras bitolas e as entradas manuais geram novas soluções. O programa identifica as novas seções como estudo mesmo se todos os índices locais forem inferiores à unidade. A verificação de malha, equilíbrio e reprodução das memórias cobre a implementação. A validação independente de resistência para as demais geometrias continua pendente.

A geometria faz parte da identificação dos campos, da ancoragem e da montagem. O formulário omite resultados ao trocar a seção até o novo cálculo. O botão **Editar uma cópia deste caso** de um caso histórico restaura o W 250 × 44,8. Os dados do campo de entrada do MEF ficam em `perfil` no JSON para outras seções. A ausência dessa chave preserva a leitura dos casos de referência. Para reproduzir a análise elástica local com as dependências do aplicativo, use `python w250/modelo/execucao.py < entrada.json > resultado.json` na raiz do projeto. A composição das verificações e das memórias permanece no aplicativo.
