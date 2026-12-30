# AQUA NEXUS v1.3 — viabilidade e diagnósticos científicos experimentais

**Status: estudo exploratório offline separado do sistema homologado.** Revisão de 30/12/2026. Usa somente o Gold ANA/SAR e o ledger Ridge v2 já existentes; não retreina, altera o registro MLflow, atualiza previsões, modifica a base ou acrescenta séries meteorológicas. Não constitui previsão operacional, recomendação de gestão hídrica, intervalo com cobertura garantida nem estudo causal. Os diagnósticos abaixo **não integram o painel de previsão**.

## 1. Fontes externas candidatas

Pesquisa documental em fontes primárias; acesso aos arquivos e cobertura de cada estação não foram homologados nesta edição. A existência de um portal aberto não comprova, sozinha, uma licença nominal de redistribuição, completude ou compatibilidade de todas as séries.

| Fonte | Variáveis / resolução documentada | Acesso e redistribuição | Decisão v1.3 |
|---|---|---|---|
| [ANA/SAR — Cantareira](https://www.ana.gov.br/sar/outros-sistemas-hidricos/cantareira/cantareira) e [manual SAR](https://www.ana.gov.br/sar/arquivos/manual-sar_v1-0.pdf) | Volume útil (hm³ e %), cota (m), afluência e defluência (m³/s), medição diária. | O [PDA ANA 2025–27, item 64](https://www.gov.br/ana/pt-br/todos-os-documentos-do-portal/documentos-cor/planos-de-dados-abertos/plano-de-dados-abertos-2025-2027/view) classifica SAR como aberto, atualização diária e sem sigilo. [Decreto 8.777/2016](https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2016/decreto/d8777.htm): reúso com atribuição. Licença nominal CC específica não identificada, conforme Data Card. | **Única base analítica efetivamente usada**. Gold histórico 01/01/2018–30/11/2026. |
| [ANA/HidroWeb](https://www.snirh.gov.br/hidroweb/apresentacao) e [séries históricas](https://www.snirh.gov.br/hidroweb/serieshistoricas) | Chuva (mm), vazão (m³/s), nível (cota), climatologia. Rede convencional com observações diárias; telemetria em resoluções próprias de cada estação, não assumidas como uniformes. | Portal [SNIRH](https://www.snirh.gov.br/hydroweb/) descreve dados em formato aberto. A [documentação do acesso automatizado](https://www.snirh.gov.br/hidroweb/acesso-api) exige solicitação de cadastro; [Swagger Hidro Webservice](https://www.ana.gov.br/hidrowebservice/swagger-ui/index.html) documenta consultas com autenticação. Há [arquivos oficiais por estação](https://www.gov.br/ana/pt-br/assuntos/noticias-e-eventos/noticias/agencia-disponibiliza-series-historicas-de-dados-de-niveis-e-vazoes-de-estacoes-em-todo-o-pais/) de níveis/vazões históricos, com corte original explicitado pela ANA. | Viável para extensão por estações com cadastro/inventário eticamente obtido, cobertura e licença do recurso verificados. Não foi feita solicitação externa, ingestão nem redistribuição nesta edição. |
| [INMET — Dados Históricos Anuais](https://portal.inmet.gov.br/dadoshistoricos), [BDMEP](https://portal.inmet.gov.br/servicos/bdmep-dados-historicos) e [estações automáticas](https://portal.inmet.gov.br/servicos/esta%C3%A7%C3%B5es-autom%C3%A1ticas) | Precipitação (mm), temperatura (°C), umidade (%), vento, radiação. Automáticas horárias em UTC; convencionais diárias, formatos/cadência distintos. | [INMET informa acesso gratuito](https://portal.inmet.gov.br/sobre); [instruções oficiais](https://portal.inmet.gov.br/noticias/saiba-como-acessar-os-dados-meteorol%C3%B3gicos-dispon%C3%ADveis-no-site-do-inmet) alertam dados brutos, códigos 9999/Null/brancos e UTC. Não foi localizada nesta revisão licença explicitamente aplicável à redistribuição em massa do arquivo selecionado. Gratuito não equivale a uma licença nominal. | Candidato a precipitação, temperatura e umidade antecedentes. Sem download, sem série de estação validada e sem nova distribuição. |
| [CEMADEN — pluviômetros automáticos](https://www2.cemaden.gov.br/pluviometros-automatico/) e [mapa interativo](https://www2.cemaden.gov.br/mapainterativo/) | Acumulados de chuva (mm), transmissão típica a cada 10 minutos e data/hora UTC. | [CEMADEN descreve os dados como abertos](https://www.gov.br/cemaden/pt-br/com-chuvas-no-sul-impulsionadas-pelo-el-nino-rede-de-pluviometros-expande-monitoramento-de-desastres-em-2026/). [Download histórico](https://www2.cemaden.gov.br/mapainterativo/download/downhidro.php) usa formulário, e-mail e CAPTCHA; licença nominal e termos do arquivo específico ainda deverão ser confirmados. [Orientações de qualidade](https://www2.cemaden.gov.br/contato-cemaden/) destacam gaps, sensores travados e inconsistências. | Candidato para complementar cobertura espacial; não foi possível homologar acesso programático e arquivo/estações sem novo procedimento de autorização. Não se burlou CAPTCHA e não foram usados e-mail ou credenciais do autor. |

### Compatibilidade geográfica antes de qualquer integração

A ANA descreve [bacias do Cantareira](https://www.gov.br/ana/pt-br/sala-de-situacao/sistema-cantareira/sistema-cantareira-saiba-mais): as captações não se restringem à cidade de São Paulo ou à localização das barragens; as cabeceiras de Jaguari e Cachoeira têm contribuição de MG. O sistema interliga bacias PCJ e Alto Tietê e recebe transposição da UHE Jaguari/Paraíba do Sul ([informativo oficial ANA](https://www.gov.br/ana/pt-br/assuntos/noticias-e-eventos/noticias/sistema-cantareira-continuara-a-operar-na-faixa-de-atencao-em-junho/)). Assim, um pluviômetro em Campinas ou em qualquer município próximo **não é substituto para precipitação média na área de contribuição**.

É viável construir posteriormente um inventário espacial com coordenadas oficiais, datum, altitude, código da estação, responsável, período de atividade e qualidade. Delimitar as áreas de drenagem a montante das unidades SAR e validar a rede/transferências com a [BHO6 da ANA](https://www.gov.br/ana/pt-br/assuntos/noticias-e-eventos/noticias/base-de-dados-geoespaciais-da-ana-permite-gestao-mais-eficiente-das-bacias-hidrograficas/) e o [serviço de hidrografia aberto](https://portal1.snirh.gov.br/server/rest/services/dados_abertos/Hidrografia/MapServer). Alinhar CRS, verificar pertença a bacias e mudanças de estações; depois comparar agregação ponderada (por exemplo, polígonos de Thiessen recortados à bacia, se a cobertura for defensável) com referência independente. A maquete 3D genérica não oferece limites geográficos nem batimetria para essa operação.

**Gates de engenharia:** fixar versões e hashes, metadados de licença, cobertura por estação/ano, qualidade, frequência, unidade e intervalo de acumulação. Não somar acumulados cumulativos sobrepostos; converter somente de UTC para convenção diária documentada (o SAR não informa hora e pode não usar a mesma janela). Horário de verão histórico requer tratamento de calendário apropriado. Ausências não são chuva zero; rejeitar ou auditar valores inválidos, não inventar interpolação, exigir cobertura espacial e temporal mínima previamente definida. Definir variáveis observadas disponíveis **até a origem D**; chuva observada em D+1…D+7 é informação futura e não entra como feature. Uma previsão meteorológica futura exigiria arquivos históricos com data de emissão e versão, não observações retrospectivas. Não integrar sem teste temporal e avaliação de licenças do recurso.

## 2. Diagnóstico em dados existentes

Executar, sem rede e sem dependências novas:

```sh
python scripts/experimental_v13.py
```

O script produz somente [experimental_v13_results.json](experimental_v13_results.json); verifica SHA-256 Gold/ledger e o campeão v2; compara os 358 alvos com as observações SAR por data, D+7 exato, e reconcilia MAE/RMSE com as métricas publicadas. Não inclui o ponto de 07/12/2026 da checagem externa, nem calcula novas previsões.

### 2.1 Erro por período e estação (alvo D+7)

Convenção de estação meteorológica baseada no calendário do Hemisfério Sul: DJF (verão), MAM (outono), JJA (inverno), SON (primavera). **Não são estações de chuva medidas.** A classificação usa mês do alvo, não da origem.

| Grupo do alvo | N | MAE Ridge (pp) | RMSE Ridge (pp) | Viés Ridge previsão − real (pp) | MAE persistência (pp) |
|---|---:|---:|---:|---:|---:|
| DJF | 83 | 1,334 | 1,816 | −0,143 | 1,491 |
| MAM | 92 | 0,745 | 0,980 | +0,246 | 1,022 |
| JJA | 92 | 0,324 | 0,484 | −0,049 | 0,689 |
| SON | 91 | 1,307 | 1,915 | −0,967 | 2,069 |
| Total 08/12/2025–30/11/2026 | 358 | 0,916 | 1,415 | −0,228 | 1,311 |

O maior MAE Ridge nesse recorte foi DJF, o maior RMSE foi SON; viés negativo em SON indica subestimação média **naquela amostra**, não uma causa climática ou uma regra geral do modelo. Há uma única janela anual, origens consecutivas com horizontes sobrepostos e ajuste do campeão anterior já avaliado neste holdout. Não se fazem testes de significância i.i.d nem se definem níveis de alerta oficiais. O JSON contém os 12 grupos mensais adicionais.

### 2.2 Viabilidade de largura residual e calibração futura

Diagnóstico de largura simétrica **apenas retrospectivo**, sem gerar intervalo para o novo alvo ou a tela. Cortes fixos de calendário: 175 alvos de 08/12/2025 a 31/05/2026 na calibração; excluir sete linhas cujas origens anteriores a 01/06 e alvos posteriores ao corte cruzariam as janelas; 176 origens a partir de 01/06/2026, alvos de 08/06–30/11/2026 na avaliação. O raio foi o erro absoluto de ordem `ceil((175+1)×0,90)=159` somente na amostra de calibração, cerca de 2,029 pp, largura total 4,058 pp. Nenhum ajuste do ponto D+7 foi realizado.

| Avaliação dos alvos | Cobertos / N pela largura diagnóstica | Fração observada |
|---|---:|---:|
| Junho (08–30) | 23/23 | 100% |
| Julho | 31/31 | 100% |
| Agosto | 31/31 | 100% |
| Setembro | 22/30 | 73,33% |
| Outubro | 26/31 | 83,87% |
| Novembro | 28/30 | 93,33% |
| Total | 161/176 | 91,48% |

Apesar da cobertura total próxima ao nominal, o resultado varia fortemente por mês. O champion foi aprovado previamente com o holdout integral, que agora foi reaproveitado; portanto esta avaliação **não é um holdout independente para implantação de intervalos**. Dependência temporal, sobreposição de alvos D+7, distribuição não estacionária, uma janela anual e amostras pequenas por estação invalidam uma garantia de cobertura baseada somente nesse procedimento. Decisão: **não exibir nem publicar bandas com aparência de intervalo calibrado no dashboard**. Para futura implantação: congelar previamente o método, coletar ciclos sazonais adicionais sem consulta posterior, separar calibração e teste por origens/alvos com embargo e, conforme o caso, avaliar calibração temporal em blocos, cobertura marginal/condicional por estação e níveis, largura, estabilidade e limites físicos; rejeitar se a cobertura adequada não for comprovada. Um único ponto externo não valida um intervalo.

### 2.3 Sazonalidade do nível e drift pareado pelo mês

Referência de níveis observados: de 2018 a 30/11/2024 (período de ajuste histórico disponível). Por mês de calendário, calcular média de níveis e média de mudança diária adjacente; comparar nível médio nos **alvos** do holdout. A divisão por mês reduz confusão de comparação com meses distintos, sem eliminar mudanças interanuais. PSI descritivo (Population Stability Index): quintis de referência para cada mês, cinco bins com pseudocontagem 0,5 em cada um e frações normalizadas; `sum((q-p)*ln(q/p))`, ambos períodos do mesmo mês. O JSON conserva cortes e contagens. Nenhum threshold de decisão de retreino é alterado.

| Mês | Média nível ref. (%) | Mudança diária ref. (pp/d) | Média nível holdout (%) | PSI pareado |
|---|---:|---:|---:|---:|
| Jan | 45,54 | +0,205 | 20,46 | 3,04 |
| Fev | 53,22 | +0,278 | 30,29 | 2,95 |
| Mar | 59,81 | +0,165 | 40,82 | 3,04 |
| Abr | 61,49 | −0,023 | 43,34 | 3,04 |
| Mai | 59,41 | −0,093 | 41,29 | 3,04 |
| Jun | 57,05 | −0,079 | 39,48 | 3,04 |
| Jul | 53,94 | −0,115 | 38,25 | 3,04 |
| Ago | 50,07 | −0,134 | 34,78 | 3,04 |
| Set | 45,43 | −0,157 | 37,68 | 1,65 |
| Out | 42,33 | −0,058 | 44,87 | 1,24 |
| Nov | 40,86 | −0,028 | 55,75 | 3,04 |
| Dez | 41,13 | +0,085 | 20,34 | 2,78 |

Nesse histórico, o nível médio tende a atingir valores maiores por volta de abril e menores por volta de novembro; a mudança diária média foi positiva em dezembro–março e negativa em abril–novembro. Isso é descrição da série de armazenamento, **não pluviometria medida**. Vários meses do holdout ficaram em um extremo da distribuição histórica de mesmo mês (especialmente novembro, no sentido oposto ao início do ano). As amostras de holdout têm somente 24–31 alvos por mês; o PSI é sensível aos bins vazios, ao smoothing e à dependência dos dias; não representa risco físico, causalidade, falha oficial ou p-valor. A análise procura separar parte da sazonalidade do deslocamento de nível interanual, e não substitui o PSI já publicado.

### 2.4 Fluxos locais e mudança de armazenamento (sem balanço hidráulico)

Para cada unidade SAR, comparar vazões observadas (m³/s) em D, ou em D−1, com a diferença diária de volume útil `V(D)−V(D−1)` em hm³; excluir datas ausentes sem imputação. 3.255 pares por unidade e escolha de lag. Correlações de Pearson e Spearman por postos médios em empates são **descritivas**, sem significância ou causalidade afirmada. O agregado do sistema não contém vazões; não se somaram afluência/defluência entre reservatórios.

| Unidade | Pearson afluência D | Spearman afluência D | Pearson afluência D−1 | Pearson defluência D | Pearson defluência D−1 |
|---|---:|---:|---:|---:|---:|
| Jaguari-Jacareí | +0,885 | +0,816 | +0,786 | −0,457 | −0,446 |
| Cachoeira | +0,449 | +0,211 | +0,336 | −0,229 | −0,177 |
| Atibainha | +0,593 | +0,362 | +0,310 | −0,080 | −0,034 |
| Paiva Castro | +0,308 | +0,121 | −0,310 | +0,003 | −0,011 |

Diferenças de magnitude e sinal entre unidades e lags justificam investigação adicional, não relações hidráulicas determinadas. O próprio SAR não documenta hora idêntica para as medidas, afluência pode ser estimada operacionalmente e interdependente do armazenamento, defluência não inclui todas as transferências por túneis e há outros fluxos, captação, chuva, evaporação e decisões operacionais. Por isso não inferir balanço a partir de A−D, nem interpretar a defluência como toda a retirada do sistema. O [SSD SP Águas](https://sssp.spaguas.sp.gov.br/ssdsp/Sistema/Cantareira) inclusive caracteriza afluência/defluência totais incluindo transposições/captações; **essas grandezas não são automaticamente equivalentes às do SAR**. Cruzamento pluviometria × vazão × armazenamento e causalidade permanecem não avaliados porque as séries pluviométricas e geográficas não foram integradas.

## 3. Decisão científica e próximos passos

- A análise adicional é reproduzível e não modifica o índice homologado. O único campeão permanece Ridge 2, mesmas métricas de promoção, fontes, dados e data de corte originais.
- Fontes climáticas são **candidatas**, não dados desta edição. Fazer piloto de extração com cobertura/licença comprovadas, análise exploratória por bacia, qualidade e definição das observações disponíveis na origem. Publicar alterações somente em nova versão/revisão separada, preservando checkpoint.
- Próxima avaliação de ML, se autorizada: estabelecer avaliação desafiantes e baseline exclusivamente em janelas cronológicas, features meteorológicas antecedentes sem informação futura, validação temporal com embargo, verificar ganho no MAE/RMSE e cobertura temporal/por estação, documentação de novos riscos e revisão humana. Não usar as métricas da análise retrospectiva como critério automático de promoção.
- Não ingressam novos dados, bandas, hipóteses causais ou saídas experimentais na API oficial/projeto homologado. Não interpretar mudanças de nível, associações ou drift como alertas operacionais.
