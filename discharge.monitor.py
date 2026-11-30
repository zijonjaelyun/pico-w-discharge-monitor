# Raspberry Pi Pico 2 W / MicroPython
# Battery Lab FINAL v6: INA228 + DS18B20 + OLED + HUSKYLENS + MP3 + Wi-Fi
from machine import Pin, I2C, SoftI2C, UART
import network, socket, time, os, gc, ujson
import onewire, ds18x20, ssd1306

WIFI_SSID = "sw2-1-2.4g"
WIFI_PASSWORD = "dghs123456"
DURATION_S = 600
ALLOWED_INTERVALS = (1, 3, 5, 7, 10, 15, 30)
DEFAULT_INTERVAL = 10
INA_ADDRESS = 0x40
SHUNT_OHMS = 0.015
MP3_VOLUME = 7
USE_MP3 = True
WIFI_TIMEOUT_MS = 14000
BACKUP_SSID = "BATTERY-LAB"
BACKUP_PASSWORD = "LabBattery26"
# If school Wi-Fi blocks direct phone-to-Pico access, set True.
FORCE_BACKUP_AP = False
AUDIO_PREFS_FILE = "audio_prefs.json"

# You can rename these labels for real samples.
SAMPLE_NAMES = {1: "SAMPLE 1", 2: "SAMPLE 2", 3: "SAMPLE 3"}
SOUND_FILES = {
    "start": "start.mp3", "half": "half.mp3",
    "done": "done.mp3", "warn": "warn.mp3",
    1: "sample1.mp3", 2: "sample2.mp3", 3: "sample3.mp3"
}

