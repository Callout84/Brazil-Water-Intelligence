# Relatório de homologação — AQUA NEXUS v1.1

**Escopo:** evolução visual e integração da nova maquete 3D de Izumi, a partir da v1.0 homologada. Autor: Hewerson Francelino (estudante iniciante de Data Science na Alura; desenvolvimento assistido por IA). Publicação no GitHub autorizada pelo autor em 30/12/2026; LinkedIn não autorizado.

## 1. Integridade científica e preservação

- Backup completo da v1.0 preservado: **90/90 arquivos do manifesto conferidos por SHA-256** (além do manifesto original).
- **48/48 arquivos protegidos** comparados byte a byte: dados Bronze/Silver/Gold, SQLite, Excel, Parquet, scripts Python, SQL, MLOps, API, notebook, testes científicos, dependências e configurações.
- Os blocos completos do payload Gold + MLOps, Three.js e Plotly permanecem byte a byte idênticos no HTML v1.0, no HTML visual recebido e no HTML final. Trechos JS analíticos anteriores à cena e o setup posterior permanecem idênticos.
- Compilação modular isolada a partir do Gold preservado reproduziu exatamente o HTML final; entry points `index.html` e `dashboard/index.html` têm o mesmo hash.
- Dados seguem **13.024 medições históricas oficiais e 3.256 agregados**, de 2018-01-01 a 2026-11-30. O volume do sistema em 30/11/2026 é 596,61 hm³ / 60,7818167%. Champion Ridge v2, MAE 0,91635699 p.p. em 358 origens de teste. Nenhum dado ou modelo do snapshot foi substituído ou retreinado para esta revisão visual (os testes usam fixtures isoladas).
- **31 testes Python + 5 subtestes** reexecutados com sucesso, 17 avisos de depreciação de dependências, sem falhas. Incluem integridade SQL, valores observados, MLflow/registro em fixture isolada, API e validação de métricas.

Evidências: `qa_integridade_v11.json`, `qa_visual_integrity.json`, `qa_pytest_v11.log`, `checkpoint_v1.0.json`.

## 2. Evolução visual

Nova instalação hidráulica procedural e genérica; relevo, vegetação, estradas, estruturas, barragem, água, ondas, espuma e oito cascatas ilustrativas. Correções realizadas: normais do relevo e vias, margens e cabeceira do vale, repetição excessiva de textura/ondas, cache de sombras, agrupamento estático por material e instâncias de vegetação. Câmeras, zoom, órbita, clique contextual, tela cheia, qualidade baixa/média/alta, controle do fluxo visual, alternativas 2D, filtros e exportação.

A geometria representa apenas a série selecionada, não quatro instalações reais. Altura ilustrativa: `0.35 + 5.15 × clip(volume_pct, 0, 100) / 100`, sem unidade física; sem batimetria. Escoamento/cascatas não representam vazões medidas, abertura de comportas ou telemetria ao vivo. A observação, a previsão e a animação cenográfica permanecem claramente separadas.

## 3. Homologação em Chromium (30/12/2026)

