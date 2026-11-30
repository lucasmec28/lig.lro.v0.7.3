# Fila de revisão — Ligações LRO

Atualizada em 30/11/2026 conforme as últimas orientações do usuário. Trabalhar
em uma ligação por vez. Após a pausa para pesquisa e a correção da emenda,
o usuário retomou a base e esclareceu a montagem. Evitar novas simulações
dispendiosas antes de representar o caminho resistente definido.

## Etapa corrente

**Placa de base W engastada — RETOMADA, NÃO CONCLUÍDA.** Porca inferior,
grout envolvendo as hastes e contorno externo a 45°, contato haste–furo sem
folga inicial apenas na análise. Montagem sólida implementada; três
diagnósticos com barra concluídos, mas convergência ainda pendente.
O usuário autorizou o furo ajustado só no modelo elástico; implementação
concluída, preservando o furo real no desenho/verificações. Quatro execuções pelos
chumbadores (incluindo inversão M/V) passaram no equilíbrio e recuperação
de forças. Variação de momentos normalizada pelo maior componente: 11,002%
entre malhas 3 e 2; 7,616% entre 2 e 1. Componentes isolados ainda variam mais;
não declarar convergência completa. Passaram 70 testes de software.
A pergunta sobre o furo está resolvida.
Referências: `BASE_FURO_ELASTICO_20261130.md` e `BASE_CISALHAMENTO_ESCOPO.md`.
Confirmado: porca inferior diretamente na placa, sem arruela inferior;
grout também em contato direto com a placa. Essa decisão está resolvida.

**End plate de momento — aguarda continuidade.** Revisão EP-M-R01 registrada
em `END_PLATE_MOMENT_RETOMADA_20261130.md`; a retomada atual da base prevalece.

**Histórico da pausa da base.** A pesquisa de Python,
Ansys e SolidWorks não identificou substituição direta demonstrada para a
base com seis nervuras e esforços locais. Fontes e limites em
`BASE_REUSO_PESQUISA_20261130.md`. Não iniciar novas simulações por inércia;
o motor permanece fora do pacote Streamlit. Faltam a qualificação da
distribuição local e a integração resistente, interface e exportações.
Escopo corrigido pelo usuário em 30/11: V pelos chumbadores por contato
haste–furo, sem arruelas soldadas, ou pela barra de cisalhamento. Sem
contribuição do atrito placa–apoio. Definição prevalente em
`BASE_CISALHAMENTO_ESCOPO.md`; os casos históricos abaixo não a qualificam.
Em 29/11, o desenvolvimento foi retomado: montagem esparsa otimizada,
comparador de malhas e estimativa inicial por campo concluído implementados;
49 testes numéricos passaram. Apoios de 20 e 10 mm reproduziram os valores
anteriores e confirmaram a sensibilidade dos esforços locais. A base não
está concluída nem liberada. Registro desta etapa:
`BASE_SHELL_MESH_STUDY_20261129.json`.
Em 28/11, o contato de Coulomb superou o ciclo da aderência rígida no
caso NMV com seis nervuras; 41 testes passaram. Cascas de 10/6/4 mm
concluíram com apoio de 20 mm. Entre 6 e 4 mm, as forças médias das barras
variaram 0,071% em tração e 1,015% em compressão. O apoio de 10 mm também
concluiu e revelou sensibilidade local significativa, apesar da pequena
variação nas barras. Persistem diferenças frente ao sólido; falta qualificação externa e
integração resistente. Não declarar a base concluída por esses testes.
Detalhes em `BASE_FIXED_REVIEW_IN_PROGRESS.md` e
`BASE_SHELL_CONTACT_VALIDATION_20261128.json`; histórico anterior preservado.

A emenda unificada N/M forte/V, com talas internas opcionais, foi implementada
no ramo de revisão no commit `affd28a`. O usuário delimitou expressamente
esse domínio depois da discussão biaxial; não voltar a pedir essa decisão.
Isso não significa que a prévia biaxial esteja qualificada ou publicada.

## Próximas etapas, em ordem

1. **Placa de base W engastada — RETOMADA, NÃO CONCLUÍDA.**
   Adaptar à montagem confirmada; preservadas as pendências de distribuição
   local, chumbadores, nervuras e exportações.
2. **End plate de momento — AGUARDA CONTINUIDADE.** Revisão EP-M-R01 conforme a
   orientação de 30/11; a pausa da base não equivale à sua conclusão.
3. **Ligação de duas talas à alma de coluna ou viga — PENDENTE.**
   Trata-se de ligação viga–apoio, distinta da emenda W prioritária acima.
4. **Placa de base W rotulada e demais ligações indicadas — PENDENTES.**
5. **Investigar K do recorte W — PENDENTE, ÚLTIMA PRIORIDADE.**
   Só iniciar depois de concluídas as etapas anteriores. Rever referências e
   hipótese local em balanço, incluindo a continuidade no W completo,
   flexibilidade do gusset e da união parafusada. Não alterar K por inferência.

## Já revisadas

- End plate rotulada com inclinação, esforços locais N/V e filetes separados.
- End plate de momento: revisão EP-M-R01, conforme documento próprio.
- W–gusset–W: desenho dinâmico cotado, JSON, Le automático do gusset (WWG-R03).
- W–gusset–W: WWG-R04 CONCLUÍDA e publicada em 27/11/2026,
  commit `2b6068302edf64d71c42b8dc1f02e782c98a0c69`.
  Conferência no app: ao alterar passo para 70 mm, L recorte = 230 mm,
  K = 2,0 e Le = 460 mm. Hipótese aceita e registrada no app/Word.
  Modos antigos de JSON preservados. A investigação aprofundada do K
  continua somente na etapa 5, sem impedir as ligações anteriores.

## Lembrete condicionado

Existe lembrete para retomar K somente quando as etapas anteriores estiverem
explicitamente concluídas. Atualizar este arquivo ao terminar cada etapa;
não marcar CONCLUÍDA por mero início, proposta ou preparação local.