PAGE = r'''<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Battery Lab | 실시간 전지 모니터</title>
<style>
*{box-sizing:border-box}
:root{--bg:#0b1220;--panel:#152236;--line:#304158;--fg:#eff6ff;--sub:#a5b5c8;--good:#71e6b8}
body{margin:0;background:var(--bg);color:var(--fg);font-family:system-ui,-apple-system,sans-serif}
main{max-width:1020px;margin:0 auto;padding:20px 14px 45px}
header{display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:9px}
small,.muted{color:var(--sub);font-size:12px}
.logo{color:var(--good);font-size:11px;font-weight:800;letter-spacing:2px}
h1{font-size:25px;margin:5px 0 0}
h2{font-size:14px;margin:0 0 10px}
.panel{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:14px}
.banner{margin:15px 0;display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap;align-items:center}
.banner b{font-size:16px}.banner p{margin:5px 0 0;color:var(--sub);font-size:12px}
.pill{display:inline-block;font-size:12px;border-radius:7px;padding:7px 10px;background:#203449;color:#b0c2d4}
.pill.ok{background:#144638;color:#8af3c9}
.pill.off{background:#263344;color:#a4b3c6}
.kpis{display:grid;grid-template-columns:repeat(4,1fr);gap:10px}
.kpi label{display:block;color:var(--sub);font-size:12px;margin-bottom:8px}
.kpi strong{font-size:clamp(18px,3vw,29px)}.kpi span{color:var(--sub);font-size:12px}
.meta{display:flex;flex-wrap:wrap;justify-content:space-between;gap:12px;font-size:13px;color:var(--sub);margin:18px 0 10px}
.meta b{color:var(--fg)}
.track{height:8px;background:#293d53;border-radius:10px;overflow:hidden}
#progress{height:100%;width:0%;background:var(--good);transition:width .25s}
.controls{display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin:18px 0}
button,select,input,a.btn{border:1px solid #425773;background:#1c3048;color:var(--fg);border-radius:8px;font:inherit;font-size:13px;padding:9px 11px}
button{cursor:pointer;font-weight:700}button.primary{background:var(--good);border-color:var(--good);color:#09261c}
button:disabled,select:disabled{opacity:.45;cursor:default}
a.btn{text-decoration:none;font-weight:700}
.charts{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}
.chart-head{display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap}
.chart-controls{display:flex;gap:6px;align-items:center;flex-wrap:wrap;margin:9px 0}
.chart-controls select{padding:6px 7px;min-width:115px}
.chart-controls input{padding:6px 8px;width:88px;min-width:0}
.chart-controls input:disabled{opacity:.40}
.chart-msg{min-height:16px;color:#fdbe80;font-size:11px}
canvas{display:block;width:100%;height:183px}
#disconnect-banner{display:none;margin:12px 0;background:#42232d;border:1px solid #c76b78;color:#ffe3e6;border-radius:12px;padding:14px 16px;font-size:13px;line-height:1.6}
#disconnect-banner strong{display:block;font-size:16px}
#connection.offline{color:#ff9da8;font-weight:800}
body.offline #disconnect-banner{display:block}
body.offline #start,body.offline #stop,body.offline #gap{opacity:.4;pointer-events:none}
body.offline #csv-download{opacity:.4;pointer-events:none}
.sound-panel{margin:0 0 17px;padding:15px 16px}
.sound-top{display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap}
.sound-top strong{font-size:14px}
.sound-line{display:flex;gap:12px;align-items:center;flex-wrap:wrap;margin-top:13px}
.sound-line label{color:var(--sub);font-size:12px}
#volume-slider{flex:1;min-width:140px;padding:0;height:20px;accent-color:var(--good);cursor:pointer}
#volume-display{font-size:12px;min-width:49px;text-align:right}
#sound-mute{min-width:114px}
#sound-mute.is-muted{background:#394052;border-color:#667080;color:#f2d4d5}
body.offline #sound-mute,body.offline #volume-slider{pointer-events:none;opacity:.45}
.note{margin:16px 0;color:var(--sub);font-size:12px;line-height:1.6}
#modal{display:none;position:fixed;inset:0;background:#000b;align-items:center;justify-content:center;padding:20px;z-index:5}
#modal .panel{text-align:center;max-width:350px;width:100%;border-color:#46ba8f}
#modal h2{font-size:23px}
@media(max-width:680px){.charts{grid-template-columns:1fr}.kpis{grid-template-columns:repeat(2,1fr)}}
</style>
</head>
<body>
<main>
<header><div><div class="logo">PICO 2 W / BATTERY LAB v6</div><h1>전지 방전 모니터</h1></div><small id="connection">연결 중...</small></header>
<section id="disconnect-banner" role="alert"><strong>● Pico 연결 끊김</strong><span>데이터를 받을 수 없습니다. 현재 숫자와 그래프는 마지막 수신값입니다. Pico 전원과 연결된 Wi-Fi를 확인하세요. 자동으로 재연결을 시도합니다.</span></section>
<section class="panel banner">
 <div><b id="state">측정 대기</b><p id="state-msg">측정 간격을 선택하고 시작하세요.</p></div>
 <div id="tag-indicator" class="pill off">AI 시료 인식 대기</div>
</section>
<div class="kpis">
 <div class="panel kpi"><label>전압</label><strong id="voltage">--</strong> <span>V</span></div>
 <div class="panel kpi"><label>전류</label><strong id="current">--</strong> <span>mA</span></div>
 <div class="panel kpi"><label>전력</label><strong id="power">--</strong> <span>mW</span></div>
 <div class="panel kpi"><label>온도</label><strong id="temperature">--</strong> <span>°C</span></div>
</div>
<div class="meta">
 <div>최근 인식 시료 <b id="tag-name">없음</b> · 실험 시료 <b id="run-name">미등록</b> · 저장 <b id="count">0</b>개</div>
 <div><b id="timer">00:00 / 10:00</b></div>
</div>
<div class="track"><div id="progress"></div></div>
<div class="controls">
 <label for="gap" class="muted">기록 간격</label>
 <select id="gap">
  <option value="1">1초</option><option value="3">3초</option><option value="5">5초</option>
  <option value="7">7초</option><option value="10" selected>10초</option>
  <option value="15">15초</option><option value="30">30초</option>
 </select>
 <button class="primary" id="start" onclick="startTest()">측정 시작</button>
 <button id="stop" onclick="stopTest()">측정 중지</button>
 <a href="/csv" class="btn" id="csv-download">CSV 다운로드</a>
</div>
<section class="panel sound-panel">
 <div class="sound-top">
  <div><strong>&#51020;&#49457; &#50504;&#45236;</strong><div class="muted" id="sound-state">MP3 &#44032;&#45733;</div></div>
  <button id="sound-mute" onclick="toggleMute()" aria-pressed="false">&#128266; &#51020;&#49548;&#44144;</button>
 </div>
 <div class="sound-line">
  <label for="volume-slider">&#48380;&#47464;</label>
  <input id="volume-slider" type="range" min="0" max="31" step="1" value="7" oninput="previewVolume()" onchange="commitVolume()">
  <b id="volume-display">7 / 31</b>
 </div>
</section>
<div class="charts">
 <section class="panel">
  <div class="chart-head"><h2>전압 (V)</h2><small>Y축 설정</small></div>
  <div class="chart-controls"><select id="v-mode" onchange="scaleChanged('v')"><option value="zero" selected>0 기준</option><option value="auto">데이터 자동 확대</option><option value="manual">직접 지정</option></select><input id="v-min" type="number" step="any" inputmode="decimal" placeholder="최소" disabled oninput="drawAll()"><input id="v-max" type="number" step="any" inputmode="decimal" placeholder="최대" disabled oninput="drawAll()"></div>
  <div id="v-msg" class="chart-msg"></div><canvas id="v-chart"></canvas>
 </section>
 <section class="panel">
  <div class="chart-head"><h2>전류 (mA)</h2><small>Y축 설정</small></div>
  <div class="chart-controls"><select id="i-mode" onchange="scaleChanged('i')"><option value="zero" selected>0 기준</option><option value="auto">데이터 자동 확대</option><option value="manual">직접 지정</option></select><input id="i-min" type="number" step="any" inputmode="decimal" placeholder="최소" disabled oninput="drawAll()"><input id="i-max" type="number" step="any" inputmode="decimal" placeholder="최대" disabled oninput="drawAll()"></div>
  <div id="i-msg" class="chart-msg"></div><canvas id="i-chart"></canvas>
 </section>
 <section class="panel">
  <div class="chart-head"><h2>전력 (mW)</h2><small>Y축 설정</small></div>
  <div class="chart-controls"><select id="p-mode" onchange="scaleChanged('p')"><option value="zero" selected>0 기준</option><option value="auto">데이터 자동 확대</option><option value="manual">직접 지정</option></select><input id="p-min" type="number" step="any" inputmode="decimal" placeholder="최소" disabled oninput="drawAll()"><input id="p-max" type="number" step="any" inputmode="decimal" placeholder="최대" disabled oninput="drawAll()"></div>
  <div id="p-msg" class="chart-msg"></div><canvas id="p-chart"></canvas>
 </section>
 <section class="panel">
  <div class="chart-head"><h2>온도 (°C)</h2><small>Y축 설정</small></div>
  <div class="chart-controls"><select id="t-mode" onchange="scaleChanged('t')"><option value="zero" selected>0 기준</option><option value="auto">데이터 자동 확대</option><option value="manual">직접 지정</option></select><input id="t-min" type="number" step="any" inputmode="decimal" placeholder="최소" disabled oninput="drawAll()"><input id="t-max" type="number" step="any" inputmode="decimal" placeholder="최대" disabled oninput="drawAll()"></div>
  <div id="t-msg" class="chart-msg"></div><canvas id="t-chart"></canvas>
 </section>
</div>
<p class="note">실시간 측정은 약 0.5~1초 주기, CSV 기록은 선택한 간격으로 진행됩니다. '0 기준'은 실제 값의 크기를 비교하기 쉽고, '데이터 자동 확대'는 작은 차이를 크게 보여줄 수 있습니다. '직접 지정'에서 최소·최대값을 원하는 대로 입력할 수 있습니다.</p>
<p id="warning" class="note"></p>
</main>
<div id="modal"><div class="panel"><div style="font-size:34px;color:#71e6b8">✓</div><h2>측정 완료!</h2><p>10분 동안의 측정 결과를 CSV로 저장했습니다.</p><a class="btn" href="/csv">CSV 다운로드</a> <button onclick="document.getElementById('modal').style.display='none'">닫기</button></div></div>
<script>
const $=id=>document.getElementById(id);
const charts=[['v',1,'#71e6b8'],['i',2,'#89b7fc'],['p',3,'#f4ba7a'],['t',4,'#c5a8ff']];
let rows=[],lastDone=-1,lastRun=0,loading=false;
let lastHeartbeat=Date.now();
let isOffline=null,volumeEditing=false;
const TIMEOUT_MS=3000, DISCONNECT_MS=6000;
const fmt=(v,n)=>typeof v==='number'&&isFinite(v)?v.toFixed(n):'--';
function clock(t){t=Math.max(0,Math.floor(t||0));return String(Math.floor(t/60)).padStart(2,'0')+':'+String(t%60).padStart(2,'0')}
async function api(path){
 const ctrl=new AbortController();
 const timeout=setTimeout(()=>ctrl.abort(),TIMEOUT_MS);
 try{
  const r=await fetch(path,{cache:'no-store',signal:ctrl.signal});
  if(!r.ok)throw Error('HTTP '+r.status);
  return await r.json();
 }finally{clearTimeout(timeout)}
}
function previewVolume(){
 volumeEditing=true;
 $('volume-display').textContent=$('volume-slider').value+' / 31';
}
async function commitVolume(){
 const v=Number($('volume-slider').value);
 try{
  const r=await api('/api/audio?volume='+v);
  if(!r.ok)throw Error(r.error||'Audio failed');
 }catch(e){alert('Volume update failed: '+e.message)}
 finally{volumeEditing=false;refresh()}
}
async function toggleMute(){
 const current=$('sound-mute').getAttribute('aria-pressed')==='true';
 $('sound-mute').disabled=true;
 try{
  const r=await api('/api/audio?mute='+(current?'0':'1'));
  if(!r.ok)throw Error(r.error||'Audio failed');
 }catch(e){alert('Mute update failed: '+e.message)}
 finally{refresh()}
}
function showAudio(s){
 if(typeof s.sound_volume!=='number')return;
 const mute=$('sound-mute');
 mute.setAttribute('aria-pressed',s.sound_muted?'true':'false');
 mute.classList.toggle('is-muted',!!s.sound_muted);
 mute.textContent=s.sound_muted?'\uD83D\uDD07 \uC18C\uB9AC \uCF1C\uAE30':'\uD83D\uDD0A \uC74C\uC18C\uAC70';
 $('sound-state').textContent=!s.mp3_enabled?'MP3 off':s.sound_muted?'\uC74C\uC18C\uAC70 \uC911':'\uC74C\uC131 \uC548\uB0B4 \uD65C\uC131';
 mute.disabled=isOffline||!s.mp3_enabled;
 $('volume-slider').disabled=isOffline||!s.mp3_enabled;
 if(!volumeEditing){
  $('volume-slider').value=String(s.sound_volume);
  $('volume-display').textContent=s.sound_volume+' / 31';
 }
}
function setConnection(connected){
 if(isOffline===!connected)return;
 isOffline=!connected;
 document.body.classList.toggle('offline',isOffline);
 const indicator=$('connection');
 if(isOffline){
  indicator.textContent='● Pico 연결 끊김';
  indicator.classList.add('offline');
  $('state').textContent='연결 끊김';
  $('state-msg').textContent='Pico 응답이 없어 측정 상태를 확인할 수 없습니다.';
  $('gap').disabled=true;
  $('start').disabled=true;
  $('stop').disabled=true;
  $('sound-mute').disabled=true;
  $('volume-slider').disabled=true;
  $('csv-download').setAttribute('aria-disabled','true');
 }else{
  indicator.textContent='● Pico 연결됨';
  indicator.classList.remove('offline');
  $('csv-download').removeAttribute('aria-disabled');
 }
}
function watchdog(){
 if(Date.now()-lastHeartbeat>=DISCONNECT_MS)setConnection(false);
}
function scaleChanged(k){const m=$(k+'-mode').value;$(k+'-min').disabled=m!=='manual';$(k+'-max').disabled=m!=='manual';drawAll()}
function drawChart(key,idx,color){
 const canvas=$(key+'-chart'),ctx=canvas.getContext('2d');
 const w=Math.max(260,canvas.clientWidth||300),h=183,dpr=Math.min(devicePixelRatio||1,2);
 canvas.width=Math.round(w*dpr);canvas.height=Math.round(h*dpr);ctx.setTransform(dpr,0,0,dpr,0,0);
 const vals=rows.filter(r=>typeof r[idx]==='number'&&isFinite(r[idx]));
 const msg=$(key+'-msg');msg.textContent='';ctx.font='11px sans-serif';ctx.fillStyle='#a4b5c8';
 if(!vals.length){ctx.fillText('저장된 데이터가 없습니다',45,90);return}
 const actual=vals.map(r=>r[idx]),mode=$(key+'-mode').value;
 let lo=Math.min(...actual),hi=Math.max(...actual);
 if(mode==='manual'){
  const amin=$(key+'-min').value.trim(),amax=$(key+'-max').value.trim();
  if(amin===''||amax===''||!isFinite(Number(amin))||!isFinite(Number(amax))||Number(amin)>=Number(amax)){
   msg.textContent='유효한 Y축 최솟값과 최댓값을 입력하세요.';return
  }
  lo=Number(amin);hi=Number(amax);
 }else if(mode==='zero'){
  lo=Math.min(0,lo);hi=Math.max(0,hi);
  if(hi===lo)hi=lo+1;
 }else{
  const padding=Math.max((hi-lo)*0.08,Math.abs(hi)*0.0001,0.000001);
  lo-=padding;hi+=padding;
 }
 const span=hi-lo;
 const prec=span>=100?0:span>=10?1:span>=1?2:span>=.1?3:span>=.01?4:span>=.001?5:6;
 const L=54,R=12,T=11,B=28,W=w-L-R,H=h-T-B;
 ctx.strokeStyle='#304258';ctx.lineWidth=1;
 for(let j=0;j<=4;j++){
  const y=T+H*j/4;
  ctx.beginPath();ctx.moveTo(L,y);ctx.lineTo(w-R,y);ctx.stroke();
  ctx.fillStyle='#a4b5c8';ctx.fillText((hi-span*j/4).toFixed(prec),2,y+3);
 }
 for(let j=0;j<=10;j+=2){const x=L+W*j/10;ctx.fillText(j+'m',x-7,h-5)}
 ctx.save();ctx.beginPath();ctx.rect(L,T,W,H);ctx.clip();
 ctx.strokeStyle=color;ctx.lineWidth=2;ctx.beginPath();
 vals.forEach((r,j)=>{
  const x=L+Math.max(0,Math.min(600,r[0]))/600*W;
  const y=T+(1-(r[idx]-lo)/span)*H;
  if(j===0)ctx.moveTo(x,y);else ctx.lineTo(x,y);
 });ctx.stroke();ctx.restore();
}
function drawAll(){charts.forEach(c=>drawChart(c[0],c[1],c[2]))}
function show(s){
 $('voltage').textContent=fmt(s.v,4);$('current').textContent=fmt(s.i,3);
 $('power').textContent=fmt(s.p,2);$('temperature').textContent=fmt(s.t,2);
 $('tag-name').textContent=s.sample_name||'없음';
 $('run-name').textContent=s.run_sample_name||'미등록';
 $('count').textContent=s.records;$('timer').textContent=clock(s.elapsed)+' / 10:00';
 $('progress').style.width=Math.min(100,100*s.elapsed/600)+'%';
 $('gap').disabled=s.state==='RUN';$('start').disabled=s.state==='RUN';$('stop').disabled=s.state!=='RUN';
 if(s.state==='RUN')$('gap').value=String(s.interval);
 const tag=$('tag-indicator');tag.className=s.has_tag?'pill ok':'pill off';
 tag.textContent=s.has_tag?('✓ 시료 인식 완료 · ID'+s.tag+(s.visible?' · 카메라 감지 중':'')):'AI 시료 인식 대기';
 $('state').textContent=({READY:'측정 대기',RUN:'● 측정 중',DONE:'✓ 측정 완료',STOP:'측정 중지됨'})[s.state]||s.state;
 $('state-msg').textContent=s.state==='RUN'?'실시간으로 측정 및 기록하고 있습니다.':s.state==='DONE'?'측정이 완료됐습니다. CSV를 다운로드하세요.':'간격을 선택하고 측정 시작을 누르세요.';
 $('warning').textContent=s.warning||'';
 showAudio(s);
 $('connection').textContent='● Pico 연결됨 · '+(s.network_mode==='BACKUP'?'예비 Wi-Fi':'학교 Wi-Fi');
 if(s.state==='DONE'&&lastDone!==s.run_id){lastDone=s.run_id;$('modal').style.display='flex'}
}
async function refresh(){
 if(loading)return;loading=true;
 try{
  const s=await api('/api/status');
  lastHeartbeat=Date.now();
  setConnection(true);
  show(s);
  if(s.run_id!==lastRun){rows=[];lastRun=s.run_id}
  if(s.records<rows.length){rows=[]}
  if(rows.length<s.records){const fresh=await api('/api/data?from='+rows.length);rows=rows.concat(fresh)}
  drawAll();
 }catch(e){watchdog();}
 loading=false;
}
async function startTest(){try{const r=await api('/api/start?interval='+$('gap').value);if(!r.ok)throw Error(r.error||'시작 실패');rows=[];lastRun=r.run_id;$('modal').style.display='none';refresh()}catch(e){alert('측정 시작 실패: '+e.message)}}
async function stopTest(){try{await api('/api/stop');refresh()}catch(e){alert('중지 실패: '+e.message)}}
// The user's selection must not be overwritten by status polling.
try{
 const prior=localStorage.getItem('batterylab_gap');
 if(['1','3','5','7','10','15','30'].indexOf(prior)>=0)$('gap').value=prior;
 $('gap').addEventListener('change',()=>localStorage.setItem('batterylab_gap',$('gap').value));
}catch(e){}
window.addEventListener('resize',drawAll);
refresh();
setInterval(refresh,1500);
setInterval(watchdog,1000);
window.addEventListener('pageshow',refresh);
document.addEventListener('visibilitychange',()=>{if(!document.hidden)refresh()});
</script>
</body>
</html>
'''

