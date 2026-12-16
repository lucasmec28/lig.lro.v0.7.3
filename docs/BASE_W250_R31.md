# Base W 250 × 44,8 sem enrijecedores • R31

A R31 faz a leitura dos resultados da [R30](BASE_W250_R30.md). Conserva as forças do MEF, o controle elástico da raiz, o corte por fileira e os índices de resistência. O quadro inicial, a seção de pressão e grupos, as duas memórias Word, o Markdown e o JSON distinguem a conferência numérica, a hipótese construtiva e os excessos.

## Como usar

1. No catálogo, abra a base W sem enrijecedores com flexão biaxial. O formulário inicia com os cinco esforços zerados. Informe as ações de cálculo no plano médio da placa. N positivo comprime. Mx atua no eixo forte, paralelo às mesas.
2. Ajuste a espessura, os filetes, a bitola e o embutimento. O exemplo Mx15 fornece apenas as dimensões iniciais. A bitola define a planta da chapa, as posições dos quatro chumbadores, os furos, as arruelas e a camada de graute. Edite o fuste e os materiais na lateral. O app mostra a planta mínima para acomodar a projeção a 45° e os limites de referência antes do cálculo.
3. Marque a opção de arruelas soldadas somente se corresponder ao detalhe. Confira a planta, o corte, a locação no fuste e a arruela. Cada vista tem escala própria. As porcas são esquemáticas.
4. Clique em **Resolver pelo MEF**. Os avisos de interferência permitem calcular. Ações nulas, entradas inválidas e geometria fora do domínio, como chapa sem apoio integral ou porca fora do fuste, impedem uma solução válida. Os controles resistentes continuam ativos quando há avisos.
5. Confira a envoltória, os mapas, as condições pendentes e os documentos. As duas memórias Word incorporam a mesma prancha e os mesmos alertas. O JSON de resultados inclui o campo `interferencias`. Para consultar casos anteriores, use **Casos calculados e apoio de referência** no painel lateral. O seletor da R03 foi retirado.

## Como interpretar

| Situação | Uso na R31 |
|---|---|
| Filetes sem corte externo | A folga não condiciona esta combinação. Verificar as quatro rigidezes e os componentes. |
| Corte com arruelas soltas | Triagem. Justificar separadamente o mecanismo de transferência após a acomodação ou mudar o detalhe. |
| Corte com arruelas superiores soldadas | V/4 é condicional. Exige quatro arruelas idênticas ajustadas e centradas, tolerâncias compatíveis com a mobilização conjunta e soldagem perimetral à placa em obra depois do ajuste. A haste não é soldada à arruela. |
| Campo anterior ao caminho de corte ou só apoio rígido | Referência parcial. Editar uma cópia e refazer a solução com o detalhe e o apoio deformável. |
| Penetração total nas mesas ou no perfil inteiro | Experimental. A verificação da seção não encerra o controle local da junta. |
| fck maior que 50 MPa | Estudo fora da faixa de concreto considerada para a referência brasileira. |

No registro de montagem, identificar o desenho e sua revisão e confirmar os itens conferidos pelo projetista. O registro é opcional para analisar e exportar. A chave do formulário muda com projeto, combinação, geometria, apoio, arruela ou filete. Confirmar a montagem não modifica nenhuma demanda ou resistência. Um excesso nas hastes, arruelas ou transferência prevalece sobre a declaração. O furo da arruela é conferido com o corte atuante, inclusive nas fileiras alternativas. A solda deve desenvolver a resistência plena da haste ao corte. Conferir também a diferença entre a capacidade do furo e a da haste antes de adotar o detalhe.

As verificações são locais, estáticas, sem torção e sem crédito de atrito ou armadura na combinação principal. A transferência do perfil é integral pelas soldas, sem redistribuição plástica. São mantidas as limitações da [arruela da R29](ARRUELA_W250_R29.md). Os chumbadores ASTM F1554 Gr. 55 e o carregamento biaxial exigem justificativa como método alternativo, conforme ABNT NBR 8800:2024 com Errata 1:2025, 6.1.1.3 e 6.7.1.1. Não extrapolar a Tabela 18 para esse material. A conferência numérica não demonstra a montagem, a rigidez global do engaste ou a resistência integral do fuste, da fundação e do solo. A moldura verde identifica o escopo local conferido. Cada combinação recebe seu próprio resultado, inclusive quando há solicitação superior à resistência ou condições de montagem a comprovar.

## Proximidade da troca de fileira

