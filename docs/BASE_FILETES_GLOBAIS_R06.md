# Placa de base com filetes sólidos no modelo global

## Geometria do ensaio

A R06 aplica a carga no topo da coluna e resolve em conjunto a placa, o perfil, seis nervuras, os cordões em T, os quatro chumbadores com suas arruelas e porcas, o graute e o bloco. O caso sintético combina compressão de 40 kN, momento de 3 kN·m e cortante de 2 kN. A análise usa simetria no plano da alma. No semimodelo existem 19 pares de contato sem atrito. Seis permitem abertura ou compressão entre as nervuras e a peça receptora. Os demais representam as interfaces da R04. A rigidez normal de penalização vale 1.000.000 N/mm³. A geometria elástica do furo permanece ajustada à haste de 17 mm, com furo de detalhamento de 22 mm.

Cada junta em T tem dois filetes contínuos de pernas iguais de 6 mm no ensaio. Nas nervuras centrais, o filete horizontal e o vertical de cada lado formam um único sólido contínuo no canto. Cada seção nominal de garganta é integrada individualmente. Nas quatro nervuras laterais, o encontro coplanar com a mesa conserva a continuidade elástica da hipótese anterior. A preparação e a penetração dessa junta de topo continuam em aberto. A ligação da própria coluna à placa mantém a hipótese de continuidade da R04.

**Interferência com a arruela original.** No caso anterior, os centros dos chumbadores estão em x = ±65 mm e y = ±30 mm, e a arruela quadrada mede 40 mm de lado. No quadrante positivo, uma borda está em y = 10 mm e o pé do filete central alcança y = 12,25 mm. Outra borda está em x = 45 mm e o pé do filete lateral alcança x = 47,25 mm. Há sobreposição de 2,25 mm em ambas as direções. A montagem original é preservada. Para o ensaio R06 adota-se arruela quadrada de 35 mm, com a mesma espessura de 8 mm, mantendo chumbadores e porcas nas coordenadas originais. A folga geométrica mínima entre arruela e pé do cordão fica em 0,25 mm. A variante serve à análise de convergência. A folga de montagem e o dimensionamento da arruela para um projeto exigem verificação própria.

![Vista em planta do quadrante positivo da placa, com as duas arruelas e as regiões de sobreposição.](BASE_ARRUELA_E_FILETES_R06.png)

## Grandezas verificadas

A integração das tensões de cada tetraedro quadrático fornece o vetor de força na garganta. A tensão média resulta de seu módulo dividido pela área nominal integrada. São 212,13 mm² em cada cordão horizontal das nervuras centrais e 169,71 mm² nos demais cordões deste caso. O semimodelo contém oito seções independentes de garganta. Um campo de deslocamentos com tensão hidrostática uniforme de 50 MPa recuperou as áreas geométricas e 50 MPa em todas as oito seções das três malhas.

Os cortes da placa mantêm as 11 posições da R04. Em cada uma são avaliados o momento fletor por unidade de largura e o momento torsor por unidade de largura, pelos dois lados do plano. Os cortes adicionais a 1 e 2 mm de cada lado da borda da nervura central e no pé do filete complementam a leitura. O critério numérico permanece em 5% para cada grandeza e cada limite do corte, usando 100 |b − a| / máx(|a|, |b|). Verificar a convergência da tensão média e verificar a resistência de cálculo da solda são etapas distintas.

## Resultados do modelo global

| Malha | Alvo local (mm) | Nós | Elementos C3D10 | Carga atingida | Tempo de solução (min) | Resíduo normalizado de equilíbrio |
|---|---:|---:|---:|---:|---:|---:|
| A | 2,0 | 126.187 | 73.599 | 100% | 39,5 | 6,33 × 10⁻⁷ |
| B | 1,5 | 149.683 | 88.809 | 100% | 53,6 | 6,78 × 10⁻⁷ |
| C | 1,2 | 185.596 | 112.676 | 100% | 68,3 | 6,74 × 10⁻⁷ |

Tamanho efetivamente medido, em mm. Em cada região toma-se a mediana do comprimento médio das seis arestas de vértice dos tetraedros. Na placa são usados os elementos dos balanços centrais com centro a até 2 mm do corte original e nos 3 mm superiores. A amostra da coluna fica acima de z = 225 mm, e a do bloco abaixo de z = −130 mm.

