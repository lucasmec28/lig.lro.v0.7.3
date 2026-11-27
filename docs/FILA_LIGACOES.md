# Fila de revisão — Ligações LRO

Atualizada por orientação do usuário em 27/11/2026. Trabalhar em uma
ligação por vez e concluir antes de iniciar a seguinte.

## Etapa corrente

Emenda W por talas: revisão iniciada. Modelos existentes e fontes comparados;
aguarda-se definição do usuário sobre momento somente no eixo forte ou
também no eixo fraco antes de definir o novo domínio de esforços.

## Próximas etapas, em ordem

1. **Emenda W por talas — EM ANDAMENTO, NOVA PRIORIDADE.** Unificar os cartões
   “Emenda W · tração axial” e “Emenda W · N/M/V” em uma única ligação.
   Cobrir N de tração/compressão, momentos e cortante pelos métodos
   tecnicamente sustentados. Rever entradas necessárias, automações,
   desenho dinâmico cotado, salvar/abrir JSON e Word completo/resumido.
   Resumo com duas tabelas: entradas/propriedades e resultados.
   Análise inicial e decisões em aberto: `W_SPLICE_R01_REVIEW.md`.
2. **Placa de base W engastada — EM ANDAMENTO, RETOMAR APÓS EMENDA.**
   Concluir revisão incluindo motor local já autorizado, disposições de
   chumbadores externas e entre mesas, nervuras e exportações.
3. **Placa de base W rotulada — PENDENTE.** Rever após a base engastada.
4. **Ligação de duas talas à alma de coluna ou viga — PENDENTE.**
   Trata-se de ligação viga–apoio, distinta da emenda W prioritária acima.
5. **Investigar K do recorte W — PENDENTE, ÚLTIMA PRIORIDADE.**
   Só iniciar depois de concluídas as etapas 1–4. Rever referências e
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
