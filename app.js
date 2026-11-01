// app.js — HealthAI Monitor

const API_URL = window.location.origin;
const POLL_MS = 5000;
let history = [];

window.addEventListener('DOMContentLoaded', () => {
  startClock();
  pollStatus();
  pollHistory();
  setInterval(pollStatus,  POLL_MS);
  setInterval(pollHistory, POLL_MS * 3);
});

// ── Tab switching ──────────────────────────────────────────
function switchTab(name, el) {
  document.querySelectorAll('.screen').forEach(s => s.classList.remove('active'));
  document.querySelectorAll('.nav-tab').forEach(t => t.classList.remove('active'));
  document.getElementById('screen-' + name).classList.add('active');
  el.classList.add('active');
  if (name === 'history') setTimeout(drawAllCharts, 50);
}

// ── Clock ──────────────────────────────────────────────────
function startClock() {
  const tick = () => { document.getElementById('clock').textContent = new Date().toTimeString().slice(0,8); };
  tick(); setInterval(tick, 1000);
}

// ── Polling ────────────────────────────────────────────────
async function pollStatus() {
  try {
    const data = await fetch(`${API_URL}/api/status`).then(r => r.json());
    updateHome(data);
    updateSensors(data.sensors);
    updateAI(data.ai, data.ai_online);
    if (data.health?.breakdown) updateBreakdown(data.health.breakdown);
  } catch(e) { console.error('Poll error:', e); }
}

async function pollHistory() {
  try {
    history = await fetch(`${API_URL}/api/history`).then(r => r.json());
    drawAllCharts();
  } catch(e) {}
}

// ── Home screen ────────────────────────────────────────────
function updateHome(data) {
  const { health, sensors, alerts, ai } = data;
  const score  = health?.overall || 0;
  const status = health?.status  || 'good';

  // Hero card
  setText('scoreNumber', Math.round(score));
  setText('scoreStatus', capitalize(status));
  setText('heroSub', statusPhrase(status));
  document.getElementById('scoreBar').style.width = score + '%';

  // Hero mini metrics
  setText('hm-temp', sensors?.temperature != null ? parseFloat(sensors.temperature).toFixed(1) : '--');
  setText('hm-hum',  sensors?.humidity    != null ? parseFloat(sensors.humidity).toFixed(0)    : '--');
  setText('hm-pm25', sensors?.pm25        != null ? parseFloat(sensors.pm25).toFixed(1)        : '--');
  setText('hm-db',   sensors?.noise_db    != null ? parseFloat(sensors.noise_db).toFixed(0)    : '--');

  // Metric cards
  setMetricCard('mc-aqi',      sensors?.air_quality_aqi, 'AQI',  aqiStatus(sensors?.air_quality_aqi));
  setMetricCard('mc-pm10',     sensors?.pm10,            'µg',   pm25Status(sensors?.pm10));
  setMetricCard('mc-pressure', sensors?.pressure != null ? parseFloat(sensors.pressure).toFixed(0) : null, 'hPa', null);
  const gasK = sensors?.gas != null ? (sensors.gas / 1000).toFixed(0) : null;
  setMetricCard('mc-gas', gasK, 'kΩ', gasStatus(sensors?.gas));

  // Alert banner
  const banner = document.getElementById('alertBanner');
  if (alerts?.length) {
    banner.style.display = 'flex';
    setText('alertText', `${fmtKey(alerts[0].sensor)}: ${alerts[0].status.toUpperCase()} — ${alerts[0].value}`);
  } else {
    banner.style.display = 'none';
  }

  // AI snippet
  if (ai?.assessment) {
    setText('aiSnippet', ai.assessment);
    setText('aiSnippetTime', ai.timestamp ? `Updated ${ai.timestamp}` : '');
  }
}

function setMetricCard(cardId, value, unit, status) {
  const card   = document.getElementById(cardId);
  const valEl  = document.getElementById(cardId.replace('mc-', 'mc-val-'));
  const statEl = document.getElementById(cardId.replace('mc-', 'mc-st-'));
  if (!card || !valEl) return;
  valEl.textContent = value != null ? value : '--';
  if (statEl && status) {
    statEl.textContent = capitalize(status);
    statEl.className   = 'metric-status st-' + status;
  }
  card.className = 'metric-card' + (status ? ' ' + status : '');
}

