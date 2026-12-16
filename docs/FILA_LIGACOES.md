# Fila de revisão das ligações LRO

Atualização de 16/12/2026. A tabela registra as rotinas incluídas nesta versão. Os links levam aos critérios, limites e casos de verificação de cada ligação.

| Ordem | Ligação | Situação | Conferência |
|---|---|---|---|
| 1 | [Duas talas na alma de coluna](DUAS_TALAS_R02.md) | R02.1 publicada no [GitHub](https://github.com/lucasmec28/lig.lro.v0.7.3/commit/f91a337eee13bf3489086d7c43ed4c26df84bdb4) e conferida no [Streamlit](https://lig-lro-073.streamlit.app/) | O exemplo de partida excede a resistência, com índice 2,77. Mantido para mostrar como identificar e ajustar a geometria. |
| 2 | [Duas talas na alma de viga](TALA_DUPLA_VIGA_VIGA.md) | R01 incluída nesta versão e testada | Chapa central, recortes, interferências, reforço oposto, JSON e Word. Conferir painel sob ações combinadas e recorte comprimido nos casos sinalizados. |
| 3.1 | [Base W rotulada](BASE_ROTULADA.md) | Tipo 2 com quatro hastes | Painel local com N e V, conferência de malha e do comprimento enterrado. |
| 3.2 | [Base W sem enrijecedores no eixo forte](BASE_UNIAXIAL.md) | Nova rotina Tipo 1 | Compressão ou tração, 4, 6 ou 8 hastes e três caminhos alternativos de corte. |
| 3.3 | [Base W biaxial](BASE_BIAXIAL_PLACA.md) e [ancoragem](BASE_BIAXIAL_ANCORAGEM.md) | R03 por componentes e [estudo 3D R28](BASE_W250_R28.md) | Modelo principal e placa flexível opcional, com controle de convergência e grupos equilibrados por hipótese. |
| 3.4 | [Duas chapas laterais](BASE_ENRIJECIDA.md) | Verificações complementares | Placa, enrijecedores, alavanca, soldas e ancoragem. O exemplo exige revisão. |
| 4 | [K da diagonal W](INVESTIGACAO_K_RECORTE.md) | Investigação paramétrica concluída | WWG-R04 mantida. O K local de 2,0 representa um balanço ideal. Um valor específico exigiria determinar as rigidezes e identificar o modo local. |

Consulte o [roteiro de escolha das bases W](BASES_W.md) para distinguir os métodos e as convenções de sinais. A rotação da ligação e a estabilidade do conjunto ficam no modelo global. Permanecem as verificações locais das peças da ligação.

## Antes do uso em projeto

1. Aplicar a revisão da base biaxial aos cálculos anteriores que usaram a interação parcial do guia. Exemplo de regressão com chapa de 19 mm e índice corrigido de 0,419 para 2,502.
2. Conferir os componentes e as pendências de cada detalhe. Os exemplos incluem casos de reprovação intencionais.
3. Registrar a versão e a combinação usadas em cada memória. Para o K específico do recorte, conferir a contenção efetiva pelo perfil e pelo grupo.

## Histórico

Permanecem as revisões de emenda W por talas com N/M/V, end plate rotulada inclinada, end plate de momento EP-M-R01 e W–gusset–coluna [WWG-R04](W_GUSSET_R04.md). A emenda de dois perfis W é distinta das ligações de viga à alma de um apoio.
