# Base com porca de nivelamento — implementação e resultados

**Atualização posterior:** o usuário autorizou o furo ajustado à haste
somente no modelo elástico, mantendo o furo real no desenho e verificações.
A pendência de decisão abaixo está resolvida. O gerador atual usa superfícies
coincidentes e nós independentes no contato haste–furo, sem deslocamento
virtual `*CLEARANCE`. Os resultados e limitações numéricas deste documento
pertencem à montagem anterior; não comprovam a nova geometria elástica.

30/11/2026. **Convergência local não concluída; sem liberação resistente
ou alteração do Streamlit.** Este registro prevalece sobre as anotações
anteriores de que havia somente preparação geométrica.

## Implementação

`ContactAssembly` e `tools.base_cfe.current` geram sólidos C3D10 com porca
inferior diretamente apoiada na placa, sem arruela inferior. O grout toca a
placa fora da projeção da porca, envolve as hastes e possui contorno exterior
a 45°. Não há contribuição por atrito, pré-tração ou arruelas soldadas.
As duas rotas de V são separadas: contato haste–furo ou barra. As ações
axiais dos chumbadores continuam ativas.

As porcas são colares elásticos equivalentes, com dimensões e referência
obrigatórias. A porca inferior deve ultrapassar o furo físico. Não foi
escolhida uma dimensão comercial para um projeto. Furos físicos, diâmetro
nominal e de passo permanecem distintos.

O cálculo usa CalculiX 2.24, materiais elásticos e pequenos deslocamentos,
com contato unilateral. Os corpos são separados nas interfaces de contato.
A ponta de cada haste está ligada ao concreto por equações coincidentes,
na profundidade informada. Não se infere capacidade do concreto.

O pós-processador verifica equilíbrio global e integra tensões dos pontos
de Gauss para conferir as forças de apoio independentemente. Cortes
circulares recuperam forças e momentos locais nas hastes; reações na ponta
enterrada não são forças locais junto à placa. Na placa, a integração
adaptativa na espessura separa erro de quadratura e erro de malha.
O comparador conserva entradas e locais físicos dos cortes; não escolhe
tolerância resistente nem declara convergência automaticamente.

## Resultados executados

**Todos os casos são sintéticos**, não exemplos aprovados. Entradas, campos
locais e hashes constam em `BASE_CFE_CURRENT_DIAGNOSTICS_20261130.json`.
N=40 kN, M=3 kN·m, V=2 kN; meia geometria; W de 80 × 60 mm, placa de
180 × 140 × 25 mm, quatro hastes e seis nervuras. Furo de 22 mm, porca
inferior equivalente D=30 mm/h=12 mm e grout de 30 mm são dados explícitos
de teste, **não valores normativos**. O bloco e suas restrições laterais
e inferiores pertencem ao diagnóstico.

| Rota: barra | Fator de malha | Nós | Elementos | K normal (N/mm³) | Tempo do solver | Erro de equilíbrio normalizado |
|---|---:|---:|---:|---:|---:|---:|
| Diagnóstico inicial | 3 | 31.285 | 16.073 | 1.000.000 | 169,7 s | 1,28 × 10⁻⁵ |
| Refinamento | 2 | 37.075 | 19.291 | 1.000.000 | 250,0 s | 1,29 × 10⁻⁵ |
| Sensibilidade de K | 3 | 31.285 | 16.073 | 10.000.000 | 207,6 s | 1,28 × 10⁻⁵ |

As três execuções concluíram os incrementos e passaram na recuperação
independente de forças. Os fatores 3 e 2 são malhas grosseiras de diagnóstico,
acima do tamanho inicial do adaptador. Jacobianos positivos não demonstram
convergência.

Na grade de 36 pontos, aumentar K em 10 vezes alterou os componentes de
momento da placa em até **0,102%**; refinar a malha de 3 para 2 alterou em
até **14,070%**. Cada percentual é a maior diferença entre componentes
nos mesmos pontos, dividida pelo maior componente no par comparado.
Não é a variação de um máximo global garantido ou critério de aceitação.

