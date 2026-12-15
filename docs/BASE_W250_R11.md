# Placa de base sem enrijecedores · estudo 3D R11

No catálogo, abra a base W biaxial e escolha **Modelo 3D · W 250 × 44,8 · R11**. A R03 por componentes continua como opção inicial. Os dois caminhos mostram medidas adotadas, mínimos, máximos aplicáveis e dimensões indicadas pela norma. A referência geométrica da ação muda entre eles. Transporte o momento se mudar seu ponto de aplicação.

## Casos de estudo

São 52 resultados para ações majoradas no plano médio. X paralelo às mesas e N positivo em compressão. O vetor físico é (Vx, Vy, −N), com momentos (−Mx, −My, 0). O perfil é A572 Gr. 50, a placa A36, os filetes E70 e as hastes ASTM F1554 Gr. 55. Abrir um caso calculado dispensa o processamento da malha 3D. As dimensões do fuste podem variar sem repetir a análise somente sob a hipótese de base rígida.

| Caso | N (kN) | Mx e My (kN·m) | Vx e Vy (kN) |
|---|---:|---|---|
| Bt32 | −100 | 10,607 e 10,607 | 12 e −16 |
| C1t32 | 600 | 0 e 0 | 0 e 0 |
| T1t32 | −160 | 0 e 0 | 0 e 0 |

Os casos são exemplos numéricos. Os rótulos C1 e T1 identificam combinações do estudo. Os sufixos t, H, D, I e J distinguem espessura, embutimento, haste, refinamento e terminação. Os sufixos soft e hard variam a rigidez da junta. O sufixo curta altera o comprimento deformável. C1ct considera apoio direto do perfil como sensibilidade. A malha inclui oito cordões, filetes de alma de 6 mm e concordância nominal de 10 mm.

## Critérios e limites

- A memória Word completa ou resumida registra os resultados, as premissas e os itens pendentes. O JSON reúne os resultados detalhados. Mantenha o arquivo de entradas para repetir uma combinação livre.
- O MEF da R11 é elástico. Usa apoio unilateral rígido, junta adicional G/a na garganta, contato radial simultâneo nas quatro hastes sem atrito e sem mobilizar arruelas soldadas. A geometria preserva o furo alargado. Comprovar a transferência de corte no detalhe real. A verificação completa das arruelas e a rigidez de engaste ficam pendentes.
- O índice de solda por comprimento é sensível à representação da garganta e das pontas. A resistência é avaliada após o equilíbrio. A média de pressão no apoio rígido é indicativa. Mesmo um índice inferior a um não libera a ligação. Confirmar compatibilidade de deformações e pressões locais em análise própria.
- ABNT NBR 8800:2024 com Errata 1 de 25/02/2025. A Tabela 18 orienta a solução padronizada e não enquadra a flexão biaxial com aço Gr. 55. Adotar graute expansivo com resistência característica mínima igual a duas vezes o fck do concreto. Diferenciar altura até a ponta da haste e profundidade até o apoio da porca. O concreto requer projeto conforme NBR 6118.
- A ancoragem local segue como referência complementar o ACI 318-19, capítulo 17, e o AISC Design Guide 1, 3ª edição. Consultar [tração](../w250/Tracao.md) e [corte](../w250/Corte.md). A armadura geral não é computada no cone. A alternativa de armadura dedicada exige comprovação do caminho das forças e desenvolvimento nos dois lados. Não há verificação global do fuste, da fundação ou do solo.

## Reprodução local

Use Python 3.12 de 64 bits com as assertivas ativas. Na raiz do repositório, instale as dependências e abra o app.

```sh
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Combinações inéditas requerem CVXOPT com CHOLMOD e memória livre para fatorar o sistema. Quando a memória do servidor for insuficiente, execute localmente. Para resolver diretamente um arquivo de entrada exportado, em um terminal compatível com redirecionamento de entrada, use o comando abaixo.

```sh
python w250/modelo/execucao.py < entrada_W250.json > saida_W250.json
python -m unittest discover -s tests -p 'test_w250*.py'
python -m unittest discover -s tests -p 'test_medidas_w.py'
```

O arquivo `w250/resultados.zip` guarda resultados JSON e máscaras iniciais de contato. As máscaras são estimativas iniciais. O cálculo confere novamente o equilíbrio e a compatibilidade de contato.
