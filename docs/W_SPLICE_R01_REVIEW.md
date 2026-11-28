# Emenda W por talas — revisão iniciada em 27/11/2026

Registro histórico da análise inicial. Atualização de 28/11/2026: após a
discussão biaxial, o usuário autorizou explicitamente o escopo N de tração/
compressão, momento apenas no eixo forte e um cortante. A emenda unificada
com talas internas opcionais foi implementada no ramo de revisão no commit
`affd28a`. As perguntas abertas abaixo pertencem à análise inicial e já não
são pendências desse domínio. A prévia biaxial permanece separada; não
atribuir suas cinco ações ao módulo N/M forte/V. A etapa corrente é a base
engastada, conforme `FILA_LIGACOES.md`.

## Solicitação do usuário

Uma única ligação no catálogo em lugar de “Emenda W · tração axial” e
“Emenda W · N/M/V”. Tração, compressão, momentos e cortante; entradas claras,
automações, desenho dinâmico cotado, JSON de entradas e memórias Word
completa/resumida. Resumo com exatamente duas tabelas: entradas/propriedades
e resultados. Foco nos mecanismos principais, sem criar critérios.

## O que existe

Pacote de produção lido: commit `2b6068302edf64d71c42b8dc1f02e782c98a0c69`.
O pacote histórico contém ambos os modelos. Não são simples duplicatas:

| Item | Axial M004 | Convencional N/M/V |
| --- | --- | --- |
| Forças | N positivo, M/V/T nulos | N e M/V assinados |
| Partilha | N entre alma e mesas por área | N/M integralmente nas mesas; V/Ve na alma |
| Talas | 2 externas, 4 internas e 2 de alma | 4 ou 8, com internas opcionais |
| Momento | Não contemplado | Apenas eixo forte; eixo fraco excluído |
| Malha da alma | 2 posições × 3 níveis por lado | 2 posições × 3 níveis por lado |
| JSON | Modelo axial próprio | Modelo convencional próprio |
| Memória | Modelo axial | Completa extensa, sem resumo de duas tabelas |

As ações N/M/V da rota convencional mantêm seus sinais. Compressão não é
convertida em tração. O conjunto de verificações locais já inclui talas,
parafusos, contato/rasgamento e região perfurada dos perfis. A verificação
global opcional é separada e pode permanecer no Robot, conforme escopo
definido pelo usuário.

## Fontes efetivamente reconferidas nesta revisão

- Arquivo fornecido `NBR 8800-24-25.pdf`: página física 92, impressa 70,
  itens 6.1.5 e 6.1.6, inspecionada visualmente. O piso de 45 kN de 6.1.5.2
  é distinto da recomendação de 6.1.5.3, cuja adoção cabe ao responsável.
- Arquivo fornecido `Livro Fakury - Dimensionamento de Elementos Estruturais
  de Aço e Mistos Aço e Concreto-4.pdf`: páginas físicas 57–59, 61–65 e 67,
  impressas 310–312, 314–318 e 320. O exemplo 10.14.7 fundamenta N/M nas
  mesas, V nas talas de alma, compressão da tala entre filas de parafusos,
  rasgamento, flexão e tensões combinadas na tala de alma, grupo excêntrico
  de parafusos e alternativa com talas internas. O exemplo usa norma antiga;
  coeficientes antigos não substituem a NBR atual fornecida.
- Documentação histórica do repositório: `W_CONVENTIONAL_NMV_SCOPE.md`,
  `CONVENTIONAL_W_IMPLEMENTATION_CONTRACT.md`,
  `PARAMETRIC_DOMAIN_ADDENDUM.md`, `CONVENTIONAL_SPLICE_AUDIT0914_METHOD.md`.
  São registros da implementação, não substitutos da fonte normativa.

## Pontos concretos a simplificar

1. Uma entrada de catálogo e formulário. O modelo convencional é candidato
   a núcleo por já contemplar os sinais de N/M/V. A mudança de partilha de
   um JSON axial antigo deve ser declarada; não transformar um resultado
   antigo silenciosamente nem reutilizar uma aprovação armazenada.
2. Comprimentos das talas, contagens, furos e comprimentos locais derivados
   devem acompanhar a geometria. Relações do modelo devem ser calculadas,
   evitando pedir duas medidas dependentes e depois acusar inconsistência.
3. Cotas e indicação dos eixos/esforços devem acompanhar o projeto real.
   N positivo traciona; N negativo comprime. Entradas são ações simultâneas
   já combinadas e majoradas, sem nova majoração de cargas.
4. Agrupar resultados pelo componente/mecanismo governante e preservar
   solicitação, resistência, unidade, caso e referência da mesma linha.
   Não somar capacidades das duas extremidades em série.
5. O código atual contém telas adicionais de contato x/y e interação líquida
   linear V/M expressamente identificadas como não normativas. Sua função
   será revista; não apresentá-las como requisitos da NBR. Remoção do núcleo
   de aprovação exige conservar os estados-limite fundamentados na fonte.
6. Avisos de montagem, desvios do preset industrial, recomendações, limites
   reais de resistência e geometria impossível devem ser distintos. Um aviso
   não deve apagar resultados independentes nem impedir a exportação.
7. A seleção da recomendação 6.1.5.3 não pode virar uma pendência genérica
   escondida. Expor uma escolha compreensível e preservar sua decisão no JSON
   e na memória. Não inferir dispensa da recomendação apenas por N ser majorado.
8. Global no Robot; parâmetros de serviço/deslizamento só quando aplicáveis.
   Resumo Word com duas tabelas editáveis e conclusão fiel aos resultados.

## Definição técnica em aberto

Pergunta enviada ao usuário: somente momento no eixo forte do W ou também
momento no eixo fraco? As duas rotas existentes não cobrem flexão biaxial.
Esse ponto muda a partilha de forças, os grupos de parafusos e as interações;
não é apenas acrescentar mais um campo de entrada. Não afirmar cobertura
biaxial nem publicar uma unificação apresentada como completa antes de resolver.

## Validação planejada após fechar o domínio

Casos de tração, compressão, momento e cortante, suas combinações e reversões;
equilíbrio dos grupos; falha resistente real; aviso sem bloqueio de exportação;
troca de geometria; ida/volta pelo catálogo; importação sem perda de entradas;
resultado antigo invalidado após edição; duas tabelas no Word resumido;
correspondência entre desenho, JSON e cálculo. As fontes e os testes devem
ser suficientes para o domínio escolhido, sem abrir novas verificações globais.
