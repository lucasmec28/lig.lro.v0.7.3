# Molduras do catálogo de ligações

O verde indica que há verificação documentada da rotina no escopo local que o cartão descreve. Uma rotina pode exigir dados de projeto, contenções declaradas ou um procedimento de soldagem específico. O laranja identifica famílias com lacunas do método, variantes parciais ou documentação insuficiente. A classificação é conservadora para cartões com mais de uma variante.

A moldura não avalia a geometria exibida, a combinação ou o projeto do usuário. A conferência da rotina também não certifica fabricação, montagem ou estabilidade da estrutura. O cálculo e os avisos próprios de cada ligação continuam determinando seu resultado.

## Critério de revisão em 15/12/2026

Foram confrontados o escopo das famílias em [guided_selection.py](../w_gusset_overlay/lro/guided_selection.py), a auditoria histórica de 25 famílias em `docs/AUDITORIA_CATALOGO_0958.md` dentro de `codigo_lro.zip`, os registros de validação desse pacote e as revisões posteriores. As referências a itens nesta tabela usam a numeração da auditoria.

| Famílias com moldura verde | Fundamentação dentro do escopo local |
|---|---|
| Bases W rotulada e no eixo forte | [Tipo 2](BASE_ROTULADA.md) e [Tipo 1](BASE_UNIAXIAL.md) |
| End plates rotulada e engastada | Revisões EP-NV e de momento no [histórico](../README.md), item 4 e respectivos domínios |
| Contraventamento W | [WWG-R04](W_GUSSET_R04.md), com comprimentos efetivos e restrições declaradas |
| Emenda W com talas parafusadas e emenda W soldada de topo | Revisões de emenda da [fila](FILA_LIGACOES.md) e memórias de método do pacote, itens 9 e 15 |
| Cantoneiras duplas R015, R016 e R017 | Validações específicas do pacote. O recorte exige informar o travamento |
| Cantoneiras axiais 1L e 2L | Itens 13 e 14, apenas a extremidade declarada |
| Gussets dos itens 16 a 20 | Geometrias e cargas dentro do domínio informado, incluindo o corte completo no canto |
| Cantoneiras de apoio simples e duplas | Itens 21 e 22, cortante descendente e estado final |
| Viga com apoio direto entre mesas e console enrijecido | Item 24 e exemplos de `docs/INTEGRACAO_CONSOLE.txt` do pacote |

| Famílias com moldura laranja | Motivo para manter a revisão aberta |
|---|---|
| Single plate | Há cenários parciais na alma de viga |
| Duas talas na alma da coluna ou da viga | [Nervura e contato da coluna](DUAS_TALAS_R02.md) e [painel da viga](TALA_DUPLA_VIGA_VIGA.md) |
| Base W engastada anterior e base U | Legado com hipóteses de arruela a confirmar e transferência parcial na base U |
| Base W biaxial e base com duas chapas laterais | [R03 e R20](BASE_W250_R20.md), [R29 em validação para transferência de corte e montagem](BASE_W250_R29.md) e [componentes complementares](BASE_ENRIJECIDA.md) |
| Viga sobre viga com chapa e apoios com variantes | Transferência fora do plano e casos parciais, itens 23 e 25 |
| Emenda W com talas soldadas | Modelo registrado como candidato no relatório da rotina |

A lista positiva está em [catalogue_ui.py](../w_gusset_overlay/lro/catalogue_ui.py). Novas famílias recebem laranja por padrão. Ao mudar a classificação, registrar o fundamento e atualizar a lista, os testes e a assinatura do módulo em `app.py`.
