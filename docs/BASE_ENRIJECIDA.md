# Base W com duas chapas laterais contínuas

A rotina avalia uma combinação estática por vez. O equilíbrio é de uma placa rígida sobre graute curado. O detalhamento usa modelos elásticos complementares. **O resultado é parcial**. Os índices servem para localizar componentes críticos e revisar dimensões. Eles não comprovam o comportamento integrado da ligação.

A configuração enrijecida está fora dos detalhes simplificados da Figura 21 da ABNT NBR 8800:2024. Os itens 6.7.1.1 e 6.1.1.3 permitem estudar configurações alternativas com justificativa própria. A referência brasileira adotada inclui a Errata 1 de 25/02/2025.

## Operação

1. Abra **Duas chapas laterais · analítica**. Informe as ações de cálculo na **face inferior da placa**. N positivo comprime. O eixo x é paralelo às mesas. Mx* positivo comprime +y e My* positivo comprime +x. Mz positivo gira de +x para +y. Para o caso de momento apenas no eixo forte, informe My* e Mz iguais a zero e mantenha os cortantes da combinação.
2. Escolha o W e os aços do perfil, da placa e das laterais. Verifique as dimensões da seção com o catálogo de fornecimento. As laterais se estendem ao longo de L, adjacentes às extremidades das mesas, com altura H constante no trecho central. O trecho reto também define a altura remanescente no fim do chanfro.
3. Informe as pernas dos filetes E70. A hipótese de ligação direta contempla uma linha externa em cada mesa e duas linhas de alma. Cada ponta de mesa tem dois filetes verticais. Cada lateral tem um filete externo contínuo na base. Confirme o acesso e a sequência de montagem.
4. Escolha 4, 6 ou 8 hastes A36 em duas linhas. Distâncias à borda são medidas até os eixos extremos. No arranjo com linhas paralelas a y, a faixa sugerida em x considera hastes externas, a arruela e o filete da lateral. Confira as demais distâncias, a ferramenta, a tolerância de locação e o desenho. A faixa de montagem não substitui as disposições normativas.
5. Informe o bloco e o graute. Meça hef do topo do concreto estrutural até a face de apoio da porca embutida. O comprimento h₁ da Tabela 18 é uma referência construtiva diferente. Confirme a especificação de resistência do concreto nas duas bases de cálculo. O valor informado é empregado como f′c no ACI e como fck na referência brasileira.
6. Confirme as rigidezes do apoio e das hastes. Se houver desvios, informe Δx e Δy em milímetros por haste na ordem da planta. Os desvios representam o centro do furo em relação à haste no cálculo de contato lateral. Para verificar flexão da haste, informe diâmetro mínimo da raiz e braço até a restrição. Esses dados dependem da rosca e da montagem real.
7. Examine o desenho, os índices, as faixas, as pernas e as pendências. A memória simplificada tem duas tabelas, desenho e pendências. A completa acrescenta hipóteses, equações e valores dos casos críticos. Salve a combinação em JSON e use **Retomar uma combinação salva** para recuperar os dados. O identificador do arquivo é `base_w_duas_laterais`, versão 1. A importação recalcula os resultados.

## Interpretação do exemplo inicial

O exemplo mantém o W 250 × 44,8 com seis hastes de 3/4″ e esforços N = 84 kN, Mx* = 44 kN·m, My* = 12 kN·m, Vx = 48 kN e Vy = −36 kN. É um ensaio da rotina. Há limites ultrapassados nas hipóteses analisadas.

| Grandeza | Resultado de referência |
|---|---:|
| Folga radial entre haste e furo da placa | 6,975 mm |
| Cortante por haste com furos centrados | 10,000 kN |
| Maior índice do conjunto original, flexão na face da mesa | 0,973464 |
| Balanço transversal da placa sob pressão | 1,125485 |
| Solda direta W à placa, ação integral | 2,333616 |
| Solda externa da lateral à placa, soma de envoltórias | 2,430568 |
| Envoltória ACI parcial de tração e corte | 1,442436 |
| Menor folga da arruela em relação ao conjunto soldado | −2,725 mm |

A dimensão de montagem inclui o deslocamento radial possível no furo da placa e os 0,75 mm de folga radial do furo da arruela. O valor negativo indica interferência potencial. Os índices das soldas são limites de cenários separados. Investigue o caminho real antes de redimensionar a ligação com base nessas envoltórias.

## Modelos e limites

