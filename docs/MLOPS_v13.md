# MLOps Control Center — apresentação v1.3

A revisão **Analytical Intelligence** modifica somente a apresentação estática do MLOps já homologado. O modelo, o alias, as métricas, as observações Gold, o SQLite, os limites e os registros de execução permanecem congelados. O dashboard lê o snapshot local existente em `data/gold/mlops.json`; não chama MLflow/FastAPI, não executa treino e não reavalia/promove o champion. O [manual MLOps v1.2 preservado](MLOPS.md) continua sendo a referência dos comandos e da arquitetura.

## Champion, comparabilidade e experimentos

No snapshot identificado em 30/12/2026, Ridge v2 é o champion, com alias registrado; v1 Persistência é baseline aprovado e v3 Random Forest foi rejeitado após seleção na partição de desenvolvimento (seu holdout não foi consultado). A interface concatena métricas sem duplicar a baseline e verifica o alias, a versão, o run_id, a partição, o tamanho de amostra e as métricas registradas em experimentos concluídos antes de apresentar a comparação. Ausência de concordância, ou divisão por zero, resulta em indisponibilidade, não em melhora fictícia.

Melhoria relativa (%) = 100 × (erro baseline − erro champion) / erro baseline. MAE e RMSE medem erro em pontos percentuais do volume útil. Valores positivos de melhoria indicam menor erro; resultados não são garantias futuras. São 358 observações por partição:

| Partição | Métrica | Baseline (p.p.) | Champion (p.p.) | Melhoria |
|---|---|---:|---:|---:|
| Desenvolvimento | MAE | 1,117 | 0,648 | 42,0% |
| Desenvolvimento | RMSE | 1,376 | 0,919 | 33,2% |
| Holdout temporal | MAE | 1,311 | 0,916 | 30,1% |
| Holdout temporal | RMSE | 1,887 | 1,415 | 25,0% |

São três runs únicos e cinco avaliações por partição. O painel informa status real do run, versão, alias, data UTC e motivo textual do registro. O histórico contém uma inicialização, duas aprovações, uma promoção e uma rejeição; **não existe rollback registrado no snapshot da execução real local do projeto**. O exercício operacional de rollback citado no manual ocorreu somente em fixture de teste isolada.

## Critérios de retreinamento

A função `monitor()` em `src/mlops.py` exige três critérios simultâneos:
1. Novo SHA do dataset em relação ao champion ativo.
2. Ao menos 365 dias de calendário adicionais desde a última observação conhecida na versão ativa.
3. PSI ≥ 0,25 nas duas últimas janelas mensais consecutivas de um mesmo escopo; `drift_history` só registra janelas com ao menos 20 datas distintas.

O dashboard avalia os campos e janelas já exportados; não reexecuta `monitor()`. Confere que o monitor refere-se ao champion ativo e concilia o resultado dos três critérios com `monitoring.condition_met`. Quando a prova dos critérios ou essa conciliação não está disponível, apresenta elegibilidade não verificável.

| Critério | Snapshot |
|---|---|
| Dataset alterado | Não (SHA inalterado) |
| Dados novos suficientes | Não (0 / 365 dias) |
| Drift consecutivo | Sim (outubro/2026: PSI 1,480129, n=31; novembro/2026: PSI 2,051692, n=30) |
| Elegibilidade técnica | Não, dois critérios bloqueiam |
| Autorização operacional | Não registrada no dashboard; comando local não executado |

O PSI pode refletir sazonalidade e não demonstra degradação por si só. O gráfico mantém as linhas do método original (atenção ≥ 0,10 e alto ≥ 0,25), com suas janelas reais e tooltip de período/amostra. A avaliação dos critérios não equivale a autorização humana, nem dispara treinamento, promoção, rejeição ou rollback. Mesmo quando todos os critérios técnicos passam em uma fixture de QA, o painel permanece somente leitura. Os erros D+7 conciliados fora do corte continuam separados da reprodução histórica e não acionam retreinamento isoladamente.

Esta revisão não amplia a cobertura do modelo para reservatórios individuais. A previsão e a checagem externa dizem respeito ao Sistema Cantareira agregado; as tabelas de auditoria e de elegibilidade mantêm o escopo registrado independente dos filtros da aba executiva.
