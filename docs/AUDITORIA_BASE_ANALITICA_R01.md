# Placa de base W com duas chapas laterais contínuas

**Revisão de desenvolvimento · 03/12/2026**

A revisão (1) permite programar e verificar o equilíbrio de uma placa globalmente rígida, a interação de tração e corte no aço das hastes e as solicitações nas raízes das abas externas sob as hipóteses de faixas. O conjunto enrijecido em flexão oblíqua ainda precisa de dimensionamento local e de comparação independente para seu domínio de aplicação.

A rotina inicial incluía duas, quatro ou seis nervuras individuais. A geometria principal da revisão (1) tem duas chapas contínuas paralelas à alma do W, prolongadas além das duas mesas. As seções sobre nervuras individuais e seus exemplos continuam úteis apenas para aquelas outras geometrias.

## Cobertura da versão funcional

| Parte | Cálculo disponível | Alcance |
|---|---|---|
| Equilíbrio vertical | N com ambos os sinais e Mx*, My* simultâneos. O cálculo recorta o polígono comprimido e integra a pressão linear sobre a área ativa. | Placa e topo dos apoios em movimento de plano rígido. As rigidezes informadas controlam a distribuição. |
| Montagem e graute curado | Apoio exclusivo em porcas, graute com porcas ajustadas ou reprodução do exemplo de área bruta. | Porcas como molas unilaterais, folga vertical inicial zero. No modo conjunto o quadrado equivalente de cada porca, incluindo seu furo, sai da área do graute. A condição real requer rigidez e projeção justificadas. |
| Corte | Vx e Vy atuam juntos e a torção Mz acrescenta parcelas a cada haste. O índice combina a tração e o corte da mesma haste. | Hastes idênticas em duas fileiras simétricas, 4/6/8 unidades, sem atrito, com contato horizontal inicial e igual rigidez lateral. As ações são informadas na cota de reação adotada na face inferior. |
| Verificações adicionais | Comparação de qmax com pressão resistente informada e estimativa elástica de flexão do núcleo da haste, incluindo esforço axial e corte. | Exigem qRd, diâmetro de raiz da rosca, fy e braço até a restrição lateral efetiva. O consultante deve caracterizar o braço para a fase e para o levantamento calculado. |
| Laterais | V, M e tensão nominal de flexão nas quatro raízes externas. A repartição distingue as duas linhas em x. | São duas linhas simples contínuas até a borda em y. As forças de hastes e porcas são concentradas para essas resultantes. A verificação da seção útil da raiz cobre apenas flexão no plano. |

## Confronto numérico

Para o exemplo da revisão (1), B × L = 320 × 480 mm, duas fileiras em x = ±120 mm, extremos em y = ±200 mm, kc = 20 N/mm³ e ki = 100.000 N/mm por haste. Nos seis casos abaixo, Mx* = 44 e My* = 12 kN·m, Vx = 48 e Vy = −36 kN. Foi usada a área bruta do exemplo, com compressão vertical exclusivamente pelo graute.

| N (kN) | Hastes | Contato (%) | qmax (MPa) | Tmax (kN) | I máximo no aço da haste |
|---:|---:|---:|---:|---:|---:|
| +84 | 4 | 36,36 | 8,377 | 51,789 | 0,824 |
| +84 | 6 | 39,09 | 7,853 | 45,568 | 0,587 |
| +84 | 8 | 41,81 | 7,486 | 39,790 | 0,434 |
| −84 | 4 | 18,03 | 8,385 | 94,396 | 2,377 |
| −84 | 6 | 23,61 | 7,691 | 76,590 | 1,531 |
| −84 | 8 | 26,96 | 6,989 | 63,359 | 1,040 |

As seis linhas reproduzem o §17.1 ao arredondamento publicado. O §17, em flexão uniaxial, usa fileiras em **y**. O §17.1 usa fileiras em **x**. Com seis e oito hastes, trocar a orientação muda os braços das forças. A interface solicita a orientação.

Com N = +84 kN e seis hastes, a lateral em x = +79 mm recebe 94,450 kN na aba +y. A outra lateral recebe 38,121 kN. A primeira leva 71,25% do total de 132,571 kN. O momento de 5,525 kN·m produz tensão de 230,2 MPa na raiz de 10 × 120 mm. Para fy = 250 MPa e γa1 = 1,10, o limite é 227,27 MPa. O índice local é 1,013. Nesta combinação a haste de maior interação tem índice 0,587.

A implementação também foi confrontada com a solução fechada de contato integral, com a distribuição elástica do grupo em levantamento integral e com a solução em compressão centrada compartilhada entre porcas e graute. Uma quadratura independente por pontos médios conferiu força e os dois momentos nos modelos com e sem porcas. São verificações do modelo matemático.

## Sensibilidade do exemplo à rigidez de apoio

Mantidos ki = 100.000 N/mm, N = +84 kN, seis hastes e os demais dados do §17.1, variar somente kc produz os resultados abaixo. Os três valores de kc são de estudo.

| kc (N/mm³) | Contato (%) | qmax (MPa) | Tmax (kN) | Índice de flexão na raiz |
|---:|---:|---:|---:|---:|
| 10 | 48,64 | 6,351 | 53,800 | 0,852 |
| 20 | 39,09 | 7,853 | 45,568 | 1,013 |
| 40 | 30,72 | 10,085 | 39,186 | 1,234 |

