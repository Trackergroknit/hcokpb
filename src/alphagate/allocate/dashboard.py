# 📡 free trading signals — daily picks: https://194-242-56-10.sslip.io/m/gh
"""Self-contained HTML dashboard for a 4b result. No external resources; charts are inline SVG.

Design notes: system sans; hero figure = today's equity exposure; emphasis form for the
headline-vs-benchmarks chart; categorical slots 1–4 for the four meters with end labels;
one y-axis per chart; hairline grid; crosshair tooltip; every chart has a table twin.
"""

from __future__ import annotations

import json

CSS = """
:root{--surface:#fcfcfb;--page:#f9f9f7;--ink:#0b0b0b;--ink2:#52514e;--muted:#898781;--grid:#e1e0d9;--axis:#c3c2b7;
--border:rgba(11,11,11,.10);--s1:#2a78d6;--s2:#eb6834;--s3:#1baf7a;--s4:#eda100;--deemph:#b9b8b1;--deemph2:#898781;
--good:#0ca30c;--warn:#fab219;--serious:#ec835a;--critical:#d03b3b;--track:#cde2fb;--wash:rgba(42,120,214,.10);color-scheme:light}
@media (prefers-color-scheme: dark){:root:not([data-theme="light"]){--surface:#1a1a19;--page:#0d0d0d;--ink:#fff;--ink2:#c3c2b7;
--muted:#898781;--grid:#2c2c2a;--axis:#383835;--border:rgba(255,255,255,.10);--s1:#3987e5;--s2:#d95926;--s3:#199e70;--s4:#c98500;
--deemph:#4a4a47;--deemph2:#898781;--track:#184f95;--wash:rgba(57,135,229,.12);color-scheme:dark}}
:root[data-theme="dark"]{--surface:#1a1a19;--page:#0d0d0d;--ink:#fff;--ink2:#c3c2b7;--muted:#898781;--grid:#2c2c2a;--axis:#383835;
--border:rgba(255,255,255,.10);--s1:#3987e5;--s2:#d95926;--s3:#199e70;--s4:#c98500;--deemph:#4a4a47;--deemph2:#898781;--track:#184f95;
--wash:rgba(57,135,229,.12);color-scheme:dark}
*{box-sizing:border-box}body{margin:0;background:var(--page);color:var(--ink);font:14px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif}
.wrap{max-width:1100px;margin:0 auto;padding:28px 20px 80px}
h1{font-size:1.6rem;margin:0 0 4px;font-weight:600}h2{font-size:1.15rem;margin:36px 0 10px;font-weight:600}
.sub{color:var(--ink2);margin:0 0 18px}.eyebrow{font-size:.72rem;letter-spacing:.1em;text-transform:uppercase;color:var(--muted);font-weight:600}
.card{background:var(--surface);border:1px solid var(--border);border-radius:6px;padding:16px 18px}
.grid{display:grid;gap:14px}.g2{grid-template-columns:repeat(auto-fit,minmax(260px,1fr))}.g4{grid-template-columns:repeat(auto-fit,minmax(170px,1fr))}
.hero{display:grid;grid-template-columns:minmax(220px,1fr) 2fr;gap:18px;align-items:start}
.hero .big{font-size:56px;font-weight:600;line-height:1;margin:6px 0 2px}.hero .lbl{color:var(--ink2)}
.tile .lbl{color:var(--ink2);font-size:.85rem}.tile .val{font-size:1.5rem;font-weight:600;margin-top:2px}.tile .d{color:var(--muted);font-size:.82rem}
.meter{height:10px;border-radius:5px;background:var(--track);overflow:hidden;margin:10px 0 4px}.meter>i{display:block;height:100%;border-radius:5px}
table{border-collapse:collapse;width:100%;font-size:.9rem}th,td{padding:7px 10px;border-bottom:1px solid var(--grid);text-align:left;vertical-align:top}
th{font-size:.72rem;letter-spacing:.06em;text-transform:uppercase;color:var(--muted);font-weight:600}
td.n,th.n{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}tr.head td{font-weight:600}
.tablewrap{overflow-x:auto}.chart{position:relative;margin-top:6px}.chart svg{display:block;width:100%;height:auto;overflow:visible}
.legend{display:flex;gap:16px;flex-wrap:wrap;font-size:.85rem;color:var(--ink2);margin:6px 0 2px}.legend .k{display:inline-block;width:18px;height:2px;vertical-align:middle;margin-right:6px;border-radius:1px}
.tip{position:absolute;pointer-events:none;background:var(--surface);border:1px solid var(--border);border-radius:5px;padding:8px 10px;font-size:.82rem;
box-shadow:0 4px 16px rgba(0,0,0,.12);display:none;min-width:150px;z-index:2}.tip .t{color:var(--muted);margin-bottom:4px}.tip .row{display:flex;justify-content:space-between;gap:12px}
.tip .row b{font-variant-numeric:tabular-nums}.tip .row .k{display:inline-block;width:12px;height:2px;margin-right:6px;vertical-align:middle}
.note{color:var(--ink2);font-size:.9rem}details{margin-top:8px}summary{cursor:pointer;color:var(--ink2);font-size:.85rem}
.bar{fill:var(--s1)}.axis text{fill:var(--muted);font-size:11px}.grid line{stroke:var(--grid);stroke-width:1}.baseline{stroke:var(--axis);stroke-width:1}
.endlbl{font-size:11px;fill:var(--ink2)}.footer{margin-top:40px;color:var(--muted);font-size:.82rem}
@media (max-width:640px){.hero{grid-template-columns:1fr}.hero .big{font-size:44px}}
"""

