# W 250 × 44,8 · R28

No cartão **Base W · sem nervuras · biaxial**, selecione **Modelo 3D · W 250 × 44,8 · R28**. A moldura continua laranja. O modelo tem conferências numéricas e serve para estudo. A validação física do conjunto permanece aberta.

## Como interpretar os resultados

O cálculo de contato e o tratamento das hastes com tração próxima de zero seguem a [R27](BASE_W250_R27.md). Os dez detalhes identificados como R27 conservam suas soluções pré-calculadas. Com o apoio deformável ativo, os mapas e as forças detalhadas representam a rigidez nominal k₀. A envoltória compara separadamente 0,5 k₀, k₀, 2 k₀ e 4 k₀. A referência rígida fica fora desse máximo. A alteração do apoio pode mudar o componente crítico.

- **Soldas.** O resumo e as memórias indicam excessos também em outros apoios. Uq compara a força por comprimento com a resistência do filete. Uloc é o controle adicional do pico local adotado no estudo. UPT representa a interação da seção com penetração total. Aumentar uma perna exige nova solução. Mantém-se a transferência integral pelas soldas, sem redistribuição plástica nem redução da solicitação por contato direto do perfil.
- **Ancoragem.** O resultado principal continua sem crédito de armadura. A alternativa exige comprovação explícita do detalhamento e do desenvolvimento dos ramos. A cada rigidez, recalculam-se as forças por haste, os modos que permanecem ativos e a interação do mesmo cenário. O resultado mostra o maior índice e a área máxima por haste. A área mínima geral do fuste não substitui essa análise.
- **Geometria.** O embutimento até o topo da porca, a espessura da porca e os 10 mm de ponta adotados devem caber na altura informada. O cobrimento inferior de 50 mm é uma referência de estudo sinalizada em separado. O projeto de concreto deve definir o cobrimento efetivo.
- **Leitura do limite.** Quando três casas decimais ocultariam um excesso ou uma folga, o sinal indica o lado correto do limite. A comparação usa o número original. As recomendações dimensionais distinguem a solução tabelada das condições estudadas.

## Casos para reprodução

Escolha a campanha calculada, o apoio deformável, o fuste centrado com 900 mm de altura, fck e f′c de 25 MPa e graute de 50 MPa. As dimensões em planta abaixo estão em mm.

| Detalhe | Fuste | O que conferir |
|---|---|---|
| C400_11_6 | 750 × 900 | Uloc de 0,974 em k₀ e 1,125 em 0,5 k₀. Rever as mesas. |
| T1_11_6 | 760 × 776 | A ancoragem passa de abaixo de 1 em k₀ para 1,031 no máximo. |
| T1_11_6 | 760 × 775 | A ancoragem nominal de 1,000440 deve aparecer acima de 1. |
| T1_11_6 | 900 × 1050 | Simulação com 130 mm² efetivos por haste e fy de 420 MPa. A alternativa com desenvolvimento admitido vai de 0,996 em k₀ a 1,029 em 4 k₀. |

Os exemplos de armadura servem para conferir a rotina. Um projeto deve demonstrar a posição, o caminho de forças, a independência e o desenvolvimento das barras. O estudo termina na ancoragem local. Permanecem fora da liberação automática o projeto global do fuste e da fundação, a confirmação da transferência de corte com folga, a resistência das arruelas, o detalhamento executivo e a rigidez global do engaste.

A campanha de referência está em [Campanha_W250_R27.csv](Campanha_W250_R27.csv). Para reproduzir os testes específicos, execute `python -m pytest -q tests/test_w250_*28.py` em um ambiente com as dependências da aplicação e pytest.

## Contato no cálculo de novas combinações

Com apoio deformável, a R28 mantém os oito primeiros passos do método de atualização dos contatos. A partir da nona iteração, quando a direção é de descida e a tentativa passa do mínimo da energia potencial, o cálculo procura o mínimo ao longo do incremento por bisseção. A derivada direcional inclui o trabalho das ações externas, a rigidez elástica e os termos das molas de contato, cada qual com energia k × máx(g, 0)² / 2 para o fechamento g. Uma tentativa sem mínimo interior segue o passo integral. O número de iterações a partir do qual se aplica a busca é uma escolha numérica.

A mudança atua na trajetória iterativa. Mantêm-se o sistema de forças, os critérios de contato e de resistência, a exigência de estabilização dos contatos, o resíduo relativo inferior a 10⁻⁷ e os controles finais de equilíbrio. A referência rígida conserva o procedimento anterior. Uma combinação sem convergência continua sem resultado.

A combinação de controle B1 usa N = −73 kN, Mx = 8,4 kN·m, My = −5,1 kN·m, Vx = 9 kN e Vy = −7 kN, chapa de 38 mm, hastes de 38,1 mm, embutimento de 385 mm, filetes de 11/7 mm nas mesas e alma, malha H e rigidez dos filetes de 1 G/a. O fuste é centrado, com 780 × 910 × 920 mm, concreto de 30 MPa e graute de 60 MPa.

No caso A4, com o mesmo fuste e 875 kN de compressão, use chapa de 25 mm, hastes de 31,75 mm, embutimento de 385 mm e filetes de 10/6 mm. O índice da chapa muda de 0,199 na referência rígida para 0,871 no apoio nominal e 1,147 em 0,5 k₀. A primeira página das memórias destaca os excessos da chapa, da haste ou do metal-base que só aparecem em outra rigidez.