# ---- Sensors ----
ina = I2C(1, sda=Pin(6), scl=Pin(7), freq=100000)
ina_ok = INA_ADDRESS in ina.scan()
print("INA228:", "OK" if ina_ok else "NOT FOUND")

oled = ssd1306.SSD1306_I2C(
    128, 64,
    SoftI2C(sda=Pin(8), scl=Pin(9), freq=50000),
    addr=0x3C
)

ds = ds18x20.DS18X20(onewire.OneWire(Pin(16)))
roms = ds.scan()
print("DS18B20:", len(roms), "sensor(s)")

husky = UART(1, baudrate=9600, tx=Pin(4), rx=Pin(5), timeout=0)
# 0x23: request all learned objects, including blocks and arrows.
HUSKY_REQUEST = b"\x55\xaa\x11\x00\x23\x33"
husky_buffer = b""

mp3 = None
if USE_MP3:
    mp3 = UART(0, baudrate=115200, tx=Pin(0), rx=Pin(1), timeout=0)

# ---- Program state ----
state = {
    "mode": "READY", "interval": DEFAULT_INTERVAL,
    "elapsed": 0.0, "run_id": 0, "file": "",
    "tag": 0, "run_tag": 0, "visible": False,
    "v": None, "i": None, "p": None, "t": None,
    "warning": "", "start_ms": 0,
    "next_mark": DEFAULT_INTERVAL, "half": False,
}
rows = []
_now = time.ticks_ms()
last_sensor_ms = time.ticks_add(_now, -1500)
last_oled_ms = time.ticks_add(_now, -1500)
last_request_ms = time.ticks_add(_now, -1500)
last_tag_seen_ms = time.ticks_add(_now, -10000)
last_temp_due_ms = None
last_audio_ms = time.ticks_add(_now, -12000)
audio_queue = []
audio_current = None
audio_phase = "IDLE"  # IDLE, STOPPING, WAIT_ACK, PLAYING
audio_phase_ms = _now
audio_attempts = 0
audio_rx = b""
audio_status = "대기"
low_current_count = 0
warn_played = False
sound_volume = MP3_VOLUME
sound_muted = False
network_iface = None
network_mode = ""
network_ip = ""

