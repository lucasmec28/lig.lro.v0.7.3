# W 250 × 44,8 · R25

A R25 mantém a placa engastada sem enrijecedores em estudo, com moldura laranja. O equilíbrio do modelo, a repetibilidade numérica e a consistência dos relatórios têm testes. A verificação física independente do conjunto continua pendente. Os exemplos usam carregamentos de cálculo e não constituem recomendações de fabricação.

## Usar a rotina

1. No catálogo selecione **Base W sem enrijecedores · flexão biaxial** e escolha **Modelo 3D · W 250 × 44,8 · R25**. O cálculo por componentes permanece separado.
2. Abra T1t32 e, na barra lateral, escolha **Estudo • 800 × 950 mm**. Confira a altura de 900 mm, o concreto de 25 MPa, o graute de 50 MPa e a centralização. A altura disponível não é o embutimento. O diâmetro físico da haste e a posição das quatro hastes são definidos pelo detalhe escolhido.
3. Em **Comparar soldas já calculadas** confira os índices do detalhe de partida e das alternativas. A comparação mantém fixos os cinco esforços, espessura e planta da chapa, chumbadores, embutimento, comprimento axial, fator de rigidez e recuo. Cada linha informa a sua malha. O fuste atual vale para todas as linhas. A memória exportada corresponde ao caso selecionado.
4. Use **Editar uma cópia deste caso** para transferir os parâmetros para **Livre**, inclusive os esforços sem arredondamento de apresentação. A cópia substitui a entrada Livre da sessão. O projeto e o fuste ficam mantidos. Altere o detalhe e clique em **Resolver pelo MEF**. As entradas mecânicas alteradas ocultam os resultados anteriores até o novo cálculo. Verifique as premissas e os avisos de fabricação, de pressão e de ancoragem.
5. Selecione o trecho na aba **Soldas** para inspecionar outras regiões. As memórias Word completa e resumida sempre exibem o trecho de maior Uloc ou UPT. O JSON exportado contém as verificações e os campos disponíveis. O arquivo de entradas do MEF inclui somente a parte mecânica.

## Critérios e limites

A referência é o plano médio da placa. N positivo indica compressão, Mx atua no eixo forte, My no eixo fraco. A ordem de entrada é N, Mx, My, Vx, Vy em kN e kN·m, sem torção. O modelo impõe as três forças e os momentos físicos −Mx, −My e zero, com equilíbrio das ligações e do apoio. Os esforços passam integralmente pelas soldas. Nas faces livres há possibilidade de pequena sobreposição numérica, quantificada pelo campo fechamento em mm.

- **Filetes**. Seis cordões nas mesas e dois na alma. A perna de mesa pode ser 6, 8, 9, 10, 11 ou 12 mm e a de alma 6, 7 ou 8 mm. As faixas são limites da malha. Conferir mínimos, máximos aplicáveis às bordas, retornos, comprimento efetivo, reforço e acesso. A H tem passo terminal de 0,75 mm. A I refina a ponta da mesa para 0,375 mm. A J recua 5 mm. A M refina a concordância nominal para pernas de mesa inferiores a 10 mm. O quadro de medidas distingue o limite de borda da aplicabilidade à junta em T.
- **Controle dos filetes**. Para E70, a = d/√2 e τRd = 0,60 × 485/1,35 MPa. A cada estação, divide-se a norma da soma vetorial das forças pelo comprimento tributário e por qRd = τRd a/1000 em kN/mm. A maior relação é Uq. O controle adicional Uloc é o máximo da norma do vetor de tensões da interface dividido por τRd. Se Uq ou Uloc exceder 1, a rotina orienta rever o detalhe. A decisão usa os valores brutos. Uloc é uma precaução de desenvolvimento. A R25 dispensa o crédito de redistribuição plástica e a comparação com uma deformação admissível importada. O módulo antigo de redistribuição fica isolado para reprodução histórica.
- **Penetração total (PT)**. Continuidade das faces no mesmo modelo de sólidos. Na configuração mista, as mesas têm PT e a alma transfere esforços por dois filetes. Na configuração integral, cada mesa usa 148 × 13 mm e a alma 218 × 7,6 mm. Isso pressupõe a extensão indicada sem recortes e sem crédito dos raios. Confirmar a geometria útil, a continuidade nas transições, a compatibilidade do metal de solda, o procedimento, as aberturas, a execução e a inspeção.
- **Controles da PT**. A extração recupera forças nodais dos dois lados da interface. Uma projeção local bilinear por quadrilátero fornece o pico bruto. Uma distribuição afim em cada retângulo, ajustada aos primeiros momentos das forças, fornece a referência seccional. Ambas são reintegradas e conferidas quanto a forças e momentos. Un e Uv comparam as tensões normal e tangencial com 250/1,10 e 0,60 × 250/1,10 MPa. A triagem UPT toma a maior raiz da soma dos quadrados dos dois índices no mesmo ponto. Essa interação é uma hipótese complementar. A projeção afim não comprova o comportamento nas bordas, nem substitui a verificação por comprimento sob distribuição não uniforme. Nenhum dos índices libera a PT.
- **Demais componentes**. Apoio unilateral rígido, graute integral, sem atrito ou confinamento favorável. A pressão média na área ativa é indicativa. A pressão mínima de pico por equilíbrio também pode exigir revisão. Arruelas soltas. Admite-se contato radial imediato das quatro hastes, preservando os furos reais no desenho. A montagem precisa assegurar a transferência do corte. A análise local considera o cone com sobreposições, bordas e subconjuntos. Não há crédito automático por armadura. O fuste global, a fundação, o solo, a rigidez global do engaste e a resistência completa do metal-base e das arruelas ficam fora da conclusão.

