# Recuperação dos esforços na placa de base enrijecida

Ensaio sintético com placa de 180 × 140 × 25 mm, compressão de 40 kN, momento de 3 kN·m e cortante de 2 kN. As unidades dos momentos de placa são N·mm/mm. O critério numérico do projeto é 5% por grandeza em cada lado da seção. A variação entre duas leituras é o módulo da diferença dividido pelo maior módulo das duas. A etapa 1 continua em verificação.

## Resultado da rodada

A troca do contorno C pelo D na mesma malha local H0 atende a 5% nas onze janelas para fletor e torsor. Ao subdividir as seis janelas críticas, cinco torsores ainda excedem o limite. Na janela 10, com o contorno C, a leitura direta do recorte mais fino chega a 235,51 N·mm/mm. O equilíbrio pelo assento, em uma faixa de 1 mm nesse mesmo recorte, fornece 295,61 N·mm/mm. A diferença é de 20,33%.

Com a montagem superior completa, o recorte mais refinado do A4 fornece 67,548 N de força axial pelos corpos superior e inferior e de 67,545 a 67,552 N pelas tensões transferidas do trecho livre. A integração direta na face da placa fornece 105,65 N. As oito gargantas de filete apresentam variação máxima de 0,53% entre as malhas globais C e D. O modelo com nervuras continua em desenvolvimento.

## Influência do modelo que fornece o contorno

A geometria, as equações de compatibilidade, os contatos e os graus de liberdade do recorte são os mesmos em cada par. Somente os deslocamentos impostos passam a vir de outra solução global. A transferência usa as funções C3D10 do mesmo sólido. Nas superfícies cilíndricas do A4, a comparação respeita o azimute e a altura em cada superfície de contato. As assinaturas no JSON permitem conferir as correspondências dos arquivos de entrada e de saída. A assinatura de comparação normaliza o título histórico, o comando do solucionador linear e o valor de cada deslocamento prescrito. Os nós e os graus de liberdade prescritos entram na assinatura.

| Janela 10, junto à nervura positiva | Margem do recorte | Contorno B | Contorno C | Variação do torsor |
|---|---:|---:|---:|---:|
| Malha original do recorte (H0) | 5 mm | 142,98 | 146,30 | 2,27% |
| Primeira subdivisão (H1) | 5 mm | 180,47 | 183,98 | 1,91% |
| H0 | 8 mm | 145,93 | 146,31 | 0,26% |
| H1 | 8 mm | 187,83 | 188,35 | 0,28% |

A janela 10 é o corte em y = 6,25 mm entre x = 40 e 90 mm. Com margem de 5 mm e H0, a troca B/C produz variação máxima de 0,89% no fletor das onze janelas. Dez torsores atendem a 5% nessa troca. A janela 5, em x = 40 mm entre y = 30 e 70 mm, é a exceção. Nela, H1 produz −0,057 e +2,220 N·mm/mm. A pequena diferença absoluta acompanha uma mudança de sinal. O critério relativo foi mantido. Nas seis janelas reavaliadas em H1, a variação do torsor nas outras cinco ficou entre 0,05% e 3,27%.

