# Model Card — AQUA NEXUS v1.4: candidatos D+7

**Estado:** experimental, offline, somente educacional. Não é previsão atual, garantia de abastecimento ou recomendação operacional. O champion Ridge v2 permanece congelado e separado; nenhuma versão nova foi aprovada. Hewerson Francelino, estudante iniciante de Data Science na Alura, concebeu/orientou o projeto; desenvolvimento e auditoria assistidos por IA.

## Dados e escopo

Usam-se somente os 16.280 registros observados/derivados originais da ANA/SAR em `data/gold/observations.csv`, de 01/01/2018 a 30/11/2026, 3.256 datas por série. Cinco experimentos separados: Jaguari-Jacareí, Cachoeira, Atibainha, Paiva Castro e Sistema Cantareira. Data SHA-256: `01ee4547a25247482d9259b2aa8aa002bc4b01b01f726efef9b9357a2ca435d3`. Os dados originais, notas e modelo champion estão preservados.

O validador rejeita chaves duplicadas, séries ou calendários incompletos, valores numéricos não finitos/ausentes, percentuais fora de [0,100], capacidade não positiva/variável e divergências de volume agregado. Não imputa registros. O Sistema Cantareira observado é soma dos volumes úteis absolutos dividida pela soma das capacidades úteis, não soma de percentuais. As previsões unitárias e a previsão agregada direta **são experimentos independentes, não reconciliados hierarquicamente**; não devem ser combinadas como um balanço. O diagnóstico de origem 30/11/2026 compara a previsão ponderada dos quatro candidatos individuais (62,57282076%) com a agregada direta (62,83692787%); diferença 0,26410711 p.p. Um valor previsto em hm³ é apenas % previsto × capacidade/100, não nova observação.

Atributos: nível % da data D e lags exatos D−7, D−14, D−28; deltas de 7/28 dias; seno/cosseno do mês; identificador da série. Alvo: nível % em D+7 exato. Não há precipitação, temperatura, vazão futura, preenchimento de lacunas nem uso dos dados após D para construir atributos. Assume-se disponibilidade da observação diária D na origem; a fonte congelada não permite verificar versões de observações nem o horário exato de publicação intradiária. A checagem externa de 07/12/2026 permanece fora do experimento.

## Protocolo temporal e seleção

O treino ajusta um estimador por série e algoritmo; somente o desenvolvimento define o candidato pelo menor MAE; persistência vence empate. Hiperparâmetros fixos do projeto original: Ridge α=10; Random Forest 80 árvores, profundidade máxima 9, mínimo 5 amostras/folha, seed 42, 2 jobs; padronização de atributos numéricos somente a partir do treino. Persistência usa valor D sem aprendizado. Não há ajuste pós-calibração ou pós-holdout. Não houve busca de hiperparâmetros pelo holdout.

| Partição | Origens inclusivas | Alvos inclusivos | n por série |
|---|---|---|---:|
| Treino | 29/01/2018–24/11/2023 | 05/02/2018–01/12/2023 | 2.126 |
| Desenvolvimento | 02/12/2023–23/11/2024 | 09/12/2023–30/11/2024 | 358 |
| Calibração | 01/12/2024–23/11/2025 | 08/12/2024–30/11/2025 | 358 |
| Holdout histórico | 01/12/2025–23/11/2026 | 08/12/2025–30/11/2026 | 358 |

Os sete pares de origem/alvo que cruzariam cada corte são excluídos. A última origem de uma partição está ao menos oito dias antes da próxima origem. Cada alvo precede a primeira origem seguinte. Lags anteriores ao corte podem ser utilizados quando eram conhecidos na origem. O backtesting é uma reprodução histórica de origens diárias, com estimador congelado, sem retreino em cada mês. Não se usa o subconjunto de holdout para escolher o candidato, mas **o holdout 2026 do Sistema Cantareira já foi consultado em v1.0–v1.3**; seus dados e os demais escopos não constituem evidência prospectiva independente para promoção. Não se calcula D+15/D+30: exigiriam protocolo prévio, nova avaliação e cobertura temporal adicional sem consulta. O horizonte homologado de apresentação permanece D+7.

## Resultados experimentais

O candidato selecionado em desenvolvimento é Ridge nas cinco séries. As métricas, em pontos percentuais, são calculadas pelas previsões do holdout histórico (n=358 por série); viés = média(previsto−observado). Erros brutos são mantidos; não houve previsão fora de [0,100] no holdout. Random Forest teve avaliação em desenvolvimento, mas seu holdout não foi consultado. Os registros detalhados estão no JSON.

