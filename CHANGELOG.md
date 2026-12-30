# Changelog

## v1.4 — Predictive Water Intelligence (30/12/2026)
- Localização pt-BR, gráficos preservados e novas abas reservatórios e meteorologia.
- EDA descritiva SAR e gate meteorológico explícito, sem séries meteorológicas não homologadas.
- Candidatos D+7 para 5 séries, avaliação temporal e diagnóstico de incerteza, sem promoção do champion.
- Workflow manual isolado, testes de falha/recuperação, novas exportações e notebook.
- Maquete Living Water, fontes históricas, SQLite, Ridge v2 e documentação original preservados.
- PR e CI, aguardando autorização do autor para integrar.

## v1.3 — Analytical Intelligence (30/12/2026)
- Comparações 7/30 dias e 12 meses por data efetivamente observada, diferenças em p.p., hm³ e variação relativa segura.
- Pontos de atenção históricos, tendência de 30 dias e média sazonal descritiva de anos anteriores.
- Previsão experimental D+7 com data-alvo brasileira, comparação pontual sem datas artificiais e separação entre previsto, observado e checagem externa.
- MLOps Control Center com champion/versionamento, baseline e melhoria, histórico efetivo e critérios individuais de elegibilidade para retreinamento.
- Diagnóstico científico separado e reprodutível de erros sazonais, relações descritivas de armazenamento e vazões, precipitação e intervalos de previsão.
- CI preserva a base científica, verifica checkpoint e executa build de apresentação e testes; configuração anterior arquivada. Teste de reconstrução SQLite verifica igualdade semântica entre versões do motor e mantém verificação binária no mesmo motor; teste anterior também arquivado.
- A maquete Living Water v1.2, o payload, dados, champion, SQLite, SQL e pipelines históricos não foram alterados.

## v1.2 — Living Water (30/12/2026)
- Ondulações, reflexos, espuma e controle de movimento independente da linha histórica.
- Três qualidades gráficas, pausa pixel-idêntica, movimento reduzido e fallback 2D.
- [PR #1 e homologação](https://github.com/Callout84/Brazil-Water-Intelligence/pull/1).

## v1.1
- Integração da maquete conceitual 3D, paisagem procedural, câmeras e controles responsivos.

## v1.0
- Base histórica ANA/SAR, quatro reservatórios, sistema agregado, SQLite, previsão experimental D+7 e MLOps local.
