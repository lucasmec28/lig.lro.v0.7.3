# Placa de base com filetes sólidos no modelo global

## Geometria do ensaio

A R06 aplica a carga no topo da coluna e resolve em conjunto a placa, o perfil, seis nervuras, os cordões em T, os quatro chumbadores com suas arruelas e porcas, o graute e o bloco. O caso sintético combina compressão de 40 kN, momento de 3 kN·m e cortante de 2 kN. A análise usa simetria no plano da alma. No semimodelo existem 19 pares de contato sem atrito. Seis permitem abertura ou compressão entre as nervuras e a peça receptora. Os demais representam as interfaces da R04. A rigidez normal de penalização vale 1.000.000 N/mm³. A geometria elástica do furo permanece ajustada à haste de 17 mm, com furo de detalhamento de 22 mm.

Cada junta em T tem dois filetes contínuos de pernas iguais de 6 mm no ensaio. Nas nervuras centrais, o filete horizontal e o vertical de cada lado formam um único sólido contínuo no canto. Cada seção nominal de garganta é integrada individualmente. Nas quatro nervuras laterais, o encontro coplanar com a mesa conserva a continuidade elástica da hipótese anterior. A preparação e a penetração dessa junta de topo continuam em aberto. A ligação da própria coluna à placa mantém a hipótese de continuidade da R04.

**Interferência com a arruela original.** No caso anterior, os centros dos chumbadores estão em x = ±65 mm e y = ±30 mm, e a arruela quadrada mede 40 mm de lado. No quadrante positivo, uma borda está em y = 10 mm e o pé do filete central alcança y = 12,25 mm. Outra borda está em x = 45 mm e o pé do filete lateral alcança x = 47,25 mm. Há sobreposição de 2,25 mm em ambas as direções. A montagem original é preservada. Para o ensaio R06 adota-se arruela quadrada de 35 mm, com a mesma espessura de 8 mm, mantendo chumbadores e porcas nas coordenadas originais. A folga geométrica mínima entre arruela e pé do cordão fica em 0,25 mm. A variante serve à análise de convergência. A folga de montagem e o dimensionamento da arruela para um projeto exigem verificação própria.

![Vista em planta do quadrante positivo da placa, com as duas arruelas e as regiões de sobreposição.](BASE_ARRUELA_E_FILETES_R06.png)

## Grandezas verificadas

A integração das tensões de cada tetraedro quadrático fornece o vetor de força na garganta. A tensão média resulta de seu módulo dividido pela área nominal integrada. São 212,13 mm² em cada cordão horizontal das nervuras centrais e 169,71 mm² nos demais cordões deste caso. O semimodelo contém oito seções independentes de garganta. Um campo de deslocamentos com tensão hidrostática uniforme de 50 MPa recuperou as áreas geométricas e 50 MPa em todas as oito seções das duas malhas.

Os cortes da placa mantêm as 11 posições da R04. Em cada uma são avaliados o momento fletor por unidade de largura e o momento torsor por unidade de largura, pelos dois lados do plano. Os cortes adicionais a 1 e 2 mm de cada lado da borda da nervura central e no pé do filete complementam a leitura. O critério numérico permanece em 5% para cada grandeza e cada limite do corte, usando 100 |b − a| / máx(|a|, |b|). Verificar a convergência da tensão média e verificar a resistência de cálculo da solda são etapas distintas.

## Resultados do modelo global

| Malha | Alvo local (mm) | Nós | Elementos C3D10 | Carga atingida | Resíduo normalizado de equilíbrio |
|---|---:|---:|---:|---:|---:|
| A | 2,0 | 126.187 | 73.599 | 100% | 6.33e-07 |
| B | 1,5 | 149.683 | 88.809 | 100% | 6.78e-07 |

A zona da ligação tem tamanho de referência de 3,5 mm em todos os casos. O alvo junto ao filete diminui entre malhas, com transição gradual para a malha circundante. A tabela seguinte mostra a tensão média resultante da garganta de cada cordão do semimodelo. As duas leituras do plano de corte são verificadas. A variação tabulada é a maior entre elas no último refinamento.

| Cordão | Malha A (MPa) | Malha B (MPa) | Variação |
|---|---:|---:|---:|
| NA1 – placa | 7,18 | 7,25 | 0,93% |
| NA2 – placa | 23,85 | 24,28 | 1,75% |
| NA1 – mesa | 8,74 | 8,88 | 1,59% |
| NA2 – mesa | 29,41 | 30,07 | 2,21% |
| NM2 – placa, lado +x | 10,27 | 10,31 | 0,35% |
| NM2 – placa, lado −x | 8,84 | 8,97 | 1,44% |
| NM4 – placa, lado +x | 24,48 | 24,65 | 0,68% |
| NM4 – placa, lado −x | 20,41 | 20,59 | 0,86% |

