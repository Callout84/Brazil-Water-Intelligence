from pathlib import Path
import json
ROOT=Path(__file__).resolve().parents[1]
def md(s):return {'cell_type':'markdown','metadata':{},'source':s.splitlines(keepends=True)}
def code(s):return {'cell_type':'code','metadata':{},'execution_count':None,'outputs':[],'source':s.splitlines(keepends=True)}
nb={'nbformat':4,'nbformat_minor':5,'metadata':{'colab':{'name':'AQUA_NEXUS_Colab.ipynb'},'kernelspec':{'name':'python3','display_name':'Python 3','language':'python'},'language_info':{'name':'python','version':'3.12'}},'cells':[
md('# AQUA NEXUS — Brazil Water Intelligence\n## Engenharia de dados, previsão de 7 dias e MLOps\n**Hewerson Francelino** • estudante iniciante Alura • projeto educacional assistido por IA.\n\nNo Colab, envie o ZIP do projeto pelo painel Arquivos. O notebook procura o projeto já extraído ou um arquivo `Brazil_Water_Intelligence_Aqua_Nexus*.zip` na pasta atual. O pacote deve ser obtido da versão entregue pelo autor. Não presume acesso ao GitHub nem coloca o projeto em produção.\n'),
code('''from pathlib import Path
from zipfile import ZipFile
import os, sys, subprocess, json, sqlite3
p=Path.cwd()
roots=[p,p.parent,*p.glob('*/')]
ROOT=next((x.resolve() for x in roots if (x/'scripts/build_project.py').is_file()),None)
if ROOT is None:
    zips=sorted(p.glob('Brazil_Water_Intelligence_Aqua_Nexus*.zip'))
    if not zips: raise FileNotFoundError('Envie o ZIP completo do projeto para a pasta atual do Colab.')
    ROOT=p/'aqua_nexus'; ROOT.mkdir(exist_ok=True)
    with ZipFile(zips[0]) as z:
        for n in z.namelist():
            assert (ROOT/n).resolve().is_relative_to(ROOT.resolve()), 'Caminho ZIP inválido'
        z.extractall(ROOT)
os.chdir(ROOT)
print('Projeto localizado:',ROOT.name)
'''),
md('## Ambiente\nNo Colab, instale as dependências fixadas. No ambiente local de homologação já preparado, não repita a instalação.'),
code('''try:
    import google.colab
    subprocess.run([sys.executable,'-m','pip','install','-r','requirements.txt'],check=True)
except ImportError:
    print('Ambiente local: dependências instaladas previamente.')
'''),
md('## Pipeline reproduzível\nSnapshot de dados históricos; `--fetch` é uma opção explícita e depende da disponibilidade da fonte. O treinamento e a homologação são executados no ambiente local, não no HTML.'),
code('''subprocess.run([sys.executable,'scripts/build_project.py'],check=True)
'''),
md('## Cobertura e qualidade\nAusência não é zero. Compare as séries por reservatório e veja as datas observadas, sem preenchimento artificial.'),
code('''import pandas as pd
import numpy as np
obs=pd.read_csv('data/gold/observations.csv',parse_dates=['date'])
assert not obs.duplicated(['date','reservoir']).any()
print(obs.groupby('reservoir').agg(inicio=('date','min'),fim=('date','max'),registros=('date','size'),volume_nulo=('volume_pct',lambda s:s.isna().sum())).to_string())
print(obs.groupby('reservoir')['volume_pct'].describe().round(3).to_string())
'''),
code('''import plotly.express as px
fig=px.line(obs.sort_values('date'),x='date',y='volume_pct',color='reservoir',title='Volume útil observado (%)',labels={'date':'Data','volume_pct':'Volume útil (%)','reservoir':'Reservatório'})
fig.update_layout(template='plotly_dark')
fig.show()
'''),
md('## SQLite e SQL\nO banco é consultado diretamente, da tabela de observações e das views geradas no pipeline.'),
code('''db=next(Path('data/gold').glob('*.sqlite*'),None) or next(Path('data').rglob('*.db'),None)
assert db and db.is_file(), 'Banco analítico ausente'
with sqlite3.connect(db) as con:
    assert con.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
    print(pd.read_sql_query("SELECT type,name FROM sqlite_master WHERE type IN ('table','view') ORDER BY type,name",con).to_string(index=False))
'''),
md('## MLOps e avaliação\nExamine os resultados registrados; não confunda replay histórico com operação ao vivo. MAE/RMSE são em pontos percentuais.'),
code('''m=json.loads(Path('data/gold/mlops.json').read_text())
print('Status:',m.get('status'))
print('Modelo ativo:',m.get('active_model'))
print(pd.DataFrame(m.get('metrics',[])).to_string(index=False))
print('Versões:',len(m.get('versions',[])))
'''),
md('## Verificação automatizada\nA execução abaixo testa as funções no pacote. A homologação gráfica independente utiliza Chromium/Playwright e consta no relatório entregue.'),
code('''subprocess.run([sys.executable,'-m','pytest','-q'],check=True)
print('Dashboard estático:',Path('dashboard/index.html').is_file())
'''),
md('## Uso\nAbra `dashboard/index.html` no navegador. Para usar a API local, rode `uvicorn src.api:app`. GitHub Pages hospeda apenas os arquivos estáticos. Não é uma plataforma de monitoramento operacional oficial.\n')
]}
for i,c in enumerate(nb['cells']): c['id']=f'aqua-{i:02d}'
(ROOT/'notebooks/AQUA_NEXUS_Colab.ipynb').write_text(json.dumps(nb,ensure_ascii=False,indent=2)+'\n')
print('Notebook criado')