def load_audio_prefs():
    global sound_volume, sound_muted
    try:
        with open(AUDIO_PREFS_FILE, "r") as f:
            values = ujson.loads(f.read())
        sound_volume = min(31, max(0, int(values.get("volume", MP3_VOLUME))))
        sound_muted = bool(values.get("muted", False))
    except (OSError, ValueError, TypeError):
        sound_volume = MP3_VOLUME
        sound_muted = False

def save_audio_prefs():
    try:
        with open(AUDIO_PREFS_FILE, "w") as f:
            f.write(ujson.dumps({"volume": sound_volume, "muted": sound_muted}))
    except OSError as exc:
        print("AUDIO PREF SAVE ERROR:", exc)

load_audio_prefs()


def reg(addr, n):
    return int.from_bytes(ina.readfrom_mem(INA_ADDRESS, addr, n), "big")


def read_ina():
    cfg = reg(0x00, 2)
    bus_raw = reg(0x05, 3) >> 4
    shunt_raw = reg(0x04, 3) >> 4
    if shunt_raw & 0x80000:
        shunt_raw -= 0x100000
    shunt_lsb = 78.125e-9 if (cfg & 0x10) else 312.5e-9
    voltage = bus_raw * 195.3125e-6
    current_ma = shunt_raw * shunt_lsb / SHUNT_OHMS * 1000
    return voltage, current_ma, voltage * current_ma


