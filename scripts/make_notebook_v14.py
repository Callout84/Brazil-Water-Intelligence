"""Generate the additive, read-only v1.4 notebook; original notebook stays unchanged."""
from pathlib import Path
import nbformat as nbf
ROOT=Path(__file__).resolve().parents[1]
nb=nbf.v4.new_notebook(metadata={'kernelspec':{'display_name':'Python 3','language':'python','name':'python3'},'language_info':{'name':'python'}})
md=nbf.v4.new_markdown_cell
code=nbf.v4.new_code_cell
nb.cells=[
md('''# 💧 AQUA NEXUS v1.4 — Predictive Water Intelligence
**Hewerson Francelino**, estudante iniciante de Data Science na Alura, ainda sem ensino superior, com intenção de ingressar futuramente na faculdade. Projeto educacional idealizado/orientado pelo autor, com desenvolvimento assistido por IA.

Este notebook consulta snapshots históricos e experimentos separados, sem reprocessar o Gold, retreinar ou promover o champion Ridge v2. Para usar no Colab, extraia o projeto completo, abra o notebook e execute a instalação em ambiente novo. Não constitui telemetria nem previsão operacional.'''),
code('''from pathlib import Path
import os, sys, json, sqlite3, subprocess
p = Path.cwd()
parents = [p, p.parent, *p.glob('*/')]
ROOT = next((x.resolve() for x in parents if (x/'data/gold/observations.csv').is_file()), None)
assert ROOT is not None, 'Extraia o ZIP completo do projeto primeiro.'
os.chdir(ROOT)
print('Projeto localizado; dados congelados.')'''),
md('## Ambiente e integridade\nAs dependências são instaladas apenas em sessão nova do Google Colab.'),
code('''try:
    import google.colab
    subprocess.run([sys.executable, '-m', 'pip', 'install', '-r', 'requirements.txt'], check=True)
except ImportError:
    print('Ambiente local; dependências já instaladas.')
subprocess.run([sys.executable, 'scripts/verify_checkpoint.py'], check=True)'''),
md('## 1. Histórico e sazonalidade\nEstes são registros observados da ANA/SAR. Ausência não é zero, e os percentuais do sistema não são somados.'),
code('''import pandas as pd
obs = pd.read_csv('data/gold/observations.csv', parse_dates=['date'])
assert len(obs)==16280 and not obs.duplicated(['date','reservoir']).any()
latest = obs[obs.date==obs.date.max()][['date','reservoir','volume_pct','volume_hm3']]
print(latest.to_string(index=False))
print('Observações:',len(obs),'|| dias:',obs.date.nunique())
seasonal = obs.assign(month=obs.date.dt.month).groupby(['reservoir','month'],as_index=False).agg(n=('volume_pct','count'),mean_pct=('volume_pct','mean'),mean_hm3=('volume_hm3','mean'))
print(seasonal.head(12).to_string(index=False))'''),
code('''import plotly.express as px
fig = px.line(obs.sort_values('date'),x='date',y='volume_pct',color='reservoir',title='Volume útil observado (%)',labels={'date':'Data','volume_pct':'Volume útil (%)','reservoir':'Reservatório'})
fig.update_xaxes(tickformat='%d/%m/%Y')
fig.update_traces(hovertemplate='%{x|%d/%m/%Y} • %{y:.2f}%')
# fig.show()  # Descomente para explorar o gráfico interativamente no Colab.'''),
md('## 2. Meteorologia e análise exploratória\nO gate verifica as fontes candidatas. Ausências são explícitas; só se integra chuva compatível quando a licença, representatividade, calendário e qualidade forem comprovados.'),
code('''meteo = json.loads(Path('data/analytical_v14/meteorology_gate.json').read_text())
eda = json.loads(Path('data/analytical_v14/eda.json').read_text())
print('Status meteorológico:',meteo.get('status'))
print('Estações admitidas:',meteo.get('admitted_station_count'))
print('Séries:',meteo.get('available_series'))
print('Reservatórios com EDA:',list(eda.get('reservoirs',{})))'''),
md('## 3. Experimentos por reservatório\nOs candidatos não representam previsão publicada. Os intervalos são diagnósticos retrospectivos experimentais, não garantias. O holdout consultado anteriormente não pode servir de nova evidência independente para promoção.'),
code('''candidates=json.loads(Path('data/experimental/v1.4/predictive_water.json').read_text())
print('Campos do snapshot experimental:',list(candidates))
m=json.loads(Path('data/gold/mlops.json').read_text())
print('Champion preservado:', m.get('active_model'), 'v', m.get('active_version'))
print(pd.DataFrame(m.get('metrics',[])).to_string(index=False))'''),
md('## 4. SQLite e exportação\nO banco original mantém a revisão histórica, e os resultados v1.4 ficam em banco e arquivos separados.'),
code('''with sqlite3.connect('file:data/gold/water.sqlite?mode=ro',uri=True) as db:
    assert db.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
    assert db.execute('PRAGMA foreign_key_check').fetchall()==[]
    print(pd.read_sql_query('SELECT * FROM v_system_volume ORDER BY date DESC LIMIT 3',db).to_string(index=False))
with sqlite3.connect('file:data/analytical_v14/intelligence_v14.sqlite?mode=ro',uri=True) as db:
    assert db.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
    print(db.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name").fetchall())'''),
md('## 5. Pipeline manual seguro\nO comando abaixo verifica a integridade e o gate; não treina automaticamente. Para uma tentativa explícita, use python scripts/update_v14.py --train-candidate --out .runtime/v14_updates/minha-execucao — gera somente candidato isolado para revisão; não modifica a versão publicada.'),
code('''subprocess.run([sys.executable,'scripts/update_v14.py'],check=True)
print('Painel HTML sem servidor Python ativo:', (ROOT/'dashboard/index.html').exists())'''),
md('## Limitações\nGitHub Pages serve somente arquivos estáticos. O MLflow não executa em Pages. A maquete Living Water representa uma cena 3D conceitual. Use documentação científica e relatório de homologação para verificar resultados realmente executados.')]
nbf.write(nb,ROOT/'notebooks/AQUA_NEXUS_v1.4_Colab.ipynb')
