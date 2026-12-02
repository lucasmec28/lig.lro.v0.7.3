# Placa de base W com nervuras · contato e verificação experimental R10

## Equilíbrio da montagem

A R10 confere as reações sobre o corpo formado pela placa, pelo pilar e pelas nervuras no semimodelo sob 40 kN de compressão, 3 kN·m e 2 kN no conjunto completo. Somam-se os contatos placa–grout, porca inferior–placa, arruela superior–placa e haste–furo, todos no sentido da ação sobre esse corpo. Ações internas às peças soldadas se cancelam. Os produtos vetoriais transportam todos os momentos ao mesmo ponto na face superior da placa, 25 mm acima da origem. Na metade simétrica as componentes independentes conferidas são Fx, Fz e My.

| Resultado | Global F da R09 | Global E da R09 |
|---|---:|---:|
| Abscissa efetiva da reação do grout, mm | 51,105 | 51,080 |
| Abscissa efetiva da reação da porca inferior A4, mm | 61,398 | 61,380 |
| Reação vertical resultante, kN | 20,00000 | 20,00000 |
| Reação horizontal na direção do cortante, kN | −1,00000 | −1,00000 |
| Momento das reações na face superior, kN·m | −1,499983 | −1,499982 |
| Momento externo na metade ensaiada, kN·m | +1,500000 | +1,500000 |

As abscissas são linhas de ação equivalentes no plano nominal da face. Para uma interface horizontal em z, x = (z Fx − My)/Fz. A pequena diferença de momentos inclui os arredondamentos da saída do solver e a diferença entre geometria de referência e configuração de contato. O equilíbrio global e os braços de reação estão estáveis entre F e E. A conferência local individual de Mnt continua necessária.

## Placa rígida sobre leito unilateral

O benchmark usa o mesmo binário CalculiX 2.24 e a mesma família de contato face a face por penalização da R09. A placa de 180 × 140 mm tem dois graus de liberdade independentes no plano de flexão. Equações multiponto impõem uma translação e uma rotação de corpo rígido. No plano inferior fixo, a lei normal linear equivale a um leito de Winkler uniforme em compressão. Chumbadores e cortante são retirados para isolar a operação verificada. Aplicam-se N e M no plano de apoio. A rigidez do leito é um parâmetro do ensaio de software.

Com N = 40 kN e M = 3 kN·m, a solução exata fornece comprimento comprimido de 45 mm, pressão máxima de 12,6984 MPa e centro de pressão em x = 75 mm, medido a partir do centro da placa. A R10 executa oito análises. O comprimento geométrico vem da abertura dos extremos. A área ativa e a força e o momento de contato são impressos pelo solver. A pressão de borda é reconstruída da aproximação normal da placa, multiplicada pela rigidez do leito. O maior valor nos pontos de integração também fica no JSON.

| Faixas na direção do momento | Comprimento pela cinemática, mm | Área ativa do solver / largura, mm | Pressão de borda, MPa |
|---:|---:|---:|---:|
| 9 | 44,9831 | 45,6297 | 12,7011 |
| 17 | 44,9954 | 45,3334 | 12,6991 |
| 33 | 44,9988 | 45,1717 | 12,6986 |
| 65 | 44,9997 | 45,0872 | 12,6985 |

No modelo de 65 faixas, a integração dá 40,000 kN e 3,000 kN·m em módulo. A fronteira de contato por área difere 0,194% da exata. A inversão do momento espelha o centro de pressão para −75 mm. Os casos centrado e de pequena excentricidade mantêm os 180 mm em compressão. Aumentar a rigidez de 1.000 para 1.000.000 N/mm³ reduz a penetração e conserva as reações neste caso de placa rígida. A distribuição em uma placa flexível com porcas é outro problema.

## Recuperação de um torsor pequeno de valor conhecido

Foi criado um sólido elástico com 25 mm de espessura, no mesmo corte x = 40 mm e na mesma faixa de y = 30 a 70 mm da janela 5. As faces superior e inferior têm tração nula. Nas faces verticais externas são impostos os deslocamentos de uma solução exata cúbica. Em coordenadas X = x − 40, Y = y − 50 e Z = z − 12,5, adota-se uma função harmônica W = A(XY²/2 − X³/6) + BXY + H(X² − Y²)/2 e deslocamentos (−Z ∂W/∂X, −Z ∂W/∂Y, W). A deformação volumétrica e a divergência do tensor de tensões são nulas. Com os coeficientes do arquivo de reprodução, o fletor exato é −1.477 N·mm/mm e o torsor varia linearmente ao longo da faixa. As duas metades contribuem com −31 e +34 N·mm/mm quando normalizadas pela largura total. O valor médio exato vale +3 N·mm/mm.

A mesma recuperação dos onze cortes do projeto foi aplicada à solução do CalculiX. Os valores representam os lados − e +. Cada linha abaixo compara o mesmo sólido, as mesmas condições, os mesmos nós, os mesmos tetraedros e o mesmo binário. Foi trocado apenas o método de solução das equações lineares.

