# W–gusset–coluna W — WWG-R03

Revisão de 27/11/2026, solicitada após a publicação da WWG-R02.

## Projeto JSON

Na barra lateral: **Salvar projeto JSON** e **Abrir projeto salvo**. O arquivo
pode ser salvo antes do cálculo, inclusive com o formulário incompleto.
Todas as entradas de `Case` são preservadas, também quando seus controles
estão ocultos: forças, perfis, geometria, materiais, parafusos, soldas,
contenção da coluna, métodos de estabilidade, comprimentos, fatores e fontes.

Contrato: `schema_version = 1`, `connection_type = w_brace_gusset`, unidades
internas N/mm/MPa/graus, entradas em `connection` e propriedades dos dois
perfis em `catalogue_profiles`. As forças continuam em kN no formulário.
Valores originais em N são conservados enquanto o usuário não editar a força.

A importação valida identidade, formato, unidades, tipos, limites dos controles,
opções dos catálogos e propriedades dos perfis antes de substituir qualquer
entrada. Arquivo inválido, incompleto ou de outra família mantém o projeto
atual e os resultados existentes. Importação válida invalida o cálculo anterior
e requer recalcular. Resultados eventualmente acrescentados ao JSON não são
usados como aprovação. Nenhum dado técnico ausente é completado na importação.

## Le automático da faixa do gusset

O usuário solicitou K fixo e Le automático para esta tipologia: diagonal W
com alma parafusada a uma face do gusset, ligado somente à mesa da coluna W
por dois filetes. Adota-se o modelo de faixa equivalente já existente, agora
com **K = 1,20** e **L = G eixo** no modo automático. O valor é uma referência
complementar AISC; não é apresentado como fator prescrito pela NBR 8800.

G eixo mede da face da coluna até o eixo da posição de parafusos mais próxima
da coluna, na direção da diagonal. Na convenção geométrica do aplicativo:

`L = brace_end + (10 + d × sin(theta)/2) / cos(theta)`

`Le = 1.20 × L`

O comprimento acompanha o perfil, o ângulo e a posição da furação. Não é a
altura vertical do gusset, seu perímetro, a borda inclinada, a folga de 10 mm
ou o comprimento total da diagonal. A medida é identificada no croqui;
K, L, Le, método e referência aparecem nas duas versões da memória.

### Referência e escolha do fator

- Dowswell, B. (2006), *Effective Length Factors for Gusset Plate Buckling*,
  Engineering Journal 43(2), 91–102: Tabela 1, p. 99, registra K = 1,20 e l1
  para single brace segundo AISC Manual 1995. Figuras 3–4, p. 93, identificam
  a largura efetiva e os comprimentos.
  https://ej.aisc.org/index.php/engj/article/download/877/876/876
- RISAConnection, *Vertical Brace Connections*, seção **Compression Checks**:
  usa o comprimento no centro da faixa de Whitmore e K = 1,20 para gussets
  apoiados em apenas uma borda; atribui o critério ao AISC Design Guide 29.
  https://help.risa.com/risahelp/risaconnection/Content/Design%20Checks/Vertical%20Brace%20Connections.htm

Não se adotou a redução para K = 0,70 proposta na Tabela 7 de Dowswell.
O próprio artigo exclui ensaios com excentricidade fora do plano da base
comparativa (p. 95), e a união unilateral desta aplicação não demonstra
contenção lateral pelo perfil. O critério de extremidade estática autorizado
pelo responsável técnico permanece declarado; esta revisão não converte essa
autorização em uma dispensa normativa geral para qualquer W recortado.

O modo manual do gusset fica em **Ajuste avançado — estabilidade do gusset**,
com Le direto ou K × L e referência explícita. Seus dados permanecem guardados
ao voltar ao automático. O trecho recortado da diagonal e a contenção local
da coluna são componentes separados e não recebem o K do gusset. A verificação
global da barra continua no Robot. As equações resistentes da NBR, a largura
simétrica limitada ao contorno físico e as verificações existentes não mudam.

## Verificação

Testes cobrem ida e volta de todos os campos, rascunho vazio, modos de
estabilidade, rejeição atômica de arquivos inválidos, N/kN, entradas ocultas,
atualização geométrica do Le e equivalência de resistência com o mesmo Le
informado manualmente. O resumo Word continua com exatamente duas tabelas.

No pacote de produção, apenas os quatro módulos W-gusset foram alterados.
O código das demais famílias permanece idêntico ao commit publicado anterior.
