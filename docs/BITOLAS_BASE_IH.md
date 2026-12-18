# Chumbadores da base I/H biaxial

O seletor oferece as sete bitolas nominais da Tabela 18 da ABNT NBR 8800:2024, com Errata 1 de 25/02/2025. O modelo de quatro hastes externas considera rosca UNC, aço ASTM F1554 Gr. 55, porca sextavada pesada concretada e arruela superior quadrada em ASTM A572 Gr. 50. A tabela da norma trata do detalhe padronizado em A36. O aplicativo mostra suas medidas como referência e verifica a solução alternativa do projeto.

## Geometria usada no cálculo

Os valores abaixo estão em mm, exceto a bitola nominal. A borda é a distância entre o eixo da haste e a borda da placa em cada direção. A geometria da arruela é dada pelo lado e pela espessura. O furo indicado aqui atravessa a placa. Para a arruela superior, o modelo adota o diâmetro físico da haste acrescido de 1,5 mm.

| Código | Bitola | Diâmetro físico | Furo | Arruela | Graute | Borda |
|---|---|---:|---:|---:|---:|---:|
| D19 | 3/4″ | 19,05 | 33 | 50 × 6,3 | 40 | 40 |
| D22 | 7/8″ | 22,225 | 40 | 65 × 6,3 | 50 | 45 |
| D25 | 1″ | 25,4 | 45 | 75 × 8 | 60 | 50 |
| D32 | 1 1/4″ | 31,75 | 50 | 75 × 9,5 | 60 | 50 |
| D38 | 1 1/2″ | 38,1 | 50 | 75 × 12,5 | 60 | 50 |
| D44 | 1 3/4″ | 44,45 | 60 | 100 × 12,5 | 70 | 65 |
| D50 | 2″ | 50,8 | 80 | 125 × 16 | 90 | 100 |

D32, D38 e D44 preservam os detalhes dos casos arquivados. Em relação à Tabela 18, as três têm bordas diferentes. D38 e D44 também diferem no furo e no graute, e D38 difere no lado e na espessura da arruela. As outras quatro opções usam os valores de referência da tabela para essas medidas. O espaçamento das hastes depende do perfil, do espaço ocupado pela arruela e dos pisos geométricos da malha. Confirme as interferências, as tolerâncias e o acesso para montagem no desenho.

## Limites da análise

- O embutimento efetivo é medido do topo do concreto até a face superior da porca enterrada. A faixa de 100 a 635 mm pertence ao estudo numérico. A cota h₁ da Tabela 18 chega à ponta da haste. Informe a medida correspondente ao detalhe real e confira a espessura da porca, a sobra da haste e os cobrimentos.
- A inclusão das quatro bitolas adicionais amplia o domínio de estudo. O resultado requer conferência independente da ligação e do encaminhamento do corte. A avaliação termina na ancoragem local.
- O cálculo utiliza as áreas efetiva de tração e de raiz da série UNC do [Thread Pitch Chart da Portland Bolt](https://www.portlandbolt.com/technical/thread-pitch-chart/). A área líquida de apoio da porca enterrada vem do AISC Design Guide 1, 3ª edição, Tabela 4-2. Os limites geométricos da porca pesada e a tolerância da posição do furo seguem a ASME B18.2.2-2010. Verifique a correspondência com a especificação de fornecimento.
- Os testes em `tests/test_base_ih_bitolas.py` conferem as sete linhas, a malha de furos, a área líquida do apoio, a geometria das porcas e arruelas e as forças resistentes de referência em aço e arrancamento. A verificação numérica de componentes tem alcance distinto da validação experimental do conjunto.
