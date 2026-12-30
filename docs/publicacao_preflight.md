# Revisão de publicação — AQUA NEXUS v1.1 (30/12/2026)
 
A autorização do autor abrange somente o GitHub; rascunho LinkedIn guardado separadamente. A versão homologada foi mantida, sem alterar o HTML (SHA-256 `4e067427e80b0da83d2ec1b4418a2ea636c95dd56680c29ee85752fbba11cd3f`), dados, modelos ou identidade visual.
 
## Licenças e integridade
 
- O item 64 do [Plano de Dados Abertos ANA 2025–2027](https://www.gov.br/ana/pt-br/todos-os-documentos-do-portal/documentos-cor/planos-de-dados-abertos/plano-de-dados-abertos-2025-2027/@@download/file) registra o SAR como base aberta, de frequência diária, sem sigilo. O [Decreto 8.777/2016, art. 2º III](https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2016/decreto/d8777.htm) estabelece uso e cruzamento com atribuição. A [ANA explica o reúso dos dados abertos](https://www.gov.br/ana/pt-br/assuntos/noticias-e-eventos/noticias/ana-disponibiliza-novo-site-com-dados-abertos-do-sobre-recursos-hidricos-1). Não se presume uma licença Creative Commons específica do SAR. Fontes, datas, unidades, recorte e hashes estão no Data Card e no manifesto Bronze. Apenas extrações factuais são redistribuídas; HTML bruto do portal e prompt privado foram excluídos.
- Three.js r160 e Plotly.js 2.30.0: MIT, textos de licença preservados em `dashboard/vendor/`, incluindo o [aviso complementar oficial Plotly 2.30.0](https://cdn.plot.ly/plotly-2.30.0.min.js.LICENSE.txt) (SHA-256 `404bcce067fa66d9e044143b9e02dc598852d1ef34ef7efd11c674aed540cd85`). Geometria e texturas procedurais próprias.
- O ZIP público original apresentou 101 arquivos verificados byte a byte, além do manifesto. Nenhum segredo, configuração privada ou runtime local encontrado na revisão. O ZIP original mantém-se intacto; README, badges e notas de publicação são ajustes de apresentação. Não se adicionou licença de software ao projeto em nome do autor.
- 65.120 campos factuais (13.024 × cinco medidas) reconciliados Bronze→Gold; 3.256 agregados reconciliados; erro máximo de percentual ≤ 5×10⁻⁹. SQLite integrity_check OK, zero violações de chave estrangeira. 30/11/2026: 596,61 hm³ / 60,78181670%.
- 358 entradas do ledger de teste reconciliadas: Ridge v2 MAE 0,9163569866 p.p. e RMSE 1,4154800714; persistência 1,3110301443 / 1,886852574 p.p. (tolerância de arredondamento). O painel é snapshot histórico; MLflow/FastAPI apenas localmente.
 
## Verificações adicionais no ZIP público
 
- Pytest em cópia isolada: 30 testes + 5 subtestes aprovados, 1 skip esperado (HTML bruto original de fonte excluído do ZIP público), 17 avisos de depreciação, zero falhas.
- Chromium 131 com SwiftShader: 31/31 verificações adicionais no HTML exatamente homologado, desktop 1600×900 e celular 390×844; renderização 3D real, animação, cinco filtros, câmera, cascatas, 2D/3D, reprodução, CSV, PNG, legenda e MLOps; zero erros de página/console e requisições automáticas externas.
- Evidências: `qa_release_smoke.json`, `qa_public_pytest.log`. Docker e Podman indisponíveis neste ambiente; Docker e GitHub Actions têm YAML válido, execução do contêiner não confirmada. Notebook remoto Colab não executado.
 
- Reexecução adicional do notebook em cópia descartável do pacote público: 8/8 células de código, MLflow com três versões e champion Ridge v2, métricas reconciliadas, CSV principal/mensal e SQLite com SHA idêntico, e Pytest incorporado 30+5 com 1 skip esperado. Execução local sequencial em IPython, não Colab remoto. Evidência: `qa_notebook_publication.json`.

**Após a implantação:** Docker Compose e GitHub Actions foram efetivamente executados com sucesso em runner isolado. Ver [homologação pública](homologacao_publica.md).
