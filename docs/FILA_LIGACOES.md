# Fila de revisão das ligações LRO

Atualização de 13/12/2026. A tabela registra as rotinas incluídas nesta versão. Os links levam aos critérios, limites e casos de verificação de cada ligação.

| Ordem | Ligação | Situação | Conferência |
|---|---|---|---|
| 1 | [Duas talas na alma de coluna](DUAS_TALAS_R02.md) | R02.1 publicada no [GitHub](https://github.com/lucasmec28/lig.lro.v0.7.3/commit/f91a337eee13bf3489086d7c43ed4c26df84bdb4) e conferida no [Streamlit](https://lig-lro-073.streamlit.app/) | O exemplo de partida excede a resistência, com índice 2,77. Mantido para mostrar como identificar e ajustar a geometria. |
| 2 | [Duas talas na alma de viga](TALA_DUPLA_VIGA_VIGA.md) | R01 incluída nesta versão e testada | Chapa central, recortes, interferências, reforço oposto, JSON e Word. Conferir painel sob ações combinadas e recorte comprimido nos casos sinalizados. |
| 3 | [Base W biaxial sem enrijecedores](BASE_BIAXIAL_PLACA.md) e [ancoragem](BASE_BIAXIAL_ANCORAGEM.md) | R02 incluída nesta versão e testada | Recalcular casos antigos de interação. Sob tração o modelo é elástico complementar. Revisar rigidez, efeito de alavanca, furos alargados, flexão de hastes e detalhe de ancoragem. |
| 3 | [Base W rotulada](BASE_ROTULADA.md) | Tipo 2 R02 incluído nesta versão e testado | Geometria, ancoragem, arruelas, chapa perfurada e transferência do corte. Distribuição bidimensional com corte pelas hastes exige avaliação do detalhe. |
| 4 | [K da diagonal W](INVESTIGACAO_K_RECORTE.md) | Investigação paramétrica concluída | WWG-R04 mantida. O K local de 2,0 representa um balanço ideal. Um valor específico exigiria determinar as rigidezes e identificar o modo local. |

A base W engastada com enrijecedores permaneceu na versão anterior, por decisão do responsável técnico. A rotação da ligação e a estabilidade do conjunto ficam no modelo global. Permanecem as verificações locais das peças da ligação.

## Antes do uso em projeto

1. Aplicar a revisão da base biaxial aos cálculos anteriores que usaram a interação parcial do guia. Exemplo de regressão com chapa de 19 mm e índice corrigido de 0,419 para 2,502.
2. Conferir os componentes e as pendências de cada detalhe. Os exemplos incluem casos de reprovação intencionais.
3. Registrar a versão e a combinação usadas em cada memória. Para o K específico do recorte, conferir a contenção efetiva pelo perfil e pelo grupo.

## Histórico

Permanecem as revisões de emenda W por talas com N/M/V, end plate rotulada inclinada, end plate de momento EP-M-R01 e W–gusset–coluna [WWG-R04](W_GUSSET_R04.md). A emenda de dois perfis W é distinta das ligações de viga à alma de um apoio.
