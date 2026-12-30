# Model Card — AQUA NEXUS | D+7 Sistema Cantareira

**Status:** experimento educacional local, com MLflow Tracking e Model Registry executados. Não é previsão hidrológica oficial, alerta de emergência, telemetria ao vivo ou instrumento de gestão de recursos hídricos. 
**Autor/idealização:** Hewerson Francelino, estudante iniciante de Data Science na Alura, com desenvolvimento assistido por IA.

## Alvo e finalidade
Estimar o percentual de volume útil agregado no Sistema Cantareira exatamente sete dias corridos após a origem (`D+7`). O alvo é derivado exclusivamente das quatro séries oficiais do ANA/SAR por soma dos volumes úteis em hm³ e divisão pela capacidade útil total documentada em Data Card (981,56 hm³), não uma leitura independente direta. Não há previsão para reservatórios individuais. O modelo não usa clima, decisões de operação, vazões futuras, captação ou geometrias de barragens. É uma demonstração de ML temporal orientada a dados.

## Dados e separação
- Observações do recorte: 2018-01-01 a 2026-11-30; cinco séries em Gold (quatro observadas, uma agregada), 16.280 linhas. Somente 3.256 datas do Sistema Cantareira entram no conjunto modelável. Não se treinam conjuntamente agregados e componentes, por dependência estrutural.
- Atrasos por calendário de 7, 14, 28 dias, nível atual, deltas 7/28, representação cíclica do mês (seno/cosseno), todos conhecidos na origem. O identificador do reservatório torna explícito o escopo; está constante nesta versão.
- Não há preenchimento dos lags ou do alvo. Uma linha sem observação exata requerida fica fora; não se confunde dados faltantes com zero. Estrutura estática do modelo evita vazamento futuro.
- Ajuste usa apenas 2.491 exemplos: origens **2018-01-29–2024-11-23**, alvos até **2024-11-30**.
- Desenvolvimento usa 358 origens **2024-12-01–2025-11-23**, alvos até **2025-11-30**.
- Holdout independente usa 358 origens **2025-12-01–2026-11-23**, alvos **2025-12-08–2026-11-30**.
- Embargo entre partições: último alvo do conjunto anterior é anterior à primeira origem seguinte. Seleção de candidato apenas pelo MAE do desenvolvimento. Holdout consultado somente para persistência e o único desafiante escolhido; não para escolher hiperparâmetros nem retreinar. Modelo congelado no ajuste de treino, inclusive ao prever a partir do último dado.

## Algoritmos e resultado efetivamente obtido
Erro em **pontos percentuais (pp)** de volume útil, não percentuais relativos. MAE é o erro absoluto médio e RMSE penaliza erros maiores.

| Modelo | MAE dev (pp) | RMSE dev (pp) | MAE holdout (pp) | RMSE holdout (pp) | Decisão |
|---|---:|---:|---:|---:|---|
| Persistência (valor D) | 1,116914 | 1,375542 | 1,311030 | 1,886853 | Aprovado como referência |
| Ridge, α=10 | 0,648349 | 0,919130 | 0,916357 | 1,415480 | **Champion**, versão 2 |
| Random Forest, 80 árvores, profundidade máx. 9, min. folha 5, seed=42 | 0,957339 | 1,486546 | Não consultado | Não consultado | Rejeitado na seleção dev |

Ridge reduziu MAE em aproximadamente 42,0% no desenvolvimento e 30,1% no holdout comparado à persistência. Não se extrapola esse resultado para eventos hidrológicos extremos ou desempenho futuro. O conjunto independente é limitado a uma janela anual; não há pressuposto de independência entre datas nem intervalo de confiança calibrado. A estabilidade fora desse recorte não foi demonstrada.

## Snapshot experimental
Último dado modelado disponível: 2026-11-30. Estimativa pontual para 2026-12-07: **62,7542617%**. A data prevista é posterior ao corte da base, mas na data de construção do projeto é histórica; **não é previsão emitida no dia 30/11**. O alvo não existe no Gold; verificamos separadamente o dado real de 07/12/2026 em quatro consultas ANA/SAR, obtendo 634,48 hm³ = **64,6399609%**. O erro absoluto pontual retrospectivo foi **1,8856992 pp**, sem ingresso no treino, seleção, promoção ou métricas do holdout principal. Um único ponto não mede desempenho futuro. Evidência: `docs/dec7_external_check.json` e `external_check` em Gold MLOps. Não há previsões intermediárias D+1 a D+6: o estimador é direto para D+7.

## Registro, atualização e limitações
Ridge v2 corresponde ao run MLflow `402e05928e2d4d85b566289ec2b03fb5`, com artefato real scikit-learn. Persistência v1 aprovada; Random Forest v3 rejeitado. Os IDs de runs e decisões do snapshot original estão em `data/gold/mlops.json`. Novas execuções criam identificadores próprios, mas qualidade e métricas devem reproduzir os valores da mesma base/configuração. Modelo não atualizado automaticamente com dados faltantes, não substitui avaliação humana. PSI de mudança de distribuição não mede risco de escassez ou acurácia por si só. Ver `docs/MLOPS.md` para critérios de retreino, rollback e uso da API.
