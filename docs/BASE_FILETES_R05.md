# Filetes contínuos das nervuras da placa de base

A revisão R05 adota dois filetes contínuos de pernas iguais de 6 mm no caso sintético R04. Na entrada da placa de base, a perna é escolhida pelo usuário e um projeto anterior sem esse dado abre com o campo em branco. O valor é comum às juntas em T das nervuras com a placa e das nervuras centrais com as mesas. O encontro coplanar de cada nervura lateral com a mesa exige o detalhe da junta de topo.

## Esforços na garganta dos filetes

Com perna de 6 mm, cada cordão tem garganta geométrica de 4,243 mm. A transformação dos esforços do modelo global R04 em solicitações no grupo de linhas considera dois cordões, um de cada lado da nervura. O comprimento é o disponível no caso sintético, 50 mm na base da nervura central e 40 mm nas demais juntas em T. A tabela mostra o máximo em um cordão da malha B, pelo equilíbrio da nervura e pela integração direta das tensões. No grupo vertical da nervura NA2, ambos os máximos ocorrem na extremidade superior, a 65 mm da face inferior da placa.

| Nervura e peça receptora | Esforço linear por equilíbrio / direto (N/mm) | Tensão na garganta por equilíbrio / direta (MPa) |
|---|---:|---:|
| NA1 com a placa | 48,3 / 50,6 | 11,39 / 11,92 |
| NA1 com a mesa da coluna | 100,6 / 108,6 | 23,70 / 25,60 |
| NA2 com a placa | 174,0 / 183,3 | 41,01 / 43,21 |
| NA2 com a mesa da coluna | 388,0 / 409,8 | 91,46 / 96,59 |
| NM2 com a placa | 82,5 / 87,7 | 19,45 / 20,67 |
| NM1 com a placa | 82,5 / 87,7 | 19,45 / 20,67 |
| NM4 com a placa | 200,6 / 213,1 | 47,28 / 50,23 |
| NM3 com a placa | 200,6 / 213,1 | 47,28 / 50,23 |

## Cordões sólidos junto à placa

Foram recortados os dois balanços de 50 mm junto às nervuras centrais da coluna, um de cada lado do eixo x. O modelo global B fornece os deslocamentos nas faces de corte. A placa conserva os 25 mm de espessura. A face inferior recebe os deslocamentos globais decorrentes do contato com graute e porcas. Na face de simetria impõe-se deslocamento transversal nulo. As superfícies externas livres, inclusive a face externa em x, permanecem livres de tração. A rigidez local modificada pelo filete atua no submodelo. O efeito dessa alteração sobre a distribuição global de reações requer um novo modelo global.

Cada submodelo soldado inclui um filete triangular, espelhado para formar o par. A superfície inferior da nervura pode comprimir a placa ou abrir. O contato é sem atrito, com penalidade normal de 1.000.000 N/mm³. A garganta é a seção diagonal entre raiz e face do filete, com área geométrica de 212,13 mm² por cordão. As tensões são integradas nessa seção dos tetraedros quadráticos. Define-se tensão média resultante pelo módulo da força integrada dividido pela área. O máximo de borda do grupo de linhas e a média na seção de garganta do sólido correspondem a locais e operações diferentes.

A face lateral de corte padrão está em y = 18 mm e o recorte da nervura termina 12 mm acima da placa. No controle de extensão, essas distâncias aumentam para 20 e 18 mm. A face na extremidade da mesa e a face inferior da placa conservam os deslocamentos impostos. O controle sem filete usa união perfeita na área de apoio para reproduzir a hipótese da R04.

| Balanço | Perna (mm) | Alvo de malha (mm) | Extensão | Flexão na borda (N·mm/mm) | Torção na borda (N·mm/mm) | Tensão média na garganta (MPa) | Compressão sob meia nervura (kN) |
|---|---:|---:|---|---:|---:|---:|---:|
| x negativo | 0 | 2,0 | padrão | 334,49 | -110,04 | — | — |
| x positivo | 0 | 2,0 | padrão | -1369,33 | -522,51 | — | — |
| x negativo | 6 | 2,0 | padrão | 249,87 | 9,52 | 7,16 | 0,000 |
| x positivo | 6 | 2,0 | padrão | -1103,20 | 90,58 | 28,08 | 4,786 |
| x negativo | 6 | 1,5 | padrão | 252,48 | 10,34 | 7,29 | 0,000 |
| x positivo | 6 | 1,5 | padrão | -1094,08 | 105,42 | 28,50 | 4,824 |
| x negativo | 6 | 1,2 | padrão | 249,41 | 12,55 | 7,34 | 0,000 |
| x positivo | 6 | 1,2 | padrão | -1085,77 | 135,45 | 28,68 | 4,843 |
| x negativo | 6 | 2,0 | ampliada | 249,89 | 2,03 | 7,10 | 0,000 |
| x positivo | 6 | 2,0 | ampliada | -1087,31 | 64,89 | 27,24 | 4,551 |