A penetração máxima na saída nodal média passou de 0,000045689 para
0,000005026 mm com o aumento de K. Essa média nodal não é limite pontual
garantido. A tração local de A2 ficou próxima de 3,94 kN; ainda há variação
de momentos. Para forças quase nulas em A4, consultar a diferença absoluta,
pois percentuais relativos podem parecer grandes sem grande força envolvida.

**68 testes de software passaram**, incluindo geração de malhas das duas
rotas, contatos separados, conservação dos furos, integração de seção
analítica N/V/M/T e integração na espessura com salto de tensão. Não são
aprovação resistente.

## Opção pelos chumbadores: resultado rejeitado

Quatro ensaios planos reproduziram a solução analítica com `*CLEARANCE`,
incluindo a complacência p/K e folga virtual zero sobre afastamento físico
de 2 mm. O código oficial aplica o deslocamento virtual gradualmente no
passo. O ensaio plano ficou correto com aplicação integral em um passo;
as tentativas com incrementos de 25% foram rejeitadas.

Isso **não validou o contato cilíndrico**. A montagem haste–furo concluiu
o solver, mas gerou pressão nodal artificial de aproximadamente 98.562 MPa
e erro normalizado de equilíbrio de 4,46 × 10⁻⁴, acima da conferência numérica
de 10⁻⁴. O resultado foi rejeitado e não entra nos comparativos aceitos.

Mortar apresentou incompatibilidade com equações de ponta/nós quadráticos
e, na tentativa com pontas compartilhadas, com interseções de superfícies
slave/master. A variante de pontas compartilhadas não foi mantida. Uma
tentativa do solver iterativo no caso da barra não concluiu em 120 s e não
foi adotada como aceleração demonstrada.

Foi perguntado ao usuário se admite furo ajustado **somente no modelo
elástico**, reconhecendo a alteração de rigidez local, ou se prefere
preservar o furo real também na malha e continuar o desenvolvimento do
contato virtual. **Decisão pendente; silêncio não foi tratado como resposta.**
Desenho e verificações de seção líquida devem conservar o furo real.

## Pendências

- Resolver a representação haste–furo após a decisão acima.
- Refinar os esforços locais da placa: diferença de 14% ainda presente.
- Completar cortes de nervuras/soldas, compressão, tração, inversão e
  comparação independente da montagem completa.
- Conferir dimensões/referência das porcas e do furo para entradas reais.
- Integrar resistência, interface e exportações após validação.

O pacote publicado permanece inalterado; **não é necessário reboot**.

## Reproduzir

Python, numpy, scipy, gmsh e executável CalculiX 2.24:

```bash
python -m tools.base_cfe.contact_patch --current-contact \
  --executable /caminho/ccx_2.24 --output-dir /tmp/patch_atual
python -m tools.base_cfe.current --case nmv --shear-path shear_lug \
  --mesh-factor 3 --contact-method penalty --normal-penalty 1000000 \
  --executable /caminho/ccx_2.24 --output-dir /tmp/base_atual --timeout 360
python -m tools.base_cfe.inspect_current --directory /tmp/base_atual \
  --sampling docs/BASE_CFE_CURRENT_SAMPLING_20261130.json
```

`--library-dir` indica bibliotecas exigidas pelo executável. A grade acima
pertence somente ao diagnóstico sintético. Modelos, saídas incompletas ou
troca de cargas não são aceitos como estudo de convergência.

## Fontes

- [Manual oficial CalculiX 2.24](https://www.dhondt.de/ccx_2.24.pdf):
  §§6.7.7–6.7.8, §7.14 (`*CLEARANCE`) e §7.129 (`*SURFACE BEHAVIOR`).
- [Código-fonte oficial](https://www.dhondt.de/ccx_2.24.src.tar.bz2):
  `adjustcontactnodes.f`, `gencontelem_f2f.f` e `springforc_f2f.f`.
- Definições do usuário em `BASE_CISALHAMENTO_ESCOPO.md`. Nenhum critério
  resistente novo foi atribuído à NBR 8800 a partir do solver.