| Malha | Sólido do filete central NA2 | Placa junto às raízes centrais | Mesa no alto da coluna | Bloco em profundidade |
|---|---:|---:|---:|---:|
| A | 2,23 | 2,90 | 7,51 | 36,21 |
| B | 1,86 | 2,46 | 7,15 | 35,39 |
| C | 1,60 | 1,99 | 7,41 | 36,21 |

A zona da ligação tem tamanho de referência de 3,5 mm em todos os casos. O alvo junto ao filete diminui entre malhas, com transição gradual para a malha circundante. A tabela seguinte mostra a tensão média resultante da garganta de cada cordão do semimodelo. As duas leituras do plano de corte são verificadas. A variação tabulada é a maior entre elas no último refinamento.

| Cordão | Malha A (MPa) | Malha B (MPa) | Malha C (MPa) | Variação |
|---|---:|---:|---:|---:|
| NA1 – placa | 7,18 | 7,25 | 7,47 | 2,94% |
| NA2 – placa | 23,85 | 24,28 | 24,58 | 1,24% |
| NA1 – mesa | 8,74 | 8,88 | 9,05 | 1,89% |
| NA2 – mesa | 29,41 | 30,07 | 30,93 | 2,76% |
| NM2 – placa, lado +x | 10,27 | 10,31 | 10,54 | 2,18% |
| NM2 – placa, lado −x | 8,84 | 8,97 | 9,09 | 1,40% |
| NM4 – placa, lado +x | 24,48 | 24,65 | 24,87 | 0,89% |
| NM4 – placa, lado −x | 20,41 | 20,59 | 20,78 | 0,92% |

### Flexão e torção junto às nervuras centrais

O plano y = 6,25 mm coincide com a borda da nervura. Cada balanço contribui com 50 mm de largura e a seção atravessa os 25 mm da placa. Os valores abaixo usam o limite do lado y decrescente. As variações consideram os dois lados.

| Balanço | Grandeza | Malha A (N·mm/mm) | Malha B (N·mm/mm) | Malha C (N·mm/mm) | Variação |
|---|---|---:|---:|---:|---:|
| x negativo | Flexão | 158,61 | 156,36 | 156,14 | 0,14% |
| x negativo | Torção | 19,92 | 23,28 | 24,55 | 5,17% |
| x positivo | Flexão | -922,18 | -917,91 | -926,07 | 0,88% |
| x positivo | Torção | 150,83 | 166,84 | 146,30 | 12,31% |

### Critério de 5%

| Refinamento | Gargantas dentro do limite | Maior variação na garganta | Momentos da placa dentro do limite | Maior variação nos 22 momentos |
|---|---:|---:|---:|---:|
| A → B | 8/8 | 2,21% | 15/22 | 47,85% |
| B → C | 8/8 | 2,94% | 15/22 | 29,73% |

Cortes físicos que excedem 5% no último refinamento.

| Seção | Grandeza | Variação |
|---|---|---:|
| x = 40 mm, y de 30 a 70 mm | Torção | 29,73% |
| x = −40 mm, y de 0 a 6,25 mm | Torção | 13,49% |
| y = 6,25 mm, x de 40 a 90 mm | Torção | 12,31% |
| x = 40 mm, y de 0 a 6,25 mm | Torção | 8,94% |
| y = 30 mm, x de 30 a 40 mm | Flexão | 7,72% |
| y = 30 mm, x de −40 a −30 mm | Torção | 6,72% |
| y = 6,25 mm, x de −90 a −40 mm | Torção | 5,17% |

A recuperação a partir dos deslocamentos e a recuperação a partir das tensões dos pontos de integração diferiram no máximo 0,0013 MPa nas gargantas e 0,0014 N·mm/mm na torção dos dois cortes de borda. A soma das parcelas de torção por camada recupera o momento do corte completo. O arquivo numérico inclui essas parcelas, os cortes vizinhos e as 19 resultantes de contato de cada malha. No corte do pé do filete em y = 12,25 mm, a integração foi subdividida nas células curvas junto à impressão da porca de nivelamento na face inferior da placa. Os resultados incluem a diferença entre subdivisões sucessivas.