Com arruelas soldadas e corte, a prévia usa a mesma regra geométrica do controle adicional por fileira. Quando a diferença absoluta entre a distância à borda na direção da força e o espaçamento das fileiras é de até 5 mm, o app destaca a distância até a troca. Os 5 mm servem exclusivamente para chamar a atenção na interface. A tolerância real deve vir do projeto e da montagem. Se o intervalo possível cruzar o limite, avalie as posições extremas e considere a mais desfavorável. A igualdade seleciona o fundo.

A contraprova usou N = −70 kN, Mx = 14 kN·m, Vy = 16,8 kN, My = Vx = 0, chapa de 44,5 mm, chumbadores D38 e fuste centrado de 800 mm em X. Na passagem de 1.110 para 1.111 mm em Y, a distância à borda passa de 370 a 370,5 mm. A envoltória de Uel passa de 1,056 para 0,946. Trata-se da transição discreta entre duas hipóteses de cálculo. Essa variação não demonstra que 1 mm adicional proporcione ganho físico de resistência. Com arruelas soltas, Uel permaneceu em 0,854 nos dois lados e a combinação continua em triagem.

## Pressão de contato

Para ELU normal, concreto de peso normal, 20 ≤ fck ≤ 50 MPa, idade de pelo menos 28 dias, adota-se a referência de 6.6.5 sem ganho de confinamento, 0,85 fck/1,40. Para fck de 25 MPa resulta 15,179 MPa. Especificar graute expansivo com resistência característica mínima de 2 fck. Confirmar assentamento integral e execução. Conferir também 4.6.3.1, 4.9 e 6.7.1.5.

O pico de pressão elástica sem suavização é um controle adicional do estudo. A norma trata da resistência na área carregada. Um pico acima da referência exige revisão local e não prova por si só ruptura física. Para cada apoio deformável, conferir p = k máx(−dz, 0), áreas, forças e equilíbrio externo. O pico inclui todos os nós. Cada região reúne nós com força tributária superior a 0,0001 N ligados pelas arestas da malha. O resíduo é preservado. As regiões têm numeração independente em cada apoio. A média por região serve para diagnóstico. O apoio rígido isolado não possui pico elástico.

Em 4 k₀ foram repetidas as malhas H e I e duas subdivisões sucessivas junto aos picos da H. Em Mx15, o pico passou de 1,698409 a 1,699462 MPa. Em C1_Mista, de 11,595362 a 11,596705 MPa. As variações são locais e o nó crítico mudou. Não há demonstração de convergência para toda a família.

## Grupos de tração

A referência usa hastes com T acima da tolerância numérica da R30, ou T positiva quando só há resíduos. A tolerância em N é o maior valor entre 0,001 N e 10⁻⁷ Tmáx, com Tmáx em N. O confronto T > 0 mostra a seleção por sinal. A transição examina incluir ou retirar os eixos na faixa de incerteza, preservando as demandas. O valor final inclui a triagem de subconjuntos da R30. Cada interação é calculada dentro de um único apoio. A tabela exibe máximos independentes nas quatro rigidezes, sem misturar componentes de campos diferentes.

| Bt44_5 | Referência | Com transição | Com subconjuntos | Diagnóstico |
|---|---:|---:|---:|---|
| Soldada, 750 × 900 mm | 0,888562 | 1,025872 | 1,095997 | A inclusão de hastes quase sem tração muda o atendimento. |
| Solta, 800 × 950 mm | 0,957352 | 0,963835 | 1,001665 | Só o controle adicional de subconjuntos cruza 1. O valor em k₀ era 0,995677. |
| Soldada, 800 × 950 mm | 0,803789 | 0,921709 | 0,961910 | A ancoragem fica abaixo de 1. Persistem excessos nos filetes e na haste. |

O máximo final permanece como controle de revisão. A mudança provocada por subconjuntos é uma precaução da LRO. Não equivale à reprovação normativa do grupo físico por si só. A tolerância do MEF não é uma folga construtiva.

## Conferência e reprodução

A [campanha](Comparacao_W250_R31.csv) reúne dez casos, duas alternativas de arruela e três plantas centradas de fuste, 750 × 900, 800 × 950 e 850 × 1.000 mm. São 60 séries e 240 avaliações nas quatro rigidezes, com reutilização dos campos. Altura de 900 mm, fck e f′c de 25 MPa, graute de 50 MPa e perna de 6 mm para a solda da arruela. Em 18 séries de Mx15, T1_11_6 e C400_44_11_6 não houve excesso nos controles locais. Todas são sem corte. O rótulo de conferência compara a entrada mecânica, o detalhe e o fuste e coteja os máximos com o CSV. Também se reproduzem casos com excesso. Uma mudança de lado do limite 1 sempre indica divergência.