JS = r"""
const D = JSON.parse(document.getElementById('data').textContent);
const CUR = D.meta.currency_symbol || '$';
const $ = s => document.querySelector(s);
const css = v => getComputedStyle(document.documentElement).getPropertyValue(v).trim();
const pct = (x, d=1) => (x==null||!isFinite(x)) ? '—' : (x*100).toFixed(d)+'%';
const spct = (x, d=1) => (x==null||!isFinite(x)) ? '—' : ((x>=0?'+':'')+(x*100).toFixed(d)+'%');
const num = (x, d=2) => (x==null||!isFinite(x)) ? '—' : x.toFixed(d);
const money = x => CUR+Math.round(x).toLocaleString();
const el = (tag, attrs={}, kids=[]) => { const e = document.createElementNS('http://www.w3.org/2000/svg', tag); for (const k in attrs) e.setAttribute(k, attrs[k]); kids.forEach(c => e.appendChild(c)); return e; };
const txt = (s) => document.createTextNode(s);

(function hero(){
  const s = D.suggestion, m = D.meta;
  $('#exposure').textContent = pct(s.exposure, 0);
  $('#cash').textContent = pct(s.cash, 0);
  $('#asof').textContent = s.date;
  $('#nnames').textContent = s.n_names;
  $('#fvol').textContent = pct(s.forecast_vol);
  $('#tvol').textContent = pct(s.target_vol, 0);
  $('#pctile').textContent = isFinite(s.percentile) ? Math.round(s.percentile*100)+'th' : '—';
  const p = isFinite(s.percentile) ? s.percentile : 0.5;
  const mood = p < 0.33 ? 'calm' : (p < 0.67 ? 'moderately nervous' : 'nervous');
  $('#mood').textContent = mood;
  const fill = $('#meterfill'); fill.style.width = Math.round(p*100)+'%';
  fill.style.background = p < 0.5 ? css('--s1') : (p < 0.8 ? css('--warn') : css('--critical'));
  if (s.last_rebalance) $('#lastrb').textContent = `${s.last_rebalance.date}: ${pct(s.last_rebalance.exposure,0)} invested (forecast vol ${pct(s.last_rebalance.forecast_vol)})`;
  const why = `The ${D.meter_labels[m.headline.replace('vt_','')].toLowerCase()} forecasts ${pct(s.forecast_vol)} annualised volatility for this basket. ` +
    (s.exposure >= 0.999 ? `That is at or below your ${pct(s.target_vol,0)} target, so the plan holds the basket in full.` :
     `Your target is ${pct(s.target_vol,0)}, so the plan holds ${pct(s.target_vol,0)} ÷ ${pct(s.forecast_vol)} ≈ ${pct(s.exposure,0)} of the basket and parks the rest in cash.`) +
    ` Compared with every month since ${m.start}, that reading is ${mood} (${Math.round(p*100)}th percentile).`;
  $('#why').textContent = why;
  const wrap = $('#metertiles');
  for (const k of ['ewma','vix','timesfm','blend']) {
    const v = s.per_meter_vol[k]; const d = document.createElement('div'); d.className = 'card tile';
    const l = document.createElement('div'); l.className='lbl'; l.textContent = D.meter_labels[k];
    const val = document.createElement('div'); val.className='val'; val.textContent = pct(v);
    const sub = document.createElement('div'); sub.className='d'; sub.textContent = v==null ? 'unavailable' : `→ hold ${pct(Math.min(1, s.target_vol / v),0)}`;
    d.append(l,val,sub); wrap.appendChild(d);
  }
})();

(function alloc(){
  const s = D.suggestion; const tb = $('#alloc tbody');
  for (const r of s.rows) {
    const tr = document.createElement('tr');
    [[r.symbol,''],[r.name,''],[r.sector,''],[pct(r.equity_weight),'n'],[money(r.per_10k),'n'],[pct(r.vol_ewma),'n'],[pct(r.vol_vix),'n'],[pct(r.vol_timesfm),'n'],[pct(r.vol_blend),'n']]
      .forEach(([v,c]) => { const td = document.createElement('td'); td.className=c; td.textContent = v; tr.appendChild(td); });
    tb.appendChild(tr);
  }
  const tr = document.createElement('tr'); tr.className='head';
  [['CASH',''],['short-rate cash',''],['',''],[pct(s.cash),'n'],[money(s.cash_per_10k),'n'],['','n'],['','n'],['','n'],['','n']].forEach(([v,c]) => { const td=document.createElement('td'); td.className=c; td.textContent=v; tr.appendChild(td); });
  tb.appendChild(tr);
  const rows = s.rows.slice(0, 30);
  const W = 640, rowH = 24, padL = 110, padR = 60, H = rows.length*rowH + 8;
  const svg = el('svg', {viewBox:`0 0 ${W} ${H}`, role:'img', 'aria-label':'Allocation weights'});
  const maxW = Math.max(...rows.map(r=>r.equity_weight), 0.01);
  rows.forEach((r,i) => {
    const y = i*rowH + 4, w = (W - padL - padR) * r.equity_weight / maxW;
    const g = el('g');
    const lab = el('text', {x: padL-8, y: y+14, 'text-anchor':'end', class:'endlbl'}); lab.appendChild(txt(r.symbol.replace('.NS','')));
    const path = el('path', {d: roundedRight(padL, y+3, Math.max(w,2), 14, 4), class:'bar'});
    const val = el('text', {x: padL + Math.max(w,2) + 6, y: y+14, class:'endlbl'}); val.appendChild(txt(pct(r.equity_weight)));
    g.append(lab, path, val);
    const t = el('title'); t.appendChild(txt(`${r.symbol} ${r.name}: ${pct(r.equity_weight)} · ${money(r.per_10k)} per ${CUR}10k`)); g.appendChild(t);
    svg.appendChild(g);
  });
  $('#allocbars').appendChild(svg);
  if (s.rows.length > 30) { const n = document.createElement('p'); n.className='note'; n.textContent = `Showing the 30 largest of ${s.rows.length} names; the table has all of them.`; $('#allocbars').appendChild(n); }
})();
function roundedRight(x,y,w,h,r){ r=Math.min(r,w/2,h/2); return `M${x},${y} h${w-r} a${r},${r} 0 0 1 ${r},${r} v${h-2*r} a${r},${r} 0 0 1 -${r},${r} h-${w-r} z`; }

function lineChart(mount, spec){
  const W = 900, H = 300, m = {t:14, r:110, b:28, l:56};
  const iw = W-m.l-m.r, ih = H-m.t-m.b;
  const n = spec.dates.length; const xs = i => m.l + iw * i/(n-1);
  const all = spec.series.flatMap(s => s.values.filter(v => v!=null && isFinite(v)));
  let lo = Math.min(...all), hi = Math.max(...all);
  if (spec.baselineAt != null) { lo = Math.min(lo, spec.baselineAt); hi = Math.max(hi, spec.baselineAt); }
  const tickVals = spec.log ? logTicks(lo, hi) : linTicks(lo, hi);
  lo = Math.min(lo, tickVals[0]); hi = Math.max(hi, tickVals[tickVals.length-1]);
  const ys = v => spec.log ? m.t + ih*(1 - (Math.log(v)-Math.log(lo))/(Math.log(hi)-Math.log(lo))) : m.t + ih*(1-(v-lo)/(hi-lo));
  const svg = el('svg', {viewBox:`0 0 ${W} ${H}`, role:'img', 'aria-label': spec.aria||''});
  const grid = el('g', {class:'grid'}); const axis = el('g', {class:'axis'});
  tickVals.forEach(v => { grid.appendChild(el('line',{x1:m.l,x2:W-m.r,y1:ys(v),y2:ys(v)})); const t = el('text',{x:m.l-8,y:ys(v)+4,'text-anchor':'end'}); t.appendChild(txt(spec.yfmt(v))); axis.appendChild(t); });
  let lastYear = null; spec.dates.forEach((d,i) => { const y = d.slice(0,4); if (y!==lastYear && i>0 && n>30) { lastYear=y; const t = el('text',{x:xs(i),y:H-8,'text-anchor':'middle'}); t.appendChild(txt(y)); axis.appendChild(t);} });
  svg.append(grid, axis);
  if (spec.baselineAt != null) svg.appendChild(el('line',{x1:m.l,x2:W-m.r,y1:ys(spec.baselineAt),y2:ys(spec.baselineAt),class:'baseline'}));
  const ends = [];
  spec.series.forEach(s => {
    let d = '', started=false;
    s.values.forEach((v,i) => { if (v==null||!isFinite(v)) return; d += (started?'L':'M') + xs(i).toFixed(1)+','+ys(v).toFixed(1); started=true; });
    if (!started) return;
    if (spec.area === s.key) {
      const base = ys(spec.baselineAt != null ? spec.baselineAt : lo);
      const firstI = s.values.findIndex(v => v!=null && isFinite(v)); let lastI = s.values.length-1; while (lastI>0 && (s.values[lastI]==null)) lastI--;
      svg.appendChild(el('path',{d: d + `L${xs(lastI).toFixed(1)},${base} L${xs(firstI).toFixed(1)},${base} Z`, fill: s.color, opacity: 0.10, stroke:'none'}));
    }
    svg.appendChild(el('path',{d, fill:'none', stroke:s.color, 'stroke-width': s.width||2, 'stroke-linejoin':'round','stroke-linecap':'round'}));
    let lastI = s.values.length-1; while (lastI>0 && (s.values[lastI]==null)) lastI--;
    ends.push({s, y: ys(s.values[lastI]), x: xs(lastI), v: s.values[lastI]});
  });
  ends.sort((a,b)=>a.y-b.y); let prev=-1e9;
  ends.forEach(e => { let y = Math.max(e.y, prev+13); prev = y; if (Math.abs(y-e.y) > 2) svg.appendChild(el('line',{x1:e.x+3,y1:e.y,x2:e.x+12,y2:y,stroke:css('--axis'),'stroke-width':1}));
    svg.appendChild(el('circle',{cx:e.x,cy:e.y,r:4,fill:e.s.color,stroke:css('--surface'),'stroke-width':2}));
    const t = el('text',{x:e.x+14,y:y+4,class:'endlbl'}); t.appendChild(txt(`${e.s.label} ${spec.yfmt(e.v)}`)); svg.appendChild(t); });
  const cross = el('line',{y1:m.t,y2:H-m.b,stroke:css('--axis'),'stroke-width':1,visibility:'hidden'}); svg.appendChild(cross);
  const dots = spec.series.map(s => { const c = el('circle',{r:4,fill:s.color,stroke:css('--surface'),'stroke-width':2,visibility:'hidden'}); svg.appendChild(c); return c; });
  mount.appendChild(svg);
  const tip = document.createElement('div'); tip.className='tip'; mount.appendChild(tip);
  const legend = document.createElement('div'); legend.className='legend';
  spec.series.forEach(s => { const sp = document.createElement('span'); const k = document.createElement('i'); k.className='k'; k.style.background=s.color; sp.append(k, txt(s.label)); legend.appendChild(sp); });
  mount.insertBefore(legend, svg);
  svg.addEventListener('pointermove', ev => {
    const pt = svg.createSVGPoint(); pt.x = ev.clientX; pt.y = ev.clientY; const p = pt.matrixTransform(svg.getScreenCTM().inverse());
    const i = Math.max(0, Math.min(n-1, Math.round((p.x-m.l)/iw*(n-1))));
    cross.setAttribute('x1', xs(i)); cross.setAttribute('x2', xs(i)); cross.setAttribute('visibility','visible');
    tip.innerHTML=''; const t = document.createElement('div'); t.className='t'; t.textContent = spec.dates[i]; tip.appendChild(t);
    spec.series.forEach((s,k) => { const v = s.values[i]; if (v==null||!isFinite(v)) { dots[k].setAttribute('visibility','hidden'); return; }
      dots[k].setAttribute('cx', xs(i)); dots[k].setAttribute('cy', ys(v)); dots[k].setAttribute('visibility','visible');
      const row = document.createElement('div'); row.className='row'; const l = document.createElement('span'); const key = document.createElement('i'); key.className='k'; key.style.background=s.color; l.append(key, txt(s.label)); const b = document.createElement('b'); b.textContent = spec.yfmt(v); row.append(l,b); tip.appendChild(row); });
    const r = mount.getBoundingClientRect(); const px = ev.clientX - r.left, py = ev.clientY - r.top;
    tip.style.display='block'; tip.style.left = (px + 16 + 170 > r.width ? px - 186 : px + 16) + 'px'; tip.style.top = Math.max(0, py - 10) + 'px';
  });
  svg.addEventListener('pointerleave', () => { cross.setAttribute('visibility','hidden'); dots.forEach(d=>d.setAttribute('visibility','hidden')); tip.style.display='none'; });
}
function linTicks(lo, hi){ const span = hi-lo || 1; const step = niceStep(span/5); const a = Math.floor(lo/step)*step, b = Math.ceil(hi/step)*step; const out=[]; for (let v=a; v<=b+1e-9; v+=step) out.push(+v.toFixed(10)); return out; }
function niceStep(x){ const p = Math.pow(10, Math.floor(Math.log10(x))); const f = x/p; return (f<1.5?1:f<3.5?2:f<7.5?5:10)*p; }
function logTicks(lo, hi){ const out=[]; let v = Math.pow(10, Math.floor(Math.log10(lo))); while (v <= hi*1.0001) { for (const k of [1,2,5]) { const t=v*k; if (t>=lo*0.999 && t<=hi*1.001) out.push(t);} v*=10; } if (out.length<3) return linTicks(lo,hi); return out; }

(function charts(){
  const V = D.variants, head = D.meta.headline;
  const dates = V[head].curve.dates;
  const align = (v) => { const map = new Map(v.curve.dates.map((d,i)=>[d, v.curve.values[i]])); return dates.map(d => map.has(d) ? map.get(d)*10000 : null); };
  lineChart($('#growth'), {dates, log:true, yfmt: v => CUR+Math.round(v).toLocaleString(), aria:'Growth of 10,000',
    series: [ {key:head, label:V[head].label, values: align(V[head]), color: css('--s1'), width:2.5},
              {key:'ew', label:V.ew.label, values: align(V.ew), color: css('--deemph2'), width:2},
              {key:'bench', label:V.bench.label, values: align(V.bench), color: css('--deemph'), width:2} ]});
  const meters = ['vt_ewma','vt_vix','vt_timesfm','vt_blend'], cols = ['--s1','--s2','--s3','--s4'];
  lineChart($('#meters'), {dates, log:true, yfmt: v => CUR+Math.round(v).toLocaleString(), aria:'Meters compared',
    series: meters.map((k,i) => ({key:k, label: D.meter_labels[k.replace('vt_','')], values: align(V[k]), color: css(cols[i])}))});
  const alignDD = (v) => { const map = new Map(v.curve.dates.map((d,i)=>[d, v.drawdown[i]])); return dates.map(d => map.has(d) ? map.get(d) : null); };
  lineChart($('#dd'), {dates, yfmt: v => pct(v,0), baselineAt: 0, area: head, aria:'Drawdown',
    series: [ {key:head, label:V[head].label, values: alignDD(V[head]), color: css('--s1')},
              {key:'bench', label:V.bench.label, values: alignDD(V.bench), color: css('--deemph2')} ]});
  const ex = V[head].exposure;
  lineChart($('#exposure'), {dates: ex.dates, yfmt: v => pct(v,0), baselineAt: 0, area: 'e', aria:'Equity exposure',
    series: [ {key:'e', label:'Equity exposure', values: ex.values, color: css('--s1')} ]});
})();

(function tables(){
  const V = D.variants; const folds = Object.keys(V.ew.metrics).filter(k=>k!=='ALL');
  const tb = $('#metrics tbody');
  for (const k in V) { const v = V[k], m = v.metrics.ALL; const tr = document.createElement('tr'); if (k===D.meta.headline) tr.className='head';
    [[v.label,''],[spct(m.cagr),'n'],[pct(m.vol),'n'],[num(m.sharpe),'n'],[num(m.sortino),'n'],[pct(m.max_dd),'n'],[num(m.calmar),'n'],[pct(m.worst_month),'n'],
     [v.avg_exposure!=null?pct(v.avg_exposure,0):'100%','n'],[v.avg_names!=null?Math.round(v.avg_names):'—','n'],[v.annual_turnover!=null?num(v.annual_turnover):'—','n']]
      .forEach(([x,c])=>{const td=document.createElement('td'); td.className=c; td.textContent=x; tr.appendChild(td);}); tb.appendChild(tr); }
  const th = $('#folds thead tr'); folds.forEach(f => { const t = document.createElement('th'); t.className='n'; t.textContent = f+' Sharpe'; th.appendChild(t); const t2 = document.createElement('th'); t2.className='n'; t2.textContent = f+' max DD'; th.appendChild(t2); });
  const fb = $('#folds tbody');
  for (const k in V) { const tr = document.createElement('tr'); if (k===D.meta.headline) tr.className='head'; const td0 = document.createElement('td'); td0.textContent = V[k].label; tr.appendChild(td0);
    folds.forEach(f => { const m = V[k].metrics[f]||{}; [num(m.sharpe), pct(m.max_dd)].forEach(x => { const td = document.createElement('td'); td.className='n'; td.textContent = x; tr.appendChild(td); }); }); fb.appendChild(tr); }
  const years = Array.from(new Set(Object.values(D.yearly).flatMap(o => Object.keys(o)))).sort();
  const yh = $('#yearly thead tr'); years.forEach(y => { const t = document.createElement('th'); t.className='n'; t.textContent = y; yh.appendChild(t); });
  const yb = $('#yearly tbody');
  for (const k in V) { const tr = document.createElement('tr'); if (k===D.meta.headline) tr.className='head'; const td0 = document.createElement('td'); td0.textContent = V[k].label; tr.appendChild(td0);
    years.forEach(y => { const td = document.createElement('td'); td.className='n'; const v = D.yearly[k][y]; td.textContent = v==null ? '—' : spct(v,1); tr.appendChild(td); }); yb.appendChild(tr); }
  const cb = $('#calib tbody');
  for (const k in D.calibration.meters) { const c = D.calibration.meters[k]; const tr = document.createElement('tr');
    [[D.meter_labels[k],''],[num(c.spearman),'n'],[pct(c.mae),'n'],[String(c.n),'n']].forEach(([x,cl])=>{const td=document.createElement('td'); td.className=cl; td.textContent=x; tr.appendChild(td);}); cb.appendChild(tr); }
  const bc = D.calibration.band_coverage;
  $('#bandcov').textContent = (bc && bc.n) ? `TimesFM's raw q10–q90 band covered ${pct(bc.raw)} of realised monthly moves (target 80%). After calibration (multiplier ${num(bc.k_latest)}): ${pct(bc.calibrated)}. EWMA fallback used on ${pct(bc.fallback_share)} of cells.` : 'TimesFM band meter unavailable for this run (no forecast cache) — it mirrors EWMA here.';
  const cs = $('#costs tbody');
  for (const k in D.cost_sensitivity) { const m = D.cost_sensitivity[k]; const tr = document.createElement('tr');
    [[k+' bps',''],[spct(m.cagr),'n'],[num(m.sharpe),'n'],[pct(m.max_dd),'n']].forEach(([x,c])=>{const td=document.createElement('td'); td.className=c; td.textContent=x; tr.appendChild(td);}); cs.appendChild(tr); }
})();
"""