- **Equilíbrio.** O apoio é unilateral, sem crédito de compressão nas porcas. Integra-se a pressão linear positiva, descontando os furos por polígonos de área equivalente. A tração ocorre na abertura. O corte é calculado sem atrito, após mobilizar a folga, com deslocamento de corpo rígido e rotação no plano. A hipótese de contato direto com arruela solta em furo alargado exige justificativa. Ver NBR 8800, itens 6.3.3.3, 6.7.2.3, 6.7.2.5 e nota d da Tabela 18.
- **Placa.** Faixas de largura unitária sob a pressão máxima do painel, entre mesas, entre laterais e nos balanços transversais. Usa-se q a²/8 nos vãos e q a²/2 nos balanços. O limite elástico é fy tp²/(6 γa1). A espessura indicada considera uma faixa isolada. Não estão incluídas a redistribuição por rigidez da placa, a interação de momentos ortogonais e as concentrações locais junto aos furos.
- **Alavanca.** A espessura rígida de referência utiliza a Figura 15 e o item 6.3.5.3 por analogia. Para um balanço livre junto à lateral ou à mesa, aplica-se uma adaptação da viga elástica de Wald et al. com largura líquida, reação unilateral no bordo e distância medida até a linha de apoio adotada. A reação Q eleva T na verificação complementar do aço e da ancoragem. As forças de equilíbrio global permanecem as originais. Q positivo requer compatibilização do apoio deformável. Uma haste sem faixa livre exige análise própria.
- **Laterais.** Cada seção transversal distribui as cargas às linhas x = ±s, sendo s = (bf + ts)/2. Conservam-se os primeiros momentos, inclusive parcelas negativas fora do intervalo de apoio. As vigas longitudinais são contínuas, apoiadas nos eixos das mesas e com balanços nas extremidades. As integrais são avaliadas em 48 intervalos por trecho, apoios, mudanças de inclinação e posições dos furos. O maior valor amostrado pode diferir do extremo contínuo. A flexão na face das mesas continua disponível para comparação.
- **Instabilidade.** A triagem de flambagem lateral com torção adota por analogia o AISC 360-22, F11, com Cb unitário, altura máxima na esbeltez e módulo resistente local. A tensão crítica de flambagem local usa chapa longa sob compressão uniforme, uma borda apoiada e outra livre, kσ = 0,43. Esse limite elástico não inclui imperfeições, tensões residuais, travamentos reais nem a interação da chapa chanfrada com a base.
- **Soldas e W.** O grupo elástico direto recebe todas as ações transportadas à face superior da placa. No caminho pelas laterais, as cargas verticais são aplicadas integralmente às duas linhas. A reação pontual na mesa tem excentricidade ts/2 em relação à ponta. A solda de base de cada lateral recebe a soma das intensidades máximas absolutas de pressão e das hastes em uma mesma ordenada. São hipóteses alternativas, sem somar resistências. A seção idealizada do W despreza raios de concordância. Conferir a flexão local da mesa se houver restrição de rotação no apoio, distorção, acesso de soldagem e concentração na terminação dos filetes.
- **Ancoragem.** Os modos ACI são separados dos índices brasileiros. Consideram-se concreto normal fissurado, porca pesada embutida, sem crédito de armadura ou de ductilidade comprovada da haste. Conferem-se aço, cone, arrancamento local, ruptura lateral quando aplicável, ruptura de borda, pryout e envoltória N–V. A análise complementar usa a expressão básica do cone em todos os subgrupos conectados e soma os módulos do corte no pryout. O caso de borda compara haste, linha e corte acumulado por linha. Uma linha regular de três ou quatro hastes admite forças equivalentes nos extremos quando preservados os limites, o centroide, a resultante e a conexão das projeções. Casos irregulares ficam sinalizados. Para seis ou oito hastes, a ruptura lateral é individual. Verificar a ação de grupo e a transferência sob torção ou desvios de montagem.
- **Pendências.** Verificar externamente a compatibilidade dos modelos, a arruela em flexão, porcas e roscas, a ancoragem real, fendilhamento, cobrimentos, armaduras, bloco e fundação. A análise global da estrutura está fora desta rotina.

## Referências de cálculo

- ABNT NBR 8800:2024, Er1:2025, itens 6.1.1.3, 6.2, 6.3, 6.6.5 e 6.7. Tabelas 9, 11 e 18 corrigida.
- AISC Design Guide 1, 3ª edição, §§4.3.2 e 4.3.3. ACI 318-19(22), capítulo 17, concreto fissurado e ações estáticas.
- [Wald, Jaspart, Sokol e Brown, *Base Plate in Bending and Anchor Bolts in Tension*](https://orbi.uliege.be/bitstream/2268/185405/1/Base%20plate%20in%20bending%20and%20Anchor%20Bolts%20in%20tension.pdf#page=5), equações 6 e 7.
- [Buildings Department, Hong Kong, *Code of Practice for the Structural Use of Steel 2011*](https://www.bd.gov.hk/doc/en/resources/codes-and-references/code-and-design-manuals/suos2011/SUOS2011_section_09.pdf#page=21), §9.4.1(b). Referência para a hipótese elástica da ligação enrijecida.
- [ANSI/AISC 360-22, *Specification for Structural Steel Buildings*](https://vpn2.modernsteel.com/globalassets/product-files-not-searched/publications/standards/a360-22w.pdf#page=139), F11, barras retangulares.
- [JRC, *Commentary to EN 1993-1-5*](https://eurocodes.jrc.ec.europa.eu/sites/default/files/2021-12/EUR22898EN.pdf#page=64), Tabela 4.2, elementos em balanço.

Os testes em `tests/test_enrijecida_componentes.py` conferem o equilíbrio das reações, pressão uniforme, alavanca, simetria de Mx, soldas, limites geométricos, fatores das hastes, ausência de ações e restauração de dados. `tests/test_base_analitica_catalogo.py` exercita o formulário empacotado, as memórias, o bloqueio de exportação com dados inválidos e o retorno ao catálogo.
