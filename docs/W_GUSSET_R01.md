# Contraventamento W–gusset–coluna W · WWG-R01

Escopo: ligação de extremidade sob esforço axial estático, já combinado e
majorado; parafusos por contato em corte simples e dois filetes na mesa da
coluna. Não cobre análise global da estrutura, fadiga ou sismo.

## Geometria e critérios declarados

- Diagonal: projeções laterais das mesas removidas; faixa central de largura tw
  preservada; altura d mantida. Usa-se a área conservadora d × tw, sem os raios.
- Folgas de 10 mm na horizontal até a coluna e ao longo do eixo até o retorno
  das mesas; borda inferior paralela, a 20 mm; superior a 35° do eixo.
- A margem superior na ponta é entrada explícita. O comprimento recortado
  resulta da furação e das distâncias de extremidade informadas.
- Rosca no plano de corte como padrão. Furos normais; rosca fora do plano e
  execução com broca são opções declaradas, com efeito nas resistências.
- A excentricidade unilateral e=(tw+tg)/2 é registrada. Sua idealização para
  esforço axial estático foi expressamente autorizada pelo responsável técnico
  por analogia ao item 6.1.8.2. Não se declara dispensa normativa específica W.
- Cada sentido de esforço presente é verificado com no mínimo 45 kN, item
  6.1.5.2. A entrada original é preservada; não há nova majoração da combinação.

## Verificações e alcance

Parafusos: cisalhamento e pressão de contato em ambas as partes. Diagonal e
gusset: escoamento, seção líquida e rasgamento em tração, com caminhos U/L
explícitos e Cts=0,5. Gusset: faixa nominal de Whitmore limitada pelo contorno
físico e pela projeção sobre a raiz soldada. A dispersão de 30° é complementar,
distinta dos 35° da borda geométrica.

Solda: grupo elástico de dois filetes, mantendo o momento real no plano relativo
ao centro da raiz. Coluna: envelope conservador de intensidade normal para
efeitos locais da mesa/alma; posição junto à extremidade é explícita.

Compressão: faixa retangular equivalente; comprimentos efetivos de flexão
informados pelo projetista, com identificação dos vínculos e do método. O valor
de Le deve ser o maior das direções de flexão. Usa-se o menor carregamento
elástico entre flexão e limite torsional sem contribuição do empenamento e a
curva de resistência de 5.3. O modelo de faixa não valida automaticamente a
equivalência entre uma chapa de largura variável e uma barra prismática.
Os comprimentos devem ser compatíveis com a geometria atual. Sem Le/fonte,
essa verificação permanece pendente. Sem contenção lateral relativa entre
mesas declarada e referenciada, a flambagem lateral da alma também permanece
pendente. Campos mistos de tração/compressão na raiz exigem avaliação específica.

Um aviso de detalhamento mantém os resultados disponíveis. Falhas resistentes
e verificações pendentes continuam identificadas na tela e nos dois Word.
Não há aprovação global quando existe verificação pendente.

## Fontes

ABNT NBR 8800:2024, com Errata 1:2025, arquivo fornecido pelo usuário: itens
5.2, 5.3, 5.7, 6.1.5, 6.1.8, 6.1.11, 6.2, 6.3 e 6.5. As remissões específicas
constam da versão completa da MC. Normas fornecidas não são redistribuídas.

Complemento para a largura efetiva: Bo Dowswell, “Effective Length Factors for
Gusset Plate Buckling”, Engineering Journal, 2006, p. 92.
https://ej.aisc.org/index.php/engj/article/download/877/876
Não foi adotado automaticamente um fator K dessa publicação para o detalhe.

Perfis e materiais são os do catálogo existente do aplicativo. A origem de
cada propriedade aparece na memória completa; conferir com o fornecimento.

## Verificação do software

Executar em um ambiente com requirements.txt e pytest:

```sh
python -m pytest -q tests/test_w_gusset_engine.py
python -m pytest -q tests/test_w_gusset_ui.py
python -m pytest -q test_catalogue_home.py
```

Os testes conferem dimensões aprovadas, equações com valores independentes,
unidades, esforços mínimos, rosca, equilíbrio da solda, pendências de
compressão, furos impossíveis, avisos sem bloqueio, arranjo editável, navegação,
invalidação de resultados antigos e contrato de duas tabelas nativas no resumo.
Os dois DOCX do exemplo foram renderizados e conferidos visualmente: resumo
de duas páginas e completo de cinco páginas. A paginação varia com os dados.
Testes de software não substituem a validação do projeto pelo responsável técnico.