def send_mp3(cmd):
    if mp3 is None:
        return
    try:
        mp3.write((cmd + "\r\n").encode())
        print("MP3 CMD:", cmd)
    except Exception as exc:
        print("MP3 WRITE ERROR:", exc)


def set_volume(level):
    global sound_volume
    try:
        level = int(level)
    except (ValueError, TypeError):
        return False, "Invalid volume"
    if not 0 <= level <= 31:
        return False, "Volume must be 0..31"
    sound_volume = level
    if mp3 is not None:
        send_mp3("AT+VOL=%d" % (0 if sound_muted else sound_volume))
    save_audio_prefs()
    print("AUDIO VOLUME:", sound_volume)
    return True, ""


def set_mute(mute):
    global sound_muted, audio_phase, audio_current, audio_status
    mute = bool(mute)
    sound_muted = mute
    if mp3 is not None:
        if mute:
            audio_queue[:] = []
            audio_phase = "IDLE"
            audio_current = None
            audio_status = "Muted"
            send_mp3("AT+STOP")
            time.sleep_ms(80)
            send_mp3("AT+VOL=0")
        else:
            send_mp3("AT+VOL=%d" % sound_volume)
    save_audio_prefs()
    print("AUDIO MUTED:", sound_muted)
    return True, ""


def queue_audio(event, urgent=False):
    # Completion and experiment start can preempt previous audio.
    global audio_phase, audio_current, last_audio_ms, audio_status
    if mp3 is None or sound_muted or sound_volume == 0 or event not in SOUND_FILES:
        return False
    if urgent:
        audio_queue[:] = [event]
        audio_phase = "IDLE"
        audio_current = None
        last_audio_ms = time.ticks_add(time.ticks_ms(), -10000)
    elif event != audio_current and event not in audio_queue:
        audio_queue.append(event)
    audio_status = "재생 대기: " + SOUND_FILES[event]
    return True


def update_audio(now):
    global audio_phase, audio_current, audio_phase_ms
    global audio_attempts, audio_rx, last_audio_ms, audio_status
    if mp3 is None:
        return
    if sound_muted or sound_volume == 0:
        audio_queue[:] = []
        if mp3.any():
            mp3.read()
        return
    try:
        if mp3.any():
            chunk = mp3.read()
            if chunk:
                audio_rx += chunk
                if len(audio_rx) > 512:
                    audio_rx = audio_rx[-256:]
                while b"\n" in audio_rx:
                    one, audio_rx = audio_rx.split(b"\n", 1)
                    msg = one.strip().decode("utf-8", "ignore")
                    if not msg:
                        continue
                    # This is printed for all responses, not just errors.
                    print("MP3 RESPONSE:", msg)
                    if "+PLAY:START" in msg:
                        if audio_phase == "WAIT_ACK":
                            audio_phase = "PLAYING"
                            audio_status = "재생 확인: " + SOUND_FILES[audio_current]
                    elif "+PLAY:END" in msg:
                        if audio_phase == "PLAYING":
                            audio_phase = "IDLE"
                            audio_current = None
                    elif "ERR:" in msg or msg.startswith("ERR"):
                        if audio_phase == "WAIT_ACK":
                            audio_status = "재생 오류: " + msg
                            if audio_attempts < 2:
                                audio_phase = "STOPPING"
                                audio_phase_ms = now
                                send_mp3("AT+STOP")
                            else:
                                audio_phase = "IDLE"
                                audio_current = None

        if audio_phase == "IDLE":
            if audio_queue and time.ticks_diff(now, last_audio_ms) >= 3500:
                audio_current = audio_queue.pop(0)
                audio_attempts = 0
                audio_phase = "STOPPING"
                audio_phase_ms = now
                audio_status = "준비: " + SOUND_FILES[audio_current]
                send_mp3("AT+STOP")

        elif audio_phase == "STOPPING":
            if time.ticks_diff(now, audio_phase_ms) >= 200:
                # Directly request the named SD file after STOP settles.
                send_mp3("AT+SPLAY=sd0," + SOUND_FILES[audio_current])
                audio_attempts += 1
                audio_phase_ms = now
                last_audio_ms = now
                audio_phase = "WAIT_ACK"
                audio_status = "요청: " + SOUND_FILES[audio_current]

        elif audio_phase == "WAIT_ACK":
            if time.ticks_diff(now, audio_phase_ms) >= 1800:
                if audio_attempts < 2:
                    print("MP3: no PLAY:START reply, retrying")
                    audio_phase = "STOPPING"
                    audio_phase_ms = now
                    send_mp3("AT+STOP")
                else:
                    audio_status = "재생 응답 없음: " + SOUND_FILES[audio_current]
                    audio_phase = "IDLE"
                    audio_current = None

        elif audio_phase == "PLAYING":
            # Lost END responses must not block subsequent TTS forever.
            if time.ticks_diff(now, last_audio_ms) >= 12000:
                audio_phase = "IDLE"
                audio_current = None

    except Exception as exc:
        audio_status = "통신 오류: " + str(exc)
        print("MP3 LOOP ERROR:", exc)
        audio_phase = "IDLE"
        audio_current = None