// ── Sensors screen ─────────────────────────────────────────
function updateSensors(s) {
  if (!s) return;

  // BME680
  setVal('big-temp',     s.temperature, 1);
  setVal('big-hum',      s.humidity,    1);
  setVal('big-pressure', s.pressure,    1);
  setBar('bar-temp',     s.temperature,  10,   35);
  setBar('bar-hum',      s.humidity,     20,   80);
  setBar('bar-pressure', s.pressure,    970, 1050);
  setDot('dot-temp', tempStatus(s.temperature));

  // Gas
  const gasK = s.gas != null ? (s.gas / 1000).toFixed(1) : null;
  const el = document.getElementById('big-gas');
  if (el) el.textContent = gasK ?? '--';
  setText('big-gas-label', s.gas_label || '--');
  setBar('bar-gas', s.gas != null ? s.gas / 1000 : null, 0, 500);
  setDot('dot-gas', gasStatus(s.gas));

  // MQ135
  setVal('big-aqi', s.air_quality_aqi, 0);
  setBar('bar-aqi', s.air_quality_aqi, 0, 500);
  setText('aqi-label', s.air_quality_label || '');
  setDot('dot-aqi', aqiStatus(s.air_quality_aqi));

  // PM
  setVal('big-pm1',  s.pm1,  1);
  setVal('big-pm25', s.pm25, 1);
  setVal('big-pm10', s.pm10, 1);
  setDot('dot-pm', pm25Status(s.pm25));

  // Noise
  setVal('big-db', s.noise_db, 1);
  setBar('bar-db', s.noise_db, 0, 100);
  setText('noise-label', s.noise_label || '');
  setDot('dot-noise', noiseStatus(s.noise_db));

  setText('lastTimestamp', s.timestamp || '--');
}

// ── AI screen ──────────────────────────────────────────────
function updateAI(ai, online) {
  const dot  = document.getElementById('aiDot');
  const text = document.getElementById('aiStatusText');
  if (online) { dot.classList.add('online'); text.textContent = 'AI Online'; }
  else        { dot.classList.remove('online'); text.textContent = 'AI Offline'; }
  if (!ai) return;
  setText('aiAssessment', ai.assessment || 'No assessment available.');
  setText('aiPrediction',  ai.prediction  || 'No prediction available.');
  setText('aiUpdated',     ai.timestamp   || '--');
  setText('aiModelName',   ai.model       || 'N/A');
  const ul = document.getElementById('aiRecommendations');
  ul.innerHTML = ai.recommendations?.length
    ? ai.recommendations.map(r => `<li>${escHtml(r)}</li>`).join('')
    : '<li>No recommendations at this time.</li>';
}

async function triggerAnalysis() {
  const btn = document.getElementById('analyzeBtn');
  const txt = document.getElementById('analyzeBtnText');
  btn.classList.add('loading'); txt.textContent = 'Analyzing…';
  try {
    const ai = await fetch(`${API_URL}/api/analyze`, { method:'POST' }).then(r => r.json());
    updateAI(ai, true);
    if (ai.assessment) setText('aiSnippet', ai.assessment);
  } catch(e) { console.error(e); }
  finally { btn.classList.remove('loading'); txt.textContent = 'Analyze Now'; }
}

function updateBreakdown(breakdown) {
  const container = document.getElementById('breakdownBars');
  if (!container) return;
  const labels = { temperature:'Temperature', humidity:'Humidity', air_quality:'Air Quality', pm25:'PM2.5', pm10:'PM10', noise_db:'Noise' };
  container.innerHTML = '';
  for (const [key, info] of Object.entries(breakdown)) {
    const score = info.score || 0;
    const color = statusColor(info.status);
    const row = document.createElement('div');
    row.className = 'breakdown-row';
    row.innerHTML = `<span class="breakdown-label">${labels[key]||key}</span><div class="breakdown-bar"><div class="breakdown-fill" style="width:${score}%;background:${color}"></div></div><span class="breakdown-score" style="color:${color}">${Math.round(score)}</span>`;
    container.appendChild(row);
  }
}

// ── Charts ─────────────────────────────────────────────────
function drawAllCharts() {
  if (!history.length) return;
  drawChart('historyChart', history.map(h => h.health_score),  '#10B981', 0,  100, true);
  drawChart('chartTemp',    history.map(h => h.temperature),    '#5EEAD4', 15, 35);
  drawChart('chartHum',     history.map(h => h.humidity),       '#60A5FA', 20, 80);
  drawChart('chartPM25',    history.map(h => h.pm25),           '#F59E0B', 0,  50);
  drawChart('chartDB',      history.map(h => h.noise_db),       '#A78BFA', 0,  90);
}

