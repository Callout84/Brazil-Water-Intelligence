# Homologação — AQUA NEXUS v1.2 / Living Water

Data: 30/12/2026 · PR [#1](https://github.com/Callout84/Brazil-Water-Intelligence/pull/1) · revisão exclusivamente visual.
Base: v1.1 (38f346d8733555433f06c032b677bb9a8362228f). Correção original de Izumi: fix/aqua-nexus-water-motion (56ee23f8b6e4f593e4acf4414fdab23e0b15d6bc).

## Integridade

- python scripts/verify_checkpoint.py: 43/43 arquivos protegidos presentes e idênticos; cinco arquivos HTML brutos de terceiros já excluídos da distribuição pública.
- python dashboard/build.py: regenerou **somente o HTML** com 16.280 registros Gold existentes. As duas entradas dashboard/index.html e index.html são idênticas.
- SHA-256 dos dois HTML: f9b45e3f7bc84f4b16e7bd558f2456dcf5056a5136c5fb2dc373482d16852a13.
- 35 arquivos rastreados da arquitetura analítica e infraestrutura comparados diretamente com a v1.1: nenhum modificado. Three.js, Plotly, payload Gold/MLOps e trechos JavaScript analíticos idênticos byte a byte.
- SQLite: integrity_check OK, 0 violações de chaves estrangeiras. Banco, dados, pipelines, modelos e resultados publicados preservados, sem regeneração nem retreinamento. Apenas testes unitários de MLOps usam modelos artificiais em fixtures temporárias.
- python -m pytest -q: **30 aprovados + 5 subtestes; 1 skip esperado** (markup privado não redistribuído); 17 avisos de depreciação. Backups originais verificados por hash e mantidos.

Evidências: [checkpoint](qa_checkpoint_v12.json), [integridade](qa_integridade_v12.json), [Pytest](qa_pytest_v12.log).

## Revisão do controle de água

Ondas em diferentes escalas, gradientes/reflexos procedurais, espuma no jusante, oito cascatas ilustrativas. Correção de portabilidade GLSL: quadrado de coordenada lateral por multiplicação explícita, evitando potência com base negativa. Relógio de animação acompanha segundos reais mesmo em rasterização lenta e é reiniciado ao ocultar a guia/alternar para 2D. O controle Animar/Pausar água e a exibição de fluxo são independentes da linha temporal. Preferência de movimento reduzido respeitada; ativação voluntária possível.

## Chromium com WebGL real (SwiftShader)

O teste independente abriu **ambos os HTML** (1280×720 e 390×844), verificando renderização e pixels do reservatório e vertedouro, e aprovou **27/27**. Com cascatas desligadas, a comparação em região fixa de 9.990 pixels do reservatório (diferença máxima RGB ≥ 3) encontrou:

| Qualidade | Pixels modificados | Triângulos (sem cascatas) |
|:--|--:|--:|
| Baixa | 99,72% | 190.032 |
| Média | 94,52% | 330.432 |
| Alta | 99,11% | 400.632 |

Durante cada comparação: mesma data 30/11/2026, volume útil 60,7818167%, mesma altura ilustrativa e câmera. A região das cascatas teve 60,74% de pixels alterados; jusante 93,43%. A pausa produziu zero pixels alterados na região de água, inclusive relógios de cascata e onda estáveis. O tempo histórico avançou com o relógio visual congelado; o botão retomou o movimento mantendo a data selecionada. A opção 2D suspendeu o tempo visual e desabilitou o controle; retorno 3D retomou. No celular, movimento reduzido congelou a imagem e os toques de ativação/pausa funcionaram. Nenhum erro JavaScript/console ou requisição externa.

[Evidência JSON independente](qa_water_motion_v12.json) · [Baixa A](../assets/v1.2/low-water-A.png) / [B](../assets/v1.2/low-water-B.png) · [Média A](../assets/v1.2/medium-water-A.png) / [B](../assets/v1.2/medium-water-B.png) · [Alta A](../assets/v1.2/high-water-A.png) / [B](../assets/v1.2/high-water-B.png) · [Pausa A](../assets/v1.2/freeze-A.png) / [B](../assets/v1.2/freeze-B.png).

A primeira execução integral de python scripts/qa_dashboard.py aprovou 128/130. Duas verificações de retomada e mudança de preferência de movimento capturavam o estado cedo demais com processos WebGL simultâneos. O harness passou a esperar a condição real, com limite de 60 s, sem relaxar as asserções. O reteste específico dos dois pontos, na mesma versão HTML, passou 2/2. A evidência da primeira execução foi preservada. **A segunda execução integral da suíte corrigida passou 130/130**, incluindo todos os controles de filtros, legendas, exportação, quatro resoluções e fallback sem WebGL.

[Execução final 130/130](qa_dashboard_v12_final.json) · [Log final](qa_dashboard_v12_final.log) · [Execução inicial](qa_dashboard_v12_run1.json) · [Reteste específico](qa_wait_retest_v12.json) · [Captura desktop](../assets/v1.2/qa_water_desktop.png) · [Captura mobile](../assets/v1.2/qa_water_mobile.png).

## Limitações

Esta é uma maquete procedural conceitual. As ondas, o brilho, os reflexos e a espuma não são observações físicas, resultados hidrodinâmicos, reflexão óptica por traçado de raios, batimetria, abertura real de comportas ou telemetria. Os percentuais medem diferenças de pixels nas regiões e instantes testados, não uma métrica científica de movimento da água. Os testes do Chromium usam SwiftShader (software/CPU), não uma GPU dedicada; não constituem promessa de FPS em hardware do visitante. Dados e indicadores continuam históricos.

## Mídia

A capa, o GIF e o MP4 foram produzidos a partir de capturas reais do dashboard recompilado, sem gerar dados novos. A sequência de quadros é retimada para apresentação, não um benchmark de renderização: 176 quadros a 12 fps (14,67 s), 32 capturas distintas de movimento com data fixa (duas sequências de 16), 2 capturas de pausa pixel-idênticas e vídeo silencioso decodificado. Foram removidas bordas pretas introduzidas pelo Chromium em tela cheia, com recorte e redimensionamento espacial documentados. A mídia passa pela verificação de decodificação. [Evidência de gravação](qa_media.json).

A homologação desta atualização visual foi executada localmente. Nenhum pipeline completo ou treino do modelo publicado foi necessário para esta alteração; o workflow de CI da versão anterior foi preservado.