| Tamanho nominal | Torsor por Cholesky iterativo (− / +) | Torsor por fatoração direta SPOOLES (− / +) |
|---:|---:|---:|
| 5,00 mm | 2,7382 / 3,1148 | 2,9403 / 3,0599 |
| 2,50 mm | 2,0562 / 2,7177 | 2,9961 / 3,0040 |
| 1,67 mm | 0,8526 / 1,2054 | 2,9992 / 3,0007 |

Em uma malha com orientação espelhada dos tetraedros, a solução direta mais fina deu 3,0009 / 2,9992. O ensaio mostra que o erro algébrico pode dominar uma pequena resultante por cancelamento, mesmo com campo contínuo e sem quina reentrante ou contato. A inspeção posterior do código identificou o critério efetivo da compilação distribuída. A rotina preiter passa um argumento de 10⁻⁴, mas o PCG encerra quando o maior resíduo em módulo fica abaixo de 0,005 vezes a média dos termos iniciais não desprezíveis do lado direito. Os ensaios da R11 confirmam essa distinção. O par de resultados diretos justifica repetir os recortes da base real com fatoração direta, conservando malha, contorno e lei de contato. O teste por si só não determina a causa na ligação completa. [Distribuição do solver](https://www.dhondt.de/).

## Espécime nº 1 de Behboud, Zareian e Rezaeian

A comparação independente usa a placa de 360 × 360 × 15 mm, quatro hastes Ø20 mm a 40 mm das bordas, diâmetro medido de 17,65 mm no trecho roscado, 545 mm de embutimento e cerca de 50 mm de grout. O ensaio tinha porcas de nivelamento encostadas diretamente na placa. A Tabela 7 fornece rigidez inicial de 9.756 kN·m/rad, por regressão nos ciclos até 0,005 rad. Os primeiros escoamentos ocorreram a +85,19 e −89,01 kN·m. A rotação experimental desconta a flexão do pilar, conforme a Tabela 5. [Artigo e tabelas](https://doi.org/10.1177/87552930231165322).

O modelo reduzido considera o conjunto metálico superior rígido, contato unilateral sob a placa, camada de grout comprimida e superfície do concreto com flexibilidade de semiespaço elástico. A influência de Boussinesq é integrada na área de cada célula quadrada. As hastes têm rigidez axial em série nos trechos liso e roscado. A porca inferior recebe compressão e a arruela superior transmite tração à mesma haste. As áreas nominais de assento são retiradas da área de grout. Pressupõem-se porcas encostadas, ausência de pré-tração e pontos de ancoragem fixos. O modelo não reproduz folgas iniciais, escorregamento, dano, deformação local da ancoragem ou flexão independente das chapas e nervuras.

O caso central usa E do aço de 200 GPa, módulos assumidos de 25 GPa para concreto e grout, 200 mm de trecho roscado ativo e assento circular equivalente de 32 mm. Os resultados a 0,001 rad constam abaixo. A rigidez de referência do artigo não foi usada para ajustar nenhum parâmetro. O modelo é linear por sentido de carregamento em flexão pura enquanto se mantém a mesma região comprimida.

| Células por lado | Rigidez, kN·m/rad |
|---:|---:|
| 16 | 16.675 |
| 24 | 16.768 |
| 32 | 16.809 |
| 48 | 16.841 |
| 64 | 16.852 |

O resultado de 64 células por lado supera a rigidez do ensaio em 72,7%. A resposta estável com a malha continua demasiadamente rígida frente à medição. Duas variações combinadas de sensibilidade com 32 células, incluindo os extremos idealizados da área roscada efetiva, deram 15.491 e 18.821 kN·m/rad. Esses extremos descrevem o estudo paramétrico e não são um intervalo de confiança. Os ciclos e a eventual perda de aderência no grout, a flexão das chapas e a flexibilidade do conjunto haste–ancoragem precisam ser distinguidos por comparação com deslocamentos e deformações medidos.

O depósito indicado no artigo encaminha à versão 7374187. No acesso consultado, a API retornou acesso restrito e a lista pública de arquivos vazia. Os dados utilizados acima provêm das figuras e tabelas abertas do artigo. [Metadados da versão experimental](https://zenodo.org/records/7374187).

## Reprodução

A partir da raiz do repositório, com NumPy, SciPy e o binário CalculiX 2.24 nas opções indicadas, executar em um diretório de resultados novo. Se a distribuição do binário exigir bibliotecas adicionais, incluí-las no caminho de bibliotecas do processo.

```sh
python -m tools.base_cfe.rigid_bed resultados/leito --executable /caminho/ccx_2.24
python -m tools.base_cfe.stiffened_test1 resultados/ensaio1.json
python -m tools.base_cfe.twist_benchmark resultados/torcao --divisions 3 --solver SPOOLES --executable /caminho/ccx_2.24
python -m tools.base_cfe.bearing_balance --r09 docs/BASE_SECOES_ALINHADAS_R09.json --output resultados/equilibrio.json
```

[Resultados numéricos](BASE_REFERENCIAS_CONTATO_R10.json) · [Quatro etapas](BASE_QUATRO_ETAPAS.md)