def decode_husky_packets():
    global husky_buffer
    ids = []
    while len(husky_buffer) >= 6:
        start = husky_buffer.find(b"\x55\xaa")
        if start < 0:
            husky_buffer = husky_buffer[-1:]
            break
        if start:
            husky_buffer = husky_buffer[start:]
        if len(husky_buffer) < 6:
            break
        length = husky_buffer[3]
        if length > 60:
            husky_buffer = husky_buffer[1:]
            continue
        end = 6 + length
        if len(husky_buffer) < end:
            break
        packet = husky_buffer[:end]
        husky_buffer = husky_buffer[end:]
        if sum(packet[:-1]) & 0xFF != packet[-1]:
            continue
        # Blocks 0x2A and arrows 0x2B have 10 data bytes; ID is the last two.
        if packet[4] in (0x2A, 0x2B) and length >= 10:
            payload = packet[5:-1]
            tag_id = payload[8] | (payload[9] << 8)
            if tag_id > 0:
                ids.append(tag_id)
    if len(husky_buffer) > 256:
        husky_buffer = b""
    return ids


def update_husky(now):
    global husky_buffer, last_request_ms, last_tag_seen_ms
    try:
        if husky.any():
            incoming = husky.read()
            if incoming:
                husky_buffer += incoming
                ids = decode_husky_packets()
                if ids:
                    tag_id = ids[0]
                    was_visible = state["visible"]
                    changed = tag_id != state["tag"]
                    state["tag"] = tag_id
                    state["visible"] = True
                    last_tag_seen_ms = now
                    if changed or not was_visible:
                        print("HUSKYLENS RECOGNIZED: ID", tag_id)
                        queue_audio(tag_id, urgent=True)
                    # Important fix: tag can be recognized AFTER the run starts.
                    if state["mode"] == "RUN" and state["run_tag"] == 0:
                        state["run_tag"] = tag_id
                        print("EXPERIMENT SAMPLE SET: ID", tag_id)
        if state["visible"] and time.ticks_diff(now, last_tag_seen_ms) > 2000:
            state["visible"] = False
        if time.ticks_diff(now, last_request_ms) >= 650:
            husky.write(HUSKY_REQUEST)
            last_request_ms = now
    except Exception as exc:
        print("HUSKYLENS ERROR:", exc)


def update_temperature(now):
    global last_temp_due_ms
    if not roms:
        return
    try:
        if last_temp_due_ms is None:
            ds.convert_temp()
            last_temp_due_ms = time.ticks_add(now, 750)
        elif time.ticks_diff(now, last_temp_due_ms) >= 0:
            state["t"] = ds.read_temp(roms[0])
            ds.convert_temp()
            last_temp_due_ms = time.ticks_add(now, 750)
    except Exception as exc:
        last_temp_due_ms = None
        print("TEMP ERROR:", exc)


def update_sensor(now):
    global last_sensor_ms, low_current_count, warn_played
    if time.ticks_diff(now, last_sensor_ms) < 500:
        return
    last_sensor_ms = now
    if not ina_ok:
        state["warning"] = "INA228 not connected"
        return
    try:
        state["v"], state["i"], state["p"] = read_ina()
        state["warning"] = ""
    except Exception as exc:
        state["warning"] = "INA228 read error"
        print("INA228 ERROR:", exc)
        return
    if state["mode"] == "RUN" and state["v"] > 0.5 and abs(state["i"]) < 1:
        low_current_count += 1
        if low_current_count >= 8:
            state["warning"] = "Voltage detected but almost no current"
            if not warn_played:
                queue_audio("warn")
                warn_played = True
    else:
        low_current_count = 0
        warn_played = False


def new_csv_name():
    existing = os.listdir()
    for number in range(1, 1000):
        name = "run_%03d.csv" % number
        if name not in existing:
            return name
    raise OSError("No available CSV filename")


def record(elapsed):
    if state["v"] is None or not state["file"]:
        return
    t = round(state["t"], 2) if state["t"] is not None else None
    row = [round(elapsed, 2), round(state["v"], 5),
           round(state["i"], 4), round(state["p"], 4),
           t, state["run_tag"]]
    with open(state["file"], "a") as f:
        f.write("%.2f,%.5f,%.4f,%.4f,%s,%d\n" % (
            row[0], row[1], row[2], row[3],
            "" if t is None else str(t), row[5]))
    rows.append(row)
    print("SAVE", len(rows), "t=", row[0], "V=", row[1], "I=", row[2])


def start_test(gap):
    global low_current_count, warn_played
    if state["mode"] == "RUN":
        return False, "Already running"
    if gap not in ALLOWED_INTERVALS:
        return False, "Invalid interval"
    if state["v"] is None:
        return False, "Sensor not ready"
    try:
        filename = new_csv_name()
        with open(filename, "w") as f:
            f.write("time_s,voltage_V,current_mA,power_mW,temperature_C,sample_id\n")
    except Exception as exc:
        return False, str(exc)
    rows[:] = []
    state["file"] = filename
    state["mode"] = "RUN"
    state["run_id"] += 1
    state["interval"] = gap
    state["run_tag"] = state["tag"]
    state["start_ms"] = time.ticks_ms()
    state["elapsed"] = 0.0
    state["next_mark"] = gap
    state["half"] = False
    state["warning"] = ""
    low_current_count = 0
    warn_played = False
    record(0)
    queue_audio("start", urgent=True)
    print("TEST START:", filename, "INTERVAL:", gap)
    return True, ""


def stop_test():
    if state["mode"] != "RUN":
        return False
    state["elapsed"] = min(DURATION_S, max(0, time.ticks_diff(time.ticks_ms(), state["start_ms"]) / 1000))
    if rows and state["elapsed"] - rows[-1][0] > 0.4:
        record(state["elapsed"])
    state["mode"] = "STOP"
    print("TEST STOPPED:", state["file"])
    return True


