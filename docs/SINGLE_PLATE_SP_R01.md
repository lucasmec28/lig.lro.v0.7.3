# Single plate SP-R01

Revisão de 27/11/2026 sobre o pacote 0.9.73 + WWG-R01.

## Filetes contínuos curtos

A ABNT NBR 8800:2024, corrigida 2025, item 6.2.6.2.3, contém uma alternativa
ao comprimento mínimo max(4w; 40 mm): limitar a perna considerada no cálculo
a 25% do comprimento efetivo. Fonte: PDF fornecido pelo usuário, página
impressa 81, página 103 do arquivo.

A revisão aplica wcalc = min(w especificado; L útil/4) aos filetes contínuos
da single plate. Nos grupos de três bordas, aplica-se separadamente a cada
borda, considerando os alívios sem solda. Área, centroide e inércia do grupo
usam as gargantas efetivas. As dimensões de fabricação permanecem preservadas.
O aviso informa o comprimento útil, a perna especificada e a perna de cálculo.
A regra não é estendida aos cordões intermitentes de 6.2.6.2.4.

Também se usa a perna efetiva na verificação de desenvolvimento da chapa.
Limites mínimo/máximo da perna física, comprimentos não positivos, soldas fora
do receptor e demais verificações permanecem ativos.

## Distância entre as mesas

A projeção da mesa da viga de apoio é (bf-tw)/2, medida desde a face da alma,
assim como o afastamento da ponta da viga. A geometria agora compara os
contornos físicos, incluindo trecho recortado, retorno da seção completa e
desnível. A folga solicitada não aumenta artificialmente o material dos perfis.

- Sobreposição positiva: aviso de colisão física, com pedido de revisão do detalhe.
- Contornos separados, mas distância abaixo da folga informada: aviso de montagem.
- Distância suficiente: nenhum desses avisos.

Concordâncias, envelope da ferramenta e demais interferências continuam em
verificações próprias. O cálculo não substitui a conferência de fabricação.

## Regressão W200

Para W200 × 15,0 nos dois lados, bf=100 mm, tw=4,3 mm e g=57 mm:
projeção=47,85 mm; separação física=9,15 mm. Não há sobreposição de mesas,
mas faltam 0,85 mm para a folga de montagem de 10 mm informada.

Com largura da raiz de 47 mm, alívio de 15 mm e perna de 4 mm, os cordões
às mesas têm 32 mm úteis. L/4=8 mm; wcalc=4 mm. Portanto a resistência e
a distribuição do grupo não sofrem redução neste caso.

O cálculo passa a apresentar 21 verificações, preservando o NÃO ATENDE de
contato e rasgamento da alma (índice 1,106087622303072, com mínimo normativo
de 45 kN). As pendências de chapa, transferência e receptores do modelo
condicionado de três bordas continuam declaradas. A correção dos avisos
não demonstra aprovação completa da ligação.

## Arquivos e reprodução

Fontes desta correção: single_plate_overlay/lro/ e interface em
w_gusset_overlay/app.py. Executar python build_w_gusset_overlay.py atualiza
dg39_candidate.zip e seu hash no carregador app.py. Publicar os dois juntos;
requirements.txt contém a revisão de implantação para reiniciar o processo.
codigo_lro.zip permanece inalterado.

Testes, em processos Python separados:

    python -m pytest -q tests/test_single_plate_detailing.py
    python -m pytest -q tests/test_single_plate_ui.py test_catalogue_home.py tests/test_w_gusset_ui.py

Incluem equilíbrio do grupo com redução de garganta, preservação do resultado
sem redução, colisões, contato, folgas, recortes, desnível, importação de estado
e ambas as opções de Word. A versão resumida existente da single plate mantém
sua estrutura anterior; esta revisão não muda a estrutura editorial das MCs.