| Série | MAE Persistência | MAE Ridge candidato | RMSE Persistência | RMSE Ridge | Viés Ridge |
|---|---:|---:|---:|---:|---:|
| Jaguari-Jacareí | 1,508 | 0,780 | 1,840 | 1,124 | −0,205 |
| Cachoeira | 4,223 | 4,875 | 6,029 | 6,357 | −2,957 |
| Atibainha | 3,254 | 3,206 | 4,591 | 4,488 | +0,033 |
| Paiva Castro | 5,468 | 4,853 | 7,425 | 6,764 | −0,324 |
| Sistema Cantareira | 1,311 | 0,911 | 1,887 | 1,415 | −0,245 |

Em Cachoeira, Ridge é pior que persistência no holdout e falha esse gate. Cachoeira (3,99%) e Atibainha (0,78%) também não atingem melhoria mínima de 5% no MAE de desenvolvimento. Em todos os casos, o SHA inalterado, zero dias adicionais e ausência de holdout independente/evidência contra o incumbent impedem promoção; não há autorização humana. Não se compara numericamente o candidato agregado com o champion como "melhoria científica independente": janelas de treino diferentes e avaliação conhecida. Aprovação exige dados futuros de qualidade, janela nova e avaliação predefinida. Não se executou atualização dos dados nem reavaliação do champion.

## Incerteza e calibração temporal experimental

Usam-se somente 358 resíduos da calibração: real−previsto. Dois métodos:

- **Quantis residuais empíricos:** quantis 5%/95% dos resíduos da calibração (interpolação linear), somados à previsão.
- **Split conformal temporal descritivo:** q = erro absoluto de ordem ceil((358+1)×0,9)=324 na calibração, limites simétricos previsão ±q. As bandas são limitadas a [0,100]; a largura é calculada após esse limite físico. Os escores nunca acessam os resultados do holdout.

O nível nominal é 90% (alvo do método, **não garantia**). Cobertura observada = fração de alvos históricos entre limites, largura média em p.p.; usa-se conjunto de avaliação separado da calibração. Alvos diários se sobrepõem em D+7 e apresentam dependência temporal, em particular mudança de distribuição e sazonalidade. A hipótese de permutabilidade/exchangeability não é assumida; não se reivindica cobertura conformal teórica em séries temporais não estacionárias. Cobertura por estação do alvo (DJF, MAM, JJA, SON, Hemisfério Sul; não medição de chuva) e por categoria PSI da janela **da origem** estão no JSON. Grupos vazios mantêm cobertura/largura nulas. O PSI tem referência somente no treino, usa o método original de histogramas suavizados e limiares 0,10/0,25; não redefine o monitor operacional.

| Série | Cobertura residual | Largura res. (p.p.) | Cobertura conformal | Largura conf. (p.p.) |
|---|---:|---:|---:|---:|
| Jaguari-Jacareí | 87,99% | 3,116 | 89,11% | 3,300 |
| Cachoeira | 91,06% | 19,919 | 91,06% | 20,126 |
| Atibainha | 73,46% | 8,050 | 74,02% | 8,334 |
| Paiva Castro | 70,39% | 11,624 | 70,39% | 11,690 |
| Sistema Cantareira | 79,33% | 2,630 | 77,65% | 2,591 |

Somente Cachoeira alcança 90% de cobertura empírica nos dois métodos, com bandas largas e desempenho pontual inferior à baseline. Nenhum método é aprovado como intervalo para previsão de novas datas. Por exemplo, conformal agregado cobre apenas 63,86% no verão e 69,23% na primavera, versus 95,65% no inverno. A maior parte das origens do holdout está em PSI alto; não há base comparável suficiente para afirmar efeito causal do drift. Todos os intervalos publicados são resultados de uma avaliação histórica experimental, não calibrados para uso operacional. O registro de candidato pode incluir um ponto experimental de origem 30/11/2026 e alvo 07/12/2026 sem banda futura e sem verdade-terreno integrada; o dashboard mantém as bandas restritas à auditoria histórica e a previsão champion já homologada.

## Reprodutibilidade e testes

`scripts/predictive_v14.py` executa offline, sem alterar a base, e gera `data/experimental/v1.4/predictive_water.json`. A execução local separada de MLflow está documentada em [MLOPS_v14.md](MLOPS_v14.md). Os testes em `tests/test_predictive_v14.py` verificam partições, exclusão de lags ausentes, perturbação futura sem alterações em treino/calibração, comparações com observações originais, cobertura, largura, grupos por estação/drift, políticas de promoção, chaves e agregado, proteção do champion e rollback isolado. Não há execução automática de novo treino na página ou ingestão meteorológica pelo experimento.
