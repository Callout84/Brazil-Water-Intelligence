# 💧 AQUA NEXUS — Brazil Water Intelligence

**Future Intelligence · MLOps & Digital Twin Series — Projeto 01 / v1.4 — Predictive Water Intelligence**  
Análise hídrica histórica, engenharia de dados, previsão de sete dias e gêmeo digital conceitual do Sistema Cantareira.

<p align="center">
  <a href="https://callout84.github.io/Brazil-Water-Intelligence/"><img src="assets/dashboard_button.svg" alt="Acessar dashboard interativo AQUA NEXUS" width="300"></a>
</p>

<p align="center">
  <img src="assets/technology_badges.svg" alt="Python 3.12 · SQLite · Pandas · Scikit-learn · MLflow · FastAPI · Three.js · Plotly · Docker · Pytest" width="760">
</p>

[Dashboard público (main)](https://callout84.github.io/Brazil-Water-Intelligence/) · [HTML offline da branch](index.html) · [Relatório de homologação v1.4](docs/homologacao_v14.md) · [Notebook Colab v1.4](notebooks/AQUA_NEXUS_v1.4_Colab.ipynb)

![AQUA NEXUS — capa](assets/AQUA_NEXUS_Capa.png)

> **Projeto educacional.** Dados históricos públicos, sujeitos a revisão; não é telemetria ao vivo, alerta oficial, réplica hidráulica ou recomendação operacional. A geometria 3D é própria e conceitual.

## Predictive Water Intelligence v1.4

Evolução incremental, com a identidade e maquete Living Water preservadas. **A v1.4 foi preparada em branch separada; o GitHub Pages serve apenas a versão integrada à main. A integração inicial depende de autorização do autor.**

- Localização pt-BR refinada: datas e eixos Plotly, meses, legendas, tabelas, tooltips, separadores e timestamps UTC identificados; campos nativos de data seguem o navegador, com espelho de leitura pt-BR.
- Nova inteligência individual de reservatórios: evolução, sazonalidade, variações e associações descritivas com afluência/defluência. Integração meteorológica explicitamente bloqueada: zero estações admitidas, sem dados fictícios.
- Cinco séries × três modelos D+7 avaliados: Persistência, Ridge e Random Forest; conjuntos cronológicos com embargo, calibração separada e diagnóstico de cobertura/largura. Todos são **candidatos históricos experimentais**; o Ridge v2 continua champion, sem promoção ou bandas futuras homologadas.
- MLflow isolado: 15 runs reais e cinco registros candidatos, sem alias champion. Workflow de atualização manual, por padrão verifica; execução opcional é isolada, sem publicação ou retreinamento da versão ativa.
- Banco auxiliar SQLite, Excel, CSV, notebook Colab e consultas SQL separados dos artefatos históricos. Model cards e Data Card anteriores permanecem intactos.

**Homologação local:** 268 verificações Chromium, 48 Pytest + 36 subtestes (1 skip esperado), 8 células notebook local. [Arquitetura v1.4](docs/arquitetura_v14.md) · [Data Card adicional](docs/DATA_CARD_v14.md) · [Meteorologia e EDA](docs/meteorologia_eda_v14.md) · [Model Card v1.4](docs/MODEL_CARD_v14.md) · [MLOps v1.4](docs/MLOPS_v14.md) · [Notebook v1.4](notebooks/AQUA_NEXUS_v1.4_Colab.ipynb) · [Homologação v1.4](docs/homologacao_v14.md) · [Excel v1.4](data/analytical_v14/AQUA_NEXUS_analytical_v14.xlsx).

## Analytical Intelligence v1.3

Evolução incremental da **Living Water**: a maquete, as águas, os dados históricos da ANA, o banco SQLite e o champion Ridge v2 foram preservados. A apresentação agora inclui:

- **Visão executiva:** variações em 7 e 30 dias e 12 meses, em pontos percentuais, variação relativa e hm³, com datas de comparação exatas. Sem observação ou denominador zero, a comparação correspondente permanece indisponível. Referências podem anteceder o recorte ativo, e sua data é mostrada.
- **Contexto:** pontos de atenção calculados, média móvel descritiva de 30 dias completos e sazonalidade do mesmo mês de anos precedentes; não são alertas oficiais nem previsões.
- **Previsão experimental D+7:** data-alvo em DD/MM/AAAA, comparação pontual entre previsão e observação/checagem retrospectiva quando disponíveis; sem horários ou datas artificiais, nem geração de novas previsões no navegador.
- **MLOps Control Center:** champion, versão, baseline, ganhos MAE/RMSE, experimentos, decisões efetivamente registradas e critérios individualizados de elegibilidade para retreinamento. A elegibilidade técnica não autoriza automaticamente uma execução local.
- **Ciência experimental:** diagnóstico independente com os dados congelados, erro por estação, drift sazonal, relações descritivas de fluxos/armazenamento e investigação de precipitação. O diagnóstico de intervalos não sustenta a publicação de bandas como previsões estatisticamente calibradas. [Metodologia experimental](docs/experimental_v13.md).

**Validação local v1.3:** 130/130 regressão Chromium, 27/27 Living Water, 38/38 executivo/Plotly, 33/33 MLOps e 31 testes Python + 18 subtestes (1 skip esperado). [Homologação v1.3](docs/homologacao_v13.md) · [MLOps v1.3](docs/MLOPS_v13.md) · [Changelog](CHANGELOG.md) · [Checkpoint v1.2](docs/checkpoint_v1.2.json).

## Living Water v1.2

A correção proposta no [Pull Request #1](https://github.com/Callout84/Brazil-Water-Intelligence/pull/1) acrescenta ondas em múltiplas escalas, reflexos procedurais mais visíveis e espuma ilustrativa no escoamento. O botão **Animar/Pausar água** controla a animação independentemente da reprodução das datas; o fluxo visual do vertedouro pode ser ocultado separadamente. As três qualidades gráficas mantêm a animação. A preferência inicial de movimento reduzido é respeitada e pode ser substituída por uma escolha explícita do visitante.

O nível representado continua vinculado exclusivamente ao percentual histórico da seleção. Reflexos, ondulações e espuma são aproximações visuais, não medições, velocidades físicas nem telemetria. A v1.1 permanece recuperável no commit [38f346d](https://github.com/Callout84/Brazil-Water-Intelligence/tree/38f346d8733555433f06c032b677bb9a8362228f), além dos backups privados. Os 43 arquivos protegidos e o payload completo foram verificados sem alteração. Não houve regeneração do histórico ou retreinamento do modelo publicado.

**Homologação v1.2:** 130/130 verificações Chromium na execução integral final, 27/27 verificações independentes de água/vertedouro/movimento reduzido e 30 testes Python + 5 subtestes (1 skip esperado). [Evidências da homologação Living Water](docs/homologacao_v12.md).

## Evolução visual v1.1

A maquete original desenvolvida por Izumi foi integrada à estrutura modular existente, com geometria procedural, barragem genérica, relevo, vegetação, água animada e iluminação. A maquete representa **a série selecionada**, não uma réplica dos quatro reservatórios nem uma simulação hidráulica. O nível é um mapeamento visual normalizado do percentual observado; fluxo, comportas e demais elementos são ilustrativos, não medições adicionais. A v1.0 original foi preservada separadamente, e o núcleo analítico (dados, SQLite, MLflow, modelos, API e SQL) não foi alterado. Consulte o relatório de homologação v1.1 para as evidências.

## Problema de negócio

Acompanhar a disponibilidade hídrica histórica de quatro reservatórios com dados confiáveis, comparar tendências e demonstrar como previsões de curto prazo podem ser validadas e monitoradas com rastreabilidade. O produto foi concebido como portfólio educacional de Analytics, Data Science, MLOps e visualização 3D, não como apoio à operação real.

## O que este projeto responde?

- Qual era o volume útil dos reservatórios numa data? Como evoluiu no tempo?
- Como o total do Sistema Cantareira é calculado sem somar percentuais?
- Um modelo estatístico simples melhora a referência de persistência para a previsão de sete dias?
- Como registrar, comparar, aprovar, rejeitar, monitorar e recuperar versões de modelos localmente?

### Base analítica e exemplo verificado

- 13.024 registros diários observados, quatro reservatórios (Jaguari-Jacareí, Cachoeira, Atibainha e Paiva Castro), de 01/01/2018 a 30/11/2026.
- 3.256 dias derivados do conjunto completo, **16.280** linhas analíticas ao todo. Capacidade útil conjunta: **981,56 hm³**, segundo ANA/DAEE.
- No recorte de 30/11/2026, **596,61 hm³ / 60,78%** de volume útil do sistema. Resultado derivado da soma dos volumes úteis observados, conferido no boletim ANA. Não é o nível atual.

| Reservatório | Volume útil observado em 30/11/2026 |
|---|---:|
| Jaguari-Jacareí | 61,90% |
| Cachoeira | 73,45% |
| Atibainha | 44,71% |
| Paiva Castro | 29,65% |

Fonte: [ANA/SAR](https://www.ana.gov.br/sar0/MedicaoCantareira) · [Resolução conjunta ANA/DAEE 925/2017](https://www.gov.br/ana/pt-br/legislacao/resolucoes/resolucoes-regulatorias/2017/925/) · [Boletim diário de 30/11/2026](https://www.gov.br/ana/pt-br/sala-de-situacao/sistema-cantareira/boletins/diario/boletim_02_cantareira_publica_2026-11-30.pdf).

## Machine Learning e MLOps executado localmente

Objetivo: estimar o **volume útil do sistema sete dias à frente**. Modelos congelados após treino; desenvolvimento e holdout cronológicos, com separação entre origem e alvo. MAE e RMSE em pontos percentuais.

| Modelo | MAE desenvolvimento | MAE teste independente | RMSE teste |
|---|---:|---:|---:|
| Persistência (baseline) | 1,117 | 1,311 | 1,887 |
| Ridge (champion) | 0,648 | 0,916 | 1,415 |
| Random Forest | 0,957 | — | — |

O Ridge foi selecionado no desenvolvimento e aprovado após 358 origens independentes. O MAE no teste caiu aproximadamente 30,1% frente à persistência. Isso é desempenho histórico da amostra, não garantia para períodos futuros. Random Forest não consultou o holdout. O snapshot experimental com origem em 30/11/2026 e alvo 07/12/2026 estimou 62,75%; a data-alvo está fora da base usada no treino. Uma coleta oficial separada para 07/12/2026 confirmou 64,64% (erro absoluto de 1,89 p.p. nesse caso, sem generalização). Essa checagem não participou do treino, da escolha do modelo nem do cálculo do holdout. Trata-se de reconstrução retrospectiva, não previsão emitida contemporaneamente em novembro.

O MLflow registra experimentos, parâmetros, modelos reais e versões; a aprovação do champion exige ganho no desenvolvimento e validação contra baseline no holdout. Monitoramento PSI e erros baseiam-se em replay temporal. Retreinamento é condicionado a uma base nova e critérios documentados. O rollback usa o alias do registro local.

## Demonstração

[Acesse o dashboard interativo](https://callout84.github.io/Brazil-Water-Intelligence/) · [Abra o HTML offline](index.html) · [Vídeo de demonstração](assets/AQUA_NEXUS_Demo.mp4) · [Notebook Colab](notebooks/AQUA_NEXUS_Colab.ipynb)

![Interações reais no dashboard](assets/AQUA_NEXUS_Demo.gif)

Selecione datas e reservatórios, anime ou pause a água independentemente da linha do tempo, alterne vistas 3D/2D, exporte dados e explore o painel de MLOps. O HTML estático é a apresentação principal. **O GitHub Pages não executa FastAPI nem MLflow**; esses serviços funcionam localmente, inclusive para reproduzir o registro.

## Reproduza localmente

Com Python 3.12 e uma instalação isolada, na pasta extraída:

```sh
python -m pip install -r requirements.txt
python scripts/build_project.py
python -m pytest -q
```

Para uma atualização da apresentação, sem regenerar dados ou modelos, execute `python scripts/verify_checkpoint.py`, `python dashboard/build.py` e copie `dashboard/index.html` para `index.html`. Para verificar os arquivos científicos antes de regenerar a base: `python scripts/verify_checkpoint.py`. A CI v1.3 verifica os checkpoints e recompila somente a apresentação, sem executar pipelines de geração ou retreinar o champion publicado. Para testes do dashboard: `python -m playwright install chromium` e `python scripts/qa_dashboard.py`. Para servir localmente a API: `uvicorn src.api:app --host 127.0.0.1 --port 8000` e acesse `http://127.0.0.1:8000/docs`. Execute `python -m src.mlops monitor` para uma avaliação de drift, `python -m src.mlops conditional-retrain` para checar o gatilho de retreinamento, e `python -m src.mlops rollback --version N` apenas com uma versão anteriormente aprovada. Para Docker: `docker compose run --rm trainer` e depois `docker compose up api tracking`. Os serviços usam um volume isolado do runtime do host. A execução Docker Compose foi validada em runner isolado do GitHub Actions (trainer, API, MLflow Tracking e limpeza do volume de teste).

## Arquitetura e tecnologia

Python, Pandas, NumPy, SQLite, SQL, Apache Parquet, Scikit-learn, MLflow, FastAPI, HTML5, CSS3, JavaScript, Three.js, WebGL, Plotly, Pytest, Playwright, Docker e GitHub Actions.

- `data/bronze/` fontes factuais e manifestos SHA-256
- `data/silver/` dados normalizados
- `data/gold/` CSV, Parquet, SQLite, indicadores e exportação do MLOps
- `src/`, `sql/`, `tests/` processamento, API, consultas e verificações
- `dashboard/`, `index.html` aplicação e build independente
- `notebooks/`, `docs/`, `assets/` notebook, metodologia, governança, relatórios e mídia

### Validação da v1.1

- 48/48 arquivos científicos preservados, 90/90 arquivos do backup original verificados.
- 31 testes Python e 5 subtestes aprovados na v1.1.
- 125/125 verificações Chromium consolidadas (incluindo reteste específico do fallback), mais 4 controles de seleção 3D. Desktop, tablet, celular, filtros, gráficos, legendas, CSV/PNG, animações e alternativas 2D.
- **35/35 verificações no dashboard público sem autenticação e 20/20 links originais do README verificados.**
- [GitHub Actions: pipeline, Pytest e Chromium 125/125 aprovados](https://github.com/Callout84/Brazil-Water-Intelligence/actions/runs/52747306759). [Docker Compose: treino, FastAPI e MLflow Tracking aprovados](https://github.com/Callout84/Brazil-Water-Intelligence/actions/runs/52747681479).
- A maquete é procedural, sem batimetria ou telemetria; o teste WebGL foi realizado em software SwiftShader. Desempenho em GPU dedicada e Colab remoto não foram homologados.

[Homologação local](docs/homologacao.md) · [Homologação pública](docs/homologacao_publica.md) · [Revisão de publicação](docs/publicacao_preflight.md) · [Data Card](docs/DATA_CARD.md) · [Model Card](docs/MODEL_CARD.md) · [MLOps](docs/MLOPS.md).

## Integridade e licenciamento

Os registros factuais são dados abertos ANA/SAR conforme o [Plano de Dados Abertos 2025–2027](https://www.gov.br/ana/pt-br/todos-os-documentos-do-portal/documentos-cor/planos-de-dados-abertos/plano-de-dados-abertos-2025-2027/view) e a [política de dados abertos ANA](https://www.gov.br/ana/pt-br/acesso-a-informacao/dados-abertos/dados-abertos/). A versão destinada ao GitHub contém somente os dados factuais extraídos e atribuição, não o HTML original do site. Código das bibliotecas Three.js e Plotly.js é distribuído sob MIT (textos de licença e avisos complementares em `dashboard/vendor/`). A cena utiliza geometria procedural original.

Consulte [arquitetura](docs/arquitetura.md), [decisões](docs/decisoes.md), [homologação](docs/homologacao.md) e demais documentos na pasta `docs/`.

## Sobre o autor

**Hewerson Francelino** — estudante iniciante de Data Science na Alura, ainda sem ensino superior, com intenção de ingressar futuramente na faculdade e em busca da primeira oportunidade profissional em dados.

Idealizei o desafio, orientei os objetivos e acompanhei o desenvolvimento. Utilizei inteligência artificial para apoiar implementação, automação, análise, revisão de código, testes e documentação como parte do meu aprendizado, sem atribuir a mim experiência profissional ou domínio técnico que ainda não demonstrei. [Perfil GitHub](https://github.com/Callout84).