## Conferência

A [campanha em CSV](Campanha_W250_R25.csv) contém 73 soluções anteriores com transferência integral e 21 novas, incluindo repetições de malha. C1ct é um controle histórico de contato direto e fica fora da campanha principal. As 21 soluções R25 incluem campos da placa, somando 43 mapas disponíveis. Os demais casos podem ser recalculados. As assinaturas incluem tipo de solda e perna da alma, preservando a leitura dos mapas antigos com filetes de 6 mm na alma. O CSV usa vírgula decimal. As pernas inativas aparecem como zero e os índices inaplicáveis ficam vazios. As duas colunas de ancoragem consideram fustes centrados de 700 × 800 e 800 × 950 mm com 900 mm de altura, fck = f′c = 25 MPa e graute de 50 MPa.

| Comparação em malha H | Resultado a reproduzir |
| --- | --- |
| T1t32 e T1_11_6 | Uloc de 1,023577 para 0,916358. Pressão média na área ativa de 41,77 MPa no segundo detalhe, acima da referência de 15,18 MPa. |
| C1t32, C1_10_7 e C1_10_8 | Uloc de 1,415981, 1,213053 e 1,060582. Rever a alma. |
| Mx15 e My15 | Uloc de 0,421743 e 1,274010 respectivamente. Não extrapolar o eixo forte. |
| B_12_6 | Uq de 0,935606 e Uloc de 1,279363. Rever as mesas. |
| B_Mista e B50_Mista | UPT de 1,014518 e 0,945258. Em ambas, a referência local do metal-base excede 1. |
| T1_PT e T1_PT_I | Na comparação H/I, UPT de 0,868123 e 0,868202, pico de 20,864845 e 31,482592. O pico local não se estabilizou. |

No estudo anterior da terminação recuada de 5 mm, T1 com 12/6 mm chegou a Uloc = 0,999941 no refinamento RJ com contato. O arquivo T1_12_6_J conserva apenas a malha J com transferência integral. A advertência da R24 é uma referência de sensibilidade do detalhe específico.

## Reprodução local

Com Python 3.12, a partir do diretório que contém app.py e os pacotes ZIP, instalar as dependências em ambiente virtual. Preservar os arquivos ZIP internos. O cálculo em sólidos pode consumir vários GB. Usar o interpretador com as verificações ativas.

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Para executar os testes e o solucionador de um arquivo de entrada salvo pela tela, usar outro terminal no mesmo ambiente.

```bash
python -m pip install pytest
python -m pytest -q tests/test_w250*.py
python w250/modelo/testar_malhas.py
python w250/modelo/execucao.py < entrada_W250.json > resultado.json
```

O teste de malhas percorre 44 detalhes em cada um dos dois extremos geométricos, confere os jacobianos e os cortes e recupera um campo analítico de tensões nas partes com PT. Não aplica carregamento nesses 88 controles.

## Referências de projeto

ABNT NBR 8800:2024, itens 6.1.1.3, 6.2, 6.5 e 6.7, Tabelas 9, 11 e 18. Conferir a edição oficial corrigida vigente. O item 6.7.1.3 prevê momento em torno do eixo de maior inércia. O modelo biaxial usa a possibilidade de método alternativo de 6.7.1.1 e requer comprovação das hipóteses. ACI 318-19, capítulo 17, e AISC Design Guide 1, 3ª edição, orientam a análise complementar da ancoragem. Ver também os históricos [R20](BASE_W250_R20.md) e [R19](BASE_W250_R19.md).
