# W 250 × 44,8 • Limites de aplicação da R19

Em **Base W sem enrijecedores · flexão biaxial**, selecionar **Modelo 3D**. O catálogo preserva as 52 soluções da R11 e afasta C1ct, com contato direto entre o perfil e a chapa. Há 22 casos adicionais. Os 73 estados disponíveis incluem variantes de malha, junta e detalhamento. As [equações da R17](BASE_W250_R17.md) permanecem válidas para o modelo de estudo. A moldura laranja indica que a verificação automática ainda está bloqueada.

## Decisão sobre os filetes

Toda a carga passa pelos oito filetes. A referência resistente por comprimento vem da ABNT NBR 8800:2024, versão corrigida, Tabela 9. A solução estática conserva em cada garganta as três forças e os três momentos calculados pelo MEF. O controle de equilíbrio não comprova ductilidade, rotação disponível nem capacidade do metal-base.

| Casos | Resultado da solda | Uso |
| ---: | --- | --- |
| 20 | Ambos os índices elásticos abaixo de 1 | Manter os controles da chapa, do perfil, das hastes, do concreto e da execução. |
| 29 | Pico na garganta, índice por comprimento abaixo de 1 | Conferir rigidez, terminação, compatibilidade e metal-base. |
| 23 | Excesso por comprimento, campo estático possível | Exigir justificativa da redistribuição. Não reduzir a demanda automaticamente. |
| 1 | B170 com limite estático inferior acima de 1 | Rever a ligação. |

Se o intervalo do mínimo estático incluir 1, o resultado é inconclusivo. Não foi fixado um limite arbitrário de deformação. O cálculo por resistência da solda não dispensa as verificações separadas do metal-base.

## Apoio unilateral

Para compressão C em kN e distâncias u e v do centro da reação às bordas mais próximas de uma chapa B × L em mm, o pico em MPa satisfaz

    p ≥ 1000 C / min(A líquida, 2 L u, 2 B v, 4,5 u v).

Para dado pico, uma faixa encostada na borda minimiza a distância do centro da carga à borda. Isso fornece os dois limites de faixa. Para o canto, com x e y medidos a partir das bordas, a integral da parte positiva de 1 − x/(3u) − y/(3v) no quadrante é 1,5 u v. Ponderada pela pressão, a integral é pelo menos um terço da força. As faixas e o canto ignoram os vazios, o que mantém o limite necessário. A área líquida considera os quatro furos. Se u ou v for nulo com C positivo, não existe pressão finita em uma área positiva para essa resultante.

A comparação com a referência sem confinamento serve como alerta de equilíbrio. Um valor inferior à referência não verifica a pressão local. O cálculo não resolve a fundação ou o fuste global. A mudança de fuste reavalia os cones, as bordas e os demais modos da ancoragem local com as mesmas reações. Não se atribui resistência à armadura mínima nem à solda de arruela. O corte pressupõe contato das quatro hastes e despreza atrito.

## Conferência

Usar Python 3.12. Rodar `python -m pytest -q tests/test_w250*.py` e `python -m streamlit run app.py`. A documentação do [IDEA StatiCa para soldas](https://www.ideastatica.com/support-center/support-center-knowledge-base/check-of-welds-according-to-eurocode) descreve um tratamento plástico próprio. O [modelo de apoio](https://www.ideastatica.com/support-center/support-center-knowledge-base/concrete-block) usa contato compressivo deformável. O [relatório do PROFIS, p. 5](https://files-ask.hilti.com/original/d5/d5h6mqhdfl.pdf#page=5) mostra a equação de excentricidade do ACI 318-19. A comparação é documental. Não houve ensaio físico ou execução comercial desta base.