O aumento da rigidez do apoio elevou a pressão e a solicitação da raiz enquanto reduziu a tração máxima. Para uma base real, caracterizar kc, a rigidez axial da ancoragem e a rigidez da montagem sobre porcas. Havendo intervalos plausíveis, verificar as grandezas governantes em cada estado de contato. Se cargas de montagem já atuam quando o graute endurece e as porcas permanecem carregadas, é necessário transportar a deformação ou a reação inicial para a fase seguinte. Os três modos atuais representam estados independentes com apoios inicialmente ajustados.

## Pontos em aberto para concluir o dimensionamento

| Tema | Informação ou desenvolvimento necessário | Conferência para encerrar |
|---|---|---|
| Flexibilidade da placa, painéis internos e alavanca | Espessura da placa, geometria real do W, comprimentos das laterais e soldas, contorno dos furos e áreas de contato das porcas/arruelas. Completar a compatibilidade entre placa, alma, mesas e laterais. O apêndice A fornece energia e contato unilateral. | Usar as mesmas reações para haste, placa e soldas e fechar N, Mx e My. Confrontar as solicitações da solução flexível com a hipótese de placa rígida, documentar estabilidade em ordem de aproximação e áreas de pressão e verificar as tensões nominais de placa. |
| Chapas laterais, soldas e W receptor | Altura e contorno ao longo do chanfro, trechos retos, espessuras, bordas contidas, juntas e áreas resistentes. Indicar em quais interfaces se executa a penetração total. Para filetes, informar perna e comprimento por interface. | Verificar seções ao longo de cada lateral, flexão fora do plano, corte e instabilidade. Extrair esforços da junta real e conferir o metal-base do W junto às mesas e à alma. |
| Chumbadores e caminho do corte | Diâmetro nominal, furo real, rosca, porca/arruela, comprimento deformável, espessura de graute, altura livre e embutimento. Conferir o engajamento físico dos chumbadores em cada direção e a classe dos furos. | Conferir parede dos furos, seção líquida, rasgamento, punção e flexão da arruela. Verificar compressão e estabilidade da haste e a ancoragem. A hipótese de contato inicial no modelo é independente da dimensão do furo executado. |
| Bloco, graute e fundação | Dimensões, fck e resistência de graute, bordas, tipo e profundidade de ancoragem, espessura do bloco, condição de fissuração e armadura efetiva. A rota por chave pede ainda orientação, seção e embutimento útil. | Conferir ruptura do grupo e bordas sob N/V, arrancamento e transferência à armadura/fundação. O escopo metálico pode ter resultado individual com a parcela civil identificada separadamente. |
| Engaste do pórtico em serviço | Combinações de ELS e rigidez das partes incluídas na fronteira da ligação, inclusive bloco e solo quando aplicável. | Obter as rotações e rigidezes nos dois eixos e confrontar com a vinculação usada no modelo estrutural. |

O próximo caso de referência deve usar o detalhe real das duas chapas. A sequência analítica é reproduzir o Exemplo 5 do SCI com as mesmas hipóteses do guia, confrontar o painel e as reações de linha com uma solução independente e completar a compatibilidade biaxial. O Rayleigh–Ritz do apêndice A admite funções contínuas por peça e integração sem malha de elementos finitos. A aproximação de ordem finita requer convergência das forças, momentos e rotações relevantes. Uma outra formulação analítica ou resultados experimentais publicados compatíveis podem servir ao confronto.

## Base documental

- ABNT NBR 8800:2024 e Errata 1:2025. Os itens 6.7.1.1 e 6.7.1.3 delimitam o caso prescritivo e remetem as outras configurações ao item 6.1.1.3. Os itens 6.3.3.3 e 6.3.6 tratam do uso de furos no modelo de ligação por contato. Os itens 6.7.2.3 a 6.7.2.5 distinguem os dispositivos de transferência de cortante, incluindo arruela especial soldada com furo padrão. A penetração total na junta de aço exige as verificações aplicáveis do item 6.2 e de seu metal-base.
- SCI P122, Exemplo 5, figuras 51–56, pp. 137–147. O caso é simétrico, com 425 kN de compressão, 290 kN·m em um eixo e duas chapas laterais. A solicitação publicada na raiz é 58,4 kN·m por lateral. O exemplo dá uma referência externa para a geometria e para esse carregamento. [Exemplo de base enrijecida](https://civiltechnocrats.wordpress.com/wp-content/uploads/2013/11/28430301-worked-examples-for-the-design-of-steel-structures-euro-code.pdf#page=143)
- Rotinas analíticas fornecidas pelo projetista, versão inicial e revisão (1), em especial §§5–13, 15, 17 e apêndice A da revisão (1). Os resultados acima identificam os exemplos do roteiro separadamente do caso publicado pelo SCI.

## Execução

Abrir `preview/placa_base_analitica.html` no navegador, inclusive offline. No ambiente do repositório, `streamlit run preview_base_fixed.py` abre o mesmo módulo como opção inicial. Rodar `node --test tests/base_analitica.test.cjs` para conferir os cálculos.
