# MLOps v1.4 — registro experimental isolado

Esta extensão não substitui o [manual operacional existente](MLOPS.md), nem o [Control Center v1.3](MLOPS_v13.md). O fluxo **Gold existente → validação → atributos → treino candidato → avaliação temporal → registro MLflow isolado → avaliação de elegibilidade** foi executado localmente. Publicação de modelos/alias, retreinamento operacional e monitoramento ao vivo **não ocorreram**. O champion original Ridge v2, SQLite, snapshot MLflow e dados Gold continuam intactos. Veja o [Model Card v1.4](MODEL_CARD_v14.md).

## Reprodução local

No ambiente com as dependências já fixadas, a partir da raiz do projeto:

```sh
# Candidatos e diagnóstico determinístico, sem criar registro MLflow:
python scripts/predictive_v14.py

# Registro real local separado (diretório deve ser novo/vazio e se chamar v14-candidates):
python scripts/predictive_v14.py \
  --output data/experimental/v1.4/predictive_water.json \
  --registry-dir .runtime/v14-candidates \
  --registry-audit data/experimental/v1.4/registry_audit.json

python -m pytest -q tests/test_predictive_v14.py
```

O script nunca escreve no Gold. Com `--registry-dir`, rejeita diretório não vazio para impedir repetição silenciosa de registros e utiliza tracking/registry SQLite exclusivos, sem tocar o runtime do champion; restaura URIs MLflow no final. Única fonte de entrada: observações SAR congeladas e identidade/hash do snapshot champion. Um corte novo exige pré-registro de protocolo e revisão, não é automaticamente avaliado. O workflow manual pode reproduzir o estudo em workspace isolado, preservar logs e arquivos resultantes e encaminhar revisão; não deve aprovar ou publicar automaticamente resultados. Não está configurado um cron de ingestão/retraining.

## Evidência do registro

A execução local criou **15 runs reais concluídos** (5 séries × 3 algoritmos); registrou parâmetros, seed, atributos, SHA dos dados, partições, MAE/RMSE/viés/n e flags experimentais. Os cinco candidatos Ridge escolhidos em desenvolvimento foram registrados no Model Registry separado com versão 1 de cinco nomes experimentais, status `experimental_pending`, sem alias e sem evento de promoção. Para os cinco, o artefato sklearn foi recarregado e a previsão de uma sonda verificada exatamente contra o estimador original. Os demais algoritmos mantêm runs de comparação, não versões promovidas. O diretório local do runtime, caminhos absolutos e pickles de modelos não são publicados; podem ser reproduzidos a partir do código/dados fixados. O registro de auditoria público `data/experimental/v1.4/registry_audit.json` contém IDs de runs, datas UTC, estado, versão, algoritmo, escopo, SHA do dataset, flags e evidência de recarga; sem path local ou credenciais.

O resultado determinístico `predictive_water.json` é independente de IDs e timestamps aleatórios do MLflow. O dashboard estático apresenta audit/read-only; não executa Python, MLflow nem FastAPI. Não há serviços de inferência hospedados nem atualização ao vivo.

## Gates, drift, erro e rollback

A elegibilidade de promoção experimental exige todos os critérios: qualidade validada; SHA novo; ≥365 dias adicionais desde a versão ativa; avaliação temporal inteiramente posterior à última observação conhecida; ganho de MAE em desenvolvimento ≥5%; holdout não pior que persistência; evidência contra incumbent em janela **nova**; autorização humana explícita. Nenhum candidato atende o conjunto. O PSI exploratório é calculado por janela mensal a partir dos bins de referência do treino, mantendo a definição original, e os erros backtest observados são agregados por mês, sem tratá-los como produção. O monitor já homologado do champion continua exigindo drift em duas janelas consecutivas, mudança de SHA e ≥365 dias novos; drift sozinho nunca aciona treino. O experimento candidato não invoca o comando de retreinamento e não altera gates existentes.

A função de teste executa a guarda de alias operacional preexistente em **outro registro MLflow temporário**, com três versões de fixture: inicializa versão aprovada 1, promove versão aprovada 2, rejeita tentativa de rollback à versão candidata 3, mantém alias 2 e reverte à versão aprovada 1. Confere ledger de eventos e alias real. A fixture é uma verificação de comportamento, não evento real do champion. O `registry_audit.json` experimental possui lista de eventos vazia; o champion original e sua história permanecem preservados.
