# AQUA NEXUS v1.1 — homologação pública (30/12/2026)

**Repositório:** https://github.com/Callout84/Brazil-Water-Intelligence  
**Dashboard:** https://callout84.github.io/Brazil-Water-Intelligence/  
**Status do dashboard:** publicado e verificado sem autenticação em desktop e celular emulado.

## Evidências e escopo

- 110 arquivos da primeira publicação comparados pelo Git blob SHA com a árvore pública (nenhuma diferença); posterior workflow Docker e esta nota não alteram o núcleo nem o dashboard.
- HTML publicado: HTTP 200 em sessão anônima, HTTPS validado por curl, SHA-256 `4e067427e80b0da83d2ec1b4418a2ea636c95dd56680c29ee85752fbba11cd3f`, idêntico ao artefato homologado.
- 35/35 verificações Chromium independentes na URL pública: WebGL (27 chamadas de desenho, 330.528 triângulos, oito cascatas), animação observada em pixels reais com KPI invariável, cinco filtros/níveis, câmera e zoom, modos 2D/3D, reprodução, exportações CSV/PNG, séries históricas, legenda, MLOps e governança, desktop e celular. Zero exceções JavaScript, console ou requisições automáticas a terceiros. Testes em SwiftShader de software; não foi usada GPU física. O Chromium portátil usou proxy HTTPS do ambiente de teste e o TLS foi conferido separadamente com curl.
- 20/20 destinos originais do README verificados sem autenticação, incluindo fontes oficiais, links internos, dashboard, capa, GIF, vídeo, notebook e badges SVG. Capa/GIF/vídeo idênticos aos arquivos homologados.
- Pré-publicação: testes Python 30 + 5 subtestes no pacote público (1 skip esperado por exclusão de HTML original de terceiros), 31/31 verificações Chromium adicionais offline, 8/8 células do notebook executadas localmente de novo e snapshot científico validado. A homologação local completa da v1.1 está documentada separadamente.
- 65.120 valores factuais Bronze/Gold conferidos independentemente; 3.256 agregados reconciliados; SQLite íntegro e métricas de 358 exemplos do holdout verificadas. Dados históricos oficiais ANA/SAR, não telemetria, projeções experimentais. Maquete 3D genérica e conceitual.
- Github Pages serve somente HTML estático; o MLflow e a API FastAPI são locais. Docker Smoke verificou os contêineres em runner isolado, nunca um serviço real no GitHub Pages.

## GitHub Actions — executados e aprovados
 
- [Validate AQUA NEXUS](https://github.com/Callout84/Brazil-Water-Intelligence/actions/runs/52747306759): pipeline, instalação do Chromium 151, 30 testes + cinco subtestes (1 skip esperado, 16 avisos de depreciação) e **125/125 controles Chromium em uma execução integral**.
- [Docker smoke](https://github.com/Callout84/Brazil-Water-Intelligence/actions/runs/52747681479): Compose validado, imagem criada, treino e três versões do registro reproduzidos, FastAPI e MLflow Tracking inicializados, health ready / champion v2, previsão D+7 reconciliada com valor experimental, observações disponíveis, escopo individual responde 422 conforme esperado e volume de teste removido. Tudo em runner isolado, sem substituir nenhum dado publicado.
- Evidências de jobs: [qa_github_actions.json](qa_github_actions.json). Os avisos de depreciação das ações Node.js e bibliotecas foram registrados; nenhum interrompeu a execução.
 
**Relatórios:** [pré-publicação](publicacao_preflight.md), [homologação v1.1](homologacao.md), [navegador público](qa_public_browser.json), [README](qa_public_readme.json), [notebook local](qa_notebook_publication.json).

**Limites:** navegador/headless e celular emulado, sem teste físico de GPU, Colab hospedado não executado. LinkedIn não autorizado e não publicado.
