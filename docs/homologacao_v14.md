# AQUA NEXUS v1.4 — Predictive Water Intelligence | Relatório de homologação

Revisão de 30/12/2026 · projeto educacional de análise histórica e MLOps. Base: [v1.3, commit 8b9190b](https://github.com/Callout84/Brazil-Water-Intelligence/tree/8b9190bc1ff63e9330a1917b8a40d2b129909664). A v1.4 foi preparada em **feature/aqua-nexus-v1.4-predictive-intelligence**; nenhum merge/publicação Pages v1.4 é autorizado automaticamente.

## Comparação v1.3 → v1.4

| Área | v1.3 | v1.4 |
|---|---|---|
| Maquete 3D | Living Water, três qualidades, movimento independente | Geometria, shader, câmeras e controles mantidos byte a byte |
| Frontend | Análise executiva e MLOps | Localização pt-BR, datas, eixos, separadores, UTC; abas reservatórios e meteorologia; resize do Plotly corrigido |
| Dados | 16.280 linhas ANA/SAR, SQLite e checkpoint | Mesma base imutável; EDA separada e gate meteorológico verificável |
| ML | Ridge v2 champion D+7 agregado | 15 experimentos D+7 em 5 séries × 3 algoritmos; 5 candidatos registrados; nenhum promovido |
| Incerteza | Viabilidade exploratória | Dois métodos retrospectivos separados, calibração, largura e cobertura sazonal/drift; **nenhuma banda futura aprovada** |
| MLOps | Monitor, champion, gates | Registro isolado, testes de promoção/rollback, workflow manual e publicação vedada |
| Entrega | Notebook e SQLite históricos | Notebook adicional e SQLite/Excel/CSV novos; originais intactos |

## Integridade e escopo científico

- Checkpoint v1.0: 43 arquivos verificados, 5 HTML brutos privados excluídos conforme versões anteriores. Checkpoint completo de v1.3 em [manifesto arquivado](checkpoints/publication_manifest_v1.3.json); 38 arquivos originais de dados/código/SQL/vendor/notebook/testes/dependências verificados por SHA. O build e a CI anteriores foram arquivados.
- O payload Gold + MLOps e vendors Three.js/Plotly originais são idênticos byte a byte. A maquete Living Water permanece com o mesmo hash do checkpoint; payload novo é separado. Os dois HTMLs recompilados: SHA-256 efe7bcd74262304489a38b8d82f0fc88e1a26b1a1c29d5ff5f90bd24dc7cb6c1. [Evidência de integridade](qa_integridade_v14.json).
- Gold: 13.024 observações reais ANA/SAR e 3.256 agregados, 01/01/2018 a 30/11/2026; SQLite original com integrity_check OK, zero violações FK. Nenhuma observação histórica foi substituída e o Ridge v2/ledger/champion snapshot não foram retreinados.
- Novo banco intelligence_v14.sqlite, EDA SQLite, 30 linhas de métricas, 1.790 linhas de backtest, 10 métodos/intervalos por série, 40 grupos sazonais, 20 janelas, 5 candidatos e gate meteorológico explícito. O Excel e CSVs derivam desses artefatos; [manifesto de exportação](../data/analytical_v14/export_manifest.json).

## Meteorologia e EDA

A pesquisa examinou fontes oficiais ANA/HidroWeb, INMET e CEMADEN e a cadeia de disponibilidade temporal. ANA exige cadastro para API; INMET permitiu sondagem limitada de duas séries reais mediante HTTP Range e CRC do ZIP, sem redistribuição de registros; o formulário CEMADEN exige informação de contato e CAPTCHA, não contornados. A cobertura 2018–2026, licença específica do recurso, representatividade de bacia e disponibilidade até a origem não foram homologadas de forma integral. **0 estações e 0 observações meteorológicas admitidas; precipitação diária, acumulados 7/15/30 e temperatura permanecem indisponíveis.**

EDA utiliza exclusivamente SAR observado. Estatísticas descritivas mensais/estações, variações p.p., volume e relativa, episódios P10 históricos e associações defasadas de afluência/defluência local com mudança de armazenamento. O P10 é descritivo e não alerta oficial; correlação não demonstra causalidade. Sem chuva apropriada, não há afirmação sobre relação entre precipitação e recuperação. [Pesquisa/EDA](meteorologia_eda_v14.md) · [Data Card adicional](DATA_CARD_v14.md).

## Candidatos D+7 e incerteza

Treino, desenvolvimento, calibração e holdout cronológicos, cada fronteira com embargo 7 dias. Seleção por MAE no desenvolvimento, sem otimizar no holdout. As métricas a seguir correspondem a 358 origens retrospectivas por série; **o holdout não é evidência nova independente para promover o campeão**. Verificação independente no código de integração: 1.790 alvos em Gold e 15 métricas MAE/RMSE/viés reconciliados.

| Série | MAE persistência | MAE Ridge candidato | RMSE candidato | Viés candidato | Cobertura conformal histórica / largura p.p. |
|---|---:|---:|---:|---:|---:|
| Jaguari-Jacareí | 1,508 | 0,780 | 1,124 | −0,205 | 89,11% / 3,300 |
| Cachoeira | 4,223 | 4,875 | 6,357 | −2,957 | 91,06% / 20,126 |
| Atibainha | 3,254 | 3,206 | 4,488 | +0,033 | 74,02% / 8,334 |
| Paiva Castro | 5,468 | 4,853 | 6,764 | −0,324 | 70,39% / 11,690 |
| Sistema Cantareira | 1,311 | 0,911 | 1,415 | −0,245 | 77,65% / 2,591 |

MAE, RMSE, viés e largura em pontos percentuais. Cachoeira piorou em relação ao baseline; Atibainha tem melhora pequena. A cobertura experimental nominal de 90% não se sustenta de maneira consistente entre estações e mudanças de distribuição. Dois métodos (resíduos e split conformal temporal) verificados historicamente com calibração e avaliação separadas, sem garantia ou banda futura. Diferença entre agregado direto candidato e média individual ponderada por capacidade: 0,2641 p.p.; diagnóstico, sem impor coerência hierárquica nem somar percentuais. Não foram implementados D+15/D+30, para evitar expansão sem evidência temporal nova.

O Model Registry original fica congelado com Ridge v2. Uma nova execução isolada registrou 15 runs MLflow reais e cinco versões candidatas carregadas e conferidas, sem alias operacional; todos os gates de promoção terminaram bloqueados (novo dataset não disponível, zero dias novos, falta de holdout novo independente, aprovação ausente, outros critérios conforme série). Resultado preditivo reproduzido em segunda execução byte a byte; nenhuma banda futura aprovada. [Model Card v1.4](MODEL_CARD_v14.md) · [MLOps v1.4](MLOPS_v14.md) · [Registro auditado](../data/experimental/v1.4/registry_audit.json).

## Automação, notebook e QA científica

- Workflow de atualização manual, sem agendamento periódico/fetch automático. Verify-only local aprovado; o comando de treino é opt-in, cria registro isolado estável e output de revisão transacional. O teste de falha prova cleanup, não sobrescrita de versões anteriores e proteção de Gold; teste do registro comprova promoção aprovada/bloqueada e rollback de fixture isolada. O caminho manual local completo foi executado com sucesso: 15 runs e 5 registros candidatos isolados carregados, output JSON byte a byte idêntico à análise original (SHA 282871b2…), hashes do Gold e champion inalterados. [Evidência da atualização local](qa_manual_update_v14.json) e [auditoria do registry de teste](qa_manual_registry_v14.json). Workflow manual remoto não é acionado nesta branch antes da integração.
- Notebook v1.4: 8/8 células executadas sequencialmente no IPython local, não no Colab remoto; sem reconstrução da base. [Evidência](qa_notebook_v14.json).
- Pytest local: 48 aprovados, 1 skip esperado, 36 subtestes e 17 avisos de dependências. Inclui 8 testes EDA/gate, 7 experimentais ML + 18 subtestes, exportação e recuperação da atualização. [Pytest](qa_pytest_v14.log) · [EDA](qa_eda_v14.log) · [Predictive](qa_predictive_v14.log).
- QA analítica específica final: 40/40 no Chromium (axes, tooltips reais, PNG, candidatos, intervalos, filtros e estados bloqueados, fixture opcional vazia, UTC e reabertura de abas em 390px). Inicialmente um resize deixou gráficos Plotly com o SVG desktop quando reabertos no mobile; causa reproduzida e correção de resize apenas dos gráficos visíveis validada. [JSON](qa_analytical_v14.json). As suítes analíticas anteriores também passaram no HTML final: 38/38 executivo/Plotly e 33/33 MLOps ([executivo](qa_analytical_executive_v14.json), [MLOps](qa_analytical_mlops_v14.log)).

## Homologação visual final e mídia

- Suite completa final: **130/130**; [JSON](qa_dashboard_v14.json) e [log](qa_dashboard_v14.log). Filtros, cinco séries, CSV/PNG, gráficos e legendas, timeline, câmeras, zoom, tela cheia, 2D, fallback real sem WebGL, resoluções 1920×1080, 1280×720, 768×1024 e 390×844. Zero erros inesperados.
- Living Water independente: **27/27** no mesmo SHA final ([JSON](qa_water_motion_v14.json)). Com cascatas ocultas, regiões de 9.990 pixels da água mudaram em 90,84% (baixa), 99,74% (média), 95,52% (alta), com câmera/data/valor/altura fixos. Cascatas 60,63% e jusante 95,22%; pausa pixel-idêntica, reprodução histórica independente, mobile/toque e movimento reduzido.
- Suites analíticas 111/111 (40 v1.4, 38 executivo anterior, 33 MLOps anterior) no HTML final. Total 268 verificações Chromium locais. O ensaio focal novo faz fallback 2D deliberado para verificar lógica analítica; WebGL foi testado nas duas suítes separadas.
- Desempenho local indicativo em SwiftShader/CPU, sob captura e carga concorrente: baixa 5 frames/4,7332s (≈1,06 fps, 947ms), média 7/6,8163s (≈1,03 fps, 974ms), alta 8/9,6996s (≈0,82 fps, 1212ms). Não são benchmarks de throughput em GPU, não representam a experiência real de todos os visitantes. [Relatório](qa_water_performance_v14.json).
- Mídia: 173 quadros, 12fps, 14,42s, vídeo silencioso 1280×720, GIF 960×540; cinco capturas de água distintas, 83.550 pixels alterados em data e KPI fixos, pausa conferida, replay real, novas abas e MLOps. Ambas mídias decodificadas, captura sem quadrantes pretos, hashes registrados. [Prova](qa_media_v14.json). [Capa](../assets/AQUA_NEXUS_Capa.png), [GIF](../assets/AQUA_NEXUS_Demo.gif), [MP4](../assets/AQUA_NEXUS_Demo.mp4).

A CI real do PR deve passar sem skip antes de solicitar autorização de integração. A execução duplicada da main e validação anônima de Pages v1.4 somente ocorrerão após o merge autorizado.

## Limitações e bloqueios

Não há dados meteorológicos aceitos, promoção, nova evidência temporal independente, previsão operacional, monitoramento ao vivo, agendamento automático, intervalos futuros, previsões D+15/D+30 ou GPU dedicada homologada. Edge e Firefox não estão instalados no ambiente disponível; Chrome for Testing na CI e Chromium local renderizado em software são as plataformas de homologação. Desempenho SwiftShader não é referência de GPU real. A versão pública da v1.4 será verificada somente após autorização de merge.
