# End plate de momento — retomada da revisão

30/11/2026. Retomada autorizada pelo usuário após a pesquisa de reutilização
do motor da base. Referência de código: commit
`99ec44187b7bda8e66c29b9842acbcfe82a10327`, ramo
`codex/w-splice-biaxial-r01`. A base permanece pausada, não concluída.

## Conferência executada

A implementação EP-M-R01 já oferece entradas e resultados por componente,
aviso de esforços combinados/majorados e relatórios resumido e completo.
A revisão desta etapa conferiu o código e executou as suítes existentes,
sem introduzir critérios normativos ou modificar resistências.

Execuções em processos separados, com Python 3.12, pytest 9.2.0 e
Streamlit 1.65.0:

```bash
python -m pytest -q tests/test_end_plate_moment_summary.py
python -m pytest -q tests/test_end_plate_moment_ui.py
```

Resultados: **8 testes de síntese/relatório e 1 teste de interface passaram**.
O teste de interface percorre os cinco exemplos de momento, permite editar
a extensão da chapa e gera o Word. A síntese verifica cobertura dos
componentes, preservação de casos reprovados/não qualificados e recálculo
da entrada atual para não reutilizar resultado antigo na memória.

Também foi executada uma conferência complementar sobre os dois ZIPs
efetivamente carregados pelo app:

| Exemplo existente | Verificações na envoltória | Word completo | JSON salvo/reaberto | Aviso de montagem |
|---|---:|---|---|---|
| 4E, extensão acima e abaixo | 23 | Duas tabelas | Entradas e resultados idênticos | Cálculos preservados |
| 4E, extensão somente acima | 23 | Duas tabelas | Entradas e resultados idênticos | Cálculos preservados |
| MRE1/2 | 23 | Duas tabelas | Entradas e resultados idênticos | Cálculos preservados |
| 8ES | 26 | Duas tabelas | Entradas e resultados idênticos | Cálculos preservados |
| 4ES | 26 | Duas tabelas | Entradas e resultados idênticos | Cálculos preservados |

Para provocar o aviso de montagem, alterou-se somente `tool_radius` para
100 mm nos exemplos, em memória. Essa perturbação diagnóstica não é uma
dimensão recomendada ou adotada para projeto. Em todas as variantes,
apareceu uma ocorrência de interferência e permaneceram idênticos os IDs,
solicitações, resistências e casos da envoltória. Os exemplos originais
foram preservados.

## Alcance

Não foi identificada falha nesses fluxos que exigisse alteração funcional.
Nenhum código de terceiros foi copiado; os dois pacotes e o código do app
permanecem iguais ao commit de referência. O único aviso das suítes foi
uma depreciação de API do plugin de testes anyio/pytest, sem falha de teste.

Esta é uma conferência de retomada da implementação existente, não uma nova
qualificação independente de todas as equações nem uma aprovação de projeto.
Não foram adicionados modelos de rotação, chapa fina com alavanca, reforços
da coluna ou novas disposições de parafusos. A etapa da fila permanece em
revisão; os limites técnicos registrados em `END_PLATE_MOMENT_R01.md`
continuam vigentes.