def update_experiment(now):
    if state["mode"] != "RUN":
        return
    elapsed = min(DURATION_S, max(0, time.ticks_diff(now, state["start_ms"]) / 1000))
    state["elapsed"] = elapsed
    if elapsed >= DURATION_S / 2 and not state["half"]:
        state["half"] = True
        queue_audio("half")
    if elapsed >= state["next_mark"]:
        record(elapsed)
        while state["next_mark"] <= elapsed:
            state["next_mark"] += state["interval"]
    if elapsed >= DURATION_S:
        if not rows or rows[-1][0] < DURATION_S - 0.1:
            record(DURATION_S)
        state["mode"] = "DONE"
        state["warning"] = ""
        queue_audio("done", urgent=True)
        print("TEST COMPLETE:", state["file"])


def as_text(value, decimals):
    return "--" if value is None else ("%." + str(decimals) + "f") % value


def update_oled(now):
    global last_oled_ms
    if time.ticks_diff(now, last_oled_ms) < 500:
        return
    last_oled_ms = now
    try:
        oled.fill(0)
        oled.text("LAB %s %03d" % (state["mode"], int(state["elapsed"])), 0, 0)
        if state["tag"]:
            msg = "AI:ID%d %s" % (state["tag"], "OK" if state["visible"] else "SAVED")
        else:
            msg = "AI:WAITING"
        oled.text(msg[:16], 0, 10)
        oled.text("V:" + as_text(state["v"], 3) + "V", 0, 20)
        oled.text("I:" + as_text(state["i"], 2) + "mA", 0, 30)
        oled.text("P:" + as_text(state["p"], 2) + "mW", 0, 40)
        oled.text("T:" + as_text(state["t"], 1) + "C", 0, 50)
        oled.show()
    except Exception as exc:
        print("OLED ERROR:", exc)


def service_hardware():
    now = time.ticks_ms()
    update_temperature(now)
    update_sensor(now)
    update_husky(now)
    update_experiment(now)
    update_audio(now)
    update_oled(now)


def wifi_diagnostic(wifi):
    try:
        wifi.disconnect()
        nearby = wifi.scan()
        matching = [item for item in nearby
                    if item[0].decode("utf-8", "ignore") == WIFI_SSID]
        if matching:
            best = max(matching, key=lambda x: x[3])
            print("SCHOOL SSID VISIBLE. RSSI:", best[3], "SECURITY:", best[4])
        else:
            print("SCHOOL SSID NOT FOUND IN SCAN (could be hidden or out of range)")
    except Exception as exc:
        print("WIFI SCAN UNAVAILABLE:", exc)


def start_backup_ap(sta=None):
    if sta is not None:
        try:
            sta.disconnect()
        except Exception:
            pass
        sta.active(False)
    try:
        ap = network.WLAN(network.AP_IF)
    except AttributeError:
        ap = network.WLAN(network.WLAN.IF_AP)
    ap.active(False)
    try:
        ap.config(ssid=BACKUP_SSID, security=3, key=BACKUP_PASSWORD)
    except (TypeError, ValueError):
        ap.config(ssid=BACKUP_SSID, security=3, password=BACKUP_PASSWORD)
    ap.active(True)
    for _ in range(30):
        if ap.active():
            break
        service_hardware()
        time.sleep_ms(100)
    if not ap.active():
        raise RuntimeError("Backup AP could not start")
    time.sleep_ms(500)
    ip = ap.ifconfig()[0]
    print("BACKUP WIFI ACTIVE:", BACKUP_SSID)
    print("BACKUP WIFI PASSWORD:", BACKUP_PASSWORD)
    print("OPEN ON PHONE: http://%s/" % ip)
    return ap, "BACKUP", ip


def connect_wifi_or_backup():
    if FORCE_BACKUP_AP:
        print("BACKUP WIFI FORCED BY CONFIG")
        return start_backup_ap()
    wifi = network.WLAN(network.STA_IF)
    wifi.active(True)
    if not wifi.isconnected():
        print("CONNECTING SCHOOL WIFI:", WIFI_SSID)
        try:
            wifi.connect(WIFI_SSID, WIFI_PASSWORD)
        except Exception as exc:
            print("WIFI CONNECT ERROR:", exc)
        deadline = time.ticks_add(time.ticks_ms(), WIFI_TIMEOUT_MS)
        last_report = time.ticks_add(time.ticks_ms(), -2500)
        failure_codes = (
            getattr(network, "STAT_WRONG_PASSWORD", -3),
            getattr(network, "STAT_NO_AP_FOUND", -2),
            getattr(network, "STAT_CONNECT_FAIL", -1)
        )
        while not wifi.isconnected() and time.ticks_diff(deadline, time.ticks_ms()) > 0:
            now = time.ticks_ms()
            if time.ticks_diff(now, last_report) >= 2000:
                print("WIFI STATUS:", wifi.status())
                last_report = now
            if wifi.status() in failure_codes:
                break
            service_hardware()
            time.sleep_ms(100)
    if wifi.isconnected():
        ip = wifi.ifconfig()[0]
        print("SCHOOL WIFI CONNECTED:", WIFI_SSID)
        print("PICO IP:", ip)
        print("OPEN ON PHONE: http://%s/" % ip)
        return wifi, "SCHOOL", ip
    print("SCHOOL WIFI CONNECTION FAILED/TIMED OUT. STATUS:", wifi.status())
    print("Wi-Fi status 1 means still connecting, not proof of wrong password")
    wifi_diagnostic(wifi)
    print("STARTING BACKUP ACCESS POINT...")
    return start_backup_ap(wifi)


last_wifi_check_ms = time.ticks_add(time.ticks_ms(), -10000)
wifi_disconnected_since = None