Como contraprova adicional fora da campanha, em **Nova combinação**, use W 250 × 44,8, N = 0, Mx = 15 kN·m, My = 0, Vx = 3 kN e Vy = −4 kN. Use chapa de 44,5 mm, filetes de 10/6 mm, malha H, rigidez de solda 1 G/a, D38 com hef de 400 mm, arruelas soldadas com perna de 6 mm e fuste de 800 × 950 × 900 mm. Obtiveram-se Uel de 0,215 no MEF e 0,276 com fileiras, Uloc dos filetes de 0,428, U da ancoragem de 0,376 e U do pico de 0,112. O controle do furo pela força atuante dá 0,024. A capacidade de 88,50 kN do furo é inferior a 196,48 kN da haste ao corte. Confirmar o caminho de carga e os requisitos do projeto. Este exemplo continua condicionado à montagem.

Na raiz do projeto, com as dependências instaladas, executar os comandos abaixo. Regenerar um CSV separado e confrontar a referência antes de alterá-la.

```sh
python estudos/r31_escopo.py comparacao_local.csv
python -m pytest -q tests/test_w250_*31.py
```

Na API, usar `integrar(..., detalhe=...)`, obter `anc = ancoragem.avaliar(obj, **p)` e preparar `obj = dict(obj, r31=escopo31.avaliar(obj, anc))` antes de gerar as memórias. A interface faz as três etapas. As chaves `r31.pressao`, `r31.grupos.linhas`, `r31.maximos`, `r31.excessos`, `r31.pendencias`, `r31.cobertura` e `r31.transferencia` registram os resultados. Chamadas antigas sem o bloco de leitura continuam identificadas pela revisão anterior.

## Referências de comparação

- [Tekla Structural Designer, base de pilar AISC 360](https://help.trimble.com/doc/tekla-structural-designer/2026/ref_baseplatesaisc360). Repartição com arruelas soldadas e análise por fileira. A extensão à flexão da raiz em duas direções é escolha da LRO.
- [Gomez, Kanvinde e Deierlein, Engineering Journal, 2011](https://ej.aisc.org/index.php/engj/article/download/1021/1020/1020). Ensaios de transferência de cisalhamento. O contato adicional no furo da placa depende da montagem e do deslocamento.
- [Hilti PROFIS Design Guide ACI 318-19, p. 69](https://viewer.joomag.com/profis-design-guide-ac-318-19-july-2022/0546853001659024142/p69) e [p. 70](https://viewer.joomag.com/profis-design-guide-ac-318-19-july-2022/0546853001659024142/p70). Reproduzem-se separadamente os fatores de excentricidade 0,79 e 0,86. As máscaras de tração e os subconjuntos são controles adicionais da LRO.
- [Hilti PROFIS, área efetiva de compressão](https://files-ask.hilti.com/original/3v/3v9m4effj1.pdf). A verificação por área efetiva junto ao perfil difere do pico elástico. Sob flexão biaxial, conferir em especial o contato distante do perfil. A comparação com softwares comerciais é documental.

## Recursos da solução 3D

O processamento mantém a malha, a simetria aplicável e a fatoração CHOLMOD. A matriz em coordenadas e os blocos de trabalho são liberados antes da fatoração. Na mesma máquina Linux com uma thread, o pico de memória do processo de cálculo passou de 1.088 para 885 MiB no caso com Mx = 14 kN·m, N = −70 kN e Vy = 16,8 kN, com arruelas soldadas. Na combinação biaxial com N = −50 kN, Mx = 14 kN·m, My = 8 kN·m, Vx = 6 kN e Vy = −4 kN, o pico na solução de referência foi de 2.184 para 1.741 MiB. Medidas para D38, malha H, chapa de 44,5 mm e filetes de 10 e 6 mm.

Antes de iniciar uma nova malha, o app estima a memória disponível e distingue os problemas de meia malha dos que exigem malha inteira. As reservas são parâmetros operacionais, sem efeito sobre esforços, tolerâncias de convergência ou resistência. Valores de pico dependem da plataforma. Se o servidor tiver memória insuficiente, preserve as ações e a geometria e faça a análise com o repositório completo em uma máquina com mais memória.