O corte tabulado coincide com y = 6,25 mm, junto à lateral da nervura. Os resultados completos incluem também o pé do filete em y = 12,25 mm e as seções vizinhas. A geometria adota pé de solda vivo e sem raio especificado. O estudo utiliza forças e momentos integrados em seções, sem tomar a tensão pontual nessa aresta como resistência.

| Comparação | Balanço | Variação da flexão | Variação da torção | Variação da tensão média da garganta |
|---|---|---:|---:|---:|
| Malhas de 2,0 e 1,5 mm | x negativo | 1,03% | 7,93% | 1,84% |
| Malhas de 2,0 e 1,5 mm | x positivo | 0,83% | 14,08% | 1,48% |
| Malhas de 1,5 e 1,2 mm | x negativo | 1,21% | 17,59% | 0,60% |
| Malhas de 1,5 e 1,2 mm | x positivo | 0,76% | 22,17% | 0,62% |
| Recorte padrão e ampliado, malha de 2,0 mm | x negativo | 0,00% | 78,73% | 0,75% |
| Recorte padrão e ampliado, malha de 2,0 mm | x positivo | 1,44% | 28,36% | 2,99% |

Os dez submodelos atingiram 100% dos deslocamentos aplicados. O maior resíduo normalizado de equilíbrio das reações foi 4.98e-08. Nas duas malhas mais finas a maior variação dos quatro momentos na borda foi 22,17%. Ao ampliar o domínio, a torção local ainda mostrou sensibilidade aos contornos impostos. No balanço positivo, ao refinar de 1,5 para 1,2 mm, a torção passou de +105,42 para +135,45 N·mm/mm. No mesmo refinamento, a flexão variou no máximo 1,21% e a tensão média resultante na garganta variou no máximo 0,62% entre os dois balanços. O critério de 5% continua excedido pela torção. Uma análise global que inclua os filetes poderá conferir a redistribuição de esforços e o efeito das condições de contorno do recorte. A aprovação resistente do conjunto permanece pendente.

## Aplicação no app

A tela da placa de base abre pelo catálogo. Ao selecionar nervuras de alma, de mesa ou ambas, a seção Enrijecedores da base mostra o campo de perna em milímetros. O campo aceita valores decimais, calcula a garganta de cada cordão e acompanha o salvamento do projeto em JSON. Na aba de enrijecedores, o desenho identifica a perna selecionada. As memórias completa e resumida registram a perna e a garganta. A mudança de valor invalida o documento anterior para que a próxima exportação use a escolha atual. Foram executados 203 testes da placa de base e 8 testes do catálogo, incluindo o fluxo com perna de 8 mm e garganta de 5,66 mm.

## Reprodução

A partir de uma solução completa da malha B registrada na R04, o comando abaixo gera a malha e calcula o submodelo de um dos balanços. O diretório de saída deve ser novo para aquela solução. Para a outra nervura, usar --side -1. Usar --leg 0 para o controle solidário e --width 20 --height 18 para o controle de extensão. A opção --library-dir pode apontar para as bibliotecas do executável. Omitindo --leg, o submodelo lê a perna do projeto quando ela tiver sido preenchida.

```sh
python -m tools.base_cfe.rib_weld_submodel CASO_B CASO_LOCAL --executable /caminho/ccx_2.24 --side 1 --leg 6 --size 1.5
```

[Resultados numéricos R05](BASE_FILETES_R05.json) · [Modelo global R04](BASE_REFINAMENTO_LOCAL_R04.md) · [Manual do Ansys sobre submodelagem e contornos de corte](https://ansyshelp.ansys.com/public/Views/Secured/corp/v252/en/ans_adv/Hlp_G_ADV4_2.html)