def maintain_wifi(now):
    global last_wifi_check_ms, wifi_disconnected_since
    global network_iface, network_mode, network_ip
    if network_mode != "SCHOOL" or network_iface is None:
        return
    if time.ticks_diff(now, last_wifi_check_ms) < 5000:
        return
    last_wifi_check_ms = now
    wifi = network_iface
    try:
        if wifi.isconnected():
            if wifi_disconnected_since is not None:
                print("SCHOOL WIFI RECONNECTED")
            wifi_disconnected_since = None
            new_ip = wifi.ifconfig()[0]
            if new_ip != network_ip:
                network_ip = new_ip
                print("NEW PICO IP: http://%s/" % new_ip)
        else:
            if wifi_disconnected_since is None:
                wifi_disconnected_since = now
                print("SCHOOL WIFI LOST - reconnecting")
                try:
                    wifi.connect(WIFI_SSID, WIFI_PASSWORD)
                except OSError as exc:
                    print("RECONNECT ERROR:", exc)
            elif time.ticks_diff(now, wifi_disconnected_since) >= 20000:
                print("SCHOOL WIFI DID NOT RECOVER. SWITCHING TO BACKUP AP")
                network_iface, network_mode, network_ip = start_backup_ap(wifi)
                wifi_disconnected_since = None
    except Exception as exc:
        print("WIFI MONITOR ERROR:", exc)


def send_response(client, body, ctype="application/json; charset=utf-8", status="200 OK", filename=None):
    if isinstance(body, str):
        body = body.encode("utf-8")
    head = ("HTTP/1.1 %s\r\nContent-Type: %s\r\nCache-Control: no-store\r\n"
            "Connection: close\r\nContent-Length: %d\r\n" % (status, ctype, len(body)))
    if filename:
        head += 'Content-Disposition: attachment; filename="%s"\r\n' % filename
    client.write((head + "\r\n").encode())
    for pos in range(0, len(body), 512):
        client.write(body[pos:pos + 512])


def sample_name(tag):
    return SAMPLE_NAMES.get(tag, "ID %d" % tag) if tag else ""


def get_status():
    return {
        "state": state["mode"], "interval": state["interval"],
        "elapsed": round(state["elapsed"], 2), "run_id": state["run_id"],
        "records": len(rows), "tag": state["tag"],
        "has_tag": bool(state["tag"]), "visible": state["visible"],
        "sample_name": sample_name(state["tag"]),
        "run_sample_name": sample_name(state["run_tag"]),
        "v": state["v"], "i": state["i"],
        "p": state["p"], "t": state["t"],
        "warning": state["warning"],
        "mp3_enabled": mp3 is not None,
        "sound_muted": sound_muted,
        "sound_volume": sound_volume,
        "network_mode": network_mode,
        "network_ip": network_ip
    }


def handle_client(client):
    try:
        client.settimeout(6)
        request = client.recv(1024)
        if not request:
            return
        parts = request.split(b"\r\n", 1)[0].split(b" ")
        if len(parts) < 2:
            return
        path = parts[1].decode()
        route, _, query = path.partition("?")
        if route == "/":
            print("WEB: dashboard opened")
            send_response(client, PAGE, "text/html; charset=utf-8")
        elif route == "/api/status":
            send_response(client, ujson.dumps(get_status()))
        elif route == "/api/data":
            start = 0
            for q in query.split("&"):
                if q.startswith("from="):
                    try:
                        start = max(0, int(q[5:]))
                    except ValueError:
                        start = 0
            send_response(client, ujson.dumps(rows[start:]))
        elif route == "/api/start":
            gap = DEFAULT_INTERVAL
            for q in query.split("&"):
                if q.startswith("interval="):
                    try:
                        gap = int(q[9:])
                    except ValueError:
                        gap = -1
            ok, error = start_test(gap)
            send_response(client, ujson.dumps({"ok": ok, "error": error, "run_id": state["run_id"]}))
        elif route == "/api/stop":
            send_response(client, ujson.dumps({"ok": stop_test()}))
        elif route == "/api/audio":
            params = {}
            for q in query.split("&"):
                if "=" in q:
                    k, v = q.split("=", 1)
                    params[k] = v
            if "mute" in params:
                if params["mute"] not in ("0", "1"):
                    ok, error = False, "Invalid mute value"
                else:
                    ok, error = set_mute(params["mute"] == "1")
            elif "volume" in params:
                ok, error = set_volume(params["volume"])
            else:
                ok, error = False, "Missing audio parameter"
            send_response(client, ujson.dumps({"ok": ok, "error": error,
                                               "muted": sound_muted,
                                               "volume": sound_volume}))
        elif route == "/csv":
            if not state["file"]:
                send_response(client, "No data", "text/plain", "404 Not Found")
            else:
                with open(state["file"], "rb") as f:
                    content = f.read()
                send_response(client, content, "text/csv; charset=utf-8", filename=state["file"])
        elif route == "/favicon.ico":
            send_response(client, b"", "image/x-icon", "204 No Content")
        else:
            send_response(client, "Not Found", "text/plain", "404 Not Found")
    except Exception as exc:
        print("HTTP ERROR:", exc)
    finally:
        client.close()
        gc.collect()


def main():
    global network_iface, network_mode, network_ip
    print("BATTERY LAB FINAL v6 - NO STARTUP MUSIC")
    oled.fill(0)
    oled.text("BATTERY LAB", 0, 0)
    oled.text("CONNECT WIFI...", 0, 18)
    oled.show()
    if mp3 is not None:
        # Explicitly stop playback after a Pico soft reboot; the MP3 module
        # may remain powered while MicroPython restarts.
        time.sleep_ms(200)
        send_mp3("AT+STOP")
        time.sleep_ms(150)
        send_mp3("AT+VOL=%d" % (0 if sound_muted else sound_volume))
        time.sleep_ms(150)
        # Play each requested announcement only once. Do not play any file now.
        send_mp3("AT+REPEATMODE=5")
    # NO STARTUP AUDIO. The song 0001.mp3 is never requested.
    # Voice announcements are triggered only by actual events.
    network_iface, network_mode, network_ip = connect_wifi_or_backup()
    server = socket.socket()
    try:
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    except OSError:
        pass
    server.bind(("0.0.0.0", 80))
    server.listen(3)
    server.settimeout(0.035)
    print("BATTERY LAB READY: http://%s/" % network_ip)
    try:
        while True:
            now = time.ticks_ms()
            update_temperature(now)
            update_sensor(now)
            update_husky(now)
            update_experiment(now)
            update_audio(now)
            update_oled(now)
            maintain_wifi(now)
            try:
                client, _ = server.accept()
            except OSError:
                client = None
            if client is not None:
                handle_client(client)
            time.sleep_ms(10)
    finally:
        server.close()
        if network_iface is not None:
            network_iface.active(False)

main()

