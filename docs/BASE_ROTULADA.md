# Placa de base W rotulada · Tipo 2 · R02

O cartão analítico trata um pilar W centrado, placa retangular, quatro chumbadores internos em malha quadrada, ação axial e cortante no plano da alma na face superior da placa. N positivo comprime. V pode ter ambos os sinais. O momento externo é nulo. A configuração avançada anterior continua disponível.

## O que conferir ao lançar a ligação

1. Selecione o perfil, a placa, a bitola e o detalhe de fabricação. O detalhe atual supõe contato integral, soldas de penetração total na alma e nas mesas, porcas pesadas e arruelas especiais. O arquivo antigo em versão 1 conserva a geometria anterior, com confirmação de montagem pendente.
2. Escolha um caminho para V. O atrito só mobiliza resistência com compressão de contato. As arruelas soldadas requerem filetes nas quatro bordas. A faixa apresentada para a perna considera a chapa, a arruela, o comprimento dos filetes e a folga estimada até a concordância do perfil. Verifique o raio do perfil fornecido e o acesso para soldar.
3. Informe o bloco e o embutimento efetivo medido do topo do concreto à face superior da porca enterrada. O comprimento até a ponta inclui também a altura máxima da porca e uma ponta de uma bitola. Confira a medida de fabricação. O cobrimento livre adotado é de 76,2 mm nas laterais e no fundo.
4. Leia a conclusão e as condições de montagem junto com o maior índice resistente. Uma interferência ou dimensão insuficiente pode reprovar o detalhe mesmo com índice resistente inferior a 1. As memórias simplificada e completa incluem essas condições.

## Referências e limites

A ABNT NBR 8800:2024, com a Errata 1:2025, trata do encaminhamento de esforços no item 6.7. Para o bloco, aplica-se o maior valor entre as dimensões de referência da Tabela 18 corrigida e as necessárias para a placa e a saia de graute. A altura considera também o comprimento real do bloco. Assim, um comprimento de 1.100 mm requer altura de pelo menos 1.100 mm nesse critério, mesmo quando o comprimento mínimo calculado é 900 mm.

O detalhe atual adota o maior entre o passo da tabela e quatro diâmetros arredondados para cima em milímetros. A montagem de 1 pol. fica com 102 mm de passo, enquanto a tabela traz 100 mm. O aplicativo compara as dimensões e calcula a ancoragem com a geometria informada pelo ACI 318-19, capítulo 17, para concreto normal fissurado, sem crédito de armadura suplementar. O cálculo de ancoragem abrange embutimentos efetivos até 635 mm. Soluções diferentes da tabela exigem justificativa própria, conforme o item 6.7.1.1. O aplicativo não atribui a elas atendimento prescritivo automático pelo item 6.7.1.5. O dimensionamento civil do bloco e de sua armadura segue separado.

Em tração, o cálculo inclui a flexão e a punção da arruela superior também quando a transferência de corte selecionada é por atrito e V é nulo. Se a faixa de tração exceder a alma reta, a verificação de interação da união pilar–placa fica sem resultado até se definir a distribuição.

### Corte pelas hastes

O programa compara a divisão entre quatro hastes com a mobilização da linha dianteira ou da linha oposta. A força individual máxima é Q = |V|/2. O cálculo da solda da arruela conserva a força resistente de corte sem redução da haste, conforme o item 6.7.2.5. Os modelos complementares usam as ações efetivas.

- **Haste.** O braço em curvatura reversa é er = (tp + ta/2)/2, com tp e ta iguais às espessuras da placa e da arruela. A verificação suplementar emprega Mr = Q er, área bruta πdb²/4, módulo plástico db³/6 e interação quadrática de tensão normal e cisalhamento. Referências no AISC Design Guide 1, 3ª edição, §4.3.3, e no comentário C-J3-4a da AISC 360.
- **Alma e solda.** A transferência até a face superior da placa inclui o binário |V| (er + ta/2). Na alma reta, a tensão de flexão se soma em módulo à parcela axial no envelope linear com cisalhamento.
- **Placa perfurada.** A faixa longitudinal por lado recebe |V|/2. As verificações das seções bruta e líquida e dos caminhos de rasgamento com um e dois furos usam os itens 6.5.5 e 6.5.6 da NBR 8800. A abertura descontada é o diâmetro do furo mais 2 mm. A largura transversal líquida bn desconta duas aberturas. A verificação elástica complementar usa An = bn tp, Wn = bn tp²/6 e Mloc = |V| (er + ta/2 + tp/2). O momento local é transportado entre seções e não é somado como ação externa.
- **Limite do modelo.** As faixas são hipóteses complementares de distribuição. Sob corte pelas hastes, o resultado permanece condicionado à verificação da distribuição bidimensional entre alma, filetes e furos e da interação com a flexão devida a N. Se a geometria extrapolar a faixa, o cálculo informa o limite e omite as resistências correspondentes.

## Casos de referência e regressão

Os casos abaixo partem da placa A36 de 3/4 pol., hastes de 1 pol., bloco 900 × 650 × 950 mm, concreto de 30 MPa e graute de 60 MPa. O embutimento é 300 mm, salvo indicação em contrário.

| Perfil | N / V em kN | Resultado esperado |
| --- | --- | --- |
| W 250 × 44,8 | +150 / +22 por atrito | Atende no domínio da ligação. Índice resistente 0,663. |
| W 250 × 44,8 | −100 / 0 | Cone com índice 0,719. O comprimento estimado de 351,1 mm fica abaixo do h₁ de referência de 465 mm. |
| W 250 × 44,8 | −100 / 0 com hef de 420 mm | Atende no domínio da ligação. Verificam-se ambas as condições da arruela superior. |
| W 250 × 44,8 | −100 / ±22 pelas hastes | Interação de ancoragem 0,950. Seção perfurada 0,435. Conclusão condicionada. |
| W 200 × 31,3 | +30 / +4 pelas hastes | Folga estimada de 4,13 mm junto à concordância, insuficiente para filete de 5 mm. |
| W 310 × 52,0 | +700 / +125 pelas hastes | Excedem o limite a placa, a haste, a união e a resistência do concreto ao corte. |

A suíte `tests/test_rotulada_analitica.py` confere valores independentes, sinais opostos de V, ações nulas, interferências, bloco alongado, navegação, persistência e geração de DOCX e PDF. Uma varredura adicional percorreu os 99 perfis W e as sete bitolas com quatro pares N/V em kN, usando bloco de 2.200 × 1.400 × 2.400 mm, hef de 440 mm e os demais dados iniciais. Foram aplicados −100/0 por atrito e +30/+4, +750/+125 e −100/−22 pelas hastes. Dos 2.772 cenários, 124 foram barrados por impossibilidade geométrica, 2.162 reprovaram, 443 ficaram condicionados e 43 atenderam no domínio. A varredura avalia robustez e coerência de estados. A validação dos valores numéricos é feita nos casos de referência.