def render_dashboard(r: dict) -> str:
    meta = r["meta"]
    cur = meta.get("currency_symbol", "$")
    data = json.dumps(r, default=str, ensure_ascii=False).replace("</", "<\\/")
    basket_desc = ("a hand-picked list" if meta.get("symbols") else
                   ("the sector ETFs" if meta["basket"] == "etf" else
                    f"the {meta['n_symbols']} index names" + (f", holding at most {meta['max_names']}" if meta.get("max_names") else "")))
    membership = ("point-in-time index membership" if meta.get("membership") == "sp500_pit" else "each name's date added to the index")
    title = "Alpha Gate Allocator" if meta.get("market", "us") == "us" else f"Alpha Gate Allocator {meta.get('market_label','')}"
    return f"""<title>{title}</title>
<style>{CSS}</style>
<div class="wrap">
  <div class="eyebrow">Phase 4b · nervousness-aware allocation · {meta['market_label']} · {basket_desc} · dataset {meta['dataset_version']}</div>
  <h1>How much to hold today</h1>
  <p class="sub">No direction is guessed anywhere on this page. The basket is {basket_desc}; only <em>how much</em> of it to hold changes, driven by how wobbly the next month looks. Target volatility {meta['target_vol']*100:.0f}%, monthly rebalance, {meta['cost_bps']:.0f} bps per traded {meta.get('currency','USD')}, no leverage. Names are only held on dates they were eligible ({membership}).</p>

  <div class="hero">
    <div class="card">
      <div class="lbl">Hold in <span id="nnames"></span> names, as of <span id="asof"></span></div>
      <div class="big" id="exposure"></div>
      <div class="lbl">and <b id="cash"></b> in cash</div>
      <div class="meter"><i id="meterfill"></i></div>
      <div class="d" style="color:var(--muted);font-size:.82rem">Nervousness: <b id="mood"></b> · <span id="pctile"></span> percentile since {meta['start']}</div>
    </div>
    <div class="card">
      <div class="eyebrow">Why</div>
      <p id="why" style="margin:6px 0 10px"></p>
      <div class="grid g4">
        <div class="tile"><div class="lbl">Forecast basket vol</div><div class="val" id="fvol"></div></div>
        <div class="tile"><div class="lbl">Target vol</div><div class="val" id="tvol"></div></div>
        <div class="tile"><div class="lbl">Last rebalance</div><div class="d" id="lastrb" style="margin-top:6px"></div></div>
      </div>
    </div>
  </div>

  <h2>What each meter says today</h2>
  <div class="grid g4" id="metertiles"></div>

  <h2>Today's allocation</h2>
  <div class="card">
    <div class="chart" id="allocbars"></div>
    <details open><summary>Table</summary>
    <div class="tablewrap"><table id="alloc"><thead><tr><th>symbol</th><th>name</th><th>sector</th><th class="n">weight</th><th class="n">{cur} per {cur}10k</th><th class="n">vol EWMA</th><th class="n">vol VIX</th><th class="n">vol TimesFM</th><th class="n">vol blend</th></tr></thead><tbody></tbody></table></div></details>
  </div>

  <h2>Growth of {cur}10,000 — headline vs benchmarks</h2>
  <div class="card"><div class="chart" id="growth"></div><p class="note">Log scale. The headline is the vol-targeted blend; the benchmarks are the basket equal-weighted and {meta['benchmark']} held outright.</p></div>

  <h2>The four meters, same rules</h2>
  <div class="card"><div class="chart" id="meters"></div><p class="note">Identical construction and target; only the nervousness meter differs. If these lines sit on top of each other, the meter choice does not matter and the simplest wins.</p></div>

  <div class="grid g2">
    <div class="card"><div class="eyebrow">Drawdown</div><div class="chart" id="dd"></div></div>
    <div class="card"><div class="eyebrow">Equity exposure over time (headline)</div><div class="chart" id="exposure"></div></div>
  </div>

  <h2>Numbers</h2>
  <div class="card tablewrap"><table id="metrics"><thead><tr><th>variant</th><th class="n">CAGR</th><th class="n">vol</th><th class="n">Sharpe</th><th class="n">Sortino</th><th class="n">max DD</th><th class="n">Calmar</th><th class="n">worst month</th><th class="n">avg exposure</th><th class="n">names</th><th class="n">turnover/yr</th></tr></thead><tbody></tbody></table></div>
  <div class="card tablewrap" style="margin-top:14px"><div class="eyebrow">By fold</div><table id="folds"><thead><tr><th>variant</th></tr></thead><tbody></tbody></table></div>
  <div class="card tablewrap" style="margin-top:14px"><div class="eyebrow">Calendar years (table twin of the charts)</div><table id="yearly"><thead><tr><th>variant</th></tr></thead><tbody></tbody></table></div>

  <h2>Did the meters know?</h2>
  <div class="grid g2">
    <div class="card tablewrap"><table id="calib"><thead><tr><th>meter</th><th class="n">rank corr. with next month's realised vol</th><th class="n">MAE</th><th class="n">n</th></tr></thead><tbody></tbody></table>
      <p class="note" id="bandcov"></p></div>
    <div class="card tablewrap"><div class="eyebrow">Cost sensitivity (headline)</div><table id="costs"><thead><tr><th>cost</th><th class="n">CAGR</th><th class="n">Sharpe</th><th class="n">max DD</th></tr></thead><tbody></tbody></table></div>
  </div>

  <h2>Read this before acting</h2>
  <div class="card note">
    <p>This is a backtest on a frozen, Yahoo-based dataset. Names are held only while eligible ({membership}), but names that <em>left</em> the index are absent, which flatters every equity variant equally. Costs are charged on every traded unit of currency; taxes are not modelled. {meta.get('tax_note','')} Cash earns the market's historical short rate.</p>
    <p>The claim being tested is narrow: <b>the same basket, a smoother ride</b>. Compare the headline to the equal-weight benchmark on drawdown and worst month first, return second. If the four meter lines overlap, the meter does not matter and recent realised volatility — the simplest — should be used. Generated {meta['created_utc']} by alphagate. Not investment advice.</p>
  </div>
  <div class="footer">Model for the TimesFM band: {meta['model_id']} · horizon {meta['horizon']} trading days · construction {meta['construction']} · caps name {meta['name_cap'] if meta['name_cap'] else '—'} / sector {meta['sector_cap'] if meta['sector_cap'] else '—'}</div>
</div>
<script id="data" type="application/json">{data}</script>
<script>{JS}</script>
"""
