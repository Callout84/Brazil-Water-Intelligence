# Arquitetura e governança • AQUA NEXUS

Projeto educacional da série Future Intelligence — MLOps & Digital Twin v1.0, autoria de Hewerson Francelino.

```mermaid
flowchart LR
  A[Fonte oficial histórica] --> B[Bronze: originais + SHA-256]
  B --> S[Silver: normalização e controle de qualidade]
  S --> G[Gold: SQLite, Parquet, CSV]
  G --> M[Treino temporal + MLflow]
  M --> R[Registro e decisão de promoção]
  R --> E[Predições versionadas + replay histórico]
  G --> H[Empacotador HTML estático]
  E --> H
  R --> F[FastAPI local]
  H --> U[Three.js + Plotly no navegador]
```

## Evolução visual v1.1

O frontend modular preserva o payload analítico e integra uma maquete procedural de barragem genérica, sincronizada à série e data selecionadas. Os fluxos animados são cenográficos, não representam vazão medida nem abertura real de comportas.

## Fronteiras

- Os níveis representados na cena 3D são relativos, conceituais e vinculados aos valores históricos. Não se trata de uma simulação hidráulica, mapa de engenharia georreferenciado ou telemetria de operação ao vivo.
- Dados observados, previsões experimentais de sete dias e elementos visuais simulados são separados. Ausência de observação não significa zero; não há preenchimento artificial dos registros oficiais.
- Percentuais devem preservar denominador e definição do órgão oficial. Nunca interpretar percentual de um reservatório como volume absoluto nem somar percentuais.
- GitHub Pages serve o HTML estático; não hospeda FastAPI, MLflow ou retreinamento. A demonstração no navegador é um snapshot dos processos reais executados localmente.
- Serviços API e acompanhamento MLflow são destinados a execução local para aprendizagem, sem autenticação ou garantias de produção. As portas do Compose são vinculadas ao loopback.
- Para os próximos projetos, reusar a estrutura e contratos, não as métricas, dados ou modelos do Cantareira.
