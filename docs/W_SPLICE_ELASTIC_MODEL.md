# Emenda W por talas — modelo elástico de distribuição

Preparado em 27/11/2026. Estado: hipótese mecânica adotada pelo usuário, com
equilíbrio e compatibilidade conferidos. **Integrado a uma prévia isolada de
revisão; ainda não substitui as duas rotas do aplicativo de produção e não
constitui aprovação resistente completa da ligação.**

## Integração em revisão

`streamlit run preview_w_splice.py` abre o formulário unificado com cinco
ações, talas internas opcionais, desenho cotado, JSON e Word. O resumo Word
contém exatamente duas tabelas editáveis. Foram executados 39 testes de
distribuição, grupos físicos, serialização, integração de componentes,
exportação e interface. Esse número não qualifica estados-limite ainda
pendentes.

O cálculo conserva os vetores distintos em cada plano de corte do mesmo
parafuso e as seções de equilíbrio antes/depois de cada fila. O piso de
45 kN utiliza a resultante das três forças, preservando os dois momentos
independentes em casos separados. A importação do modelo axial antigo
declara expressamente a mudança de caminho de N.

Permanecem em revisão o rasgamento em bloco e as rupturas combinadas das
regiões perfuradas sob flexão no plano das talas, a integração dos demais
estados-limite locais e o deslizamento biaxial quando solicitado. A prévia
não emite aprovação completa. A política de esforços mínimos continua
explícita; avisos de montagem não bloqueiam as exportações.

Foi localizada a referência Jönsson, *Generalized Block Failure*, Nordic
Steel 2015, DTU, para análise de blocos sob N/V/M. O próprio autor classifica
o método como aproximação, não limite inferior rigoroso, e apresenta
validação experimental de blocos C. **Não foi incorporado como resistência
da NBR nem adotado automaticamente.** Consulta ao projetista registrada
antes de qualquer adoção desse complemento:
https://www.steel.byg.dtu.dk/-/media/subsites/steel/bolted-connections/jonsson-paper.pdf

## Entradas confirmadas

Uma combinação estática simultânea, com os sinais preservados:

| Entrada | Significado |
| --- | --- |
| N | Força axial: tração positiva e compressão negativa |
| M forte | Momento de flexão no plano da alma |
| M fraco | Momento de flexão no plano das mesas |
| V alma | Cortante no plano da alma |
| V mesas | Cortante paralelo às mesas |

Os esforços já são combinados e majorados. A análise global e os efeitos
globais pertinentes pertencem ao modelo estrutural, conforme orientação do
usuário. Torção não foi solicitada. A identificação pelos nomes dos planos
evita presumir correspondência automática com os eixos locais do Robot.

## Fontes e distinção entre método e resistência

- NBR 8800:2024, versão corrigida 2025, arquivo fornecido: fonte das
  resistências e requisitos aplicáveis; não atribui a esta proposta uma
  partilha única das cinco ações entre as oito talas.
- Fakury, §10.14.7, páginas impressas 310–320, arquivo fornecido: referência
  da alocação convencional N/M forte nas mesas e V na alma. Os coeficientes
  antigos não substituem a norma atual.
- SCNZ CON3102, Hamid/Cowie, 2015, páginas 4–5 e figura 2: emenda sem crédito
  de contato entre pontas, flexão no plano da tala e grupo elástico de
  parafusos. PDF inspecionado visualmente:
  https://storage.scnz.org/steel-advisor/connections/CON3102.pdf
- SCI P358, seção 6.6, principalmente páginas impressas 185–186 e 195:
  geometrias de talas internas/externas e contribuições de área/inércia no
  eixo fraco. Seus coeficientes Eurocode não são importados para a NBR.
  https://steelconstruction.info/upload/Wiki-Files/a/a9/SCI_P358.pdf

O modelo de peças paralelas abaixo é uma **idealização mecânica adotada pelo usuário em 27/11/2026**.
As referências não são citadas como se prescrevessem todas as suas condições
de contorno. A matriz de rigidez independente verifica a dedução matemática,
não a correspondência com todo comportamento real possível da ligação.

## Hipótese adotada

Cada conjunto de talas de uma mesa é representado por barras prismáticas
elásticas paralelas, com mesmo módulo de elasticidade e mesmo comprimento
entre seções de extremidade. Em cada extremidade, o trecho W completo é
idealizado como uma seção rígida comum às talas. As peças têm compatibilidade
de deslocamentos e rotações nessas seções, conservando suas áreas, posições
e inércias próprias.

Isso **não é um engaste da barra na estrutura global**. É uma condição local
do modelo de distribuição entre as peças da emenda. A flexibilidade local
das mesas do W e a deformação relativa de contato dos furos não estão
representadas nesse submodelo. Não há crédito de compressão pelo contato
entre pontas dos perfis nem seção-caixão formada pelas talas para aumentar
a resistência à flambagem.

A distribuição interna em cada grupo de parafusos é uma segunda idealização:
grupo elástico de conectores iguais, sujeito às resultantes transmitidas
pela respectiva peça. Não se deve interpretar a composição desses dois
submodelos como uma análise única que já calcula deslizamento e todas as
flexibilidades da emenda. O usuário confirmou expressamente esta hipótese
em 27/11/2026. Ela deve permanecer declarada no app e na memória, sem
ser apresentada como uma partilha única prescrita pela NBR.

## Repartição entre as duas mesas e a alma

