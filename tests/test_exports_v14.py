from pathlib import Path
import csv,json,sqlite3,hashlib
from scripts.export_v14 import rows_from, ROOT, A, P
def test_export_v14_semantically_matches_json_csv_and_frozen_gold():
    d=json.loads((P/'predictive_water.json').read_text())
    rows=rows_from(d)
    assert len(rows['candidate_predictions'])==5*358
    assert len(rows['candidate_metrics'])==30
    m=json.loads((A/'export_manifest.json').read_text())
    assert hashlib.sha256((ROOT/'data/gold/water.sqlite').read_bytes()).hexdigest()==m['frozen_water_sqlite_sha256']
    with sqlite3.connect(f'file:{A/"intelligence_v14.sqlite"}?mode=ro',uri=True) as c:
        assert c.execute('pragma integrity_check').fetchone()[0]=='ok'
        assert c.execute('pragma foreign_key_check').fetchall()==[]
        for name,expected in rows.items():
            assert c.execute(f'SELECT COUNT(*) FROM [{name}]').fetchone()[0]==len(expected)
            with (A/f'{name}.csv').open() as f: actual=list(csv.DictReader(f))
            assert len(actual)==len(expected)
            if name=='candidate_metrics':
                saved=c.execute('SELECT reservoir,model,phase,mae,rmse,bias,n FROM candidate_metrics ORDER BY reservoir,model,phase').fetchall()
                expected_check=sorted((r['reservoir'],r['model'],r['phase'],r['mae'],r['rmse'],r['bias'],r['n']) for r in expected)
                assert saved==expected_check
        assert c.execute('SELECT COUNT(*) FROM candidate_promotion WHERE eligible=1').fetchone()[0]==0
        assert c.execute('SELECT COUNT(*) FROM candidate_intervals WHERE approved_for_forecast=1').fetchone()[0]==0
        gate=json.loads((A/'meteorology_gate.json').read_text())
        assert c.execute('SELECT admitted_station_count,forecast_use FROM weather_gate').fetchone()==(gate['admitted_station_count'],int(gate['forecast_use']))
    from openpyxl import load_workbook
    wb=load_workbook(A/'AQUA_NEXUS_analytical_v14.xlsx',read_only=True)
    assert all(name in wb.sheetnames for name in rows)
    assert wb['candidate_predictions'].max_row==1+len(rows['candidate_predictions'])
    wb.close()
