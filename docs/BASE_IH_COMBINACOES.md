# Base I/H 3D com várias combinações

## Verificar a mesma placa

1. No catálogo, abra **Base I/H · flexão biaxial 3D**. Escolha o perfil e mantenha a opção **Livre**.
2. Informe os cinco esforços de cálculo da primeira combinação no plano médio da placa. **N** positivo comprime. **X** é paralelo às mesas. As forças físicas são (Vx, Vy, −N) e os momentos físicos são (−Mx, −My, 0). Use kN e kN·m.
3. Clique em **Adicionar combinação** para inserir outra linha. Dê um nome único a cada caso. Use **×** para retirar uma linha.
4. Informe as dimensões e os materiais comuns ao lote, o fuste e a forma de transferência do corte. A placa aceita também 9,5, 12,7 e 16 mm. Digite as pernas dos filetes em mm, com até duas casas decimais. As restrições de malha dependem do espaço da seção e das arruelas. Confira os limites de execução e o [detalhe das sete bitolas](BITOLAS_BASE_IH.md).
5. Clique em **Verificar combinações**. A tela informa o número de casos. A resolução é sequencial. Cada caso pode demorar vários minutos e requer memória suficiente no servidor.
6. Consulte a **Envoltória por critério**. Para cada controle, o aplicativo identifica o maior aproveitamento, a combinação e a rigidez do apoio. **Word da envoltória** reúne o lote. Escolha uma combinação para conferir os mapas e emitir o Word completo ou resumido daquele caso.

## Reutilizar um projeto

- Em **Abrir entradas ou projeto (JSON)**, selecione o arquivo. Um projeto completo restaura o detalhe e as combinações. O JSON simples do MEF traz apenas uma entrada e pode exigir ajustes no fuste e nas arruelas.
- Em arquivos com uma série, a combinação ativa entra no cálculo. Selecione as demais em **Outras combinações do arquivo para verificar junto**. É possível acrescentar linhas manuais. Casos alternativos devem representar o mesmo detalhe físico adotado no lote.
- Para um único caso, marque **Incluir projeto, fuste e arruelas no JSON** antes de salvar o projeto. Para várias combinações, o salvamento já inclui os dados comuns e as linhas. O arquivo de projeto armazena as entradas. A importação limpa resultados e confirmações de montagem.
- Na mesma sessão, o cálculo reaproveita casos concluídos com as mesmas entradas. Após uma falha, confira o aviso e verifique novamente. Mudanças na geometria, no fuste ou nas arruelas invalidam o conjunto anterior. A alteração dos esforços de uma linha exige nova avaliação dessa linha.

## Interpretar os índices

Cada avaliação conserva as cinco ações simultâneas do caso e verifica as quatro rigidezes de apoio do estudo. A referência de apoio rígido é separada. As alternativas de distribuição do corte permanecem associadas à combinação correspondente. A tabela identifica empates e controles informativos. Se alguma análise falhar, os máximos disponíveis são parciais.

O lote não cria combinações normativas nem aplica coeficientes adicionais. A torção informada na série é exibida e exige verificação externa. A solução local não atesta a rigidez global do engaste, a fundação, a armadura do fuste ou o detalhamento de montagem. Seções e detalhes fora da campanha original exigem verificação independente. Um índice abaixo de 100% não encerra essas pendências.
