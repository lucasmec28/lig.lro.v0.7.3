# Placas de base W · revisão de 16/12/2026

No [catálogo de ligações](https://lig-lro-073.streamlit.app/), filtre por **Placas de base**. Confira o caminho das forças e a posição dos chumbadores antes de escolher a rotina. As entradas representam uma combinação já majorada. N positivo comprime.

| Escolha no catálogo | Quando usar | O que conferir |
|---|---|---|
| [Rotulada · analítica](BASE_ROTULADA.md) | Tipo 2, quatro chumbadores internos, N e V sem momento aplicado | Escolha atrito ou arruelas soldadas. Para V pelos chumbadores, consulte o painel local, o embutimento, as malhas e a ancoragem. |
| [Eixo forte · NBR 8800](BASE_UNIAXIAL.md) | Tipo 1 sem enrijecedores, 4, 6 ou 8 chumbadores externos, M no eixo forte e V paralelo à alma | Selecione um caminho para V. A rotina aplica os casos C1 a C3 e T1 a T3. M com N nulo é uma extensão por equilíbrio. |
| [I/H sem nervuras · biaxial 3D](BASE_IH_3D.md) | W, HP, VS, CS, CVS ou seção I/H manual com N, Mx, My, Vx e Vy no plano médio da placa e quatro hastes externas iguais | A campanha [R31](BASE_W250_R31.md) cobre o W 250 × 44,8. As outras seções permanecem em estudo. Com corte, avaliar o ajuste e a solda das arruelas. Arruelas soltas com corte ficam em triagem. |
| [Duas chapas laterais · analítica](BASE_ENRIJECIDA.md) | Duas chapas contínuas, 4, 6 ou 8 hastes | As verificações complementares têm hipóteses próprias. Examine também a alavanca, a solda e o resultado de ancoragem. |

A base W engastada anterior saiu do catálogo, da busca e do menu lateral. O código e o leitor de JSON da versão antiga continuam no pacote para conferências internas. A interface atual não abre nem converte esses projetos. O cartão da base U continua separado.

## Antes de transportar esforços

O caso uniaxial parte de M na face superior e momento positivo comprime o lado direito do desenho. A solução biaxial sem enrijecedores usa x paralelo às mesas e y paralelo à alma. Mx positivo comprime +y e My positivo comprime −x. Na solução com chapas laterais, as ações estão na face inferior e My* positivo comprime +x. Transfira o momento ao ponto de referência considerando o braço do corte e aplique a convenção do cartão de destino.

## Como interpretar as memórias

1. Confira seção, bloco, posições das hastes, resistência do graute e caminho do corte. Um caminho por atrito ou chave declarado como verificado externamente continua pendente fora do app.
2. Abra os índices de componente e as observações de montagem. Compare a solicitação com a resistência antes do arredondamento. Um índice abaixo de 1 em um componente não libera os demais.
3. Na opção biaxial, confira as quatro rigidezes, a pressão por região e os grupos de tração. Consulte as hipóteses de corte e reveja o detalhe quando a tolerância de execução puder mudar a fileira solicitada.
4. Salve o projeto em JSON e escolha a memória resumida ou detalhada. Se houver alterações, gere novamente a memória da combinação.

O procedimento simplificado da ABNT NBR 8800:2024, seção 6.7, tem limites geométricos e de carregamento. As análises complementares por faixas, placa flexível, rigidez das hastes e contato direto em furo alargado com arruela solta dependem das hipóteses documentadas. A nota d da Tabela 18 corrigida e os itens 6.7.2.3 e 6.7.2.5 tratam do dispositivo para transferir corte aos chumbadores. Verifique externamente a fundação, o bloco, suas armaduras e as hipóteses do modelo global.
