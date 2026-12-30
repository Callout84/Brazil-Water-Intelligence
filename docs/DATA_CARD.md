# Data Card | AQUA NEXUS — Sistema Cantareira

**Projeto educacional, recorte histórico fechado.** Não é monitoramento operacional em tempo real nem substitui os boletins oficiais.

## Origem e permissão de utilização

- Agência Nacional de Águas e Saneamento Básico (ANA), [Sistema de Acompanhamento de Reservatórios — SAR](https://www.ana.gov.br/sar0/MedicaoCantareira), formulário histórico do Sistema Cantareira. Coleta pública em 30/12/2026; sem credenciais e sem acesso privado. URLs de cada consulta, momentos de obtenção, hashes SHA-256 e contagens originais em `data/bronze/manifest.json`.
- [Manual SAR, capítulo 6](https://www.ana.gov.br/sar/arquivos/manual-sar_v1-0.pdf#page=23): o módulo Cantareira oferece registros diários de cota, volume útil acumulado (hm³ e %), afluência e defluência. A documentação [Entendendo o Mapa, a Tabela e o Gráfico](https://www.ana.gov.br/sar/outros-sistemas-hidricos/entendendo-o-mapa-a-tabela-e-o-grafico) qualifica os dados como brutos e sujeitos a consolidação.
- [Plano de Dados Abertos ANA 2025–2027](https://www.gov.br/ana/pt-br/todos-os-documentos-do-portal/documentos-cor/planos-de-dados-abertos/plano-de-dados-abertos-2025-2027/view), inventário, item 64 (SAR): base aberta, disponibilizada em dados.gov.br, atualização diária e sem conteúdo sigiloso. A [política de dados abertos da ANA](https://www.gov.br/ana/pt-br/acesso-a-informacao/dados-abertos/dados-abertos/) estabelece livre utilização de dados abertos. O [Decreto 8.777/2016](https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2016/decreto/d8777.htm) prevê reutilização dos dados abertos com crédito à fonte.
- Fundamento de redistribuição: dados factuais da base expressamente aberta; crédito original à ANA/SAR. Não foi encontrada uma licença nominal individual para a tabela SAR, portanto não se afirma que a tabela tenha uma licença Creative Commons BY específica. A licença geral do **conteúdo editorial** gov.br/ana (CC BY-ND 3.0) não é apresentada como licença do conjunto de dados. A preparação pública inclui os valores factuais extraídos, scripts, resultados analíticos próprios e metadados, sem o HTML integral do portal, logotipos, imagens ou textos editoriais. As respostas HTML originais comprimidas são preservadas apenas no pacote privado de evidências.

Atribuição: **ANA — Sistema de Acompanhamento de Reservatórios (SAR), dados de operação do Sistema Cantareira, coleta de 30/12/2026.** Análises e visualizações do projeto não representam conclusões da ANA.

## Cobertura

- Período: **01/01/2018 a 30/11/2026**, pela data de medição publicada; sem converter para UTC, pois a tabela não especifica instante/hora. Recorte inicia após a Resolução ANA/DAEE 925/2017 e termina no último mês completo escolhido.
- Unidade de análise Bronze/Silver: um reservatório por dia, 4 unidades de registro para cinco represas físicas (Jaguari/Jacareí é tratado como uma unidade pelo SAR).
- 13.029 linhas factuais de Bronze; o formulário devolveu cinco linhas do dia seguinte à data final de cada consulta, incluindo o sobreposto 01/01/2026 em Atibainha. Essas linhas estão auditadas e foram excluídas segundo os limites individuais solicitados.
- 13.024 medições observadas em Silver, 3.256 por unidade, sem lacunas de datas, duplicidades restantes nem nulos nos cinco campos quantitativos. Gold adiciona 3.256 agregados derivados do sistema; total 16.280 linhas, distinguindo observações e derivados. Não são 16.280 medições individuais.
- Sem imputação, preenchimento sintético, interpolação, substituição de nulos por zero nem extrapolação do recorte.
- O piloto cobre apenas o Cantareira; não representa todos os mananciais brasileiros nem disponibilidade per capita.

## Entidades e capacidades

[Resolução Conjunta ANA/DAEE nº 925/2017, art. 1º e quadro](https://www.gov.br/ana/pt-br/legislacao/resolucoes/resolucoes-regulatorias/2017/925/) e [anexo original de capacidades](https://www.gov.br/ana/pt-br/acesso-a-informacao/legislacao2/resolucoes/resolucoes-regulatorias/2017/Anexo925a.jpg).

| ID SAR | Unidade | Volume útil total (hm³) | Cota operacional mínima (m) | Cota operacional máxima (m) |
|---|---|---:|---:|---:|
|29001|Jaguari-Jacareí|808,04|820,80|844,00|
|29002|Cachoeira|69,65|811,72|821,88|
|29003|Atibainha|96,26|781,88|786,72|
|29004|Paiva Castro|7,61|743,80|745,61|
|sys|Sistema Cantareira (derivado)|981,56|—|—|

Volume útil total não é volume total incluindo volume morto, cota absoluta de lâmina, superfície, vazão, produção de água tratada ou potência. Um hm³ = 1 milhão de m³ = 1 bilhão de litros.

## Dicionário Gold

Arquivo canônico: `data/gold/observations.csv`; equivalente em Parquet, SQLite `v_gold_observations`.

| Coluna | Tipo/unidade | Definição |
|---|---|---|
| date | ISO YYYY-MM-DD | Data de medição da ANA, sem hora informada |
| reservoir | texto | Nome canônico da unidade |
| reservoir_id | texto | Código SAR para 4 unidades; `sys` identifica agregado do projeto |
| volume_pct | real, % | Percentual de volume útil diretamente informado pelo SAR; para sys, cálculo derivado das quatro medições em hm³ |
| volume_hm3 | real, hm³ | Volume útil armazenado; direta ou soma das quatro unidades para sys |
| capacity_hm3 | real, hm³ | Capacidade útil operacional conforme Resolução 925/2017 |
| cota_m | real, m | Cota publicada, não confundida com altura visual de 3D; nula para sys |
| afluencia_m3s | real, m³/s | Vazão afluente informada; nula para sys |
| defluencia_m3s | real, m³/s | Vazão liberada a jusante, sem as transferências por túneis, segundo SAR; nula para sys |
| data_kind | categoria | `observed` (medição SAR) ou `derived_observed` (sistema calculado a partir dos dados SAR) |
| snapshot_id | texto | Arquivo Bronze de origem (direto); nulo para sys, rastreável pelo dia e composição |
| source_row | inteiro lógico | Número da linha de fatos (1-base) no arquivo Bronze; nulo para sys |

O total hídrico equivalente é `100 × soma(volume útil hm³ das quatro unidades) / 981,56`; **não** se usa média aritmética simples entre percentuais. Se faltar qualquer volume no dia, não se emite agregado sys. Cota e vazões do agregado ficam nulas por não representarem métricas diretamente agregáveis para este sistema; afluências podem envolver fluxos e contabilização complexa, e defluências não incluem transferências pelos túneis. Não inferimos consumo nem balanço hídrico por uma subtração dessas vazões.

## Qualidade e ressalvas

A reconciliação de porcentagens individuais usa o envelope de arredondamento `0,005 pp + 100×0,005 hm³/capacidade útil`, derivado da precisão de duas casas decimais em cada medição. Em 226 de 13.024 registros (5 Jaguari-Jacareí, 1 Cachoeira, 162 Atibainha, 58 Paiva Castro), diferença excede esse envelope, mas nenhuma excede 0,08334 pp (máximo em Paiva Castro). Pode refletir precisão, histórico de curva/denominador ou consolidação; a causa não foi demonstrada. Os valores publicados são mantidos, sem substituição pelo percentual recalculado. `data/gold/audit.json` preserva as linhas e desvios. O agregado usa os hm³ publicados e o denominador regulatório de 981,56 hm³, e foi validado em quatro datas com boletins oficiais.

Um nulo futuro fica nulo, e uma ausência de dia é contabilizada em auditoria. Zero de vazão é permitido quando veio explicitamente da fonte. O pipeline rejeita chaves conflitantes, reservatório desconhecido, hash incompatível, formato numérico inesperado, alteração estrutural do portal ou valor negativo nas grandezas desta série. Para caso futuro com volume útil negativo/volume morto, é necessária avaliação metodológica específica, pois este recorte não contém esses valores.

## Checagens externas

| Data | Cálculo Gold (%) | Publicação oficial (%) |
|---|---:|---:|
|30/11/2025|20,987000|20,99|
|31/08/2026|32,987286|32,99|
|30/10/2026|50,688700|50,69|
|30/11/2026|60,781817|60,78|

Referências: [boletim ANA datado 30/11/2026](https://www.gov.br/ana/pt-br/sala-de-situacao/sistema-cantareira/boletins/diario/boletim_02_cantareira_publica_2026-11-30.pdf), [boletim de 01/09/2026](https://www.gov.br/ana/pt-br/sala-de-situacao/sistema-cantareira/boletins/diario/boletim_02_cantareira_publica-1788292481.98.pdf), [notícia ANA de 30/11/2026](https://www.gov.br/ana/pt-br/assuntos/noticias-e-eventos/noticias/sistema-cantareira-passara-a-operar-na-faixa-normal-em-dezembro/).

## Reprodução e governança

```bash
python -m src.water_data build
python -m unittest discover -s tests -p test_water_data.py -v
```

O build lê os cinco CSVs factuais Bronze e o manifesto, verifica seus hashes SHA-256, produz Silver/Gold, arquivos Parquet e SQLite com PK/FK, índice temporal, fatos, dimensões, views e histórico de ingestão. A versão redistribuível reproduz os resultados offline sem as respostas HTML. Para reconsulta, preserve o checkpoint e use outra pasta: `python -m src.water_data all --data-dir data_snapshot_nova --refresh`. Uma reconsulta pode produzir números diferentes após revisão pela ANA. Se falhar a fonte e não houver checkpoint, o pipeline para sem gerar observações artificiais. Não misture snapshots antigos/novos sem revisão dos hashes e da data de ingestão. O recorte de datas é explícito no código; ampliá-lo implica nova versão, testes e documentação.

A tabela SQLite `v_daily_change` tem variação em pontos percentuais versus a observação anterior e `gap_days`; ela só representa mudança diária quando gap_days=1. A view `v_monthly` expõe médias (não somas de armazenamento), mínimo, máximo, registros e dias válidos. Os dados Gold podem alimentar Power BI/Excel via CSV ou Parquet, sem duplicar sys com componentes.

### Série exploratória

Em 30/11/2026, o sistema tinha 596,61 hm³ úteis (60,7818% do limite de 981,56 hm³), com aumento de 2,98 pp sobre 23/11/2026 (57,8008%) e 39,79 pp sobre 30/11/2025 (20,987%). Mínimo do recorte: 19,2581% em 13/01/2026; máximo: 85,8980% em 05/05/2023. Não extrapolar essas comparações como causalidade climática ou garantia de abastecimento.

A referência de faixas regulatórias só vale para o **sistema**: Normal ≥60%; Atenção [40,60); Alerta [30,40); Restrição [20,30); Especial <20%. Uma classificação pelo volume observado do dia é indicação didática por patamar, não autorização operacional oficial: a regra oficial usa condição ao final do mês e decisões dos gestores, conforme Resolução 925/2017. As faixas não são níveis físicos de cota e não se aplicam isoladamente a uma represa.

## Privacidade, aplicação e limitações

Nenhum dado pessoal nem credencial foi coletado. As séries e a maquete destinam-se a ensino, portfólio, comparação histórica e avaliação experimental de previsão. Não constituem alertas oficiais, projeto de segurança de barragens, réplicas geográficas físicas nem recomendação de operação. Uma maquete 3D conceitual pode representar percentual útil, não converter volume em altura física sem curvas cota–área–volume e DEM adequados.
