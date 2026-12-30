# AQUA NEXUS v1.3 — Analytical Intelligence | Homologação

30/12/2026 · Projeto educacional · branch feat/aqua-nexus-analytical-intelligence  
Base v1.2: [commit d6e3beb](https://github.com/Callout84/Brazil-Water-Intelligence/tree/d6e3beb703bae8b3f900b177190b52b1ee1146a3). Nenhum dado novo foi acrescentado ao Gold e o modelo Ridge v2 não foi retreinado.

## Comparativo da evolução

| Área | v1.2 Living Water | v1.3 Analytical Intelligence |
|---|---|---|
| 3D | Maquete, ondas/reflexos/espuma, controle independente | Preservada byte a byte, inclusive controle e cálculos de nível |
| Executivo | Volume e mudança diária | 7/30 dias e 12 meses: p.p., hm³, percentual relativo, referência explícita; atenção e sazonalidade |
| Tendência | Série histórica e médias por mês | Média móvel de 30 dias completos, sem preenchimento de lacunas |
| Previsão | Gráfico temporal com uma previsão D+7 | Data DD/MM/AAAA, barras de comparação pontual, observação histórica e checagem externa separadas; sem datas fictícias |
| MLOps | Champion, métricas, drift e histórico | Versão e alias comprovados, baseline × champion por partição e métricas, motivos e quatro critérios de elegibilidade, eventos efetivos |
| Ciência | Modelo congelado e holdout | Diagnóstico experimental independente de erros sazonais, relações descritivas e ponto de partida para chuva, intervalos e drift |
| CI | Pipeline completo da versão histórica | Verificação dos checkpoints, build HTML e testes reais, sem regenerar Gold nem retreinar snapshot |

## Integridade científica

- 43/43 arquivos do checkpoint v1.0 conferidos; 5 páginas brutas de terceiros excluídas da publicação como antes. O workflow original de CI e o teste original de reconstrução SQLite foram arquivados byte a byte; a versão v1.3 verifica o snapshot sem regenerar o pipeline, com hashes registrados.
- 39 arquivos analíticos/infraestrutura (dados, SQLite, SQL, notebooks, código Python, vendors, scripts de build, testes não afetados e dependências) comparados ao Git da v1.2, **0 divergências**. O teste de reconstrução SQLite foi adaptado para portabilidade de versões; a versão original do teste está arquivada byte a byte, sem modificar dados ou código de produção.
- Blocos Three.js, Plotly e payload embutido iguais à v1.2; corpo completo da maquete Living Water idêntico. SQLite integrity_check OK, nenhuma violação de chave estrangeira.
- 16.280 linhas Gold (13.024 observações ANA/SAR e 3.256 agregados; 01/01/2018–30/11/2026). Os dois index.html recompilados são idênticos: SHA-256 c2c5202ad01332e63a0a2035344c85b32edd9a43514c8101dd5a7e0b3e516800.
- [Checkpoint v1.2](checkpoint_v1.2.json), [integridade v1.3](qa_integridade_v13.json), [log do checkpoint](qa_checkpoint_v13.log).

## Análise executiva — último dia histórico disponível

Sistema Cantareira, 30/11/2026: 596,61 hm³ e 60,7818167% de volume útil.

| Janela | Data-base | Diferença p.p. | Diferença hm³ | Variação relativa do percentual |
|---|---|---:|---:|---:|
| 7 dias | 23/11/2026 | +2,98 | +29,26 | +5,16% |
| 30 dias | 31/10/2026 | +9,58 | +94,00 | +18,70% |
| 12 meses | 30/11/2025 | +39,79 | +390,61 | +189,62% |

A variação relativa é (atual − base)/base ×100, não uma diferença em pontos percentuais. As referências podem anteceder o recorte. O algoritmo utiliza datas exatas de calendário, ajusta fevereiro bissexto ao último dia válido, e mantém ausências como indisponíveis. Média móvel só é mostrada quando os 30 dias completos têm observações; é descritiva. Contexto sazonal compara a leitura selecionada com média diária do mesmo mês de anos precedentes (sem uso de datas futuras). Não é alerta oficial nem evidência de causalidade.

Verificação independente do código JS real contra CSV: 90 comparações de p.p./hm³/variação relativa em cinco séries × seis datas incluindo início e 29/02, 30 contextos sazonais e lacuna da média móvel, sem divergências.

## Previsão e MLOps

Origem 30/11/2026, alvo 07/12/2026 (D+7): previsão retrospectiva experimental de 62,7542617% e checagem externa ANA/SAR de 64,6399609%, erro absoluto 1,885699 p.p. Uma única observação externa, sem participação no treino, seleção ou métricas do holdout. O gráfico mostra a data e a comparação pontual, não inventa uma série diária intermediária nem calcula uma previsão individual.

Champion Ridge v2 preservado. MAE do holdout (358 origens) 0,916357 p.p., contra 1,311030 p.p. da persistência (melhoria relativa 30,1%); RMSE 1,415480 p.p./1,886853 p.p. (melhoria 25,0%). Comparações de desenvolvimento são mantidas separadas. O MLOps registra três runs únicos, cinco avaliações e decisões reais; zero rollback registrado no snapshot, distinto do rollback demonstrado em fixture de teste. Critérios técnicos: novo SHA **não**, 0/365 dias adicionais **não**, drift consecutivo de out/nov (PSI 1,480/2,052) **sim**. Bloqueio técnico por dois critérios e sem autorização operacional registrada; nada é executado pelo dashboard estático.

[Documentação MLOps v1.3](MLOPS_v13.md) · [Data Card original](DATA_CARD.md) · [Model Card original](MODEL_CARD.md).

## Ciência experimental separada

[Série de diagnósticos v1.3](experimental_v13.md) e [resultados reproduzíveis](experimental_v13_results.json). Script separado lê dados congelados, reconcilia 358 erros e analisa estação meteorológica/calendário, fluxos, armazenamento e PSI sazonal. Não cria modelos novos. Um diagnóstico temporal residual de raio nominal 90% obteve 161/176 = 91,48% de cobertura no bloco de avaliação, mas setembro 22/30 = 73,33%; holdout já utilizado para aprovação do champion, dependência entre dias e ausência de validação verdadeiramente nova impedem apresentar intervalo calibrado no painel. Fontes oficiais ANA/HidroWeb, INMET e CEMADEN foram pesquisadas; não foram homologados arquivo, estação, licença e janela meteorológica compatíveis, então nenhuma chuva foi incorporada.

## Testes locais

- **Regressão Chromium 130/130 aprovada em uma execução integral final**: filtros, cinco séries, gráficos, legendas, CSV e PNG reconciliados, câmeras, zoom, reprodução, 3D/2D, quatro resoluções até 390px, toque, fallback sem WebGL e ausência de falhas inesperadas. [JSON](qa_dashboard_v13.json) · [log](qa_dashboard_v13.log).
- **Living Water 27/27** na suite independente: comparações reais de 9.990 pixels no reservatório com vertedouro desligado, baixa 95,64%, média 94,30%, alta 95,17% variaram ≥3; mesmo nível, câmera e data. Cascatas e jusante com movimento, pausa pixel-idêntica, reprodução histórica independente, toque e movimento reduzido. [JSON](qa_water_motion_v13.json) · [log](qa_water_motion_v13.log).
- Pytest: 31 aprovados e 18 subtestes; 1 skip esperado (HTML bruto não redistribuído), 17 avisos de depreciação. Os testes de MLOps usam fixtures isoladas, não retreino do champion.
- **38/38** [Executivo/Plotly](qa_analytical_executive.json): comparação com Gold, formato D+7, seleção, 390px, tooltip por mouse real, dados únicos, múltiplos e ausentes inclusos em fixtures locais temporárias.
- [MLOps](qa_analytical_mlops_v13.log): 33/33 testes, champion, métricas, eventos, drift, gates individuais e zero denominador, estado desconhecido, dados simulados em memória apenas para teste.
- Registros em [Pytest](qa_pytest_v13.log). Chromium local 131.0.6778.0 em software SwiftShader; A CI executa Chrome for Testing; o resultado da execução final será registrado no PR. Edge e Firefox não disponíveis no ambiente de teste; GPU dedicada não acessível. Nenhum FPS de hardware inferido.

## Limitações

Visualização de água, espuma e reflexos é conceitual, sem batimetria, hidrodinâmica física ou telemetria real. Análises e previsão são históricas/experimentais, sem recomendar operação. O GitHub Pages serve HTML estático e não executa MLOps, MLflow ou FastAPI. O champion e dados permanecem históricos; PSI elevado pode refletir sazonalidade e não implica causalidade ou falha do modelo.

## Mídia demonstrativa

[Capa](../assets/AQUA_NEXUS_Capa.png), [GIF](../assets/AQUA_NEXUS_Demo.gif) e [MP4](../assets/AQUA_NEXUS_Demo.mp4): 167 quadros a 12 fps, 13,92 segundos, vídeo silencioso. São capturas reais do HTML v1.3, oito fontes distintas de movimento da água (85.172 pixels alterados em data e volume fixos), pausa verificada, reprodução histórica e transição entre visão executiva e MLOps/forecast. Sequência retimada para a demonstração; não constitui medição de FPS. [Metadados e hashes](qa_media_v13.json). [Desktop](../assets/v1.3/qa_desktop.png) · [Mobile](../assets/v1.3/qa_mobile.png) · [MLOps](../assets/v1.3/qa_mlops_fullhd.png).

A primeira CI ([run 52758916451](https://github.com/Callout84/Brazil-Water-Intelligence/actions/runs/52758916451)) preservou checkpoint, build e diagnóstico científico, mas um teste de igualdade binária SQLite falhou: versões distintas do motor podem organizar internamente as páginas de uma base com o mesmo conteúdo. O snapshot original permaneceu intacto. O teste foi reforçado para comparar esquema, tipos, conteúdo e integridade entre versões, mantendo comparação binária quando o motor gravador é o mesmo. O teste adicional, em cópias temporárias, recusou cinco alterações intencionais (valor, tipo, exclusão de linha, exclusão de view e violação de chave estrangeira). O teste de arquivo original permanece arquivado e seu hash confere; 13/13 testes de dados + 18 subtestes e 31/31 da suíte Python local + 18 subtestes foram aprovados após essa correção. A homologação final da CI e a confirmação pública constarão também no pull request de v1.3, após execução real.
