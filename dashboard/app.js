(() => {
"use strict";
const payload=JSON.parse(document.getElementById('payload').textContent);
const payload14=JSON.parse(document.getElementById('payload-v14')?.textContent||'{}')||{};
const $=id=>document.getElementById(id);
const rows=payload.observations||[],ml=payload.mlops||{},meta=payload.metadata||{};
const systemName=rows.some(r=>r.reservoir==='Sistema Cantareira')?'Sistema Cantareira':null;
const names=[...new Set(rows.map(r=>r.reservoir))];
const lakes=names.filter(n=>n!==systemName);
const canonical=['Jaguari-Jacareí','Cachoeira','Atibainha','Paiva Castro'];
lakes.sort((a,b)=>(canonical.indexOf(a)+1||9)-(canonical.indexOf(b)+1||9));
const ordered=[...(systemName?[systemName]:[]),...lakes],colors=['#06b6d4','#60a5fa','#34d399','#a78bfa'];
const color=n=>n===systemName?'#53dded':colors[Math.max(0,lakes.indexOf(n))%colors.length];
const dates=[...new Set(rows.map(r=>r.date))].sort(), map=new Map(rows.map(r=>[r.date+'|'+r.reservoir,r]));
const valid=x=>typeof x==='number'&&Number.isFinite(x);
const formatters=new Map();
const fmt=(x,d=1)=>{if(!valid(x))return'—';if(!formatters.has(d))formatters.set(d,new Intl.NumberFormat('pt-BR',{minimumFractionDigits:d,maximumFractionDigits:d}));return formatters.get(d).format(x)};
const dayFormatter=new Intl.DateTimeFormat('pt-BR',{day:'2-digit',month:'2-digit',year:'numeric',timeZone:'UTC'});
const utcFormatter=new Intl.DateTimeFormat('pt-BR',{day:'2-digit',month:'2-digit',year:'numeric',hour:'2-digit',minute:'2-digit',second:'2-digit',hourCycle:'h23',timeZone:'UTC'});
function brDate(iso){if(typeof iso!=='string'||!/^\d{4}-\d{2}-\d{2}$/.test(iso))return'—';const d=new Date(iso+'T00:00:00Z');return Number.isFinite(d.getTime())&&d.toISOString().slice(0,10)===iso?dayFormatter.format(d):'—'}
function brTimestamp(iso){
 if(typeof iso!=='string')return'—';
 if(/^\d{4}-\d{2}-\d{2}$/.test(iso))return brDate(iso);
 if(!/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?(?:Z|[+-]\d{2}:\d{2})$/i.test(iso))return'—';
 const d=new Date(iso);return Number.isFinite(d.getTime())?utcFormatter.format(d)+' UTC':'—'
}
function cellText(v,d=3){if(valid(v))return fmt(v,d);if(typeof v==='string'&&/^\d{4}-\d{2}-\d{2}$/.test(v))return brDate(v);if(typeof v==='string'&&/^\d{4}-\d{2}-\d{2}T/.test(v))return brTimestamp(v);if(typeof v==='boolean')return v?'Sim':'Não';return v??'—'}
const esc=s=>String(s??'—').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const percent=x=>valid(x)?fmt(x)+'%':'—';
const clamp=(n,min,max)=>Math.max(min,Math.min(max,n));
const rec=(date,name)=>map.get(date+'|'+name);const series=new Map(ordered.map(n=>[n,rows.filter(r=>r.reservoir===n)]));
const state={reservoir:ordered[0]||'',from:dates[0]||'',to:dates.at(-1)||'',date:dates.at(-1)||'',view:'executive',playing:false,rangeDates:[],mode2d:false,quality:'medium'};
let timer,scene=null,viewInitialized=new Set();
// Plotly's core bundle does not include every locale. Register the labels and date
// vocabulary locally; no network request or modification of the protected vendor file.
if(typeof Plotly!=='undefined')Plotly.register({moduleType:'locale',name:'pt-br',dictionary:{
 'Download plot as a png':'Baixar gráfico como PNG','Download plot as a PNG':'Baixar gráfico como PNG','Zoom':'Zoom','Pan':'Deslocar','Box Select':'Seleção retangular','Lasso Select':'Seleção livre','Zoom in':'Aproximar','Zoom out':'Afastar','Autoscale':'Ajustar escala','Reset axes':'Restaurar eixos','Toggle Spike Lines':'Alternar linhas-guia','Show closest data on hover':'Mostrar dado mais próximo','Compare data on hover':'Comparar dados ao apontar','Double-click to zoom back out':'Clique duas vezes para restaurar o zoom','Double-click on legend to isolate one trace':'Clique duas vezes na legenda para isolar uma série','Click to enter Plot title':'Clique para editar título','Click to enter X axis title':'Clique para editar eixo X','Click to enter Y axis title':'Clique para editar eixo Y','Taking snapshot - this may take a few seconds':'Gerando imagem — aguarde alguns segundos','Snapshot succeeded':'Imagem gerada','Sorry, there was a problem downloading your snapshot!':'Não foi possível baixar a imagem','Toggle show closest data on hover':'Alternar dados mais próximos','Toggle compare data on hover':'Alternar comparação de dados'
},format:{days:['domingo','segunda-feira','terça-feira','quarta-feira','quinta-feira','sexta-feira','sábado'],shortDays:['dom','seg','ter','qua','qui','sex','sáb'],months:['janeiro','fevereiro','março','abril','maio','junho','julho','agosto','setembro','outubro','novembro','dezembro'],shortMonths:['jan','fev','mar','abr','mai','jun','jul','ago','set','out','nov','dez'],date:'%d/%m/%Y',dateTime:'%d/%m/%Y %H:%M:%S',time:'%H:%M:%S',periods:['AM','PM'],decimal:',',thousands:'.',grouping:[3],currency:['R$','']}});
const config={displaylogo:false,responsive:true,locale:'pt-br',modeBarButtonsToRemove:['lasso2d','select2d'],toImageButtonOptions:{format:'png',scale:2,filename:'aqua-nexus'}};
function axis(label){return{title:{text:label,font:{size:10}},tickfont:{size:10,color:'#a3c0d1'},gridcolor:'#284154',zerolinecolor:'#416277',automargin:true}}
function dateAxis(label='',extra={}){return {...axis(label),type:'date',tickformat:'%d/%m/%Y',hoverformat:'%d/%m/%Y',...extra}}
function layout(yTitle,extra={}){return {margin:{l:48,r:17,t:8,b:40},paper_bgcolor:'rgba(0,0,0,0)',plot_bgcolor:'rgba(0,0,0,0)',font:{family:'system-ui',color:'#c9dce8',size:11},hovermode:'x unified',separators:',.',xaxis:dateAxis(),yaxis:axis(yTitle),legend:{orientation:'h',x:0,y:1.11,font:{size:10}},...extra}}
function trace(name, datesList, y, c, more={}){return {name,x:datesList,y,type:'scatter',mode:'lines',line:{color:c,width:2},connectgaps:false,hovertemplate:'%{x|%d/%m/%Y}<br>%{y:.2f}<extra>'+name+'</extra>',...more}}
function actualCalendar(){if(!state.from||!state.to)return[];const d=new Date(state.from+'T00:00:00Z'),end=new Date(state.to+'T00:00:00Z'),out=[];while(d<=end){out.push(d.toISOString().slice(0,10));d.setUTCDate(d.getUTCDate()+1)}return out}
function dateLine(){return state.date?[{type:'line',xref:'x',yref:'paper',x0:state.date,x1:state.date,y0:0,y1:1,line:{color:'#e8eefa',dash:'dot',width:1.2}}]:[]}
function emptyPlot(id,text='Sem dados disponíveis no recorte.'){if(typeof Plotly==='undefined')return;Plotly.react($(id),[],layout('',{xaxis:{visible:false},yaxis:{visible:false},annotations:[{text,showarrow:false,font:{color:'#a4c0d0',size:12}}]}),config)}
function updateFilterInputs(){for(const id of ['start','end','date']){const e=$(id);e.min=id==='date'?state.from:(dates[0]||'');e.max=id==='date'?state.to:(dates.at(-1)||'');e.disabled=!dates.length} $('start').value=state.from;$('end').value=state.to;$('date').value=state.date;$('reservoir').value=state.reservoir;$('timelineRange').max=Math.max(0,state.rangeDates.length-1);$('timelineRange').disabled=!state.rangeDates.length;$('timelineRange').value=Math.max(state.rangeDates.indexOf(state.date),0);$('timelineText').textContent=state.date?brDate(state.date)+' · '+fmt(state.rangeDates.indexOf(state.date)+1,0)+' / '+fmt(state.rangeDates.length,0):'Sem observações';$('play').disabled=!state.rangeDates.length;$('csv').disabled=!rows.length;if($('filterDatesPt'))$('filterDatesPt').textContent=state.from&&state.to?brDate(state.from)+' a '+brDate(state.to):'Sem recorte'}
function refreshRange(){state.rangeDates=dates.filter(d=>d>=state.from&&d<=state.to);if(!state.rangeDates.includes(state.date)){state.date=state.rangeDates.at(-1)||''}updateFilterInputs()}
function rangeRows(){return (series.get(state.reservoir)||[]).filter(r=>r.date>=state.from&&r.date<=state.to)}
function previousVolume(){const pos=dates.indexOf(state.date);if(pos<0)return null;for(let i=pos-1;i>=0;i--){let r=rec(dates[i],state.reservoir);if(valid(r?.volume_pct))return r}return null}
function threshold(v){if(!valid(v))return'Indisponível';if(v>=60)return'Normal';if(v>=40)return'Atenção';if(v>=30)return'Alerta';if(v>=20)return'Restrição';return'Especial'}
// Descriptive indicators: exact calendar targets; no substitute for a missing reading.

const signed=(v,d=2)=>valid(v)?(v>0?'+':'')+fmt(v,d):'—';
const pct2=v=>valid(v)?fmt(v,2)+'%':'—';
function calendarReference(date,span){
 if(!date||brDate(date)==='—')return null;
 const d=new Date(date+'T00:00:00Z');if(!Number.isFinite(d.getTime()))return null;
 if(span==='12m'){const year=d.getUTCFullYear()-1,month=d.getUTCMonth(),day=d.getUTCDate();const last=new Date(Date.UTC(year,month+1,0)).getUTCDate();return new Date(Date.UTC(year,month,Math.min(day,last))).toISOString().slice(0,10)}
 d.setUTCDate(d.getUTCDate()-Number(span));return d.toISOString().slice(0,10)
}
function comparisonAt(name,date,span){
 const reference=calendarReference(date,span),now=rec(date,name),prior=reference?rec(reference,name):null;
 const pp=valid(now?.volume_pct)&&valid(prior?.volume_pct)?now.volume_pct-prior.volume_pct:null;
 const hm3=valid(now?.volume_hm3)&&valid(prior?.volume_hm3)?now.volume_hm3-prior.volume_hm3:null;
 const relative=valid(pp)&&prior.volume_pct!==0?100*pp/prior.volume_pct:null;
 return {reference,referenceObserved:valid(prior?.volume_pct)||valid(prior?.volume_hm3),previousPct:valid(prior?.volume_pct)?prior.volume_pct:null,pp,hm3,relative}
}
const monthNames=['janeiro','fevereiro','março','abril','maio','junho','julho','agosto','setembro','outubro','novembro','dezembro'];
const seasonBuckets=new Map();
for(const n of ordered){const groups=new Map();for(const r of series.get(n)||[]){if(!valid(r.volume_pct))continue;const key=r.date.slice(0,7);let a=groups.get(key);if(!a){a={sum:0,n:0};groups.set(key,a)}a.sum+=r.volume_pct;a.n++}seasonBuckets.set(n,groups)}
function sameMonthContext(name,date){
 const r=rec(date,name),month=date?.slice(5,7),year=date?.slice(0,4);if(!month||!year)return {mean:null,n:0,years:0,delta:null};
 let sum=0,n=0,years=0;for(const [key,a] of seasonBuckets.get(name)||[]){if(key.slice(5,7)===month&&key.slice(0,4)<year){sum+=a.sum;n+=a.n;years++}}
 const mean=n?sum/n:null;return {mean,n,years,delta:valid(mean)&&valid(r?.volume_pct)?r.volume_pct-mean:null}
}
function executiveContext(){
 const refs=[comparisonAt(state.reservoir,state.date,'7'),comparisonAt(state.reservoir,state.date,'30'),comparisonAt(state.reservoir,state.date,'12m')];
 const cards=refs.map((c,i)=>{const label=['7 dias','30 dias','12 meses'][i],tone=!valid(c.pp)?'neutral':c.pp>0?'up':c.pp<0?'down':'neutral';
 const ref=c.referenceObserved?'Base '+brDate(c.reference):'Sem observação em '+brDate(c.reference);
 return '<div class="panel delta-card" data-span="'+['7','30','12m'][i]+'"><div class="delta-top"><span>'+label.toUpperCase()+'</span><small>'+esc(ref)+'</small></div><strong class="delta-'+tone+'" data-field="pp">'+signed(c.pp)+' <small>p.p.</small></strong><div class="delta-sub"><span data-field="hm3">'+signed(c.hm3)+' hm³</span><span data-field="relative">'+signed(c.relative)+'% rel.</span></div></div>'});
 $('deltaCards').innerHTML=cards.join('');
 const r=rec(state.date,state.reservoir),v=r?.volume_pct,d30=refs[1],missing=refs.filter(c=>!valid(c.pp)).length,same=sameMonthContext(state.reservoir,state.date),month=monthNames[Number(state.date?.slice(5,7))-1]||'mês';
 const items=[];
 if(!valid(v))items.push(['neutral','Percentual ausente na data selecionada; sem estimativa.']);
 else if(state.reservoir===systemName&&threshold(v)!=='Normal')items.push(['warning','Faixa indicativa: '+threshold(v)+'. Não é decisão operacional.']);
 else if(state.reservoir===systemName)items.push(['neutral','Faixa indicativa normal (≥60%); sem autorização operacional.']);
 else items.push(['neutral','Reservatório individual; sem classificação oficial de risco.']);
 if(valid(d30.pp))items.push([d30.pp<0?'warning':'neutral','Tendência 30 dias: '+(d30.pp>0?'alta':d30.pp<0?'queda':'estabilidade')+' de '+fmt(Math.abs(d30.pp),2)+' p.p.']);
 else items.push(['neutral','Tendência 30 dias indisponível.']);
 if(valid(same.mean))items.push(['neutral', 'Sazonalidade · '+month+': média diária de anos anteriores '+pct2(same.mean)+(valid(same.delta)?'; dia '+signed(same.delta)+' p.p. vs média.':'.')+' ('+same.n+' registros / '+same.years+' anos).']);
 else items.push(['neutral','Sazonalidade: sem registros do mesmo mês em anos anteriores.']);
 if(missing)items.push(['neutral',missing+' de 3 comparações em p.p. indisponíveis; não são zero.']);
 $('attentionList').innerHTML=items.map(([tone,text])=>'<li class="attention-'+tone+'">'+esc(text)+'</li>').join('');
}
function rolling30(values){let sum=0,n=0;return values.map((v,i)=>{if(valid(v)){sum+=v;n++}if(i>=30&&valid(values[i-30])){sum-=values[i-30];n--}return i>=29&&n===30?sum/30:null})}
function updateExecutive(){
 const r=rec(state.date,state.reservoir),v=r?.volume_pct;
 $('selectedReservoir').textContent=state.reservoir||'Sem dados';$('kpiVolume').textContent=percent(v);$('levelBar').style.width=valid(v)?clamp(v,0,100)+'%':'0%';
 $('kpiHm3').textContent=fmt(r?.volume_hm3,2);$('hm3Note').textContent=state.reservoir===systemName?'hm³ · soma observada':'hm³ · valor observado';$('kpiCota').textContent=fmt(r?.cota_m,2);$('kpiIn').textContent=fmt(r?.afluencia_m3s,2);$('kpiOut').textContent=fmt(r?.defluencia_m3s,2);
 const prev=previousVolume();$('volumeChange').textContent=valid(v)&&prev?('Δ '+(v-prev.volume_pct>=0?'+':'')+fmt(v-prev.volume_pct,2)+' p.p. vs '+brDate(prev.date)):'Sem comparação observada';
 const label=state.reservoir===systemName?threshold(v):'Observação individual';
 $('currentStatus').textContent=!valid(v)?'DADO AUSENTE':state.reservoir===systemName?'FAIXA POR VOLUME · '+label.toUpperCase():'DADO HISTÓRICO';
 $('statusDot').className='status-point '+(!valid(v)?'missing':state.reservoir===systemName&&label!=='Normal'?'warning':'');
 $('statusDetail').textContent=state.reservoir===systemName?'Faixa indicativa por volume diário; não é autorização operacional.':'Percentual do reservatório selecionado; sem classificação de risco oficial.';
 $('observedCount').textContent=lakes.filter(n=>valid(rec(state.date,n)?.volume_pct)).length+'/'+lakes.length+' reservatórios com observação em '+brDate(state.date);
 executiveContext();
 $('compareRows').innerHTML=lakes.map(n=>{const x=rec(state.date,n)?.volume_pct;return '<div class="compareRow '+(state.reservoir===n?'active':'')+'"><button data-lake="'+esc(n)+'">'+esc(n)+'</button><div class="progress"><div style="width:'+(valid(x)?clamp(x,0,100):0)+'%"></div></div><b>'+percent(x)+'</b></div>'}).join('');
 const last=(series.get(state.reservoir)||[]).filter(x=>x.date<=state.date&&valid(x.volume_pct)).slice(-31);
 if(last.length>1){let mn=Math.min(...last.map(x=>x.volume_pct)),mx=Math.max(...last.map(x=>x.volume_pct)),p=last.map((x,i)=> (i*240/(last.length-1)).toFixed(1)+','+(39-35*(x.volume_pct-mn)/Math.max(mx-mn,.1)).toFixed(1)).join(' ');$('spark').innerHTML='<defs><linearGradient id="sparkFill" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#2cd9e3" stop-opacity=".35"/><stop offset="100%" stop-color="#2cd9e3" stop-opacity=".02"/></linearGradient></defs><polygon fill="url(#sparkFill)" points="0,44 '+p+' 240,44"/><polyline points="'+p+'" fill="none" stroke="#59d9e6" stroke-width="1.7"/>'}else $('spark').innerHTML='';
 $('sceneLegend').innerHTML=ordered.map(n=>'<button data-lake="'+esc(n)+'" class="'+(state.reservoir===n?'active':'')+'" aria-pressed="'+(state.reservoir===n)+'">'+esc(n)+'</button>').join('');
 $('fallbackCards').innerHTML=lakes.map(n=>{let x=rec(state.date,n)?.volume_pct;return '<button data-lake="'+esc(n)+'" class="fallbackcard '+(state.reservoir===n?'active':'')+'"><b>'+esc(n)+'</b><span>'+percent(x)+'</span><div class="miniwater"><span style="width:'+(valid(x)?clamp(x,0,100):0)+'%"></span></div></button>'}).join('');
 if(scene)scene.update();
}
// Additional scientific views are read-only exports, separate from the original
// SAR/MLflow snapshot. A missing or blocked export never becomes synthetic data.
const v14Array=x=>Array.isArray(x)?x:[];
const v14Kpi=(label,value,note='')=>'<article class="v14-kpi"><span>'+esc(label)+'</span><b>'+esc(value)+'</b><small>'+esc(note)+'</small></article>';
const mean=a=>a.length?a.reduce((x,y)=>x+y,0)/a.length:null;
const seasonLabels=['Verão (DJF)','Outono (MAM)','Inverno (JJA)','Primavera (SON)'];
const seasonIndex=m=>m===12||m<=2?0:m<=5?1:m<=8?2:3;
const stateBox=(title,body,blocked=false)=>'<div class="v14-state '+(blocked?'blocked':'')+'"><b>'+esc(title)+'</b>'+body+'</div>';
const unavailable=text=>'<p class="fine">'+esc(text)+'</p>';
const intervalMethod=m=>({residual_quantile:'Quantis dos resíduos',temporal_split_conformal:'Conformal temporal (split)'})[m]||m;
const coverageValue=v=>valid(v)&&v>=0&&v<=1?fmt(100*v,1)+'%':'—';
const phaseName=p=>({train:'Treinamento',development:'Desenvolvimento',calibration:'Calibração',holdout:'Teste temporal consultado'})[p]||mlPhase(p);
function renderReservoirAnalysis(cal){
 const n=state.reservoir,rr=rangeRows(),pct=rr.filter(r=>valid(r.volume_pct)),hm=rr.filter(r=>valid(r.volume_hm3)),pv=pct.map(r=>r.volume_pct),hv=hm.map(r=>r.volume_hm3);
 $('individualTitle').textContent=n||'Selecione um reservatório';
 $('individualContext').textContent='Recorte observado: '+brDate(state.from)+' a '+brDate(state.to)+' · '+fmt(pct.length,0)+' observações válidas de percentual. O agregado usa volumes oficiais ponderados pela capacidade útil; nunca soma percentuais.';
 $('individualSummary').innerHTML=[
  v14Kpi('VOLUME ÚTIL MÉDIO',pct2(mean(pv)),pv.length?'Média diária observada · n='+fmt(pv.length,0):'Sem observações válidas'),
  v14Kpi('VOLUME ARMAZENADO MÉDIO',valid(mean(hv))?fmt(mean(hv),2)+' hm³':'—',hv.length?'n='+fmt(hv.length,0):'Sem volumes válidos'),
  v14Kpi('FAIXA OBSERVADA',pv.length?pct2(Math.min(...pv))+' a '+pct2(Math.max(...pv)):'—','Mínimo e máximo no recorte')
 ].join('');
 const hy=cal.map(d=>rec(d,n)?.volume_hm3??null);
 if(hy.some(valid))Plotly.react($('individualVolumePlot'),[trace(n+' · observado',cal,hy,color(n),{fill:'tozeroy',fillcolor:'rgba(6,182,212,.10)',hovertemplate:'%{x|%d/%m/%Y}<br>%{y:.2f} hm³<extra>Volume observado</extra>'})],layout('hm³',{showlegend:false,shapes:dateLine(),xaxis:dateAxis()}),config);else emptyPlot('individualVolumePlot','Sem volume armazenado observado no recorte.');
 const bins=Array.from({length:4},()=>[]);for(const r of pct){const m=Number(r.date.slice(5,7));if(m>=1&&m<=12)bins[seasonIndex(m)].push(r.volume_pct)}
 const means=bins.map(mean);
 if(means.some(valid))Plotly.react($('individualSeasonPlot'),[{type:'bar',name:'Volume útil médio observado',x:seasonLabels,y:means,marker:{color:'#29a4b7'},customdata:bins.map((a,i)=>[pct2(means[i]),fmt(a.length,0)]),hovertemplate:'%{x}<br>Média: %{customdata[0]}<br>n = %{customdata[1]} dias válidos<extra>Observado</extra>'}],layout('Volume útil (%)',{showlegend:false,xaxis:{...axis(''),type:'category'},yaxis:{...axis('Volume útil (%)'),ticksuffix:'%'}}),config);else emptyPlot('individualSeasonPlot','Sem observações válidas no recorte.');
 const study=payload14.eda?.reservoirs?.[n],low=study?.low_reference;
 if(low&&valid(low.threshold_pct)){
  const selectedCount=pv.filter(v=>v<=low.threshold_pct).length;
  $('individualEda').innerHTML=stateBox('Referência descritiva P10: '+pct2(low.threshold_pct),'<p>No período integral do estudo, '+fmt(low.n_days,0)+' dias de '+fmt(low.n_reference_days,0)+' ficaram no percentil 10 inclusivo (volume ≤ referência), em '+fmt(low.episode_count,0)+' episódios. No recorte selecionado: '+fmt(selectedCount,0)+' de '+fmt(pv.length,0)+' dias observados. P10 não é limiar operacional, nem atributo do modelo.</p>');
 }else $('individualEda').innerHTML=unavailable('Estudo descritivo integral ainda não disponível para esta seleção; os gráficos acima continuam baseados em observações Gold.');
 const associations=v14Array(study?.flow_associations).map(r=>({...r,variable:({afluencia_m3s:'Afluência',defluencia_m3s:'Defluência'})[r.variable]||r.variable,response:'Δ armazenamento D − D−1 (hm³)'}));
 if(associations.length)table('individualFlowAssociations',associations,[['variable','Variável (m³/s)'],['lag_days','Defasagem (dias)',0],['response','Resposta'],['n','n',0],['pearson_r','Pearson r'],['spearman_rho','Spearman ρ']]);
 else $('individualFlowAssociations').innerHTML=unavailable(n===systemName?'Sistema agregado sem afluência/defluência atribuída; associação não calculada.':'Sem amostra validada para associação.');
 renderCandidates();
}
function renderCandidates(){
 const exp=payload14.candidates,n=state.reservoir,entry=v14Array(exp?.series).find(r=>r.reservoir===n);
 if(!entry){
  $('candidateStatus').innerHTML=stateBox('Experimento indisponível','<p>Não há exportação científica para a seleção. Ridge v2 permanece o champion original; nenhuma previsão individual ou banda de incerteza é inventada.</p>',true);
  $('candidateWindows').textContent='';$('candidateMetrics').textContent='';$('candidateIntervals').textContent='';$('candidateIntervalGroups').textContent='';emptyPlot('candidateBacktestPlot','Sem reprodução histórica experimental disponível.');$('candidateBacktestNote').textContent='Sem previsão experimental disponível.';return;
 }
 const promotion=entry.promotion,notes=v14Array(exp.notes),reasons=v14Array(promotion?.reasons),model=typeof entry.selected_model==='object'?entry.selected_model.model||entry.selected_model.name:entry.selected_model;
 $('candidateStatus').innerHTML=stateBox('Somente experimento · '+(mlModel(model)||'candidato não selecionado'),'<p>Horizonte registrado D+'+esc(exp.horizon_days??'7')+' · corte '+esc(brDate(exp.data_end))+' · '+(promotion?.eligible===false?'promoção bloqueada':'sem promoção operacional nesta página')+'. Ridge v2 preservado no registro original.</p><p>O teste temporal já consultado não é nova evidência independente. Resultados e intervalos abaixo são auditorias retrospectivas, não previsão operacional.</p>'+(reasons.length?'<ul>'+reasons.map(r=>'<li>'+esc(r)+'</li>').join('')+'</ul>':'')+(notes.length?'<details><summary>Premissas do experimento</summary><ul>'+notes.map(r=>'<li>'+esc(r)+'</li>').join('')+'</ul></details>':''));
 const windowRows=Object.entries(entry.windows||{}).map(([phase,r])=>({phase:phaseName(phase),...r}));
 table('candidateWindows',windowRows,[['phase','Partição'],['origin_start','Primeira origem'],['origin_end','Última origem'],['target_start','Primeiro alvo'],['target_end','Último alvo'],['n','n',0]]);
 table('candidateMetrics',v14Array(entry.metrics).map(r=>({...r,model:mlModel(r.model),phase:phaseName(r.phase)})),[['model','Modelo'],['phase','Partição'],['mae','MAE (p.p.)'],['rmse','RMSE (p.p.)'],['bias','Viés (p.p.)'],['n','n',0]]);
 // No future band or forecast is drawn: only historical targets with an independently
 // observed value in the exported holdout replay. Filters subset the displayed targets.
 const replay=v14Array(entry.holdout_predictions).filter(r=>typeof r.target==='string'&&r.target>=state.from&&r.target<=state.to&&valid(r.actual_pct)).sort((a,b)=>String(a.target).localeCompare(String(b.target)));
 if(replay.length){
  const xs=replay.map(r=>r.target),traces=[
   trace('Observação histórica',xs,replay.map(r=>r.actual_pct),'#22d3ee',{mode:'markers',marker:{size:5,color:'#22d3ee'},hovertemplate:'Alvo %{x|%d/%m/%Y}<br>Observado %{y:.2f}%<extra>ANA/SAR</extra>'}),
   trace('Candidato D+7 (reprodução)',xs,replay.map(r=>valid(r.forecast_pct)?r.forecast_pct:null),'#a78bfa',{mode:'markers',marker:{size:4,color:'#a78bfa'},customdata:replay.map(r=>brDate(r.origin)),hovertemplate:'Alvo %{x|%d/%m/%Y}<br>Origem %{customdata}<br>Previsto %{y:.2f}%<extra>Candidato experimental</extra>'}),
   trace('Persistência D+7',xs,replay.map(r=>valid(r.baseline_pct)?r.baseline_pct:null),'#fbbf24',{mode:'markers',marker:{size:4,color:'#fbbf24'},hovertemplate:'Alvo %{x|%d/%m/%Y}<br>Persistência %{y:.2f}%<extra>Referência</extra>'})
  ];
  Plotly.react($('candidateBacktestPlot'),traces,layout('Volume útil (%)',{margin:{l:50,r:18,t:55,b:45},xaxis:dateAxis('Data-alvo'),legend:{orientation:'h',x:0,y:1.20,font:{size:9}},yaxis:{...axis('Volume útil (%)'),ticksuffix:'%'}}),config);
 }else emptyPlot('candidateBacktestPlot','Sem alvos históricos de avaliação no recorte.');
 $('candidateBacktestNote').textContent='Reprodução de '+fmt(replay.length,0)+' alvos observados no recorte; as tabelas de métricas preservam as partições completas do experimento. Não houve nova emissão operacional.';
 const intervals=v14Array(entry.intervals),rows=intervals.map(r=>({...r,method:intervalMethod(r.method),nominal:coverageValue(r.nominal_coverage),empirical:coverageValue(r.coverage)}));
 table('candidateIntervals',rows,[['method','Método'],['nominal','Cobertura nominal'],['empirical','Cobertura empírica'],['width_mean','Largura média (p.p.)'],['n','n',0]]);
 const groups=intervals.flatMap(r=>[...v14Array(r.by_season).map(g=>({...g,group:g.season,dimension:'Estação'})),...v14Array(r.by_drift).map(g=>({...g,group:g.group==='sem_psi'?'Sem PSI':g.group,dimension:'Distribuição'}))].map(g=>({...g,method:intervalMethod(r.method),empirical:coverageValue(g.coverage)})));
 table('candidateIntervalGroups',groups,[['method','Método'],['dimension','Recorte'],['group','Grupo'],['empirical','Cobertura empírica'],['width_mean','Largura média (p.p.)'],['n','n',0]]);
}
const sourceStatus=x=>({pass:'Verificado',blocked:'Bloqueado',not_tested:'Não testado',partial:'Parcial',not_admitted:'Não admitido',investigated:'Investigado',admitted:'Admitido',unavailable:'Indisponível',experimental_only:'Somente experimental',separate_audit:'Auditoria separada'})[x]||x||'Indisponível';
const sourceCheckName=x=>({license:'Licenciamento',licensing:'Licenciamento',documentation:'Documentação',availability:'Disponibilidade',coverage:'Cobertura',coordinates:'Coordenadas',territorial_compatibility:'Compatibilidade territorial',granularity:'Granularidade',quality:'Qualidade',access:'Acesso',redistribution:'Permissão de redistribuição',historical_coverage:'Cobertura histórica',station_coordinates:'Coordenadas das estações',basin_representativeness:'Representatividade da bacia',time_alignment:'Compatibilidade temporal',data_quality:'Qualidade dos dados',forecast_availability:'Disponibilidade na emissão da previsão'})[x]||String(x).replaceAll('_',' ');
function safeSourceLink(l){try{const u=new URL(typeof l==='string'?l:l?.url);if(u.protocol!=='https:'&&u.protocol!=='http:')return'';return '<a target="_blank" rel="noopener noreferrer" href="'+esc(u.href)+'">'+esc(typeof l==='string'?'Consultar fonte ↗':(l.label||'Consultar fonte')+' ↗')+'</a>'}catch(_){return''}}
function renderMeteorology(){
 const gate=payload14.meteorology;
 const blocked=gate?.status==='blocked',admitted=gate?.admitted_station_count;
 if(!gate)$('meteoStatus').innerHTML=stateBox('Auditoria meteorológica indisponível','<p>Exportação não localizada. Não há dados meteorológicos a exibir, nem inferências meteorológicas.</p>',true);
 else $('meteoStatus').innerHTML=stateBox(blocked?'Integração bloqueada · qualidade e representatividade não demonstradas':sourceStatus(gate.status),'<p>Estações admitidas: '+fmt(admitted,0)+'. Uso em previsão: '+(gate.forecast_use===true?'registrado no estudo':'não autorizado / não utilizado')+'.</p>'+(v14Array(gate.reasons).length?'<ul>'+gate.reasons.map(r=>'<li>'+esc(typeof r==='string'?r:JSON.stringify(r))+'</li>').join('')+'</ul>':''),blocked||!admitted);
 const vars=[['precipitation_daily_mm','Precipitação diária (mm)'],['precipitation_7d_mm','Acumulada em 7 dias (mm)'],['precipitation_15d_mm','Acumulada em 15 dias (mm)'],['precipitation_30d_mm','Acumulada em 30 dias (mm)'],['temperature_c','Temperatura (°C)']];
 $('meteoVariables').innerHTML=vars.map(([key,label])=>v14Kpi(label,'—',gate?.available_series?.[key]==null?'Sem série admitida':'Consultar exportação científica; sem valor atual')).join('');
 const sources=v14Array(gate?.sources);
 $('meteoSources').innerHTML=sources.length?sources.map(r=>'<article class="meteo-source"><h3>'+esc(r.name)+'</h3><small>'+esc(sourceStatus(r.status))+'</small><p>'+esc(r.reason||'Motivo não registrado')+'</p><p class="fine">'+esc(typeof r.access==='string'?r.access:'')+'</p>'+(r.checks&&typeof r.checks==='object'?'<ul>'+Object.entries(r.checks).map(([k,v])=>'<li>'+esc(sourceCheckName(k))+': '+esc(sourceStatus(v))+'</li>').join('')+'</ul>':'')+v14Array(r.links).map(safeSourceLink).join('')+'</article>').join(''):unavailable('Nenhum relatório de fonte disponível.');
 $('meteoRelations').innerHTML=stateBox('Análise de relações meteorológicas indisponível','<p>Não foi homologada série de precipitação ou temperatura representativa das bacias e disponível na data de origem das previsões. Não são calculadas correlações chuva–volume nem defasagens meteorológicas.</p>',true);
}
function renderAnalyticGovernance(){
 const eda=payload14.eda,exp=payload14.candidates,gate=payload14.meteorology;
 $('analyticGovernance').innerHTML='<p><b>Dados observados:</b> '+esc(eda?.status==='observed_sar_only'?'Análise exploratória ANA/SAR, período histórico':sourceStatus(eda?.status))+'; o núcleo Gold original permanece separado.</p><p><b>Meteorologia:</b> '+esc(sourceStatus(gate?.status))+'; '+(valid(gate?.admitted_station_count)?fmt(gate.admitted_station_count,0)+' estações admitidas.':'contagem não disponível.')+'</p><p><b>Modelos:</b> Ridge v2 champion original; experimentos individuais '+esc(sourceStatus(exp?.status))+'. Sem promoção automática, sem telemetria em tempo real.</p>'+(eda?.source_sha256?'<p class="v14-hash">SHA-256 da base observada analisada: '+esc(eda.source_sha256)+'</p>':'')+(exp?.dataset_sha256?'<p class="v14-hash">SHA-256 do dataset dos experimentos: '+esc(exp.dataset_sha256)+'</p>':'')+'<p class="fine">GitHub Pages contém apenas exportações estáticas versionadas. Aprendizado, validação, MLflow e atualização são processos locais separados.</p>';
}
// Plotly responsive mode does not resize a graph that was hidden during a viewport change.
// On activation or window resize, reconcile visible plot layout width with its actual container.
let plotResizeTimer=null;
function schedulePlotResize(){if(typeof Plotly==='undefined')return;clearTimeout(plotResizeTimer);plotResizeTimer=setTimeout(()=>{for(const p of document.querySelectorAll('.view.active .js-plotly-plot'))if(p.offsetWidth&&p.data&&p._fullLayout&&Math.abs(p._fullLayout.width-p.clientWidth)>2)Plotly.Plots.resize(p).catch(()=>{});},180)}
function refreshGraphs(){if(typeof Plotly==='undefined')return;const cal=actualCalendar();
 if(state.view==='executive') {let y=cal.map(d=>rec(d,state.reservoir)?.volume_pct??null);if(y.some(valid)){const traces=[trace(state.reservoir,cal,y,color(state.reservoir),{fill:'tozeroy',fillcolor:'rgba(6,182,212,.11)',hovertemplate:'%{x|%d/%m/%Y} · %{y:.2f}%<extra>'+state.reservoir+'</extra>'})],trend=rolling30(y);if(trend.some(valid))traces.push(trace('Média móvel 30 dias',cal,trend,'#fbbf24',{line:{color:'#fbbf24',width:1.6,dash:'dot'},hovertemplate:'%{x|%d/%m/%Y} · %{y:.2f}%<extra>Média móvel 30 dias</extra>'}));Plotly.react($('volumePlot'),traces,layout('%',{showlegend:traces.length>1,margin:{l:48,r:17,t:30,b:40},shapes:dateLine(),xaxis:dateAxis(),separators:',.'}),config)}else emptyPlot('volumePlot');}
 if(state.view==='historical'){let ts=ordered.map(n=>trace(n,cal,cal.map(d=>rec(d,n)?.volume_pct??null),color(n),{hovertemplate:'%{x|%d/%m/%Y} · %{y:.2f}%<extra>'+n+'</extra>'}));if(cal.length&&rows.length)Plotly.react($('historyPlot'),ts,layout('%',{shapes:dateLine(),margin:{l:50,r:18,t:45,b:45}}),config);else emptyPlot('historyPlot');
 let a=cal.map(d=>rec(d,state.reservoir)?.afluencia_m3s??null),b=cal.map(d=>rec(d,state.reservoir)?.defluencia_m3s??null);if(a.some(valid)||b.some(valid))Plotly.react($('flowPlot'),[trace('Afluência',cal,a,'#60a5fa',{hovertemplate:'%{x|%d/%m/%Y}<br>%{y:.2f} m³/s<extra>Afluência</extra>'}),trace('Defluência',cal,b,'#fbbf24',{hovertemplate:'%{x|%d/%m/%Y}<br>%{y:.2f} m³/s<extra>Defluência</extra>'})],layout('m³/s',{shapes:dateLine(),margin:{l:50,r:15,t:28,b:40}}),config);else emptyPlot('flowPlot','Sem vazão agregada; selecione um reservatório.');
 const byMonth=Array.from({length:12},()=>[]);for(const r of rangeRows())if(valid(r.volume_pct))byMonth[Number(r.date.slice(5,7))-1].push(r.volume_pct);const means=byMonth.map(a=>a.length?a.reduce((s,x)=>s+x,0)/a.length:null);
 if(means.some(valid))Plotly.react($('monthPlot'),[{type:'bar',name:'Média mensal dos registros no recorte',x:['Jan','Fev','Mar','Abr','Mai','Jun','Jul','Ago','Set','Out','Nov','Dez'],y:means,marker:{color:'#2298b0'},customdata:byMonth.map(a=>a.length),hovertemplate:'%{x}: %{y:.2f}% · %{customdata} registros<extra></extra>'}],layout('%',{xaxis:{...axis(''),type:'category'},showlegend:false}),config);else emptyPlot('monthPlot');recentTable();}
 if(state.view==='mlops')renderMLOps();
 if(state.view==='reservoirs')renderReservoirAnalysis(cal);
 if(state.view==='meteorology')renderMeteorology();
 if(state.view==='governance')renderAnalyticGovernance();
 schedulePlotResize();
}
function updateDate(date){if(!state.rangeDates.includes(date)){if(date>=state.from&&date<=state.to){const nearest=state.rangeDates.find(d=>d>=date)||state.rangeDates.at(-1);$('filterNotice').textContent='Data sem observação; avançada para a mais próxima disponível.';date=nearest}else date=state.rangeDates.at(-1)||''}state.date=date;updateFilterInputs();updateExecutive();const ids=state.view==='executive'?['volumePlot']:state.view==='historical'?['historyPlot','flowPlot']:state.view==='reservoirs'?['individualVolumePlot']:[];for(const id of ids)if($(id).data?.length)Plotly.relayout($(id),{shapes:dateLine()});}
function stop(){if(timer)clearInterval(timer);timer=null;state.playing=false;$('play').textContent='▶ Reproduzir';$('play').setAttribute('aria-pressed','false');}
function play(){if(state.playing){stop();return}if(!state.rangeDates.length)return;if(state.date===state.rangeDates.at(-1))updateDate(state.rangeDates[0]);state.playing=true;$('play').textContent='⏸ Pausar';$('play').setAttribute('aria-pressed','true');timer=setInterval(()=>{let i=state.rangeDates.indexOf(state.date)+1;if(i>=state.rangeDates.length){stop();return}updateDate(state.rangeDates[i])},Math.max(60,900/Number($('speed').value)));}
function choose(name){if(!ordered.includes(name))return;state.reservoir=name;updateFilterInputs();updateExecutive();refreshGraphs()}
function updateFilter(){stop();let s=$('start').value,e=$('end').value;if(s>e){$('filterNotice').textContent='Intervalo inválido. Alteração não aplicada.';updateFilterInputs();return}$('filterNotice').textContent='';state.from=s;state.to=e;refreshRange();updateExecutive();refreshGraphs()}
function download(blob,name){let a=document.createElement('a'),url=URL.createObjectURL(blob);a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)}
function exportCSV(){const cols=['date','reservoir','volume_pct','volume_hm3','cota_m','afluencia_m3s','defluencia_m3s','reservoir_id','capacity_hm3','data_kind','snapshot_id','source_row'];const quote=v=>'"'+String(v??'').replaceAll('"','""')+'"';download(new Blob(['\ufeff'+cols.join(',')+'\n'+rangeRows().map(r=>cols.map(k=>quote(r[k])).join(',')).join('\n')],{type:'text/csv;charset=utf-8'}),'aqua-nexus-'+state.from+'-'+state.to+'.csv')}
function exportPlot(id){if($(id).data?.length)Plotly.downloadImage($(id),{format:'png',filename:'aqua-nexus-'+id,scale:2})}
function table(id,data,fields,limit=150){let arr=(data||[]).slice(0,limit);$(id).innerHTML=arr.length?'<table><thead><tr>'+fields.map(f=>'<th>'+esc(f[1])+'</th>').join('')+'</tr></thead><tbody>'+arr.map(r=>'<tr>'+fields.map(f=>'<td>'+esc(cellText(r[f[0]],f[2]??3))+'</td>').join('')+'</tr>').join('')+'</tbody></table>':'<div class="empty">Sem registros desta operação.</div>'}
function recentTable(){table('recentTable',rangeRows().slice(-100).reverse(),[['date','Data'],['reservoir','Reservatório'],['volume_pct','Volume útil (%)',2],['volume_hm3','Volume (hm³)',2],['cota_m','Cota (m)',2],['afluencia_m3s','Afluência (m³/s)',2],['defluencia_m3s','Defluência (m³/s)',2]])}
// MLOPS_AUDIT_BEGIN
function deriveMLOpsAudit(snapshot){
 const finite=x=>typeof x==='number'&&Number.isFinite(x);
 const arr=x=>Array.isArray(x)?x:[];
 const status=(ok,label,detail)=>({status:ok===true?'pass':ok===false?'fail':'unknown',label,detail});
 const version=String(snapshot.active_version??'');
 const versions=arr(snapshot.versions),experiments=arr(snapshot.experiments||snapshot.train_history);
 const active=versions.find(r=>String(r.version)===version&&r.alias==='champion');
 const activeName=typeof snapshot.active_model==='object'?snapshot.active_model?.model||snapshot.active_model?.name:snapshot.active_model;
 const identity=active&&active.model===activeName&&active.run_id?active:null;
 const metrics=[...arr(snapshot.metrics)];
 for(const r of arr(snapshot.baseline_metrics))if(!metrics.some(x=>x.model===r.model&&x.phase===r.phase))metrics.push(r);
 const sameMetricRow=(a,b)=>a&&b&&['mae','rmse','n'].every(k=>finite(a[k])&&finite(b[k])&&Math.abs(a[k]-b[k])<1e-10);
 // A model name alone cannot establish version identity after another training/rollback.
 const match=(model,phase,runId)=>{
  const candidates=metrics.filter(r=>r.model===model&&r.phase===phase);
  if(candidates.length!==1)return null;
  const row=candidates[0];
  const runs=experiments.filter(r=>r.model===model&&r.phase===phase&&r.status==='FINISHED'&&(!runId||r.run_id===runId)&&r.run_id&&sameMetricRow(r,row)&&versions.some(v=>v.run_id===r.run_id&&v.model===model));
  return runs.length===1?{...row,run_id:runs[0].run_id}:null;
 };
 const comparison=[];
 for(const phase of ['development','holdout']){
  const baseline=match('persistencia',phase,null),champion=identity?match(activeName,phase,identity.run_id):null;
  const comparable=baseline&&champion&&baseline.n===champion.n&&baseline.n>0;
  for(const metric of ['mae','rmse']){
   const b=comparable?baseline[metric]:null,c=comparable?champion[metric]:null;
   comparison.push({phase,metric,baseline:b,champion:c,n:comparable?baseline.n:null,improvement:finite(b)&&b>0&&finite(c)?100*(b-c)/b:null});
  }
 }
 const mon=snapshot.monitoring;
 const scope=snapshot.model_scope;
 const monitoringValid=!!(identity&&mon&&String(mon.champion)===version);
 const windows=arr(snapshot.drift).filter(r=>typeof scope==='string'&&r.reservoir===scope).slice().sort((a,b)=>String(a.window_start).localeCompare(String(b.window_start)));
 const latest=windows.slice(-2);
 const monthIndex=d=>typeof d==='string'&&/^\d{4}-(0[1-9]|1[0-2])-\d{2}$/.test(d)?12*Number(d.slice(0,4))+Number(d.slice(5,7)):NaN;
 const driftKnown=monitoringValid&&latest.length===2&&latest.every(r=>finite(r.psi)&&finite(r.n)&&r.n>=20&&Number.isFinite(monthIndex(r.window_start)));
 const driftPass=driftKnown?monthIndex(latest[1].window_start)-monthIndex(latest[0].window_start)===1&&latest.every(r=>r.psi>=.25):null;
 const dataset=monitoringValid&&typeof mon.new_dataset==='boolean'?mon.new_dataset:null;
 const minimum=monitoringValid&&finite(mon.minimum_new_days)&&mon.minimum_new_days>0?mon.minimum_new_days:null;
 const days=monitoringValid&&finite(mon.new_calendar_days)?mon.new_calendar_days:null;
 const enoughDays=minimum!==null&&days!==null?days>=minimum:null;
 const recorded=monitoringValid&&typeof mon.condition_met==='boolean'?mon.condition_met:null;
 const derived=dataset===null||enoughDays===null||driftPass===null?null:dataset&&enoughDays&&driftPass;
 const consistent=recorded!==null&&derived!==null&&recorded===derived;
 const technicallyEligible=consistent?recorded:null;
 const criteria=[
  status(dataset,'Novo dataset disponível?',dataset===true?'SHA do dataset difere da versão ativa (registro).':dataset===false?'SHA inalterado em relação ao dataset da versão ativa.':'Comparação de SHA não disponível para a versão ativa.'),
  status(enoughDays,'Dados novos suficientes?',days!==null&&minimum!==null?days+' / '+minimum+' dias adicionais desde a última observação conhecida da versão ativa.':'Número de dias adicionais ou mínimo não registrado.'),
  status(driftPass,'Critério de drift atingido?',driftKnown?(monthIndex(latest[1].window_start)-monthIndex(latest[0].window_start)===1?'Duas janelas':'Janelas não consecutivas')+' · '+latest.map(r=>r.window_start.slice(5,7)+'/'+r.window_start.slice(0,4)+' PSI '+r.psi.toLocaleString('pt-BR',{minimumFractionDigits:3,maximumFractionDigits:3})+' (n='+r.n+')').join(' e ')+' · limiar ≥ 0,25.':'Duas janelas mensais válidas (≥20 observações) não disponíveis para avaliação.')
 ];
 const reasons=criteria.filter(r=>r.status!=='pass').map(r=>r.detail);
 if(!consistent)reasons.push('O estado técnico exportado não existe ou não pode ser conciliado com os três critérios; nenhuma aprovação é presumida.');
 else if(technicallyEligible===true)reasons.push('Os três critérios técnicos foram atingidos no snapshot. Isso não inicia o comando local nem registra autorização humana.');
 else reasons.push('O monitor exige os três critérios simultaneamente; o retreinamento não está habilitado neste snapshot.');
 return {identity,activeName,versions,experiments,metrics,comparison,criteria,reasons,technicallyEligible,monitoringValid,recorded,consistent,windows,latest,monitorReason:monitoringValid?mon.reason:null,events:arr(snapshot.promotions),eventsAvailable:Array.isArray(snapshot.promotions),windowsMeta:snapshot.windows||{}};
}
// MLOPS_AUDIT_END
const mlPhase=s=>({development:'Desenvolvimento',holdout:'Holdout temporal'})[s]||s;
const mlModel=s=>({persistencia:'Persistência (baseline)',ridge:'Ridge',random_forest:'Random Forest'})[s]||s;
const mlStatus=s=>({approved:'Aprovada',rejected:'Rejeitada',candidate:'Candidata',FINISHED:'Concluído',FAILED:'Falhou',RUNNING:'Em andamento',KILLED:'Interrompido'})[s]||s;
const mlEvent=s=>({approve:'Aprovação',initialize:'Inicialização',promote:'Promoção',reject:'Rejeição',rollback:'Rollback'})[s]||s;
function renderMLOpsAudit(audit){
 const label=audit.identity?'Alias champion confirmado no snapshot':'Identidade de versão não confirmada';
 $('mlSummary').innerHTML='<div class="panel kpi"><span>CHAMPION · VERSÃO ATIVA</span><div class="value">'+esc(mlModel(audit.activeName)||'Sem modelo ativo')+(audit.identity?' · v'+esc(audit.identity.version):'')+'</div><small>'+esc(label)+'</small></div><div class="panel kpi"><span>ÚLTIMA EXECUÇÃO REGISTRADA</span><div class="value">'+esc(brTimestamp(ml.last_updated))+'</div><small>Snapshot local · não é atualização ao vivo</small></div><div class="panel kpi"><span>MODELOS REGISTRADOS</span><div class="value">'+esc(audit.versions.length)+'</div><small>'+esc(ml.model_scope||'Escopo não registrado')+' · modelos locais</small></div>';
 const eligibility=audit.technicallyEligible===true?['pass','Elegível tecnicamente']:audit.technicallyEligible===false?['fail','Bloqueado pelos critérios técnicos']:['unknown','Elegibilidade não verificável'];
 $('retrainEligibility').innerHTML='<div class="ml-eligibility-head"><div><span class="section-label">MONITORAMENTO · SNAPSHOT LOCAL</span><h2>Elegibilidade para retreinamento</h2></div><span class="ml-pill '+eligibility[0]+'">'+eligibility[1]+'</span></div><div class="ml-gate-grid">'+audit.criteria.map(c=>'<article class="ml-gate"><strong>'+esc(c.label)+'</strong><span class="ml-pill '+c.status+'">'+({pass:'Atingido',fail:'Não atingido',unknown:'Indisponível'})[c.status]+'</span><p>'+esc(c.detail)+'</p></article>').join('')+'<article class="ml-gate"><strong>Retreinamento autorizado?</strong><span class="ml-pill '+eligibility[0]+'">'+(audit.technicallyEligible===true?'Tecnicamente elegível':audit.technicallyEligible===false?'Não · bloqueio técnico':'Não verificável')+'</span><p>Não há autorização operacional registrada no dashboard; a execução depende de comando Python local. Nenhuma ação é disparada nesta página.</p></article></div><div class="ml-reasons"><strong>Motivo da decisão</strong><ul>'+audit.reasons.map(r=>'<li>'+esc(r)+'</li>').join('')+'</ul><p class="fine">Motivo original do monitor: '+esc(audit.monitorReason||'não registrado')+'. PSI alto pode refletir sazonalidade e não prova piora de desempenho.</p></div>';
 const phaseRows=audit.comparison;
 $('comparisonTable').innerHTML=phaseRows.some(r=>r.baseline!==null)?'<table><thead><tr><th>Partição</th><th>Métrica</th><th>Baseline</th><th>Champion</th><th>Melhoria</th></tr></thead><tbody>'+phaseRows.map(r=>'<tr><td>'+esc(mlPhase(r.phase))+'</td><td>'+r.metric.toUpperCase()+' (p.p.)</td><td>'+fmt(r.baseline,3)+'</td><td>'+fmt(r.champion,3)+'</td><td class="'+(valid(r.improvement)?(r.improvement>=0?'ml-positive':'ml-negative'):'')+'">'+(valid(r.improvement)?(r.improvement>=0?'+':'')+fmt(r.improvement,1)+'%':'Indisponível')+'</td></tr>').join('')+'</tbody></table>':'<div class="empty">Comparação não verificável para a versão ativa no snapshot.</div>';
 const slices=[...new Set(phaseRows.filter(r=>r.n!==null).map(r=>mlPhase(r.phase)+': n='+r.n))];
 $('comparisonNote').textContent='Melhoria relativa = (erro baseline − erro champion) / erro baseline × 100; menor erro é melhor. '+(slices.length?slices.join(' · ')+'. ':'')+'Sem divisão por zero ou comparação entre partições/modelos não conciliados.';
 table('metricsTable',audit.metrics.map(r=>({...r,model:mlModel(r.model),phase:mlPhase(r.phase)})),[['model','Modelo'],['phase','Partição'],['mae','MAE (p.p.)'],['rmse','RMSE (p.p.)'],['n','n',0]]);
 const drift=audit.windows;if(drift.length&&drift.some(r=>valid(r.psi)))Plotly.react($('driftPlot'),[trace('PSI',drift.map(r=>r.window_end),drift.map(r=>r.psi),'#fbbf24',{mode:'lines+markers',customdata:drift.map(r=>[r.status,fmt(r.n,0),brDate(r.window_start),brDate(r.window_end),fmt(r.psi,3)]),hovertemplate:'%{customdata[2]} a %{customdata[3]}<br>PSI %{customdata[4]}<br>%{customdata[0]} · n=%{customdata[1]}<extra></extra>'}),trace('Limiar de drift alto (0,25)',drift.map(r=>r.window_end),drift.map(()=>.25),'#f87171',{line:{color:'#f87171',dash:'dash',width:1.5},hoverinfo:'skip'}),trace('Limiar de atenção (0,10)',drift.map(r=>r.window_end),drift.map(()=>.10),'#60a5fa',{line:{color:'#60a5fa',dash:'dot',width:1.5},hoverinfo:'skip'})],layout('PSI',{showlegend:true,margin:{l:45,r:15,t:52,b:40},xaxis:dateAxis('',{tickformat:'%m/%Y'}),yaxis:{...axis('PSI'),rangemode:'tozero'},legend:{orientation:'h',x:0,y:1.22,font:{size:9}}}),config);else emptyPlot('driftPlot');
 $('driftContext').textContent='Janelas mensais com ≥20 registros do '+(ml.model_scope||'escopo registrado')+'. Últimas janelas exibidas: '+(audit.latest.length?audit.latest.map(r=>r.window_start.slice(5,7)+'/'+r.window_start.slice(0,4)+' — PSI '+fmt(r.psi,3)).join(' | '):'indisponíveis')+'.';
 const previous=audit.events.filter(r=>r.event==='rollback').length;
 const eventCounts=['initialize','approve','promote','reject','rollback'].map(event=>mlEvent(event)+': '+audit.events.filter(r=>r.event===event).length);
 $('eventSummary').textContent=!audit.eventsAvailable?'Registro de decisões indisponível no snapshot.':eventCounts.join(' · ')+(previous===0?' · Nenhum rollback registrado neste snapshot; seu exercício em teste isolado não é evento operacional.':' · Eventos de rollback registrados.');
 const runs=new Set(audit.experiments.map(r=>r.run_id).filter(Boolean));
 $('runSummary').textContent=runs.size+' runs únicos registrados · '+audit.experiments.length+' avaliações por partição. Holdout não consultado é mantido ausente; não equivale a erro zero.';
 table('trainTable',[...audit.experiments].reverse().map(r=>({...r,model:mlModel(r.model),phase:mlPhase(r.phase),status:mlStatus(r.status)})),[['model','Modelo'],['run_id','Run ID'],['phase','Partição'],['status','Status do run'],['started_at','Execução UTC'],['mae','MAE (p.p.)'],['rmse','RMSE (p.p.)'],['n','n',0]]);
 table('versionTable',audit.versions.map(r=>({...r,model:mlModel(r.model),status:mlStatus(r.status)})),[['version','Versão',0],['model','Modelo'],['run_id','Run ID'],['status','Status'],['alias','Alias'],['created_at','Criado em UTC']]);
 table('promotionTable',[...audit.events].reverse().map(r=>({...r,event:mlEvent(r.event)})),[['event','Evento'],['version','Versão',0],['previous_version','Anterior',0],['reason','Motivo registrado'],['timestamp','Data UTC']]);
}
// A recorded D+7 forecast targets one exact date. No synthetic daily forecast or live refresh.
function renderForecast(){
 const selection=state.reservoir,forecast=(ml.forecast||[]).map(r=>({...r,target:r.date||r.target,value:r.volume_pct??r.forecast_pct})).filter(r=>r.reservoir===selection&&brDate(r.target)!=='—'&&valid(r.value)).sort((a,b)=>a.target.localeCompare(b.target));
 const ext=ml.external_check,matched=ext&&ext.reservoir===selection&&valid(ext.actual_pct)&&forecast.find(r=>r.target===ext.target&&r.origin===ext.origin&&String(r.version)===String(ext.version));
 const exactDates=[...new Set(forecast.map(r=>r.target))],targetObservations=exactDates.map(target=>({target,value:rec(target,selection)?.volume_pct})).filter(r=>valid(r.value));
 if(!forecast.length){
  emptyPlot('forecastPlot',selection!==ml.model_scope?'Modelo somente para '+(ml.model_scope||'o sistema agregado')+'; selecione-o.':'Sem previsão D+7 disponível no snapshot.');
  $('externalCheck').textContent='';$('forecastStatus').textContent='Nenhuma previsão disponível para a seleção. O dashboard não gera novas projeções.';return;
 }
 const one=exactDates.length===1,foreHover='Alvo: %{customdata[0]}<br>Previsto: %{customdata[1]}<br>Origem: %{customdata[2]}<br>Versão: %{customdata[3]}<extra>Previsão experimental D+7</extra>',
 obsHover='Alvo: %{customdata[0]}<br>Observado: %{customdata[1]}<extra>Observação histórica ANA/SAR</extra>',
 checkHover='Alvo: %{customdata[0]}<br>Observado: %{customdata[1]}<br>Origem da previsão: %{customdata[2]}<br>Erro absoluto: %{customdata[3]} p.p.<extra>Checagem externa pós-corte</extra>';
 const make=(name,arr,c,hover,shape='circle')=>{
  const x=arr.map(r=>r.target),y=arr.map(r=>r.value),customdata=arr.map(r=>r.details);
  return one?{name,x,y,customdata,type:'bar',marker:{color:c,line:{color:'#d9efff',width:.6}},text:y.map(pct2),textposition:'auto',hovertemplate:hover}:
  trace(name,x,y,c,{mode:name==='Previsão D+7'?'markers':'markers',marker:{color:c,size:11,symbol:shape,line:{color:'#d9efff',width:.7}},customdata,hovertemplate:hover})
 };
 const ft=[make('Previsão D+7',forecast.map(r=>({target:r.target,value:r.value,details:[brDate(r.target),pct2(r.value),brDate(r.origin),String(r.version??'—')]})),'#a78bfa',foreHover)];
 if(targetObservations.length)ft.push(make('Observação histórica',targetObservations.map(r=>({...r,details:[brDate(r.target),pct2(r.value)]})),'#60a5fa',obsHover,'square'));
 if(matched)ft.push(make('Checagem externa pós-corte',[{target:ext.target,value:ext.actual_pct,details:[brDate(ext.target),pct2(ext.actual_pct),brDate(ext.origin),fmt(ext.absolute_error_pp,3)]}],'#34d399',checkHover,'diamond'));
 const ticks=exactDates.length<=8?exactDates:exactDates.filter((_,i)=>i===0||i===exactDates.length-1||i%Math.ceil(exactDates.length/7)===0);
 const maxY=Math.max(100,...ft.flatMap(t=>t.y).filter(valid)),xa={...axis('Data-alvo'),type:one?'category':'date',tickmode:'array',tickvals:ticks,ticktext:ticks.map(brDate),automargin:true};
 if(!one){xa.tickformat='%d/%m/%Y';xa.hoverformat='%d/%m/%Y'}
 Plotly.react($('forecastPlot'),ft,layout('Volume útil (%)',{showlegend:true,hovermode:'closest',barmode:'group',bargap:.35,bargroupgap:.20,margin:{l:60,r:18,t:45,b:48},xaxis:xa,yaxis:{...axis('Volume útil (%)'),range:[0,maxY*1.04],ticksuffix:'%'},legend:{orientation:'h',x:0,y:1.16,font:{size:10}},separators:',.'}),config);
 const hasActual=targetObservations.length||matched;
 const windowText=one?'Origem '+brDate(forecast[0].origin)+' → alvo '+brDate(exactDates[0])+'.':exactDates.length+' datas-alvo registradas; sem interpolação entre previsões.';
 $('forecastStatus').textContent=windowText+' Horizonte fixo D+7 (não “até 7 dias”). '+(hasActual?'Observações exibidas apenas quando disponíveis na data-alvo.':'Sem observação disponível na data-alvo; não há erro observado calculável.')+' O recorte não reexecuta o modelo.';
 $('externalCheck').innerHTML=matched?'<div class="external-check"><span>CHECAGEM RETROSPECTIVA EXTERNA · PÓS-CORTE</span><div>Origem '+esc(brDate(ext.origin))+' → alvo '+esc(brDate(ext.target))+' | versão '+esc(ext.version)+'</div><b>Previsto '+pct2(matched.value)+' · observado '+pct2(ext.actual_pct)+' · erro absoluto '+fmt(ext.absolute_error_pp,3)+' p.p.</b><small>Fonte: '+esc(ext.source||'ANA/SAR')+'. Uma observação externa isolada, não incluída em treinamento, seleção de modelos nem métricas de holdout. Não é dado ao vivo.</small></div>':'';
}
function renderMLOps(){const audit=deriveMLOpsAudit(ml);renderMLOpsAudit(audit);
 renderForecast();
 const errors=ml.errors||[];if(errors.length)Plotly.react($('errorsPlot'),[trace('MAE',errors.map(r=>r.window_end),errors.map(r=>r.mae),'#06b6d4',{customdata:errors.map(r=>[brDate(r.window_start),brDate(r.window_end),fmt(r.n,0),fmt(r.mae,3)]),hovertemplate:'%{customdata[0]} a %{customdata[1]}<br>MAE %{customdata[3]} p.p. · n=%{customdata[2]}<extra>MAE</extra>'}),trace('RMSE',errors.map(r=>r.window_end),errors.map(r=>r.rmse),'#a78bfa',{customdata:errors.map(r=>[brDate(r.window_start),brDate(r.window_end),fmt(r.n,0),fmt(r.rmse,3)]),hovertemplate:'%{customdata[0]} a %{customdata[1]}<br>RMSE %{customdata[3]} p.p. · n=%{customdata[2]}<extra>RMSE</extra>'})],layout('p.p.',{margin:{l:50,r:15,t:30,b:45}}),config);else emptyPlot('errorsPlot');
 const notes=Array.isArray(ml.notes)?ml.notes:[ml.notes].filter(Boolean);$('mlNotes').innerHTML='<h2>Premissas e limites</h2><p>Escopo dos experimentos, erros, drift e previsão: '+esc(ml.model_scope||'não definido')+'. Os controles de reservatório são aplicados ao gráfico de previsão; as auditorias MLOps permanecem no escopo registrado.</p><ul>'+notes.map(n=>'<li>'+esc(typeof n==='object'?JSON.stringify(n):n)+'</li>').join('')+'<li>O dashboard apresenta resultados registrados localmente, sem serviço Python ativo. Os dados observados não são inferidos a partir de animações.</li></ul>';
}
const reduce=window.matchMedia('(prefers-reduced-motion: reduce)');
function setupScene(){
if(typeof THREE==='undefined'){enable2d();return}
const el=$('sceneContainer');let renderer;
try{renderer=new THREE.WebGLRenderer({antialias:true,alpha:false,preserveDrawingBuffer:true,powerPreference:'high-performance'});renderer.setPixelRatio(Math.min(devicePixelRatio,1.4));renderer.outputColorSpace=THREE.SRGBColorSpace;renderer.toneMapping=THREE.ACESFilmicToneMapping;renderer.toneMappingExposure=1.1;renderer.shadowMap.enabled=true;renderer.shadowMap.type=THREE.PCFSoftShadowMap;renderer.shadowMap.autoUpdate=false;renderer.shadowMap.needsUpdate=true}catch(e){enable2d();return}
const canvas=renderer.domElement;canvas.classList.add('webgl');canvas.setAttribute('role','img');canvas.setAttribute('aria-label','Paisagem hídrica tridimensional conceitual. A superfície de água reage ao volume útil observado. Use os comandos de câmera e seleção.');el.insertBefore(canvas,$('sceneLegend'));
const s=new THREE.Scene();s.background=new THREE.Color(0x9cc6d5);s.fog=new THREE.FogExp2(0xa8c9d0,.0048);
const cam=new THREE.PerspectiveCamera(43,1,.35,380);
const light=new THREE.DirectionalLight(0xfff0d4,2.6);light.position.set(-38,65,-17);light.castShadow=true;light.shadow.mapSize.set(1536,1536);Object.assign(light.shadow.camera,{left:-55,right:55,top:55,bottom:-55,near:1,far:170});light.shadow.bias=-.0004;light.shadow.normalBias=.045;s.add(light,new THREE.HemisphereLight(0xc8eaff,0x3b5033,2.0));
const fill=new THREE.DirectionalLight(0xa4d9ff,.55);fill.position.set(35,15,30);s.add(fill);
const rng=(seed)=>()=>{let t=seed+=0x6D2B79F5;t=Math.imul(t^t>>>15,t|1);t^=t+Math.imul(t^t>>>7,t|61);return ((t^t>>>14)>>>0)/4294967296};const rand=rng(71529);
const smooth=(a,b,t)=>{let x=clamp((t-a)/(b-a),0,1);return x*x*(3-2*x)};
const center=z=> 4*Math.sin((z+7)*.043)+2*Math.sin(z*.073);
const width=z=>z<0?15+8*smooth(0,42,-z)+3*Math.sin(-z*.08):11-2.6*smooth(0,44,z)+1.8*Math.sin(z*.07);
function terrainHeight(x,z){
 const d=Math.abs(x-center(z))/width(z), bank=smooth(.68,1.50,d), upland=smooth(1.05,2.65,d);
 const waves=2.2*Math.sin(x*.137+z*.051)+2.1*Math.cos(z*.093-x*.061)+1.3*Math.sin(x*.24-z*.15)+.55*Math.cos(x*.52+z*.31);
 const distant=smooth(43,95,Math.abs(x))*(7+5*Math.cos(z*.066));
 // Close the conceptual valley naturally upstream instead of exposing a rectangular water edge.
 const headwater=smooth(80,127,-z)*(7+2*Math.sin(x*.14+z*.08));
 return -1.4+bank*(9.7+waves)+upland*(4.0+3.9*Math.sin(x*.055+z*.04))+distant+headwater+.24*Math.sin(z*.09);
}
function texture(kind){
 const c=document.createElement('canvas');c.width=c.height=256;const ctx=c.getContext('2d'),img=ctx.createImageData(256,256),r=rng(1239);
 for(let y=0;y<256;y++)for(let x=0;x<256;x++){const i=4*(y*256+x);let g;if(kind==='concrete'){g=193+15*Math.sin(x*.075+1.6*Math.cos(y*.04))+7*Math.sin(x*.37)+13*(r()-.5);if(y%85<2)g-=16;if(x%128<1)g-=11}else{g=204+6*Math.sin(x*.049+y*.038+3*Math.sin(y*.052-x*.019))+5*Math.sin(y*.115-x*.039+Math.cos(x*.081))*Math.sin(x*.031+y*.073)+25*(r()-.5)}img.data[i]=img.data[i+1]=img.data[i+2]=clamp(g,0,255);img.data[i+3]=255}
 ctx.putImageData(img,0,0);const t=new THREE.CanvasTexture(c);t.colorSpace=THREE.SRGBColorSpace;t.wrapS=t.wrapT=THREE.RepeatWrapping;t.anisotropy=Math.min(renderer.capabilities.getMaxAnisotropy(),8);return t
}
const groundTex=texture('ground');groundTex.repeat.set(8,10);
const concreteTex=texture('concrete');concreteTex.repeat.set(2,2);
const terrain=new THREE.PlaneGeometry(190,220,140,160);terrain.rotateX(-Math.PI/2);terrain.translate(0,0,-20);
const p=terrain.attributes.position,colors3=[],c1=new THREE.Color(0x4e7350),c2=new THREE.Color(0x829a52),c3=new THREE.Color(0x8c826b),c4=new THREE.Color(0x435c3d);
for(let i=0;i<p.count;i++){let x=p.getX(i),z=p.getZ(i),y=terrainHeight(x,z);p.setY(i,y);const f=.5+.25*Math.sin(x*.27+z*.12)+.22*Math.cos(z*.17-x*.21)+.12*(rand()-.5);let col=c1.clone().lerp(c2,clamp(f,0,1));if(y<4.5)col.lerp(c3,clamp((4.8-y)*.19,0,.85));else col.lerp(c4,Math.max(0,.45*Math.sin(x*.165+z*.07)));colors3.push(col.r,col.g,col.b)}
terrain.setAttribute('color',new THREE.Float32BufferAttribute(colors3,3));terrain.computeVertexNormals();
const land=new THREE.Mesh(terrain,new THREE.MeshStandardMaterial({vertexColors:true,map:groundTex,roughness:1,bumpMap:groundTex,bumpScale:.055}));land.receiveShadow=true;s.add(land);
const std=(color,roughness=.75,metalness=0,tex=null)=>new THREE.MeshStandardMaterial({color,roughness,metalness,map:tex,bumpMap:tex,bumpScale:tex ? .07 : 0});
const cement=std(0xc3c5c4,.86,0,concreteTex),lightCement=std(0xe0ddd1,.83,0,concreteTex),darkCement=std(0x8e999d,.94,0,concreteTex),road=std(0x555a5c,.95),steel=std(0x71899a,.48,.42),darkMetal=std(0x2e495a,.45,.4),glass=std(0x38596e,.22,.37),orange=std(0xc27836,.62,.22),white=std(0xe6dac1,.8),roof=std(0x52768c,.7),grass=std(0x5f8445,.97),trunks=std(0x5e4b32,.97),foliage=std(0xffffff,.99);
const picks=[];function mesh(g,m,x=0,y=0,z=0,cast=true,parent=s){let o=new THREE.Mesh(g,m);o.position.set(x,y,z);o.castShadow=cast;o.receiveShadow=true;parent.add(o);return o}
function box(w,h,d,x,y,z,m,cast=true,parent=s){return mesh(new THREE.BoxGeometry(w,h,d),m,x,y,z,cast,parent)}
function pick(o,kind){o.userData.kind=kind;picks.push(o);return o}
function prism(x,w,pts,mat){const verts=[];for(let a of [x-w/2,x+w/2])for(const [y,z] of pts)verts.push(a,y,z);let n=pts.length,ix=[];for(let i=1;i<n-1;i++)ix.push(0,i+1,i,n,n+i,n+i+1);for(let i=0;i<n;i++){let j=(i+1)%n;ix.push(i,j,n+i,j,n+j,n+i)}const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(verts,3));g.setIndex(ix);const flat=g.toNonIndexed(),pos=flat.getAttribute('position'),uv=[];for(let i=0;i<pos.count;i++){uv.push((pos.getX(i)+.35*pos.getZ(i))/8,pos.getY(i)/5+.09*pos.getZ(i))}flat.setAttribute('uv',new THREE.Float32BufferAttribute(uv,2));flat.computeVertexNormals();g.dispose();return mesh(flat,mat)}
// One original generic hydraulic facility rather than four alleged real structures.
const wallprofile=[[-1.7,-2.6],[6.25,-2.6],[6.25,.5],[.5,6.5],[-1.7,6.5]];
const wall=pick(prism(0,42,wallprofile,cement),'barragem');
box(43,.34,3.8,0,6.41,-.65,lightCement);box(42.7,.065,2.45,0,6.62,-.65,road);
for(const side of [-1,1]){box(42.8,.25,.17,0,6.81,-.65+side*1.62,lightCement);for(let i=-20;i<=20;i+=2.5)box(.09,.72,.09,i,7.02,-.65+side*1.62,steel,false);box(42.8,.075,.075,0,7.35,-.65+side*1.62,steel,false)}
for(let x=-19;x<20;x+=2.5)box(1.2,.025,.075,x,6.67,-.65,white,false);
function line(a,b,r,mat){const d=new THREE.Vector3().subVectors(b,a);let o=mesh(new THREE.CylinderGeometry(r,r,d.length(),5),mat);o.position.copy(a).add(b).multiplyScalar(.5);o.quaternion.setFromUnitVectors(new THREE.Vector3(0,1,0),d.normalize());return o}
const vec=(x,y,z)=>new THREE.Vector3(x,y,z);
function building(x,z,w,d,h,y){box(w,h,d,x,y+h/2,z,lightCement);box(w+.28,.18,d+.25,x,y+h+.09,z,roof);box(w*.34,.48,d*.38,x+w*.17,y+h+.32,z,cement);for(let j=0;j<Math.max(2,Math.floor(w/.72));j++){let px=x-w/2+.43+j*.72;if(px>x+w/2-.2)break;for(let k=0;k<Math.floor(h/.6);k++){box(.39,.27,.035,px,y+.42+k*.6,z+d/2+.02,glass,false)}}for(let j=0;j<Math.floor(d/.72);j++)box(.035,.42,.4,x+w/2+.02,y+h*.64,z-d/2+.4+j*.72,glass,false);box(.70,.82,.07,x-w*.30,y+.42,z+d/2+.04,darkMetal,false)}
// Spillway bays and gate housings; all discharge animation explicitly illustrative.
const chutePts=[[5.93,.60],[5.75,1.5],[5.2,2.7],[4.24,4.0],[3.08,5.55],[1.75,7.1],[.58,9.0]];
const cascadeUniforms={time:{value:0}};
const cascadeMat=new THREE.ShaderMaterial({uniforms:cascadeUniforms,side:THREE.DoubleSide,vertexShader:`varying vec2 v;void main(){v=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,fragmentShader:`varying vec2 v;uniform float time;void main(){float a=sin(v.x*74.+sin(v.y*17.-time*3.)*1.8+sin(v.x*21.)*2.7);float b=sin(v.y*50.-time*10.+v.x*13.+2.4*sin(v.x*31.+v.y*6.));float streak=pow(max(0.,a),5.);float foam=clamp(.14+.45*streak+.12*b+.30*smoothstep(.5,1.,v.y),0.,1.);vec3 c=mix(vec3(.10,.42,.52),vec3(.86,.97,.98),foam);gl_FragColor=vec4(c,1.); #include <colorspace_fragment> }`.replace('#include <colorspace_fragment>','\n#include <colorspace_fragment>\n')});
const cascades=[];for(let j=0;j<8;j++){let x=-10.5+3*j;box(2.57,.28,.60,x,6.01,.57,darkMetal);box(2.43,1.12,.15,x,5.35,.95,steel);let verts=[],uv=[],ind=[];chutePts.forEach(([y,z],i)=>{verts.push(x-1.16,y+.13,z,x+1.16,y+.13,z);uv.push(0,i/(chutePts.length-1),1,i/(chutePts.length-1));if(i<chutePts.length-1){let a=2*i;ind.push(a,a+1,a+2,a+1,a+3,a+2)}});const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(verts,3));g.setAttribute('uv',new THREE.Float32BufferAttribute(uv,2));g.setIndex(ind);g.computeVertexNormals();let waterfall=mesh(g,cascadeMat,0,0,0,false);cascades.push(waterfall);
 // Sloped concrete chute and separating piers.
 prism(x,2.65,[[-.22,.5],[5.95,.48],...chutePts.slice(1),[-.2,9.45]],darkCement);
 prism(x-1.5,.36,[[-.25,.45],[6.6,.45],[5.2,3.35],[3.1,6.1],[1.25,9.45],[-.2,9.45]],lightCement);
 box(.16,1.25,.2,x-1.5,7.02,.8,cement);box(.8,.15,.28,x,6.94,.71,steel);
}
prism(12.0,.40,[[-.25,.45],[6.6,.45],[5.2,3.35],[3.1,6.1],[1.25,9.45],[-.2,9.45]],lightCement);
for(let side of [-1,1]){let x=side*16.5;building(x,-.5,4.15,2.2,1.55,6.62);box(2.1,.20,1.75,x,8.28,-.55,orange);for(let dx of [-.8,.8])for(let dz of [-.65,.65])box(.10,1.35,.1,x+dx,8.95,-.55+dz,orange);box(2.2,.22,1.85,x,9.68,-.55,orange)}
// Intake and downstream service buildings on conceptual terraces.
for(const [x,z,w,d,h] of [[-21,9,6.3,5,2.5],[20,12,6.5,4.3,2.2],[-22,-6,4.8,4.2,2.0],[15,24,3.3,2.6,1.6]]){const y=Math.max(1.5,terrainHeight(x,z)+.06);box(w+1.6,.48,d+1.5,x,y-.22,z,lightCement);building(x,z,w,d,h,y)}
// Curving service roads hugging terrain.
function pathway(points,w,mat){const curve=new THREE.CatmullRomCurve3(points.map(([x,z])=>vec(x,terrainHeight(x,z)+.16,z)));const v=[],idx=[],uv=[];for(let i=0;i<=110;i++){let t=i/110,pt=curve.getPoint(t),tan=curve.getTangent(t),n=new THREE.Vector3(-tan.z,0,tan.x).normalize();for(let sign of [-1,1]){let x=pt.x+sign*w/2*n.x,z=pt.z+sign*w/2*n.z;v.push(x,terrainHeight(x,z)+.19,z);uv.push((sign+1)/2,t*10)}if(i<110){let a=2*i;idx.push(a,a+2,a+1,a+1,a+2,a+3)}}let g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(v,3));g.setAttribute('uv',new THREE.Float32BufferAttribute(uv,2));g.setIndex(idx);g.computeVertexNormals();mesh(g,mat,0,0,0,false)}
pathway([[-41,-55],[-34,-29],[-28,-12],[-25,1],[-25,15],[-26,38],[-22,67]],2.1,road);
pathway([[33,-57],[32,-29],[25,-11],[23,1],[23,17],[22,35],[20,65]],2.1,road);
// Original stylized transmission structures; not mapped actual infrastructure.
for(const [x,z] of [[30,17],[36,40],[42,65]]){const y=terrainHeight(x,z),h=6.1;for(const dx of [-.7,.7])for(const dz of [-.7,.7])line(vec(x+dx,y,z+dz),vec(x+dx*.25,y+h,z+dz*.25),.065,steel);for(let j=1;j<=3;j++){let a=y+j*1.55,b=a+1.45;line(vec(x-.67,a,z),vec(x+.3,b,z),.045,steel);line(vec(x+.67,a,z),vec(x-.3,b,z),.045,steel)}for(let j=0;j<3;j++){let a=y+3.65+j*.86;line(vec(x-1.55,a,z),vec(x+1.55,a,z),.065,steel)}line(vec(x,y+6,z),vec(x,y+6.7,z),.04,steel)}
// Forest instancing: layered broadleaf canopies + height/colour variation.
const locations=[];for(let i=0;i<6200&&locations.length<1950;i++){let x=(rand()-.5)*174,z=(rand()-.5)*202-16,y=terrainHeight(x,z),d=Math.abs(x-center(z))/width(z);if(y<5.1||d<1.17||Math.abs(z)<12&&Math.abs(x)<28||Math.abs(x-(x>0?24:-26))<2.4&&z>-45&&z<65)continue;const patch=.5+.25*Math.sin(x*.31+z*.17)+.25*Math.cos(z*.21-x*.15);if(rand()>patch+.16)continue;locations.push({x,y,z,h:.65+rand()*1.5,r:rand(),a:rand()*6.28})}
const crown=new THREE.InstancedMesh(new THREE.IcosahedronGeometry(1,1),foliage,locations.length*2),trunk=new THREE.InstancedMesh(new THREE.CylinderGeometry(.075,.11,1,5),trunks,locations.length);
const dummy=new THREE.Object3D(),green=new THREE.Color();locations.forEach((o,i)=>{dummy.position.set(o.x,o.y+o.h*.45,o.z);dummy.rotation.set(0,o.a,0);dummy.scale.set(o.h,.88*o.h,o.h);dummy.updateMatrix();trunk.setMatrixAt(i,dummy.matrix);for(let k=0;k<2;k++){dummy.position.set(o.x+(k-.5)*o.h*.38,o.y+o.h*(.89+k*.31),o.z);dummy.scale.set(o.h*(.57-k*.13),o.h*(.58-k*.03),o.h*(.53-k*.10));dummy.updateMatrix();crown.setMatrixAt(i*2+k,dummy.matrix);green.setHSL(.24+.085*o.r,.34+.19*o.r,.18+.16*o.r+k*.035);crown.setColorAt(i*2+k,green)}});
crown.castShadow=true;crown.receiveShadow=true;trunk.castShadow=false;crown.count=Math.floor(locations.length*1.6/2)*2;trunk.count=crown.count/2;s.add(crown,trunk);
// Physical-looking procedural water, lit by sky/sun approximation. Geometry level is illustrative.
const waterUniforms={time:{value:0},flow:{value:1}};
const waterVertex=`varying vec3 vWorld;void main(){vec4 p=modelMatrix*vec4(position,1.);vWorld=p.xyz;gl_Position=projectionMatrix*viewMatrix*p;}`;
const waterFrag=`varying vec3 vWorld;uniform float time;uniform float downstream;uniform float flow;
// Visual only: layered travelling waves in world coordinates, not measured velocity.
float wave(vec2 p){
 float drift=downstream>.5?flow*.72:0.0;
 p.y-=time*drift;
 return sin(dot(p,vec2(.54,.87))-time*1.42+1.1*sin(p.x*.13))*.36
 +sin(dot(p,vec2(-1.22,.44))-time*1.88+1.3*sin(p.y*.16))*.20
 +sin(dot(p,vec2(2.15,1.80))+time*2.52+1.7*sin(p.x*.19+p.y*.11))*.075
 +sin(dot(p,vec2(-4.2,3.0))-time*3.16)*.024;
}
void main(){
 vec2 p=vWorld.xz;float a=wave(p);
 vec3 n=normalize(vec3((a-wave(p+vec2(.24,0.)))*2.3,.35,(a-wave(p+vec2(0.,.24)))*2.3));
 vec3 V=normalize(cameraPosition-vWorld);
 float fres=pow(1.-clamp(dot(n,V),0.,1.),2.6);
 vec3 sun=normalize(vec3(-.46,.80,-.20));
 float spec=pow(max(dot(reflect(-sun,n),V),0.),27.);
 // Broad changing reflection patterns remain visible at the default camera distance.
 float swell=wave(p*.42+vec2(19.,-7.));
 float crest=smoothstep(.05,.48,a);
 vec3 base=mix(vec3(.012,.13,.20),vec3(.025,.30,.39),.5+.5*swell);
 vec3 col=mix(base,vec3(.24,.48,.60),.15+fres*.48);
 col+=vec3(.035,.10,.13)*crest+vec3(1.,.94,.76)*spec*.48;
 if(downstream>.5){
  float lateral=p.x/11.0;
  float centerFoam=exp(-lateral*lateral)*exp(-max(p.y-8.,0.)*.095)*smoothstep(3.,9.,p.y);
  float rip=.5+.5*sin(p.y*1.65-time*3.8+sin(p.x*.64)*1.9);
  float foam=flow*centerFoam*pow(rip,4.)*.76;
  col=mix(col,vec3(.78,.94,.95),foam);
 }
 gl_FragColor=vec4(col,1.);
 #include <colorspace_fragment>
}`;
function waterplane(w,d,x,z,y,down){let mat=new THREE.ShaderMaterial({uniforms:{time:waterUniforms.time,flow:waterUniforms.flow,downstream:{value:down}},vertexShader:waterVertex,fragmentShader:waterFrag,side:THREE.DoubleSide});let m=mesh(new THREE.PlaneGeometry(w,d),mat,x,y,z,false);m.rotation.x=-Math.PI/2;return m}
const upstream=pick(waterplane(151,135,0,-70.1,3.9,0),'reservatorio'),downstream=pick(waterplane(143,105,0,55,.48,1),'jusante');
// Consolidate procedural static building/road/steel pieces by material and shadow state.
 // Keeps exact geometry, transforms and materials, while avoiding hundreds of draw calls.
 const batches=new Map();s.updateMatrixWorld(true);
 s.traverse(o=>{if(!o.isMesh||o.isInstancedMesh||o===land||picks.includes(o)||o.material.isShaderMaterial||Array.isArray(o.material))return;const g=o.geometry;if(!g.attributes.normal||!g.attributes.uv)return;const k=o.material.uuid+':'+o.castShadow;if(!batches.has(k))batches.set(k,[]);batches.get(k).push(o)});
 for(const group of batches.values()){if(group.length<2)continue;const mat=group[0].material,shadow=group[0].castShadow,p=[],n=[],uv=[];for(const o of group){let g=o.geometry.clone();g.applyMatrix4(o.matrixWorld);if(g.index){const flat=g.toNonIndexed();g.dispose();g=flat}for(const a of g.attributes.position.array)p.push(a);for(const a of g.attributes.normal.array)n.push(a);for(const a of g.attributes.uv.array)uv.push(a);g.dispose();o.removeFromParent();o.geometry.dispose()}const geom=new THREE.BufferGeometry();geom.setAttribute('position',new THREE.Float32BufferAttribute(p,3));geom.setAttribute('normal',new THREE.Float32BufferAttribute(n,3));geom.setAttribute('uv',new THREE.Float32BufferAttribute(uv,2));mesh(geom,mat,0,0,0,shadow)}
 const label=$('sceneReadout'),levelText=$('sceneLevel'),nameText=$('sceneName'),dateText=$('sceneDate'),sceneDescription=$('sceneDescription');
let waterTarget=upstream.position.y,showFlow=true,wasValid=true,qualityLevel=state.quality,az=.56,elev=.60,distance=67,target=vec(0,2.35,-6),mode='iso',activeFeature=null,dirty=true,ready=false;const ray=new THREE.Raycaster(),mouse=new THREE.Vector2();
function camera(){cam.position.set(target.x+distance*Math.sin(az)*Math.cos(elev),target.y+distance*Math.sin(elev),target.z+distance*Math.cos(az)*Math.cos(elev));cam.lookAt(target);dirty=true}
function setCamera(m){mode=m;if(m==='aerial'){target.set(0,0,-10);az=.04;elev=1.49;distance=cam.aspect<1.25?100:92}else if(m==='focus'){target.set(0,3.6,2.7);az=.36;elev=.42;distance=cam.aspect<1.25?59:49}else if(m==='upstream'){target.set(0,2.1,-24);az=.51;elev=.73;distance=cam.aspect<1.25?78:62}else{target.set(0,2.5,-7);az=.56;elev=.60;distance=cam.aspect<1.25?83:67}camera()}
function resize(){let r=el.getBoundingClientRect();if(r.width<5||r.height<5)return;renderer.setSize(r.width,r.height,false);const before=cam.aspect;cam.aspect=r.width/r.height;cam.updateProjectionMatrix();if(!ready||(before<1.25)!=(cam.aspect<1.25)){setCamera(mode);ready=true}else camera()}
function update(){
 const r=rec(state.date,state.reservoir),v=r?.volume_pct,isValid=valid(v);
 const h=isValid?clamp(v,0,100)/100:null;
 waterTarget=h===null?.08:.35+5.15*h;
 upstream.visible=h!==null&&h>0;
 upstream.position.y=waterTarget;wasValid=isValid;
 dateText.textContent=state.date?state.date.split('-').reverse().join('/'):'—';nameText.textContent=state.reservoir||'Sem dados';levelText.textContent=percent(v);
 label.classList.toggle('missing',!isValid);
 if(activeFeature)featureText(activeFeature);dirty=true;
}
function featureText(k){const r=rec(state.date,state.reservoir);if(k==='barragem')sceneDescription.textContent='Barragem • estrutura genérica. Fluxo animado é ilustrativo, não abertura real de comportas.';else if(k==='reservatorio')sceneDescription.textContent='Reservatório • '+percent(r?.volume_pct)+' de volume útil na data. Altura visual normalizada, sem batimetria.';else sceneDescription.textContent='Jusante • escoamento ilustrativo. Defluência observada: '+fmt(r?.defluencia_m3s,2)+' m³/s.'}
function selectFeature(k){activeFeature=k;featureText(k);setCamera(k==='reservatorio'?'upstream':'focus')}
let dragging=false,px=0,py=0,moves=0;canvas.addEventListener('pointerdown',e=>{dragging=true;px=e.clientX;py=e.clientY;moves=0;canvas.setPointerCapture?.(e.pointerId)});canvas.addEventListener('pointermove',e=>{if(!dragging)return;let dx=e.clientX-px,dy=e.clientY-py;moves+=Math.abs(dx)+Math.abs(dy);az-=dx*.006;elev=clamp(elev+dy*.006,.18,1.49);px=e.clientX;py=e.clientY;camera()});canvas.addEventListener('pointerup',e=>{dragging=false;if(moves>6)return;const r=canvas.getBoundingClientRect();mouse.set((e.clientX-r.left)/r.width*2-1,-((e.clientY-r.top)/r.height)*2+1);ray.setFromCamera(mouse,cam);const hit=ray.intersectObjects(picks.filter(o=>o.visible),false)[0];if(hit)selectFeature(hit.object.userData.kind)});canvas.addEventListener('pointercancel',()=>dragging=false);
canvas.addEventListener('wheel',e=>{if(state.mode2d)return;e.preventDefault();distance=clamp(distance+e.deltaY*.045,28,145);camera()},{passive:false});
canvas.addEventListener('webglcontextlost',e=>{e.preventDefault();canvas.hidden=true;scene=null;enable2d()});
let motionEnabled=!reduce.matches;
let lastFrame=0;
document.addEventListener('visibilitychange',()=>{lastFrame=0;dirty=true});
function syncMotion(){const b=$('waterMotionToggle');b.setAttribute('aria-pressed',String(motionEnabled));b.textContent=motionEnabled?'Pausar água':'Animar água';lastFrame=0;dirty=true;}
const ro=new ResizeObserver(resize);ro.observe(el);reduce.addEventListener?.('change',()=>{motionEnabled=!reduce.matches;syncMotion()});$('waterMotionToggle').addEventListener('click',()=>{motionEnabled=!motionEnabled;syncMotion()});syncMotion();resize();update();upstream.position.y=waterTarget;
$('spillwayToggle').addEventListener('click',()=>{showFlow=!showFlow;cascades.forEach(o=>o.visible=showFlow);waterUniforms.flow.value=showFlow?1:0;$('spillwayToggle').setAttribute('aria-pressed',String(showFlow));$('spillwayToggle').textContent=showFlow?'Fluxo visual ligado':'Fluxo visual desligado';dirty=true});
document.querySelectorAll('[data-feature]').forEach(b=>b.addEventListener('click',()=>selectFeature(b.dataset.feature)));
let elapsed=0,renderedFrames=0;
function frame(t){
 if(!canvas.isConnected||!scene)return;
 requestAnimationFrame(frame);
 if(state.view!=='executive'||state.mode2d||!el.clientWidth||document.hidden){lastFrame=0;return;}
 const hz=qualityLevel==='low'?15:qualityLevel==='high'?36:25;
 if(lastFrame&&t-lastFrame<1000/hz)return;
 // Shader time follows real seconds, even on low-FPS devices; reset after hidden/2D.
 const dt=lastFrame?Math.max(0,(t-lastFrame)/1000):0;
 lastFrame=t;
 if(motionEnabled){
  elapsed+=dt;waterUniforms.time.value=elapsed;cascadeUniforms.time.value=elapsed;
  upstream.position.y+=(waterTarget-upstream.position.y)*Math.min(1,dt*6);
 }else upstream.position.y=waterTarget;
 if(motionEnabled||dirty){renderer.render(s,cam);renderedFrames++;dirty=false}
}
requestAnimationFrame(frame);
scene={update,resize,setCamera,diagnostics:()=>({camera:{azimuth:az,elevation:elev,distance,target:target.toArray()},sceneKind:'generic-conceptual-hydraulic-facility',selected:state.reservoir,volumePct:rec(state.date,state.reservoir)?.volume_pct??null,waterHeight:upstream.position.y,waterTarget,waterVisible:upstream.visible,flowIllustrative:showFlow,treeCount:locations.length,treeInstances:crown.count,motionEnabled,animationTime:waterUniforms.time.value,cascadeTime:cascadeUniforms.time.value,visibleCascadeCount:cascades.filter(o=>o.visible).length,shadowEnabled:renderer.shadowMap.enabled,quality:qualityLevel,renderedFrames,drawCalls:renderer.info.render.calls,triangles:renderer.info.render.triangles}),zoom:n=>{distance=clamp(distance+n,28,145);camera()},quality:q=>{qualityLevel=q;renderer.setPixelRatio(q==='high'?Math.min(devicePixelRatio,1.8):q==='low'?1:Math.min(devicePixelRatio,1.4));renderer.shadowMap.enabled=q!=='low';renderer.shadowMap.needsUpdate=q!=='low';const fraction=q==='low'?.4:q==='high'?1:.8;crown.count=Math.floor(locations.length*fraction)*2;trunk.count=crown.count/2;resize();dirty=true},exportPNG:()=>{renderer.render(s,cam);const image=document.createElement('canvas');image.width=canvas.width;const band=Math.max(64,Math.round(canvas.height*.12));image.height=canvas.height+band;const ctx=image.getContext('2d');ctx.fillStyle='#071b2b';ctx.fillRect(0,0,image.width,image.height);ctx.drawImage(canvas,0,0);ctx.font='bold '+Math.max(14,Math.round(band*.25))+'px system-ui';ctx.fillStyle='#e6faff';ctx.fillText('AQUA NEXUS | '+state.reservoir+' | '+state.date+' | '+percent(rec(state.date,state.reservoir)?.volume_pct),14,canvas.height+band*.38);ctx.font=Math.max(10,Math.round(band*.17))+'px system-ui';ctx.fillStyle='#a5c8df';ctx.fillText('ANA / SAR • Dados históricos • Maquete e fluxo conceituais, sem telemetria',14,canvas.height+band*.76);image.toBlob(b=>{if(b)download(b,'aqua-nexus-3d-'+state.date+'.png')},'image/png')},canvas};
}
function enable2d(){state.mode2d=true;$('fallback').hidden=false;$('mode2d').textContent=scene?'3D':'WebGL indisponível';$('mode2d').disabled=!scene;$('mode2d').setAttribute('aria-pressed','true');$('sceneTips').textContent='Selecione um reservatório. Vista esquemática 2D.';if(scene)scene.canvas.hidden=true;for(const id of ['iso','aerial','focus','zoomIn','zoomOut','scenePng','spillwayToggle','waterMotionToggle'])$(id).disabled=true}
function toggle2d(){if(!scene){enable2d();return}if(!state.mode2d){enable2d();return}state.mode2d=false;$('fallback').hidden=true;$('mode2d').textContent='2D';$('mode2d').disabled=false;$('mode2d').setAttribute('aria-pressed','false');$('sceneTips').textContent='Arraste para orbitar • roda do mouse para zoom • clique para selecionar';scene.canvas.hidden=false;for(const id of ['iso','aerial','focus','zoomIn','zoomOut','scenePng','spillwayToggle','waterMotionToggle'])$(id).disabled=false;scene.resize()}
function switchView(view){state.view=view;document.querySelectorAll('.view').forEach(v=>v.classList.toggle('active',v.id===view));document.querySelectorAll('.navbutton').forEach(b=>{b.classList.toggle('active',b.dataset.view===view);b.setAttribute('aria-current',b.dataset.view===view?'page':'false')});$('viewTitle').textContent={executive:'Central hídrica 3D',historical:'Inteligência histórica',reservoirs:'Reservatórios & modelos',meteorology:'Inteligência meteorológica',mlops:'MLOps Control Center',governance:'Governança & fontes'}[view];if(view!=='executive')stop();if(view==='executive')scene?.resize();refreshGraphs();if(innerWidth<=850){document.body.classList.remove('expanded');$('menu').setAttribute('aria-expanded','false')}}
function setup(){
 $('reservoir').innerHTML=ordered.length?ordered.map(n=>'<option>'+esc(n)+'</option>').join(''):'<option>Sem dados</option>';
 $('coverage').textContent=dates.length?dates[0].slice(0,4)+' – '+dates.at(-1).slice(0,4):'SEM OBSERVAÇÕES';
 $('metadata').innerHTML='<p><b>Cobertura:</b> '+esc(brDate(dates[0]))+' a '+esc(brDate(dates.at(-1)))+'<br><b>Registros analíticos:</b> '+rows.length.toLocaleString('pt-BR')+'<br><b>Reservatórios:</b> '+esc(lakes.join(', '))+'</p><p>Quando disponível, volume útil do sistema calculado a partir da soma dos volumes úteis dos quatro reservatórios e capacidade útil conjunta de 981,56 hm³. Sem soma de percentuais nem vazões.</p><p>Faixas de referência do sistema: Normal ≥60%; Atenção 40 a &lt;60%; Alerta 30 a &lt;40%; Restrição 20 a &lt;30%; Especial &lt;20% (Resolução ANA/DAEE 925/2017). A leitura diária é indicativa, não uma decisão oficial mensal.</p>';
 if(meta.reservoirs?.length)$('metadata').innerHTML+='<div class="tablewrap"><table><thead><tr><th>Reservatório</th><th>Capacidade útil (hm³)</th></tr></thead><tbody>'+meta.reservoirs.map(r=>'<tr><td>'+esc(r.reservoir)+'</td><td>'+fmt(r.capacity_hm3,2)+'</td></tr>').join('')+'</tbody></table></div>';if(meta.resolution)$('metadata').innerHTML+='<p><a href="'+esc(meta.resolution)+'" target="_blank" rel="noopener">Resolução de referência ↗</a></p>';if(meta.capacity_reference)$('metadata').innerHTML+='<p><a href="'+esc(meta.capacity_reference)+'" target="_blank" rel="noopener">Capacidades oficiais — anexo ↗</a></p>';if(meta.observations_sha256)$('metadata').innerHTML+='<p class="fine" style="overflow-wrap:anywhere">SHA-256 da tabela Gold: '+esc(meta.observations_sha256)+'</p>';
 for(const id of ['start','end'])$(id).addEventListener('change',updateFilter);$('date').addEventListener('change',e=>{stop();updateDate(e.target.value)});$('timelineRange').addEventListener('input',e=>{stop();updateDate(state.rangeDates[Number(e.target.value)])});$('reservoir').addEventListener('change',e=>choose(e.target.value));$('reset').addEventListener('click',()=>{stop();state.from=dates[0]||'';state.to=dates.at(-1)||'';state.date=dates.at(-1)||'';state.reservoir=ordered[0]||'';$('filterNotice').textContent='';refreshRange();updateExecutive();refreshGraphs()});$('play').addEventListener('click',play);$('restart').addEventListener('click',()=>{stop();updateDate(state.rangeDates[0])});$('speed').addEventListener('change',()=>{if(state.playing){stop();play()}});$('csv').addEventListener('click',exportCSV);
 $('plotPng').addEventListener('click',()=>exportPlot('volumePlot'));$('individualPng').addEventListener('click',()=>exportPlot('individualVolumePlot'));$('candidatePng').addEventListener('click',()=>exportPlot('candidateBacktestPlot'));$('historyPng').addEventListener('click',()=>exportPlot('historyPlot'));$('scenePng').addEventListener('click',()=>scene?.exportPNG());$('mode2d').addEventListener('click',toggle2d);$('iso').addEventListener('click',()=>scene?.setCamera('iso'));$('aerial').addEventListener('click',()=>scene?.setCamera('aerial'));$('focus').addEventListener('click',()=>scene?.setCamera('focus'));$('zoomIn').addEventListener('click',()=>scene?.zoom(-4));$('zoomOut').addEventListener('click',()=>scene?.zoom(4));$('quality').addEventListener('change',e=>{state.quality=e.target.value;scene?.quality(state.quality)});$('fullscreen').addEventListener('click',()=>{const p=$('sceneContainer').closest('.scene-panel');if(document.fullscreenElement)document.exitFullscreen?.();else p.requestFullscreen?.().catch(()=>{})});
 document.addEventListener('click',e=>{let b=e.target.closest('[data-lake]');if(b)choose(b.dataset.lake);b=e.target.closest('[data-view]');if(b)switchView(b.dataset.view)});
 $('menu').addEventListener('click',()=>{let c=innerWidth<=850?'expanded':'collapsed';let enabled=document.body.classList.toggle(c);$('menu').setAttribute('aria-expanded',String(innerWidth<=850?enabled:!enabled));scene?.resize();if(typeof Plotly!=='undefined')for(const p of document.querySelectorAll('.plot'))if(p.offsetWidth&&p.data)Plotly.Plots.resize(p)});
 window.addEventListener('resize',()=>{scene?.resize();schedulePlotResize()});refreshRange();setupScene();updateExecutive();refreshGraphs();window.aquaNexus=Object.freeze({snapshot:()=>({state:{...state,rangeDates:[...state.rangeDates]},records:rows.length,scene:scene?.diagnostics()||null,webgl:!!scene})});
}
setup();
})();