### Reações verticais sobre a placa

Resultados do semimodelo espelhados para o conjunto completo, com z positivo para cima. As reações de contato entre nervura e placa são internas ao conjunto soldado.

| Malha | Graute (kN) | Porcas inferiores (kN) | Arruelas superiores (kN) | Haste no furo (kN) | Soma (kN) |
|---|---:|---:|---:|---:|---:|
| A | 36,854 | 10,748 | -7,601 | 0,000 | 40,000 |
| B | 36,842 | 10,756 | -7,598 | 0,000 | 40,000 |
| C | 36,862 | 10,747 | -7,609 | 0,000 | 40,000 |

No chumbador A4, junto à face inferior da placa, o módulo do momento fletor na malha C foi 9.997,4 N·mm pelo equilíbrio dos contatos e 10.860,7 N·mm pela integração das tensões. A diferença é 863,3 N·mm. O eixo para a redução dos esforços de contato passa pelo centro deslocado da haste.

[Dados e comparações em JSON](BASE_FILETES_GLOBAIS_R06.json)

## Conclusão da verificação

As oito gargantas em T atendem ao limite de variação de 5% nos dois refinamentos consecutivos. Na comparação direta entre as malhas de 2,0 e 1,2 mm, a maior variação foi 4,91%, na junta vertical da NA2 com a mesa. A maior tensão média da série também ocorreu nessa junta e atingiu 30,93 MPa na malha C. A perna de 6 mm foi mantida durante o estudo. O campo de perna segue configurável na versão de desenvolvimento do app.

Nos 22 resultados da placa, 15 atendem no último refinamento. A torção junto à nervura central do balanço positivo passou de 150,83 a 166,84 e depois a 146,30 N·mm/mm. No passo B → C, a parcela do primeiro milímetro sob a face soldada caiu 28,12 N·mm/mm. As demais camadas compensaram parte dessa diferença, que ficou em 20,54 N·mm/mm no corte completo. O maior percentual da placa ocorreu no corte x = 40 mm, de y = 30 a 70 mm, em que a torção passou de 12,78 a 8,98 N·mm/mm. Os cortes suplementares confirmam a forte variação espacial. No encontro da nervura lateral positiva com a mesa, a flexão varia 7,72% no corte original entre B e C. A 1 mm para dentro, varia 2,47%.

A estabilidade demonstrada vale para a tensão média das gargantas e para a geometria sintética ensaiada. A liberação resistente da ligação completa continua pendente. A investigação da placa deve concentrar a discretização através da espessura junto à raiz, com cortes nas mesmas coordenadas. O dimensionamento do detalhe real também exige compatibilizar a arruela superior com os cordões e especificar a preparação e a penetração das juntas de topo laterais. A conferência do chumbador A4 permanece registrada acima.

Foram aprovados 209 testes da placa de base e 8 testes do catálogo em processos independentes, incluindo os ensaios de integração das gargantas, das seções curvas e do carregamento da interface.

## Reprodução

Executar na raiz do repositório, com as dependências de desenvolvimento do adaptador e o CalculiX 2.24. Usar diretórios próprios para B e C, alterando o alvo dos filetes para 1,5 e 1,2 mm, respectivamente. A opção de ensaio para a arruela atua apenas no caso sintético.

```sh
python -m tools.base_cfe.current --case nmv --shear-path anchor_bearing \
  --mesh-factor 1 --joint-size 3.5 --solid-fillet-leg 6 --fillet-size 2 \
  --washer-side 35 --contact-method penalty --normal-penalty 1000000 \
  --executable /caminho/ccx_2.24 --output-dir CASO_A --timeout 14400
python -m tools.base_cfe.global_weld_review CASO_A CASO_B CASO_C --output resultados.json
```

[Submodelos e interface do app na R05](BASE_FILETES_R05.md) · [Modelo e cortes de referência na R04](BASE_REFINAMENTO_LOCAL_R04.md) · [Controles de tamanho local de malha no manual do Ansys](https://ansyshelp.ansys.com/public/Views/Secured/corp/v252/en/wb_msh/ds_Meshing_Sizing.html)