### Flexão e torção junto às nervuras centrais

O plano y = 6,25 mm coincide com a borda da nervura. Cada balanço contribui com 50 mm de largura e a seção atravessa os 25 mm da placa. Os valores abaixo usam o limite do lado y decrescente. As variações consideram os dois lados.

| Balanço | Grandeza | Malha A (N·mm/mm) | Malha B (N·mm/mm) | Variação |
|---|---|---:|---:|---:|
| x negativo | Flexão | 158,61 | 156,36 | 1,42% |
| x negativo | Torção | 19,92 | 23,28 | 14,42% |
| x positivo | Flexão | -922,18 | -917,91 | 0,46% |
| x positivo | Torção | 150,83 | 166,84 | 9,59% |

### Critério de 5%

| Refinamento | Gargantas dentro do limite | Maior variação na garganta | Momentos da placa dentro do limite | Maior variação nos 22 momentos |
|---|---:|---:|---:|---:|
| A → B | 8/8 | 2,21% | 15/22 | 47,85% |

Cortes físicos que excedem 5% no último refinamento.

| Seção | Grandeza | Variação |
|---|---|---:|
| x=40, y=[30,70] mm | Torção | 47,85% |
| x=-40, y=[0,6,25] mm | Torção | 19,61% |
| x=40, y=[0,6,25] mm | Torção | 17,20% |
| y=30, x=[30,40] mm | Flexão | 16,88% |
| y=6,25, x=[-90,-40] mm | Torção | 14,42% |
| y=6,25, x=[40,90] mm | Torção | 9,59% |
| y=30, x=[-40,-30] mm | Flexão | 8,85% |

A recuperação a partir dos deslocamentos e a recuperação a partir das tensões dos pontos de integração diferiram no máximo 0,0009 MPa nas gargantas e 0,0009 N·mm/mm na torção dos dois cortes de borda. A soma das parcelas de torção por camada recupera o momento do corte completo. O arquivo numérico inclui essas parcelas, os cortes vizinhos e as 19 resultantes de contato de cada malha. No corte do pé do filete em y = 12,25 mm, a integração foi subdividida nas células curvas junto à impressão da porca de nivelamento na face inferior da placa. Os resultados incluem a diferença entre subdivisões sucessivas.

No chumbador A4, junto à face inferior da placa, o módulo do momento fletor na malha B foi 10.013,2 N·mm pelo equilíbrio dos contatos e 10.776,9 N·mm pela integração das tensões. A diferença é 763,7 N·mm. O eixo para a redução dos esforços de contato passa pelo centro deslocado da haste.

[Dados e comparações em JSON](BASE_FILETES_GLOBAIS_R06.json)

A comparação A → B satisfaz o critério de variação da tensão média nas oito gargantas. Sete dos 22 momentos de placa excedem 5%. Na torção dos dois balanços centrais, a maior parcela da mudança entre malhas vem do milímetro superior da placa, junto à raiz do filete. A malha C, com alvo de 1,2 mm e 185.596 nós, está em cálculo para verificar a tendência. O critério resistente do conjunto continua em aberto. A diferença em relação aos submodelos R05 inclui o efeito da mudança da arruela e da representação global das soldas.

## Reprodução

Executar na raiz do repositório, com as dependências de desenvolvimento do adaptador e o CalculiX 2.24. Para a segunda malha, usar outro diretório e alterar apenas o alvo dos filetes para 1,5 mm. A opção de ensaio para a arruela atua apenas no caso sintético.

```sh
python -m tools.base_cfe.current --case nmv --shear-path anchor_bearing \
  --mesh-factor 1 --joint-size 3.5 --solid-fillet-leg 6 --fillet-size 2 \
  --washer-side 35 --contact-method penalty --normal-penalty 1000000 \
  --executable /caminho/ccx_2.24 --output-dir CASO_A --timeout 7200
python -m tools.base_cfe.global_weld_review CASO_A CASO_B --output resultados.json
```

[Submodelos e interface do app na R05](BASE_FILETES_R05.md) · [Modelo e cortes de referência na R04](BASE_REFINAMENTO_LOCAL_R04.md) · [Controles de tamanho local de malha no manual do Ansys](https://ansyshelp.ansys.com/public/Views/Secured/corp/v252/en/wb_msh/ds_Meshing_Sizing.html)
