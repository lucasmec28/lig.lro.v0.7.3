# End plate de momento — revisão R01

27/11/2026. Primeira ligação da sequência solicitada após a rotulada inclinada.

## Resultado da revisão

Mantidos os caminhos 4E (extensão nos dois lados ou somente acima), 4ES,
8ES e MRE1/2. Resistências e condições do método existentes foram preservadas.
As cinco configurações de exemplo conservaram integralmente seus snapshots
numéricos de verificação antes/depois. Esta revisão não introduz um modelo de
chapa fina com alavanca, reforços de coluna ou rotação não demonstrados.

Interface em três blocos: perfis/esforços, chapa/parafusos, geometria/resultado.
A nota junto aos esforços esclarece N, V, M, sinais e entrada já majorada.
O resumo apresenta componentes; todas as verificações continuam acessíveis.
Campos de geometria importada incompatível continuam corrigíveis. Opções de
detalhamento são recolhidas, sem apagar entradas ao trocar de variante.

O desenho mantém geometria, cotas, parafusos ativos, nervuras e soldas, com
cabeçalho mais curto. As memórias usam exatamente duas tabelas iniciais:
entradas/propriedades e resultados. A completa acrescenta desenho, premissas,
distribuição de forças e desenvolvimento de cada mecanismo em cada caso.
Não repete a envoltória completa e depois as mesmas contas duas vezes.

## Segurança da síntese

O agrupamento é somente apresentação. Solicitação, resistência, unidade e
caso provêm da mesma linha calculada. Ramos inválidos, reprovados ou não
qualificados têm prioridade sobre um ramo aprovado; não são ocultados pelo
máximo finito da envoltória. Condições do método ficam separadas da resistência.
Casos não resolvidos e todos os avisos seguem também na memória resumida.
O Word recalcula a entrada atual, ignorando um resultado antigo do chamador.

## Revisão das referências

- ABNT NBR 8800:2024, versão corrigida 2025: fonte normativa fornecida; as
  resistências existentes não foram substituídas nesta revisão de apresentação.
- AISC Design Guide 39 (2023): mantidos transferência local da alma/solda,
  chapa e mesa da coluna espessas, grupo de parafusos, cisalhamento de chapa,
  contato, bloco e verificações locais da coluna.
- AISC, Modern Steel Construction, fevereiro/2025, p.8, “End-Plate Moment
  Connection—Web Weld Design”: confirma a necessidade da transferência local
  não linear à região da alma adjacente aos parafusos. Não justifica apagar
  esse mecanismo nem aprovar automaticamente um perfil de pequena altura.
  https://www.aisc.org/globalassets/modern-steel/archives/2025/february2025.pdf
- Errata oficial DG39, 25/11/2024, conferida integralmente: Tabela 5-18,
  reforços/recortes/soldas da coluna do exemplo 5.3-2, figuras 5-11 e B-14 e
  paginação. As rotas implementadas usam tabelas 5-10/11/12/16 e coluna sem
  reforço; essas correções não alteram suas equações. Foi removida a nota
  obsoleta que dizia que a errata não havia sido consultada.
  https://www.aisc.org/globalassets/aisc/publications/revisions-and-errata/dg-39_revisions-and-errata-list-printed-copy_compiled-nov-2024.pdf

## Verificação

92 testes de cálculo/relatório e cinco subtestes passaram, incluindo rotulada
inclinada, prying e filetes independentes. 11 testes de interface/catálogo
passaram. As cinco variantes geraram Word completo e resumido. Conferência
visual dos cinco desenhos e dos documentos 4E/MRE1/2. Reexecutar cálculo e
interface em processos separados por causa da proteção de identidade do loader.
