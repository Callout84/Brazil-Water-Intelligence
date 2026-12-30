-- Use data/analytical_v14/intelligence_v14.sqlite; banco exploratório separado.
-- Os percentuais são por série; nunca somar percentuais dos reservatórios.
SELECT reservoir, model, n, mae AS mae_pp, rmse AS rmse_pp, bias AS bias_pp
FROM v_candidate_holdout ORDER BY reservoir, mae;

-- Intervalos retrospectivos experimentais, não bandas homologadas.
SELECT reservoir, method, nominal_coverage, coverage, width_mean AS width_pp, approved_for_forecast
FROM v_interval_summary ORDER BY reservoir, method;

SELECT reservoir, phase, origin_start, origin_end, target_start, target_end, n
FROM candidate_windows ORDER BY reservoir, origin_start;

SELECT reservoir, period_kind, period, n, mean_pct, mean_hm3 FROM period_summary
ORDER BY reservoir, period_kind, period;

SELECT reservoir, target, actual_pct, forecast_pct, baseline_pct, status
FROM candidate_predictions WHERE reservoir='Sistema Cantareira' ORDER BY target DESC LIMIT 10;

-- Gate meteorológico: ausência não se transforma em zero.
SELECT status, admitted_station_count, forecast_use, series_json, reasons_json FROM weather_gate;
