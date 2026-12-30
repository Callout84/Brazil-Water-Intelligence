"""Export validated Aqua Nexus Gold data to a Power BI/Excel friendly workbook."""
from pathlib import Path
import json
import pandas as pd
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter
from .water_data import DATA

DICTIONARY=[
('date','date','ISO YYYY-MM-DD','Data de medição SAR, sem hora.'),
('reservoir','text','—','Nome canônico do reservatório ou agregado.'),
('reservoir_id','text','—','Código SAR; sys é agregado do projeto.'),
('volume_pct','number','%','Medido SAR; agregado é soma hm³ / 981,56 × 100.'),
('volume_hm3','number','hm³','Volume útil armazenado.'),
('capacity_hm3','number','hm³','Capacidade útil da Resolução ANA/DAEE 925/2017.'),
('cota_m','number','m','Cota publicada; inaplicável ao sistema agregado.'),
('afluencia_m3s','number','m³/s','Vazão afluente SAR.'),
('defluencia_m3s','number','m³/s','Liberação a jusante, não inclui transferências em túneis.'),
('data_kind','text','—','observed / derived_observed. Não somar agregado e componentes.'),
('snapshot_id','text','—','Identificador do arquivo Bronze original.'),
('source_row','integer','—','Linha de registro no Bronze (base 1).'),
('month','text','YYYY-MM','Mês da medição.'),
('record_days','integer','dias','Quantidade de dias com registro.'),
('valid_days','integer','dias','Dias com volume_pct válido.'),
('mean_volume_pct','number','%','Média aritmética diária do volume útil, não soma.'),
('min_volume_pct','number','%','Mínimo percentual observado no mês.'),
('max_volume_pct','number','%','Máximo percentual observado no mês.')
]

def export(data_dir:Path=DATA):
    g=data_dir/'gold'
    obs=pd.read_csv(g/'observations.csv',dtype={'reservoir_id':str})
    monthly=pd.read_csv(g/'monthly.csv',dtype={'reservoir_id':str})
    metadata=json.loads((g/'metadata.json').read_text())
    audit=json.loads((g/'audit.json').read_text())
    data_quality=pd.DataFrame([
      ('Fonte',metadata['source_name']),('URL',metadata['source']),('Data inicial',metadata['start']),('Data final',metadata['end']),
      ('Natureza dos dados','Históricos brutos sujeitos à revisão; não é telemetria ao vivo.'),
      ('Medições observadas',metadata['observed_rows']),('Agregados do sistema',metadata['system_rows']),
      ('Capacidade útil sistema (hm³)',metadata['system_capacity_hm3']),
      ('Linhas fora do recorte removidas',audit['excluded_out_of_range']),
      ('Duplicidades removidas',audit['duplicate_rows_removed']),
      ('Flags de reconciliação de percentuais',audit['capacity_reconciliation_flag_count']),
      ('Ausência não é zero','Cota e vazões agregadas não calculadas. Não somar sys com componentes.'),
      ('Fonte regulatória',metadata['resolution']),('SHA-256 CSV',metadata['observations_sha256'])],columns=['Campo','Valor'])
    work=g/'water_report.xlsx'
    with pd.ExcelWriter(work,engine='openpyxl') as writer:
        obs.to_excel(writer,sheet_name='Observações',index=False)
        monthly.to_excel(writer,sheet_name='Mensal',index=False)
        pd.DataFrame(DICTIONARY,columns=['Coluna','Tipo','Unidade','Definição']).to_excel(writer,sheet_name='Dicionário',index=False)
        data_quality.to_excel(writer,sheet_name='Qualidade e fonte',index=False)
        for ws in writer.book.worksheets:
            ws.freeze_panes='A2'; ws.auto_filter.ref=ws.dimensions
            for cell in ws[1]:
                cell.fill=PatternFill('solid',fgColor='123149');cell.font=Font(bold=True,color='FFFFFF')
            sample=list(ws.iter_rows(min_row=1,max_row=min(250,ws.max_row),values_only=True))
            for col in range(1,ws.max_column+1):
                width=min(68,max(14,max(len(str(r[col-1] or '')) for r in sample)+2))
                ws.column_dimensions[get_column_letter(col)].width=width
        for ws in [writer.book['Observações'],writer.book['Mensal']]:
            for row in ws.iter_rows(min_row=2):
                for cell in row:
                    if isinstance(cell.value,float):cell.number_format='0.0000'
    print(f'{work.name}: {len(obs)} observações e derivados, {len(monthly)} registros mensais')
    return work
if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--data-dir',type=Path,default=DATA);args=p.parse_args()
    export(args.data_dir)