function drawChart(id, data, color, yMin, yMax, filled=false) {
  const canvas = document.getElementById(id);
  if (!canvas) return;
  const dpr = window.devicePixelRatio || 1;
  const w = canvas.offsetWidth || 200;
  const h = canvas.offsetHeight || 120;
  canvas.width  = w * dpr; canvas.height = h * dpr;
  const ctx = canvas.getContext('2d');
  ctx.scale(dpr, dpr);
  ctx.clearRect(0, 0, w, h);
  if (!data.length) return;
  const pad = {l:4,r:4,t:8,b:6};
  const iw = w-pad.l-pad.r, ih = h-pad.t-pad.b;
  ctx.strokeStyle='rgba(0,0,0,0.06)'; ctx.lineWidth=1;
  for (let i=0;i<=4;i++) { const y=pad.t+(i/4)*ih; ctx.beginPath();ctx.moveTo(pad.l,y);ctx.lineTo(pad.l+iw,y);ctx.stroke(); }
  const pts = data.map((v,i)=>({
    x: pad.l+(i/Math.max(data.length-1,1))*iw,
    y: pad.t+ih-((Math.max(yMin,Math.min(yMax,v??0))-yMin)/(yMax-yMin))*ih
  }));
  if (filled) {
    ctx.beginPath(); ctx.moveTo(pts[0].x,pad.t+ih);
    pts.forEach(p=>ctx.lineTo(p.x,p.y));
    ctx.lineTo(pts[pts.length-1].x,pad.t+ih); ctx.closePath();
    const g=ctx.createLinearGradient(0,pad.t,0,pad.t+ih);
    g.addColorStop(0,color+'30'); g.addColorStop(1,color+'00');
    ctx.fillStyle=g; ctx.fill();
  }
  ctx.beginPath(); pts.forEach((p,i)=>i===0?ctx.moveTo(p.x,p.y):ctx.lineTo(p.x,p.y));
  ctx.strokeStyle=color; ctx.lineWidth=2; ctx.lineJoin='round'; ctx.lineCap='round'; ctx.stroke();
  if (pts.length) {
    const l=pts[pts.length-1];
    ctx.beginPath(); ctx.arc(l.x,l.y,3.5,0,Math.PI*2);
    ctx.fillStyle=color; ctx.fill();
    ctx.strokeStyle='#fff'; ctx.lineWidth=1.5; ctx.stroke();
  }
}

// ── Controls ───────────────────────────────────────────────
async function testEmergency() {
  const s = document.getElementById('emergencyStatus');
  s.style.color = '#EF4444'; s.textContent = 'Activating…';
  try { await fetch(`${API_URL}/api/emergency`,{method:'POST'}); s.textContent='✓ Active (10s)'; setTimeout(()=>{s.textContent='';},11000); }
  catch(e) { s.textContent='Error'; }
}
async function activateIdle() {
  const s = document.getElementById('idleStatus');
  s.textContent = 'Activating…';
  try { await fetch(`${API_URL}/api/idle`,{method:'POST'}); s.textContent=''; document.getElementById('idleOverlay').style.display='flex'; }
  catch(e) { s.textContent='Error'; }
}
async function deactivateIdle() {
  document.getElementById('idleOverlay').style.display='none';
  await fetch(`${API_URL}/api/idle/exit`,{method:'POST'}).catch(()=>{});
}

// ── Helpers ────────────────────────────────────────────────
function setVal(id, val, decimals=1) { const e=document.getElementById(id); if(e) e.textContent=val!=null?parseFloat(val).toFixed(decimals):'--'; }
function setBar(id, val, min, max)   { const e=document.getElementById(id); if(e) e.style.width=val!=null?`${Math.min(100,Math.max(0,((val-min)/(max-min))*100))}%`:'0%'; }
function setDot(id, status)          { const e=document.getElementById(id); if(e){e.className='sensor-status-dot';if(status)e.classList.add(status);} }
function setText(id, text)           { const e=document.getElementById(id); if(e) e.textContent=text; }
function capitalize(s)               { return s?s.charAt(0).toUpperCase()+s.slice(1):''; }
function fmtKey(k)                   { return k.replace(/_/g,' ').replace(/\b\w/g,c=>c.toUpperCase()); }
function escHtml(s)                  { return s.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;'); }
function statusColor(st)             { return {good:'#10B981',warning:'#F59E0B',danger:'#EF4444',critical:'#8B5CF6'}[st]||'#3B82F6'; }
function statusPhrase(st)            { return {good:'All conditions are healthy',warning:'Some conditions need attention',danger:'Conditions are unhealthy',critical:'Conditions are critical'}[st]||'Analyzing…'; }

function tempStatus(v)  { if(v==null)return null; if(v>=18&&v<=24)return'good'; if(v>=15&&v<=28)return'warning'; return'danger'; }
function aqiStatus(v)   { if(v==null)return null; if(v<150)return'good'; if(v<300)return'warning'; return'danger'; }
function pm25Status(v)  { if(v==null)return null; if(v<12)return'good'; if(v<35)return'warning'; return'danger'; }
function noiseStatus(v) { if(v==null)return null; if(v<55)return'good'; if(v<70)return'warning'; return'danger'; }
function gasStatus(v)   { if(v==null)return null; if(v>300000)return'good'; if(v>100000)return'warning'; return'danger'; }