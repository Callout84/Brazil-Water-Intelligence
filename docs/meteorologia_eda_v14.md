# AQUA NEXUS v1.4 — engenharia meteorológica e EDA

**Revisão de 30/12/2026 · integração meteorológica deliberadamente bloqueada.** A nova análise usa exclusivamente o Gold histórico ANA/SAR congelado (01/01/2018–30/11/2026). Não se substituiu nenhum dado original, não se imputou chuva, não se editou o banco hidrográfico original. O campo "indisponível" é `null`, nunca zero meteorológico. O campeão Ridge v2 original permanece fora deste processamento.

## 1. Investigação documental e sondagem de disponibilidade real

| Fonte oficial | Evidência de acesso | Granularidade e qualidade | Gate |
|---|---|---|---|
| [ANA/SAR](https://www.ana.gov.br/sar/outros-sistemas-hidricos/cantareira/cantareira), [HidroWeb](https://www.snirh.gov.br/hidroweb/apresentacao), [acesso API](https://www.snirh.gov.br/hidroweb/acesso-api) | Páginas HidroWeb responderam HTTP 200, conteúdo HTML, não uma série. A documentação exige solicitação/cadastro para automatização da API. [Manual SRDH 2026](https://www.gov.br/ana/pt-br/assuntos/monitoramento-e-eventos-criticos/monitoramento-hidrologico/orientacoes-manuais/manuais/manual_srdh_publica.pdf/view) também prevê autenticação; não a realizamos. | SAR diário, sem hora explícita no recorte. HidroWeb reúne chuva, níveis, vazões, climatologia, convencional/telemetria com periodicidade por estação. [PDA ANA item 64](https://www.gov.br/ana/pt-br/todos-os-documentos-do-portal/documentos-cor/planos-de-dados-abertos/plano-de-dados-abertos-2025-2027/view) e [Decreto nº 8.777](https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2016/decreto/d8777.htm) respaldam base SAR aberta com atribuição. Cada recurso de estação adicional, inclusive operadoras terceiras, exige confirmação. | **Bloqueado para chuva**: nenhuma série adicional admitida; SAR existente preservado. |
| [INMET — dados históricos anuais](https://portal.inmet.gov.br/dadoshistoricos) e [Catálogo automático](https://portal.inmet.gov.br/paginas/catalogoaut) | Índice/catálogo HTML 200. O índice oferece links anuais 2018–2026; [ZIP 2026](https://portal.inmet.gov.br/uploads/dadoshistoricos/2026.zip) respondeu HTTP 206 a Range, assinatura ZIP real. Foi possível extrair somente o diretório central (630 entradas) e dois arquivos de estações mediante ranges limitados e verificação CRC (sem baixar o ZIP inteiro de 90.261.887 bytes). | Automáticas horárias em UTC; precipitação horária, temperatura, entre outras. A [orientação oficial](https://portal.inmet.gov.br/noticias/saiba-como-acessar-os-dados-meteorol%C3%B3gicos-dispon%C3%ADveis-no-site-do-inmet) esclarece acesso gratuito, dados brutos, ausência/sentinelas (9999, Null e campos vazios). Licença específica nominal de redistribuição do recurso não identificada na investigação; acesso gratuito por si só não valida todos os termos. | **Bloqueado**: acesso provado, mas cobertura integral, licença do recurso, bacia, qualidade e temporalidade ainda não comprovadas para integração. |
| [CEMADEN — pluviômetros automáticos](https://www2.cemaden.gov.br/pluviometros-automatico/), [mapa e download](https://www2.cemaden.gov.br/mapainterativo/download/downhidro.php) | Formulário respondeu HTTP 200 (redirecionou HTTPS para HTTP), com campos e-mail e CAPTCHA. [Manual do mapa](https://mapainterativo.cemaden.gov.br/arquivos/MapaInterativo.pdf) descreve recebimento do link por e-mail. Não submetemos formulário, não resolvemos CAPTCHA nem contatamos entidades. | Transmissão típica em 10 min UTC; acumulados de precipitação. [Orientações oficiais](https://www2.cemaden.gov.br/contato-cemaden/) explicam lacunas e defeitos de sensores. CEMADEN [descreve dados abertos](https://www.gov.br/cemaden/pt-br/com-chuvas-no-sul-impulsionadas-pelo-el-nino-rede-de-pluviometros-expande-monitoramento-de-desastres-em-2026/), mas termos específicos do arquivo a integrar devem ser verificados. | **Bloqueado**: não obtivemos arquivo histórico/estação, nem matriz de qualidade e licença específica. |

As sondagens HTTP são registradas em [meteorology_access_evidence.json](../data/analytical_v14/meteorology_access_evidence.json) com URL, código, tipo de conteúdo, número de bytes examinados, hashes de amostras, contagens e metadados factuais. Não se armazenou resposta integral do portal nem linha meteorológica bruta. O acesso de leitura não implica permissão para redistribuir todos os arquivos. O repositório [histórico convencional ANA](https://github.com/anagovbr/hidro-dados-estacoes-convencionais) devolveu listagem vazia no endpoint público examinado e informa em [discussão do mantenedor](https://github.com/anagovbr/hidro-dados-estacoes-convencionais/issues/1) que a coleção emergencial não receberia atualização; não foi tomado como série de chuva completa.

### 1.1 Amostra INMET 2026 real, não admitida

Sondagem em dois **candidatos** identificados pelas chaves de estação e UF no arquivo oficial, não por correspondência ambígua do nome do município (Bragança/PA não é Bragança Paulista/SP). Metadados do cabeçalho, sem redistribuição das chuvas registradas. Intervalo amostrado 01/01–30/11/2026; 334 dias UTC, 8.016 horas esperadas cada. Validação exploratória de chave data/hora única e campo numérico finito, não negativo, fora dos sentinelas ±9999. Não é consistência meteorológica especializada.

| Candidato | Coordenadas do cabeçalho (lat; lon) / altitude | Horas com valor numérico válido básico | Horas com campo ausente/rejeitado | Chaves ausentes / duplicadas | Dias UTC completos (24h válidas) |
|---|---|---:|---:|---:|---:|
| A509 Monte Verde/MG | −22,86166666; −46,04333333 / 1.544,89 m | 8.014 | 2 (branco/Null) | 0 / 0 | 332/334 |
| A744 Bragança Paulista/SP | −22,94916666; −46,5261111 / 891 m | 7.901 | 115 (branco/Null) | 0 / 0 | 265/334 |

Portanto, uma chave existente não equivale a uma medição; 69 dias da segunda estação não têm 24 campos de chuva válidos. Não os tratamos como zero nem calculamos acumulado diário ou 7/15/30 dias de um recorte incompleto. Não houve inferência de chuva no reservatório nem de recuperação hídrica a partir desses dois pontos. A lista anual disponível não comprova continuidade dos mesmos sensores desde 2018, qualidade/homogeneidade, operação em tempo real ou hora de disponibilidade de cada observação. Os hashes dos dois arquivos em memória e do diretório central, verificação de CRC e contagens são registrados na evidência acima.

A sondagem limitada pode ser repetida **manualmente, se desejada**, com `python scripts/probe_inmet_v14.py`. Usa de forma explícita o tamanho/layout da edição de 2026 inspecionada e interrompe se o upstream substituir o arquivo/range esperado. Não roda em CI, no dashboard nem em treino, não retém valores em disco e não autoriza ingestão. O JSON integral é uma evidência da execução de 30/12/2026, não uma consulta ao vivo.

### 1.2 Representatividade territorial e compatibilidade temporal

As cabeceiras das bacias de Jaguari e Cachoeira incluem MG, segundo [ANA — Sistema Cantareira](https://www.gov.br/ana/pt-br/sala-de-situacao/sistema-cantareira/sistema-cantareira-saiba-mais), com reservatórios interligados entre PCJ/Alto Tietê e aporte da transposição Paraíba do Sul. A proximidade de uma estação a um município ou barragem não garante que a chuva medida contribua para o armazenamento. O [relatório Sabesp hospedado pela ANA, 2019](https://www.gov.br/ana/pt-br/sala-de-situacao/sistema-cantareira/documentos-relacionados-2019/07-relatorio-sabesp-referente-ao-art-11-de-16-07-2019) é referência histórica de postos para estudos de cheia nas bacias Juqueri, Atibainha, Cachoeira e Jaguari; não é comprovação automática de cobertura diária 2018–26 nem autoriza transferir máximos de projeto para a base meteorológica.

A [BHO6 da ANA](https://www.gov.br/ana/pt-br/assuntos/noticias-e-eventos/noticias/base-de-dados-geoespaciais-da-ana-permite-gestao-mais-eficiente-das-bacias-hidrograficas/) permite futura seleção por áreas de drenagem e fluxo. Nossa consulta ao [serviço hidrográfico](https://portal1.snirh.gov.br/server/rest/services/dados_abertos/Hidrografia/MapServer) retornou metadado JSON 200, camada Hidrografia; **não** houve delimitação homologada das áreas a montante, teste point-in-polygon ou ponderação espacial. Sem isso, as duas coordenadas amostradas não demonstram representatividade. A maquete 3D conceitual não fornece delimitação real.

Plano para admissão futura:
1. Identificar bacias de contribuição efetiva e transposições, coordenadas/datum/altitude, operação e alterações das estações. Provar geometria, topologia e cobertura de área; comparar precipitação areal ponderada apenas quando houver sensores representativos.
2. Confirmar licença/atribuição por recurso, formato, dicionário, cadência, intervalos de acumulação e versões. Registrar Bronze original/manifesto, UTC e unidade; controles Silver de chaves, negativos, sentinelas, duplicidades, falhas, dias completos e cobertura espacial; Gold só após QA explícito.
3. Não somar campos que representam acumulados sobrepostos. Tratar fuso/calendário de verão histórico, diferenças de UTC para horário local e horário de fechamento da medição SAR, que não foi informado na tabela. Exigir janelas válidas antes de medir chuva acumulada de 7, 15 e 30 dias; não imputar ausência automaticamente.
4. Para uma previsão emitida na origem D, utilizar somente dados com hora de observação **e disponibilização** ≤ instante de emissão documentado. A chuva observada em D+1…D+7 é futura e provocaria vazamento. Séries históricas revisadas também não provam disponibilidade em D. Previsão meteorológica futura como feature exigiria arquivo das previsões emitidas com data/versão própria.
5. Avaliar melhoria contra baseline em novas janelas temporais; não obter correlação contemporânea/defasada de chuva-volumes com dados não representativos. Investigar não-estacionariedade, transferência, chuva local vs areal, captação, evaporação e operação. Não interpretar correlação como causalidade.

O [gate estruturado](../data/analytical_v14/meteorology_gate.json) exige nove dimensões: documentação, acesso, redistribuição, cobertura histórica, coordenadas, representatividade da bacia, janela temporal, qualidade e disponibilidade na origem da previsão. Nenhuma fonte foi aprovada nas nove. `python scripts/meteorology_v14.py` verifica contrato fail-closed: zero estações/dados admitidos, campos indisponíveis `null`, contagens Bronze/Silver/Gold meteorológicas não executadas `null` e `forecast_use=false`. **Nenhuma chuva, temperatura ou intervalo meteorológico entra nos experimentos ML nesta edição.**

## 2. EDA incremental dos dados observados SAR, não de chuvas

O script `python scripts/eda_v14.py` lê Gold e metadados com conferência SHA-256, valida chaves, calendário, conjunto de reservatórios e soma equivalente. Não altera Gold, SQLite original, modelos ou previsões. Produz arquivos novos em `data/analytical_v14/`: JSON EDA, cinco CSVs, banco relacional separado `eda.sqlite` e consultas em `sql/eda_v14.sql`. O banco possui fatos derivados/agrupados (não duplica toda a série original), manifesto de proveniência, chaves primárias e referências, `integrity_check`/FK. As exportações descrevem o **recorte histórico inteiro**, com indicadores dinâmicos de janela no dashboard a partir dos registros observados.

### 2.1 Estoque e períodos historicamente baixos

Cinco séries de 3.256 datas cada; 13.024 observações oficiais de quatro unidades e 3.256 registros agregados derivados. Variações de nível são diferenças em pontos percentuais; variações relativas dividem pela referência; volumes armazenados em hm³ são estoque, por isso não são somados ao longo do tempo. O sistema agrega **volumes**, jamais percentuais.

| Unidade | Média diária útil (%) | Média diária (hm³) | Mínimo histórico (%) | Data mínima | P10 descritivo (%) | Dias ≤ P10 |
|---|---:|---:|---:|---|---:|---:|
| Jaguari-Jacareí | 51,94 | 419,71 | 16,79 | 09/12/2025 | 32,37 | 326 |
| Cachoeira | 37,53 | 26,14 | 7,44 | 01/08/2018 | 23,01 | 328 |
| Atibainha | 31,39 | 30,21 | 15,57 | 29/06/2026 | 20,65 | 328 |
| Paiva Castro | 28,93 | 2,20 | 8,67 | 09/02/2023 | 17,49 | 353 |
| Sistema | 48,72 | 478,26 | 19,26 | 13/01/2026 | 31,903 | 326 |

P10 (quantil de ordem 10%, interpolação linear inclusiva na série inteira) e episódios de datas adjacentes com `volume_pct <= p10` são referências retrospectivas por unidade, **não classificações oficiais de risco** nem atributos para treinamento, pois usam o histórico inteiro. Empates podem elevar a contagem acima de 10%, como Paiva Castro. Exemplo: o episódio mais longo do sistema durou 154 dias de 12/09/2025 a 12/02/2026; no Jaguari, 170 dias de 10/09/2025 a 26/02/2026; na Cachoeira, 217 dias de 22/07/2018 a 23/02/2019. A duração por P10 não mede racionamento, risco físico ou efeito climático.

### 2.2 Evolução recente observada

Em 30/11/2026, sistema 596,61 hm³ / 60,7818167%; variações exatas D−h no CSV:

| Janela histórica | Diferença (p.p.) | Diferença (hm³) | Variação relativa do volume útil (%) |
|---|---:|---:|---:|
| 7 dias | +2,98 | +29,26 | +5,16 |
| 15 dias | +5,52 | +54,19 | +9,99 |
| 30 dias | +9,58 | +94,00 | +18,70 |
| 12 meses | +39,79 | +390,61 | +189,62 |

Para o mesmo corte, Paiva Castro apresenta queda de 13,52 p.p./1,03 hm³ em 30 dias enquanto Jaguari sobe 10,83 p.p./87,47 hm³. A diferença mostra por que examinar cada unidade e seu denominador é importante; não demonstra causa climática. O JSON/CSV inclui as quatro janelas de todas as séries e referências exatas, com D−12 meses pelo calendário (29/02 recua para 28/02 quando necessário).

### 2.3 Sazonalidade de armazenamento e defasagens de vazões locais

Agrupamento de níveis por mês e estações de calendário do Hemisfério Sul (DJF, MAM, JJA, SON). São médias de medições diárias, com N conhecido; não representam precipitação ou definição de período seco/chuvoso.

| Unidade | DJF (N=781) | MAM (N=828) | JJA (N=828) | SON (N=819) |
|---|---:|---:|---:|---:|
| Jaguari-Jacareí | 46,95% | 62,09% | 54,76% | 43,61% |
| Cachoeira | 38,07% | 42,60% | 35,34% | 34,10% |
| Atibainha | 30,40% | 35,91% | 30,13% | 29,02% |
| Paiva Castro | 27,67% | 28,61% | 30,12% | 29,27% |
| Sistema | 44,54% | 57,88% | 50,77% | 41,39% |

O comportamento sazonal é diferente entre unidades (Paiva Castro tem média maior em JJA, e as demais em MAM, nesse recorte). Não se pode atribuí-lo à chuva isoladamente.

Como **análise auxiliar de vazões SAR, não chuva**, calculou-se a correlação descritiva entre afluência/defluência local reportadas em D, D−1, D−7, D−15 ou D−30 e a mudança observada de volume `V(D)−V(D−1)`; somente pares válidos. Pearson e Spearman por postos médios, sem testes de significância i.i.d, sem alegar causalidade nem inferir lag físico. Exemplo exploratório da afluência:

| Unidade | Pearson D (N=3255) | D−1 (N=3255) | D−7 (N=3249) | D−15 (N=3241) | D−30 (N=3226) |
|---|---:|---:|---:|---:|---:|
| Jaguari-Jacareí | 0,885 | 0,786 | 0,586 | 0,479 | 0,406 |
| Cachoeira | 0,449 | 0,336 | 0,000 | −0,068 | −0,022 |
| Atibainha | 0,593 | 0,310 | −0,024 | −0,003 | 0,020 |
| Paiva Castro | 0,308 | −0,310 | −0,008 | −0,013 | −0,013 |

A diferença de magnitude e sinal é apenas descrição estatística. Pode refletir interdependência de estimativas hidráulicas, operação, transferências e autocorrelação. SAR não documenta horário idêntico de medição e defluência não abrange todos os túneis ou captações; não construir balanço com afluência − defluência nem somar vazões entre reservatórios. Nenhuma correlação de vazão foi calculada para o agregado. As correlações e lags **de chuva** permanecem não avaliados; não se inferiram estações secas e chuvosas de uma série de armazenamento. O arquivo [experimental v1.3](experimental_v13.md) permanece documento histórico para comparação.

## 3. Reprodução e testes executados

```sh
python scripts/eda_v14.py
python scripts/meteorology_v14.py
python -m pytest -q tests/test_eda_v14.py
```

A execução focal local resultou em **8/8 testes aprovados** (ver [log](qa_eda_v14.log)): reprodução byte a byte do JSON e cinco CSVs em diretório temporário, SHA da base/banco/ledger protegidos antes e depois, comparação independente de médias/sazonalidade/calendário/episódios/lag, SQL somente leitura e integridade/FK, casos adversos do gate (ausência, zero inventado, autorização e estados faltantes), contagens da sondagem. A base derivada contém 5 resumos, 80 grupos mensais/estações, 20 variações recentes, 40 associações locais e episódios históricos. As consultas SQL foram efetivamente executadas na nova SQLite.

**Limites do que foi executado:** documentação e sondagem de acesso reais; nenhum cadastro/CAPTCHA, nenhuma chuva admitida, nenhuma tentativa de construir nova previsão meteorológica. A sondagem INMET não é um teste de campo/estação homologada; períodos 2018–25 foram verificados no índice de links, não nos arquivos/valores. Licenciamento, representatividade de bacia, janela temporal e qualidade histórica permanecem condições de bloqueio e requerem revisão específica e evidência de cobertura antes de ingerir dados.
