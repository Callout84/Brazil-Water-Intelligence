# Evolução visual Aqua Nexus v1.1

## Escopo

A maquete procedimental do arquivo HTML v1.1 fornecido pelo autor foi integrada a `dashboard/template.html`, `dashboard/style.css` e `dashboard/app.js`. O empacotador original `dashboard/build.py` continua responsável por ler Gold + exportação MLOps e gerar a página offline. O entry point raiz reproduz a mesma página.

A maquete **genérica e conceitual** de uma instalação hidráulica representa a série selecionada, inclusive o agregado do Sistema Cantareira. Não é réplica geoespacial, batimétrica nem estrutural de uma barragem ou reservatório real. Não representa despacho, abertura de comportas, risco físico, velocidade ou vazão de água, nem telemetria atual. A seleção altera nome, percentual histórico, data e o nível de renderização; não remodela uma instalação observada.

## Implementação

- Relevo procedural, vegetação determinística instanciada, estruturas arquitetônicas, passarela, vias e infraestrutura genérica; materiais procedurais e iluminação direcional, hemisférica e de preenchimento.
- Água procedural com shader e ondas ilustrativas; no cenário 3D a coordenada visual de superfície é `0.35 + 5.15 * clamp(volume_pct, 0, 100) / 100`, sem unidade física. O valor analítico observado não é truncado. Seleção de data atualiza altura imediatamente; ausência oculta a superfície em vez de imputar leitura. Percentual zero não exibe água a montante.
- O controle de fluxo exibe/oculta o shader visual das oito cascatas e a espuma a jusante; não altera observações, indicadores ou modelo. Textos e exportação PNG deixam clara a natureza ilustrativa.
- Câmeras isométrica, aérea, detalhe, montante, órbita, zoom e seleção de estruturas; alternativa esquemática 2D quando WebGL indisponível; preferência de movimento reduzido desativa animações decorativas.
- Ajustes de correção visual: normais da malha das estradas, encerramento natural da cabeceira visual do vale, texturas de solo menos repetitivas, ondas multidirecionais com modulação de fase e espuma assimétrica.
- Otimização: mapa de sombras estático reaproveitado enquanto a geometria emissora é estática; geometrias arquitetônicas agrupadas por material + propriedade de sombra, preservando transformações e alvos de seleção. Vegetação em instâncias; qualidade baixa/média/alta renderiza respectivamente 40%/80%/100% do conjunto, baixa desativa sombras. A frequência-alvo configurada é 15/25/36 Hz; não constitui garantia de desempenho.

## Preservação e medição

Comparação do HTML final com o backup v1.0 confirma os três primeiros blocos de script (Three.js, Plotly.js, payload completo Gold + MLOps) byte a byte. A lógica JS antes do bloco `setupScene` e depois dele e dos controles 2D permaneceu idêntica. A atualização concentra-se apenas no código de cena, estilo, HTML, textos e versionamento.

Validação visual de desenvolvimento executada no Chromium Headless 131 mediante renderização de software SwiftShader, viewport 1600×900. O navegador inicializou WebGL real, mostrou a seleção Sistema Cantareira na data histórica 30/11/2026, percentual 60,7818167%, altura visual 3,48026356005. Inspeção de capturas reais das câmeras isométrica e detalhe. Antes/depois das otimizações, o renderer reportou 289 → 27 chamadas de desenho e 409.776 → 330.528 triângulos na cena de qualidade média inicial. São contagens do renderer, não benchmark de FPS em GPU dedicada. Não houve erro de página ou shader durante essa verificação; houve aviso de depreciação do empacotamento clássico de Three.js já usado na v1.0. A homologação completa está separada neste diretório.

As bibliotecas existentes Three.js/Plotly seguem as licenças MIT fornecidas em `dashboard/vendor`; a geometria, texturas e shaders procedurais não dependem de mapas, imagens ou modelos de terceiros.