Mantém-se a alocação nominal convencional no braço h0 = d − tf:

    F superior = N/2 − M forte/h0
    F inferior = N/2 + M forte/h0

Cada conjunto de talas de mesa recebe M fraco/2 e V mesas/2. As duas talas
de alma recebem V alma, com a excentricidade real dos respectivos grupos
de parafusos. As contribuições de N/M forte da alma não são acrescentadas
ao mesmo tempo, evitando dupla contagem.

O braço h0 é nominal, como no modelo convencional existente. Com somente
talas externas, ele não representa por si só o centroide real de chapas
livres; a idealização local de transferência no W completo precisa permanecer
declarada. O módulo de distribuição não qualifica essa flexão secundária.

## Repartição nas peças de uma mesa

Adota-se x ao longo da barra e z transversalmente à mesa. Para cada tala i:

    Ai = bi ti
    Ii = ti bi³/12  (inércia própria no plano da chapa)
    zc = Σ(Ai zi)/ΣAi
    I = Σ[Ii + Ai(zi − zc)²]

Para força normal F, cortante Q e momento C no centro da emenda, referido
ao centroide zc, a solução do conjunto de barras com extremidades comuns é:

    Ni = F Ai/ΣAi − C Ai(zi − zc)/I
    Ci = C Ii/I
    Qi = Q Ii/ΣIi

Aqui a convenção de C é Σ[Ci − (zi − zc)Ni]. O momento no eixo fraco é
transferido tanto pela flexão própria das talas quanto pelo binário das
forças normais entre as tiras internas. **Não se divide automaticamente
esse momento em 50%/25%/25%.**

O cortante utiliza a soma das inércias próprias, sem os termos de eixos
paralelos. Essa diferença decorre da matriz do modelo: as forças normais
das tiras são constantes entre suas extremidades; a variação longitudinal
do momento decorre da flexão própria de cada peça. Dividir Q por área ou
pela inércia total seria outro modelo.

Com seções de extremidade em x = ±e, as ações aplicadas a cada tala são:

| Extremidade | Fx | Fz | Momento próprio |
| --- | ---: | ---: | ---: |
| Esquerda | −Ni | −Qi | −Ci − Qi e |
| Direita | +Ni | +Qi | +Ci − Qi e |

A distância e deve corresponder às seções adotadas no modelo da conexão;
não é um comprimento de flambagem. A integração ao app deve vincular esse
valor à geometria dos grupos e manter a mesma referência no desenho e MC.

## Parafusos e CIR

Para cada extremidade e cada peça, o grupo elástico usa as coordenadas
reais dos parafusos, em relação ao seu centroide:

    J = Σ(xj² + zj²)
    qx,j = Fx/n − Cgrupo zj/J
    qz,j = Fz/n + Cgrupo xj/J
    Rj = √(qx,j² + qz,j²)

As duas extremidades estão em série. Não se somam suas resistências.
Quando há tala interna e externa, cada plano de corte recebe a ação da
peça correspondente; dois planos físicos não significam duas parcelas
iguais de resistência disponível sob qualquer distribuição.

O CIR pode substituir o submodelo elástico do grupo quando sua relação
força–deformação e seu domínio forem qualificados. Ele considera a
redistribuição associada à deformação dos conectores e exige equilíbrio
iterativo. Não determina sozinho quanto cada tala externa/interna recebe,
nem substitui os estados-limite das chapas, furos e regiões dos perfis.
Uma descrição primária dos dois métodos está na documentação Bentley:
https://docs.bentley.com/LiveContent/web/RAM%20Elements%20Connection%20Design-v2026/Help/en/Topic/rc/Topic/Help/c-rc%20Analysis%20method.html

## Exemplo numérico exclusivo para validar o método

Valores sintéticos de teste; **não representam um projeto do usuário**.
Tala externa b = 200 mm, t = 10 mm, z = 0. Duas internas b = 100 mm,
t = 10 mm, z = ±60 mm. Ações em um conjunto de mesa:
F = 40 kN, Q = 15 kN, C = 4,66 kN·m. e = 150 mm.

| Peça | N (kN) | Q (kN) | C próprio no centro (kN·m) |
| --- | ---: | ---: | ---: |
| Externa | 20,00 | 12,00 | 2,00 |
| Interna em z negativo | 28,00 | 1,50 | 0,25 |
| Interna em z positivo | −8,00 | 1,50 | 0,25 |

O binário das forças normais das internas fornece os 2,16 kN·m restantes.
A soma das forças normais é 40 kN e a dos cortantes é 15 kN.
Uma interna fica comprimida mesmo com a resultante axial do conjunto positiva.

## Conferência realizada e trabalho restante

Código: `w_splice_overlay/lro/w_splice_distribution.py`.
Testes: `tests/test_w_splice_distribution.py`.
Resultado: 18 testes passaram em 27/11/2026. Abrangem cálculo manual de
grupo 2×3, grupo assimétrico, translação/rotação, reversões, cinco ações
assinadas, dados inválidos e comparação das repartições com a solução de
uma matriz completa 6×6 de barras e transformações de excentricidade.

Ainda falta: compor e conferir as
resistências NBR, as interações e os mecanismos de ruptura, integrar a
interface única, cotas, JSON e Word completo/resumido. O Word resumido
deve conter exatamente duas tabelas. Nenhuma alteração biaxial foi publicada
no aplicativo. A fila das demais ligações permanece parada nesta emenda.
