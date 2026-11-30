# Base W engastada — pesquisa de implementação reutilizável

30/11/2026. Pesquisa solicitada pelo usuário para reduzir o custo de novas
tentativas do motor local. Foram consultadas fontes primárias de projetos
Python, documentação Ansys/SolidWorks e buscas de literatura. A inspeção foi
documental e de código; nenhum dos programas externos foi executado ou
qualificado para a base LRO nesta etapa.

## Correção posterior do escopo, 30/11/2026

O usuário esclareceu que V será resistido pelos chumbadores por contato
haste–furo, sem arruelas soldadas, ou por barra de cisalhamento. Não haverá
contribuição resistente do atrito placa–apoio. Ver
`BASE_CISALHAMENTO_ESCOPO.md`. A pesquisa inicial incluiu atrito como
requisito indevidamente; sua ausência não deve eliminar candidatos.

O contato normal para compressão/abertura permanece. O `anchorplate`
examinado não fornece o caminho no plano para V nos chumbadores; portanto,
a correção não o transforma, por si só, em substituto completo. Não se
executou nova simulação ou busca nesta correção.

## Resultado da pesquisa inicial, sob o escopo então usado

Há referências claras para partes da modelagem, mas não foi encontrada, nas
fontes examinadas, uma implementação pronta que substitua diretamente a base
W com seis nervuras, contato normal/tangencial e recuperação dos esforços
locais. Não se conclui que tal implementação inexista.

| Fonte primária | O que oferece | Limite para esta base |
|---|---|---|
| [anchorplate](https://github.com/sflabbe/anchorplate), README e `pyproject.toml` | Python com scikit-fem; placa Kirchhoff–Love/Morley, apoio Winkler só à compressão, chumbadores pontuais e aplicação de Fz/Mx/My | Sem membrana no plano ou cortante nos chumbadores; apoio simplificado. Útil para comparação de flexão/contato normal, sem cobrir as duas opções completas. A ausência de atrito tangencial não é impedimento no escopo corrigido. |
| [PyMechanical — Bolt pretension](https://mechanical.docs.pyansys.com/version/stable/examples/gallery_examples/01_basic/bolt_pretension.html) | Exemplo Python oficial que importa geometria e materiais, configura contatos, malha, etapas, parafuso e pós-processamento | É uma montagem parafusada de exemplo, não a geometria desta base. Exige adaptar o modelo e os dados declarados. |
| [SolidWorks Simulation 2024 — Connector: Bolt](https://help.solidworks.com/2024/english/SolidWorks/cworks/r_connector_bolt.htm?id=26.15.6.2.0) e [Contact Problems](https://help.solidworks.com/2024/English/SolidWorks/Cworks/c_Contact_Problems.htm) | Orientações para Foundation Bolt, parede virtual e problemas de contato | Referência de montagem no solver comercial; não é um motor Python independente nem demonstra a convergência dos esforços locais desta base. |
| [Osdag](https://osdag.fossee.in/home) e [BasePlateConnection](https://github.com/osdag-admin/osdag-core/blob/main/src/osdag_core/design_type/connection/base_plate_connection.py) | Aplicação Python de dimensionamento; código contempla famílias de bases e referências de cálculo | O projeto declara IS 800:2007. Não se identificou nessa inspeção uma substituição pronta do presente modelo local. Critérios e fatores não podem ser transplantados silenciosamente para a NBR. |

O [guia de instalação PyMechanical](https://mechanical.docs.pyansys.com/version/stable/getting_started/installation.html)
exige Ansys Mechanical instalado e licenciado. O script Python não dispensa
esse solver. Sua disponibilidade para o usuário não foi presumida.

No `anchorplate`, a listagem da raiz e o `pyproject.toml` examinados não
declaravam licença; a consulta a `LICENSE` retornou arquivo não encontrado.
Nenhum código desse repositório foi incorporado. Uma eventual reutilização
exige confirmar os termos aplicáveis, além da adequação técnica.

## Encaminhamento

Aplicada a orientação do usuário: não havendo um atalho demonstrado para o
conjunto, pausar a base e retomar a end plate de momento. Nenhuma nova rodada
de simulação da base foi iniciada. O estado numérico de 29/11 foi preservado;
as tentativas incompletas continuam sem aceitação.

Para retomar a base, o exemplo Ansys é uma referência concreta de automação
e o SolidWorks fornece instruções de modelagem de contato. Ainda seria
necessário reproduzir a geometria, os vínculos e as ações efetivamente
declarados, comparar as forças nos chumbadores e os esforços nos cortes da
placa/nervuras, e demonstrar estabilização com refinamento. Não foram
adotados coeficientes de atrito, tolerâncias ou pré-tração dos exemplos como
dados do projeto. A aprovação resistente e a integração ao app continuam
pendentes.