- Chromium Headless 131.0.6778.0 / Playwright / SwiftShader, HTML offline, SHA-256 `4e067427e80b0da83d2ec1b4418a2ea636c95dd56680c29ee85752fbba11cd3f`.
- **125/125 controles funcionais consolidados** (121 controles da execução integral + quatro controles de fallback retestados). A primeira execução registrou 124/125: o único falso negativo advinha da mensagem esperada de inicialização WebGL quando desabilitada explicitamente por parâmetro de teste. O fallback funcionou. A classificação do teste foi corrigida para aceitar exclusivamente essas mensagens esperadas; o reteste isolado da mesma versão passou 4/4. Evidência bruta conservada; não se trata de uma única execução integral 125/125.
- **4/4 controles adicionais de seleção por raycasting** com mouse real sobre água, contexto/câmera e dado inalterado.
- Reexecução complementar responsiva: desktop, tablet e celular; seleção por teclado, 2D/3D, dois traços de MLOps e fallback real sem WebGL. Todas as resoluções (1920×1080, 1280×720, 768×1024, 390×844) sem overflow horizontal. Seleção por toque no celular exercitada.
- Reconciliados os cinco recortes (quatro reservatórios e sistema) com os cinco KPIs, datas, nível/altura visual; CSV 3.256 linhas com todos os campos comparados, PNG de cena e de Plotly exportados e verificados; reprodução, filtro, navegação, legenda e retorno a 3D testados.
- A comparação real de capturas com câmera fixa identificou **138.230 de 745.308 pixels distintos (18,55%)**, comprovando movimento gráfico enquanto a altura e observação permaneceram invariantes. Qualidade baixa remove sombras; alta restaura. Controle de fluxo desliga/religa oito cascatas sem alterar a base. Movimento reduzido respeitado.
- Zero exceções JS e requisições externas automáticas nos cenários normais. O teste forçado de fallback gera exclusivamente a mensagem de contexto WebGL indisponível esperada, sem exceção JS não tratada.
- Otimização computacional: **289 → 27 chamadas de desenho** (~90,7% menos) e **409.776 → 330.528 triângulos** (~19,3% menos) no nível médio, comparando a integração inicial com a geometria otimizada. Não se trata de FPS em GPU dedicada.

Evidências: `qa_dashboard_independent.json` (consolidação), `qa_dashboard_run1.json`, `qa_fallback_rerun.json`, `qa_scene_pointer.json`, `qa_frontend_responsive_v11.log`, `qa_performance_v11.json`, `visual_v1.1.md` e capturas reais em `assets/`.

### Desempenho indicativo (1280×720)
 
Amostra de 10 callbacks RAF por qualidade, com SwiftShader de software e captura concorrente: baixa ~311 ms, média ~465 ms, alta ~667 ms; heap JS indicativo 33,1 MB. 190.128/330.528/400.728 triângulos respectivamente, 27 chamadas de desenho. O renderizador de software não foi fluido sob essa carga. A qualidade baixa e o modo 2D são alternativas; taxa real em GPU dedicada não foi medida. Estes valores são intervalos de callbacks (não benchmark de FPS da GPU).
 
### Mídia real
 
GIF 960×540 e MP4 1280×720, 176 quadros em 12 fps, aproximadamente 14,66 s, sem áudio. Capa em 1600×900 com captura real de desktop. A primeira captura em CDP não produziu quadros suficientes em software; o procedimento foi corrigido e reexecutado usando nove capturas sequenciais do compositor em nove datas diferentes, retimadas no clipe, além de capturas de interações reais. O GIF mostra filtro de data, seleção de reservatório, câmeras, fluxo, reprodução, 2D e MLOps. Não representa uma gravação contínua nativa de 12 fps. GIF decodificado em todos os quadros; MP4 conferido por ffprobe e folha de contato revisada visualmente.

Evidência de mídia: `qa_media.json`.

## 4. Limitações

A maquete é ilustrativa, não constitui operação de recursos hídricos. QA foi feito em software WebGL, sem medir placa de vídeo dedicada (inclusive a do autor). Não houve teste físico em telefones, apenas emulações de viewport/toque. A compreensão em dez segundos não foi cronometrada com pessoas. Os serviços remotos Colab/Docker/GitHub Actions não foram executados nesta etapa visual. Evidências de notebook e API HTTP local da v1.0 foram mantidas como históricas; não são novas execuções remotas. Os testes Python v1.1 são novos.

## 5. Entrega

A v1.0 fica arquivada separadamente, com ZIP original inalterado. A v1.1 contém o código completo, base, notebook, SQL, MLOps, Docker, testes, documentação, GIF, vídeo e capturas. Pacote privado e pacote preparado para GitHub (sem HTML bruto de terceiros nem prompt privado). O relatório registra a homologação local anterior à publicação. A verificação do GitHub Pages é documentada separadamente.

**Complemento da publicação:** [homologação pública e GitHub Actions](homologacao_publica.md), incluindo execução Docker Compose bem-sucedida em runner isolado.