Na janela 10, a diferença quadrática média das trações local/global na parte interior do contorno da placa foi de 2,94% para B e 2,15% para C em H1 com margem de 5 mm. Com margem de 8 mm, os valores foram de 4,80% e 2,97%. A amostragem pondera por área os centroides das faces artificiais internas e usa as normais do elemento quadrático. Exclui faces originais e regiões próximas das bordas. O erro quadrático do perfil caracteriza esse contorno. O critério seccional continua aplicado individualmente ao fletor e ao torsor. [Ansys Mechanical APDL, seção 7.2.5](https://ansyshelp.ansys.com/public/Views/Secured/corp/v252/en/ans_adv/Hlp_G_ADV4_2.html).

## Localização da variação na placa

| Janela 10 com contorno C e margem de 5 mm | Fletor | Torsor | Contribuição do milímetro superior para o torsor |
|---|---:|---:|---:|
| H0 | −926,12 | 146,30 | 85,13 |
| H1 | −916,78 | 183,98 | 122,21 |
| Segundo refinamento focalizado (F2) | −909,14 | 213,78 | 150,64 |

O F2 concluiu a carga integral com 327.816 nós e 224.432 tetraedros quadráticos. Do H1 ao F2, a diferença do torsor é de 29,80 N·mm/mm (13,94%). O milímetro em contato com a raiz responde por 28,43 N·mm/mm dessa diferença. A decomposição preserva a seção física e o braço em relação ao plano médio. A soma das seis camadas recupera a integração completa em cada lado.

### Concentração de elementos na raiz

Em um segundo ensaio, concentrei os nós já existentes num raio de 2 mm em torno da raiz, na parte reta da nervura. Mantive a mesma geometria das superfícies de contato, volumes de material, posição do contorno artificial e equações de compatibilidade. A maior movimentação de nó foi 0,2074 mm. O determinante jacobiano permaneceu positivo em todos os elementos afetados. Na malha H1 com essa distribuição, o torsor vale 198,53 N·mm/mm. Na F2 com a mesma distribuição, vale 233,47 N·mm/mm. A diferença de 14,96% confirma a sensibilidade ao refinamento nessa região.

### Conferência por equilíbrio

Para cada componente horizontal, foi integrado o equilíbrio ponderado na espessura, sem força de volume,

$$\int_{\partial V}(z-t/2)\,t_i\,dA=\int_V\sigma_{iz}\,dV.$$

O controle inclui o corte vertical na extremidade interna da faixa, o extremo livre e as ações nas faces superior e inferior. Do lado do assento, o contato é sem atrito. No volume até o plano de simetria, a tração tangencial nesse plano é nula. Do lado do filete, o balanço usa a tração tangencial transmitida pela solda. No corpo da nervura inteira, a força pode ainda ser recuperada pela ação na mesa e pela reação de simetria. Os resultados completos identificam a alternativa usada e a orientação das componentes.

Na janela 10 e no modelo global C, o volume entre a seção e o plano de simetria fornece 329,10 N·mm/mm de torsor. Os modelos A e B fornecem 337,32 e 340,74. Um controle com 1 mm de profundidade, aplicado ao próprio recorte F2, fornece 298,94 do lado do assento e 224,53 do lado soldado. O valor integrado diretamente no mesmo recorte é 213,78. A dispersão entre essas recuperações impede atribuir um único torsor validado à faixa.

Também isolei a porção externa da nervura por cortes a 1, 2, 4, 6 e 8 mm da face da mesa. A esta ação foi acrescentada a contribuição do trecho interno do filete para recompor a mesma seção de placa. Na C, a janela 10 fornece 331,92, 327,02, 320,70, 293,38 e 312,75 N·mm/mm, respectivamente. Na janela 9, os resultados são 57,95, 55,79, 53,55, 44,32 e 52,78 N·mm/mm, ante 53,71 pelo lado do assento. O corte a 6 mm coincide com o término da perna do filete vertical. Todos os cinco cortes entram no registro.

## Chumbador A4

A comparação usa a mesma seção junto à face inferior da placa. O equilíbrio considera as forças de contato e reduz os momentos ao eixo deslocado da haste. No recorte de raio 17 mm, margem vertical de 14 mm, H1 e contorno B, a flexão integrada vale 9,963 kN·mm e a flexão por equilíbrio vale 9,538 kN·mm, diferença de 4,27%. A cortante integrada vale 2,149 kN e a de equilíbrio, 2,225 kN. A força axial integrada é de 88,45 N e a de equilíbrio é de 43,35 N. Com contorno C e o mesmo recorte, a axial é de 85,52 e 40,51 N, respectivamente. A flexão e a cortante próximas em módulo ainda deixam a componente axial pendente pelo critério individual.

## Reprodução

Os comandos partem de soluções globais concluídas. B e C identificam as malhas do ensaio R06. Os valores de penalidade, as propriedades elásticas, os contatos e o executável devem corresponder aos registros.

```sh
python -m tools.base_cfe.section_patch C faixa_B --boundary-parent B --window 10 --radius 5 --height 5 --level 1 --executable /caminho/ccx
python -m tools.base_cfe.section_patch C faixa_F2 --window 10 --radius 5 --height 5 --level 2 --focused --linear-solver 'ITERATIVE CHOLESKY' --executable /caminho/ccx
python -m tools.base_cfe.section_patch C faixa_graduada --window 10 --radius 5 --height 5 --level 2 --focused --root-grading 0.70 --linear-solver 'ITERATIVE CHOLESKY' --executable /caminho/ccx
python -m tools.base_cfe.cut_boundary_profile faixa_B B --output contorno.json
python -m tools.base_cfe.plate_layers faixa_F2 --output camadas.json
python -m tools.base_cfe.strip_balance faixa_F2 --depth 1 --output equilibrio_local.json
python -m tools.base_cfe.strip_balance C --global-window 10 --depth 6.25 --output equilibrio_assento.json
python -m tools.base_cfe.strip_balance C --global-window 10 --depth 6 --output equilibrio_filete.json
```

[Resultados numéricos por janela, contorno, lado e corpo livre](BASE_CONTORNOS_R08.json).

## Comparações adicionais da R08

![Torsor por tamanho de elemento e contribuição de cada camada](BASE_TORSOR_R08.svg)

O terceiro refinamento mantém o contorno C a 5 mm. Partindo da malha H1, os tetraedros nas faixas de 2 e 0,45 mm em torno da raiz recebem subdivisões sucessivas. As equações dos nós de transição são reduzidas aos graus de liberdade independentes. A conferência geométrica reproduziu as 58.448 células, os três pares de contato e os 13.162 nós de contorno do H1 original antes da subdivisão. O maior desvio medido na geometria e nos deslocamentos prescritos foi zero. O novo recorte concluiu com 506.916 nós e 340.037 elementos. A primeira tentativa, interrompida por falta de recursos durante a execução simultânea de dois recortes, foi excluída. O mesmo arquivo de entrada foi resolvido em seguida e suas reações foram conferidas.

| Mediana da aresta média na região da raiz (mm) | Torsor pelo corte direto | Equilíbrio pelo assento, faixa de 1 mm | Equilíbrio pelo filete, faixa de 1 mm |
|---:|---:|---:|---:|
| 1,95 | 146,30 | 314,88 | 167,64 |
| 0,93 | 183,98 | 305,38 | 201,40 |
| 0,45 | 213,78 | 298,94 | 224,53 |
| 0,22 | 235,51 | 295,61 | 243,24 |

As estatísticas de aresta consideram as células que interceptam a caixa x = 45 a 85 mm, y = 5,80 a 6,70 mm e z = 24,55 a 25 mm. No terceiro refinamento, a menor aresta de vértice nessa caixa mede 0,119 mm.

A sequência que parte do mesmo H1 e subdivide primeiro apenas a faixa de 2 mm dá 213,70 N·mm/mm. Ao subdividir também a faixa de 0,45 mm, dá 235,51 N·mm/mm, variação de 9,26%.

### Resultantes da nervura obtidas por equilíbrio distribuído

Na faixa do lado soldado, o equilíbrio do conjunto nervura e filete foi integrado sobre todas as posições entre a face da mesa e uma distância L. A integração das seções transversais equivale à integral de volume das tensões na nervura e no filete. A parte do pé do filete entre esses planos recebe peso linear decrescente. A reação de simetria usa os graus de liberdade da própria nervura e peso crescente até a unidade. O cálculo confirma que os nós que fornecem essa reação pertencem exclusivamente à nervura. Foram considerados L = 2, 4, 6 e 8 mm. Todos reconstituem o esforço na mesma seção da placa, y = 6,25 mm.

| Malha | Janela | Torsor pelo assento até a simetria | Torsor pelo lado soldado, faixa dos quatro L | Maior diferença entre os dois lados | Maior diferença no fletor |
|---|---:|---:|---:|---:|---:|
| A | 9 | 56,02 | 56,32 a 56,87 | 1,49% | 8,91% |
| A | 10 | 337,32 | 330,95 a 339,41 | 1,89% | 3,77% |
| B | 9 | 56,33 | 56,14 a 57,59 | 2,20% | 7,95% |
| B | 10 | 340,74 | 332,33 a 341,20 | 2,47% | 3,93% |
| C | 9 | 53,71 | 54,04 a 55,13 | 2,58% | 4,86% |
| C | 10 | 329,10 | 321,48 a 329,93 | 2,32% | 2,68% |
| D | 9 | 53,39 | 53,47 a 54,62 | 2,25% | 2,76% |
| D | 10 | 334,75 | 321,82 a 331,01 | 3,86% | 2,48% |

O equilíbrio pelo assento e o equilíbrio distribuído pelo lado soldado são verificações independentes do valor obtido pela integração direta de tensões na raiz. A concordância dos dois equilíbrios para o torsor e a diferença da leitura direta ficam registradas separadamente.

### Outras faixas da placa

A tabela acompanha as seis janelas em que o torsor excedeu 5% do H0 ao H1 na R07. A margem é de 5 mm, com contorno C. Os valores na tabela são os do lado positivo da seção. O JSON registra também o lado negativo. Nos volumes de 1 mm em ambos os lados, o controle inclui as ações nas duas faces laterais e as trações transferidas pela coluna e pelos filetes. O contato sem atrito fornece a condição tangencial nas áreas de apoio. A geometria de cada faixa passa por conferência de área e volume.

| Janela | Torsor H1 | Segundo refinamento focalizado | Variação | Global C por equilíbrio de 1 mm, lado negativo / positivo |
|---:|---:|---:|---:|---:|
| 0 | 15,04 | 16,10 | 6,61% | 20,28 / 20,20 |
| 3 | 19,29 | 17,12 | 11,25% | 20,49 / 20,68 |
| 4 | -291,75 | -302,76 | 3,64% | -327,50 / -332,33 |
| 5 | 2,22 | -0,88 | 139,56% | 6,80 / -5,40 |
| 9 | 30,75 | 35,28 | 12,84% | 51,51 / 24,99 |
| 10 | 183,98 | 213,78 | 13,94% | 314,88 / 167,64 |

### Refinamento global através da placa

A malha D concluiu os quatro incrementos de carga com 191.234 nós, 118.142 elementos e 19 pares de contato. O alvo de malha através da placa passou de 3,5 para 2,75 mm e a malha distante foi engrossada. Na faixa de espessura intermediária (z de 8 a 17 mm), a mediana da aresta média passou de 4,78 para 3,74 mm. No trecho distante do pilar, ela passou de 7,41 para 13,45 mm. Junto ao filete central, ambas ficaram em 1,60 mm. As alterações simultâneas de malha local e distante devem ser consideradas ao interpretar a comparação C/D.

| Janela 10, mesma discretização do recorte | Margem | Contorno C | Contorno D | Variação do torsor |
|---|---:|---:|---:|---:|
| H0 | 5 mm | 146,30 | 146,39 | 0,06% |
| H1 | 5 mm | 183,98 | 184,10 | 0,06% |
| H1 | 8 mm | 188,35 | 188,60 | 0,13% |

A reprodução da malha D usa os comandos abaixo com o mesmo executável e as dependências do adaptador.

```sh
python -m tools.base_cfe.current --case nmv --shear-path anchor_bearing --mesh-factor 1 --joint-size 2.75 --far-scale 2.5 --solid-fillet-leg 6 --fillet-size 1.2 --washer-side 35 --contact-method penalty --normal-penalty 1000000 --output-dir D
python -m tools.base_cfe.run --mesh-json D/mesh.json --output-dir D --linear-solver 'ITERATIVE CHOLESKY' --contact-method penalty --normal-penalty 1000000 --executable /caminho/ccx --timeout 14400
```

| A4 · recuperação por equilíbrio / integração de tensão | Flexão (kN·mm) | Cortante (kN) | Axial (N) |
|---|---:|---:|---:|
| Global C | 9,997 / 10,848 | 2,313 / 2,172 | 69,339 / 159,130 |
| Global D | 9,998 / 10,859 | 2,311 / 2,171 | 69,286 / 161,160 |
| Recorte H1 com contorno C | 9,514 / 9,939 | 2,221 / 2,145 | 40,505 / 85,517 |
| Recorte H1 com contorno D | 9,516 / 9,942 | 2,223 / 2,147 | 42,347 / 87,506 |


Para reproduzir o refinamento adicional e as onze comparações por equilíbrio:

```sh
python -m tools.base_cfe.section_patch C faixa_refinada --window 10 --radius 5 --height 5 --level 2 --fine-root --linear-solver 'ITERATIVE CHOLESKY' --executable /caminho/ccx
python -m tools.base_cfe.plate_control C --depth 1 --output onze_faixas.json
```

### A4 com a arruela e a porca superiores completas

O novo recorte contém toda a parte superior da haste e conserva a arruela e a porca físicas. A interface no furo e o assento da arruela transmitem as forças à placa. O contorno artificial superior que atravessava a haste foi eliminado. O equilíbrio do corpo inferior usa a reação do trecho inferior da haste e os contatos abaixo da placa. As ações de ambos os corpos são reduzidas ao eixo deslocado na face inferior da placa.

No trecho livre entre z = 25 e 33 mm, a haste atravessa a arruela sem vínculo lateral nem atrito. A ligação à porca começa em z = 33 mm. Cada seção livre deve transmitir a mesma resultante quando referida ao mesmo ponto. Foram integradas as tensões no volume inteiro desse trecho com três distribuições de peso de integral unitária, uniforme, linear crescente e linear decrescente. A cada integral soma-se a ação distribuída do furo sobre a haste para transportar a resultante até a face inferior da placa. Essa ação do furo é comum ao balanço superior e à transferência pelas tensões. O balanço inferior fornece a conferência independente. A integração também confere o volume de aço e a estabilidade da quadratura.

| Malha e recorte | Axial pelo corpo superior / inferior (N) | Axial pelas tensões do trecho livre, faixa dos três pesos (N) | Axial por corte direto na face inferior (N) | Cortante pelo corpo superior (kN) | Flexão pelo corpo superior (kN·mm) |
|---|---:|---:|---:|---:|---:|
| Global A | 69,494 / 69,494 | 69,494 a 69,512 | 132,56 | 2,312 | 10,008 |
| Global B | 69,368 / 69,368 | 69,364 a 69,385 | 111,64 | 2,314 | 10,013 |
| Global C | 69,339 / 69,339 | 69,332 a 69,339 | 159,13 | 2,313 | 9,997 |
| Global D | 69,286 / 69,286 | 69,285 a 69,286 | 161,16 | 2,311 | 9,998 |
| C · H0, raio 23, margem vertical 16 mm | 69,394 / 69,393 | 69,388 a 69,396 | 159,13 | 2,313 | 9,999 |
| C · H1, raio 23, margem vertical 16 mm | 68,517 / 68,517 | 68,519 a 68,519 | 115,51 | 2,256 | 9,669 |
| C · H1, raio 26, margem vertical 20 mm | 68,550 / 68,551 | 68,552 a 68,554 | 115,75 | 2,261 | 9,688 |
| C · H2, raio 23, margem vertical 16 mm | 67,548 / 67,548 | 67,545 a 67,552 | 105,65 | 2,201 | 9,398 |
| C · H1 com trecho livre refinado, raio 23, margem vertical 16 mm | 68,443 / 68,442 | 68,440 a 68,444 | 115,38 | 2,255 | 9,670 |
| D · H0, raio 23, margem vertical 16 mm | 69,340 / 69,341 | 69,339 a 69,352 | 161,25 | 2,311 | 10,000 |
| D · H1, raio 23, margem vertical 16 mm | 68,360 / 68,360 | 68,356 a 68,360 | 117,71 | 2,256 | 9,670 |
| D · H1 com trecho livre refinado, raio 23, margem vertical 16 mm | 68,290 / 68,290 | 68,285 a 68,291 | 117,57 | 2,255 | 9,670 |

Nos casos da tabela, a maior diferença entre a transferência pelos três pesos e o equilíbrio superior foi 0,060% nas componentes Fx, Fy, Fz, Mx e My. A torção em torno do eixo da haste (Mz), próxima de zero, ainda apresenta diferenças relativas superiores a 5%. Os seis valores com sinal constam no JSON. A concordância das resultantes transferidas descreve essa montagem com contato seco sem atrito. A tensão integrada diretamente na seção de contato e os cortes isolados no trecho livre ainda mostram dispersão. A aprovação da ligação continua dependente das demais verificações.

| Malha e recorte com refinamento do trecho livre | Axial transferida pelo corte em z = 27 mm (N) | z = 29 mm (N) | z = 31 mm (N) | Axial de equilíbrio (N) |
|---|---:|---:|---:|---:|
| Global A | 65,30 | 64,63 | 69,77 | 69,49 |
| Global B | 64,95 | 64,32 | 68,55 | 69,37 |
| Global C | 63,33 | 66,07 | 66,34 | 69,34 |
| Global D | 63,32 | 66,02 | 66,32 | 69,29 |
| C · H1 com trecho livre refinado, raio 23, margem vertical 16 mm | 62,45 | 68,84 | 67,68 | 68,44 |
| D · H1 com trecho livre refinado, raio 23, margem vertical 16 mm | 62,16 | 68,63 | 67,63 | 68,29 |

Os três cortes usam a mesma quadratura de 48 pontos radiais e 192 direções com defasagem de meia divisão. A variação com a ordem e a defasagem angular também consta no JSON.

### Compensação na janela 5

Cada valor abaixo é a contribuição do intervalo para o torsor da faixa inteira de 40 mm, em N·mm/mm. A soma conserva a seção de projeto e o sinal.

| Contorno e malha local | y = 30–40 mm | 40–50 mm | 50–60 mm | 60–70 mm | Soma |
|---|---:|---:|---:|---:|---:|
| C · H0 | -30,31 | 10,22 | 13,54 | 15,53 | 8,99 |
| C · H1 | -31,50 | 7,41 | 11,26 | 15,05 | 2,22 |
| C · F2 | -32,16 | 6,14 | 10,63 | 14,51 | -0,88 |
| B · H1 | -32,05 | 6,68 | 10,66 | 14,65 | -0,06 |
| D · H1 | -31,64 | 7,38 | 11,34 | 15,14 | 2,22 |

O primeiro intervalo tem sinal oposto ao dos outros três. A passagem de +2,22 para −0,88 no contorno C é o saldo de parcelas individuais muito maiores. O critério relativo de 5% continua aplicado à seção inteira.

### Reprodução dos controles do A4 e da janela 5

```sh
python -m tools.base_cfe.section_patch C a4_fisico --radius 23 --height 16 --level 1 --focused --full-upper-hardware --refine-free-shank --linear-solver 'ITERATIVE CHOLESKY' --executable /caminho/ccx
python -m tools.base_cfe.rod_transfer a4_fisico --output a4_trecho_livre.json
python -m tools.base_cfe.plate_layers recorte_janela_5 --width-bands 4 --output janela_5.json
```

### Nervura e filete completos no recorte local

A janela é mantida em y = 6,25 mm. O recorte agora abrange a nervura desde a placa até a borda livre superior, o filete contínuo inteiro e o plano de simetria. O gerador confere que nenhum nó da nervura ou do filete recebe deslocamento imposto por um corte artificial. Os nós da simetria que fornecem a reação pertencem apenas à nervura. O assento, a ligação à mesa e o contato com a placa conservam as condições do modelo global. A extensão do domínio inclui todos os elementos que tocam a caixa física de controle, inclusive nas regiões de malha maior.

| Fonte, malha local e janela | Nós | Corte direto | Pelo assento até a simetria | Pelo equilíbrio do lado soldado (L de 2 a 8 mm) | Maior diferença entre equilíbrios | Diferença corte direto / assento |
|---|---:|---:|---:|---:|---:|---:|
| C · H0 · janela 10 | 30479 | 146,31 | 329,06 | 321,47 a 329,93 | 2,31% | 55,54% |
| C · H1 · janela 10 | 62978 | 189,60 | 321,70 | 318,67 a 324,90 | 0,98% | 41,06% |
| C · H0 · janela 9 | 30745 | 24,55 | 53,71 | 54,04 a 55,13 | 2,58% | 54,29% |
| C · H1 · janela 9 | 63920 | 31,89 | 52,56 | 53,15 a 54,01 | 2,68% | 39,33% |
| D · H1 · janela 10 | 65733 | 194,47 | 328,07 | 319,45 a 325,95 | 2,63% | 40,72% |
| D · H1 · janela 9 | 66639 | 32,75 | 52,28 | 52,53 a 53,45 | 2,19% | 37,36% |

Cada controle reconstrói o torsor na mesma seção, em N·mm/mm. A aceitação da faixa exige respeitar o critério local por grandeza e por lado. O relatório JSON inclui a flexão, as duas leituras do corte e as forças de contato.

```sh
python -m tools.base_cfe.section_patch C nervura --window 10 --radius 9 --height 8 --level 1 --focused --complete-web-rib --linear-solver 'ITERATIVE CHOLESKY' --executable /caminho/ccx
python -m tools.base_cfe.strip_balance nervura --depth 6.25 --output controle_assento.json
python -m tools.base_cfe.strip_balance nervura --depth 6 --output controle_soldado.json
```

### Quadro de aceitação numérica

O limite de 5% é avaliado separadamente para o momento fletor e o torsor em ambos os lados de cada faixa. Uma janela conta como atendida somente se os dois lados respeitarem o limite para a grandeza indicada. Todas as contagens abaixo referem-se ao mesmo caso de ensaio.

| Comparação | Janelas comparadas | Fletor dentro de 5% | Torsor dentro de 5% | Janelas que excedem no torsor |
|---|---:|---:|---:|---|
| Troca do contorno C/B, recorte H0 idêntico e margem de 5 mm | 11 | 11 | 10 | 5 |
| Troca do contorno C/B, recorte H1 idêntico e margem de 5 mm | 7 | 7 | 6 | 5 |
| Troca do contorno C/D, recorte H0 idêntico e margem de 5 mm | 11 | 11 | 11 | Nenhuma |
| Troca do contorno C/D, recorte H1 idêntico e margem de 5 mm | 4 | 4 | 4 | Nenhuma |
| H1 para F2 com contorno C, seis janelas críticas | 6 | 6 | 1 | 0, 3, 5, 9, 10 |
| C/D, integração direta nas malhas globais | 11 | 10 | 9 | 5, 9 |

O acordo entre contornos mede a influência dos deslocamentos impostos. A variação por refinamento e a conferência entre corpos livres medem aspectos diferentes da recuperação das resultantes. A etapa 1 permanece aberta enquanto houver excedências nas grandezas de projeto.

Na janela 6, o fletor integrado diretamente nas malhas globais passou de 300,70 para 317,73 N·mm/mm (5,36%) de C para D. Na mesma malha local H1, os contornos B, C e D produziram 310,80, 313,68 e 314,15 N·mm/mm. A variação C/D nesse ensaio é de 0,15%.

### Contorno a 8 mm junto à porca inferior

O recorte da janela 10 com margem de 8 mm intercepta a superfície cilíndrica entre o grout e a porca inferior do A4. A malha D exigiu mapear os nós dessa superfície pela altura e pelo azimute na face quadrática do mesmo material. Foram associados 84 valores de contorno do recorte a superfícies cilíndricas. A maior correção de posição para interpolação foi de 0,000016 mm. Cada comparação conserva os nós, graus de liberdade, contatos e demais condições do recorte.

Na repetição com contorno B e a mesma regra de transferência, o torsor foi 187,83 N·mm/mm. O registro original com B foi 187,83 N·mm/mm.

```sh
python -m tools.base_cfe.section_patch C recorte_D --boundary-parent D --match-cylinder-traces --window 10 --radius 8 --height 8 --level 1 --linear-solver 'ITERATIVE CHOLESKY' --executable /caminho/ccx
```

### Gargantas das oito soldas em T

Com perna de 6 mm no ensaio, a comparação C/D das 16 leituras (oito gargantas, ambos os lados) apresentou variação máxima de 0,53% em W_NA1_M/placa no lado positivo. A maior tensão média na D foi 30,97 MPa. O JSON contém as 16 leituras de cada malha.

### Geometria dos cortes e condição de fechamento

Nas malhas C e D, nenhuma das onze seções coincide com uma face completa de elemento da placa no lado positivo. A auditoria compara a posição dos seis nós da face quadrática com o plano e verifica que a faixa tem interseção de largura positiva. As seções físicas estão cobertas pela integral sobre elementos atravessados pelo plano. Uma recuperação independente por forças nodais na própria interface requer uma discretização da placa com faces coincidentes nas seções de controle. O ensaio correspondente deve conservar a continuidade da placa, os contatos e a seção de projeto, e confrontar o trabalho das forças nodais com os equilíbrios já medidos. A etapa permanece em verificação até essa recuperação demonstrar estabilidade nas janelas pendentes.
