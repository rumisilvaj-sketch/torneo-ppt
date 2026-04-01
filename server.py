from flask import Flask, render_template_string
from flask_socketio import SocketIO, emit
from flask_cors import CORS
import os, socket as _s

app = Flask(__name__)
app.config['SECRET_KEY'] = 'torneo-ppt-secret-2024'
CORS(app)
socketio = SocketIO(app, cors_allowed_origins="*", async_mode="eventlet")

# ── Estado global ─────────────────────────────────────────────────
state = {
    "players": [],
    "phase": "lobby",
    "currentA": 0,
    "currentB": 1,
    "nextIdx": 2,
    "round": 1,
    "picks": {},
    "logs": [],
    "champion": None
}

WINS = {"piedra": "tijera", "papel": "piedra", "tijera": "papel"}
ICONS = {"piedra": "🪨", "papel": "📄", "tijera": "✂️"}

def active():
    return [p for p in state["players"] if not p["eliminated"]]

def log(msg, kind="sys"):
    state["logs"].append({"msg": msg, "kind": kind})
    if len(state["logs"]) > 60:
        state["logs"] = state["logs"][-60:]

def push():
    ap = active()
    socketio.emit("state", {
        "phase": state["phase"],
        "players": state["players"],
        "active": ap,
        "currentA": state["currentA"],
        "currentB": state["currentB"],
        "round": state["round"],
        "logs": state["logs"][-30:],
        "champion": state["champion"],
        "picked": list(state["picks"].keys())
    })

@app.route("/")
def index():
    return render_template_string(HTML)

@socketio.on("connect")
def on_connect():
    push()

@socketio.on("join")
def on_join(data):
    name = (data.get("name") or "").strip()
    cmd  = (data.get("cmd") or "").strip().lower()
    if cmd in ["/reiniciar", "/volver"]:
        m = next((p for p in state["players"] if p["name"].lower() == name.lower()), None)
        if m:
            m["sid"] = data.get("sid", "")
            log(f"{m['name']} ha regresado al torneo.")
        else:
            emit("err", {"msg": f'No se encontró "{name}". Verifica tu nombre.'})
        push(); return
    if not name:
        emit("err", {"msg": "Escribe tu nombre."}); return
    if len(active()) >= 5:
        emit("err", {"msg": "Sala llena (5/5). ¡Gracias por querer jugar!"}); return
    if any(p["name"].lower() == name.lower() for p in state["players"]):
        emit("err", {"msg": "Ese nombre ya está registrado."}); return
    if state["phase"] != "lobby":
        emit("err", {"msg": "El torneo ya comenzó. Usa /volver si eres jugador registrado."}); return
    pos = len(state["players"]) + 1
    state["players"].append({"name": name, "sid": "", "eliminated": False})
    log(f"{name} se unió como jugador {pos}.")
    push()

@socketio.on("start")
def on_start():
    if len(active()) < 2:
        emit("err", {"msg": "Necesitas al menos 2 jugadores."}); return
    state.update({"phase":"battle","currentA":0,"currentB":1,"nextIdx":2,"round":1,"picks":{}})
    log("¡El torneo ha comenzado! Que la mejor mano gane.")
    push()

@socketio.on("pick")
def on_pick(data):
    if state["phase"] != "battle": return
    ap = active()
    if state["currentA"] >= len(ap) or state["currentB"] >= len(ap): return
    pA = ap[state["currentA"]]["name"]
    pB = ap[state["currentB"]]["name"]
    name = (data.get("name") or "").strip()
    choice = data.get("choice", "")
    if name not in [pA, pB]:
        emit("err", {"msg": "No es tu turno en este duelo."}); return
    if name in state["picks"]: return
    state["picks"][name] = choice
    other = pB if name == pA else pA
    log(f"{name} ha elegido. Esperando a {other}...")
    push()
    if pA in state["picks"] and pB in state["picks"]:
        resolve()

def resolve():
    ap = active()
    pA = ap[state["currentA"]]["name"]
    pB = ap[state["currentB"]]["name"]
    cA, cB = state["picks"][pA], state["picks"][pB]
    if cA == cB:
        log(f"¡Empate! {pA} {ICONS[cA]} vs {pB} {ICONS[cB]} — Se repite el duelo.")
        state["picks"] = {}
        push(); return
    wn, ln = (pA, pB) if WINS[cA] == cB else (pB, pA)
    log(f"{wn} {ICONS[state['picks'][wn]]} venció a {ln} {ICONS[state['picks'][ln]]}.", "win")
    log(f"{ln} ha sido eliminado. ¡Gracias por jugar!", "lose")
    next(p for p in state["players"] if p["name"] == ln)["eliminated"] = True
    state["picks"] = {}
    ap2 = active()
    if len(ap2) == 1:
        state["phase"] = "champion"
        state["champion"] = ap2[0]["name"]
        log(f"¡{ap2[0]['name']} es el CAMPEÓN del torneo!", "champ")
        push(); return
    state["currentA"] = 0
    ni = state["nextIdx"]
    state["currentB"] = ni if ni < len(ap2) else 1
    state["nextIdx"] = state["currentB"] + 1
    nxt = ap2[state["currentB"]]["name"]
    log(f"¡Felicidades {wn}! Tu siguiente rival: {nxt}.", "win")
    state["round"] += 1
    push()

@socketio.on("reset")
def on_reset():
    state.update({"players":[],"phase":"lobby","currentA":0,"currentB":1,
                  "nextIdx":2,"round":1,"picks":{},"logs":[],"champion":None})
    push()

# ── HTML completo embebido ────────────────────────────────────────
HTML = """<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Torneo PPT</title>
<script src="https://cdn.socket.io/4.7.5/socket.io.min.js"></script>
<style>
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:system-ui,sans-serif;background:#f4f4f0;min-height:100vh;color:#111}
.wrap{max-width:460px;margin:0 auto;padding:1.4rem 1rem}
.card{background:#fff;border:1px solid #e4e4e0;border-radius:14px;padding:1.2rem 1.4rem;margin-bottom:.9rem}
h1{font-size:20px;font-weight:700;margin-bottom:2px}
.sub{font-size:13px;color:#777;margin-bottom:1.2rem}
input{width:100%;padding:9px 12px;font-size:14px;border:1px solid #ddd;border-radius:8px;background:#fafaf8;color:#111;margin-bottom:8px}
input:focus{outline:none;border-color:#888}
.btn{width:100%;padding:10px;font-size:14px;font-weight:500;border:1px solid #ddd;border-radius:9px;background:transparent;color:#111;cursor:pointer;transition:.12s}
.btn:hover{background:#f0f0ea}
.btn-p{background:#111;color:#fff;border-color:transparent}
.btn-p:hover{opacity:.82;background:#111}
.btn-p:disabled{opacity:.35;cursor:not-allowed}
.g2{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:4px}
.g3{display:grid;grid-template-columns:repeat(3,1fr);gap:9px;margin:10px 0}
.cBtn{padding:1rem .3rem;border:1px solid #ddd;border-radius:12px;background:#fafaf8;cursor:pointer;text-align:center;transition:.12s;-webkit-tap-highlight-color:transparent}
.cBtn:hover{border-color:#999}
.cBtn.sel{border:2.5px solid #111}
.cBtn.off{opacity:.45;cursor:default;pointer-events:none}
.ic{font-size:28px;display:block;margin-bottom:3px}
.lbl{font-size:12px;color:#666}
.prow{display:flex;align-items:center;justify-content:space-between;padding:7px 10px;background:#f4f4f0;border-radius:8px;margin-bottom:6px;font-size:14px}
.av{width:30px;height:30px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:11px;font-weight:700;flex-shrink:0;margin-right:8px}
.badge{font-size:11px;padding:2px 10px;border-radius:20px;font-weight:600}
.bw{background:#fef3c7;color:#92400e}
.bf{background:#dbeafe;color:#1e40af}
.be{background:#fee2e2;color:#991b1b}
.bv{background:#dcfce7;color:#166534}
.bc{background:#ede9fe;color:#5b21b6}
.log{max-height:170px;overflow-y:auto;display:flex;flex-direction:column;gap:5px}
.lm{font-size:13px;padding:7px 10px;border-radius:8px;line-height:1.45}
.lm.sys{background:#f4f4f0;color:#555}
.lm.win{background:#dcfce7;color:#14532d}
.lm.lose{background:#fee2e2;color:#7f1d1d}
.lm.champ{background:#ede9fe;color:#3b0764;font-weight:600}
.stl{font-size:11px;font-weight:700;color:#999;text-transform:uppercase;letter-spacing:.05em;margin-bottom:8px}
.vs{font-size:19px;font-weight:700;text-align:center;margin:5px 0 3px}
.msg{font-size:13px;color:#666;text-align:center;min-height:18px;margin-bottom:4px}
.err-box{font-size:13px;color:#b91c1c;background:#fee2e2;padding:9px 13px;border-radius:9px;margin-bottom:9px;display:none}
.hidden{display:none}
.champ-c{text-align:center;padding:1.6rem 1rem}
.you{font-size:10px;background:#dbeafe;color:#1e40af;padding:2px 6px;border-radius:10px;margin-left:5px}
</style>
</head>
<body>
<div class="wrap">
<div id="errBox" class="err-box"></div>

<!-- LOBBY -->
<div id="sLobby">
  <div class="card">
    <h1>Torneo PPT 🏆</h1>
    <p class="sub">Comparte el enlace de esta página con todos los jugadores</p>
    <p class="stl">Jugadores (<span id="lCount">0</span>/5)</p>
    <div id="lList" style="margin-bottom:10px"></div>
    <input id="iName" type="text" placeholder="Tu nombre..." maxlength="18"/>
    <input id="iCmd"  type="text" placeholder="/reiniciar o /volver si te desconectaste..." maxlength="30"/>
    <div class="g2">
      <button class="btn" onclick="doJoin()">Unirse</button>
      <button class="btn btn-p" id="btnStart" onclick="doStart()" disabled>Iniciar torneo</button>
    </div>
    <p style="font-size:12px;color:#999;text-align:center;margin-top:8px">Mínimo 2 jugadores para iniciar</p>
  </div>
</div>

<!-- BATTLE -->
<div id="sBattle" class="hidden">
  <div class="card">
    <p class="stl">Duelo — Ronda <span id="rNum">1</span></p>
    <div class="vs" id="vsLbl"></div>
    <div class="g3">
      <div class="cBtn" id="bPiedra" onclick="doPick('piedra',this)"><span class="ic">🪨</span><span class="lbl">Piedra</span></div>
      <div class="cBtn" id="bPapel"  onclick="doPick('papel',this)"><span class="ic">📄</span><span class="lbl">Papel</span></div>
      <div class="cBtn" id="bTijera" onclick="doPick('tijera',this)"><span class="ic">✂️</span><span class="lbl">Tijera</span></div>
    </div>
    <p class="msg" id="pickMsg"></p>
  </div>
  <div class="card">
    <p class="stl">Estado del torneo</p>
    <div id="bracket"></div>
  </div>
  <div class="card">
    <p class="stl">Historial</p>
    <div class="log" id="log"></div>
  </div>
</div>

<!-- CHAMPION -->
<div id="sChamp" class="hidden">
  <div class="card champ-c">
    <div style="font-size:52px;margin-bottom:10px">🏆</div>
    <p style="font-size:22px;font-weight:700" id="champName"></p>
    <p style="font-size:14px;color:#777;margin-top:5px">Campeón del torneo</p>
  </div>
  <div class="card">
    <p class="stl">Historial final</p>
    <div class="log" id="log2"></div>
  </div>
  <button class="btn" style="margin-top:4px" onclick="doReset()">Nuevo torneo</button>
</div>
</div>

<script>
const AV=[
  {bg:'#dbeafe',tx:'#1e3a8a'},{bg:'#dcfce7',tx:'#14532d'},
  {bg:'#fef3c7',tx:'#78350f'},{bg:'#fce7f3',tx:'#831843'},
  {bg:'#ede9fe',tx:'#4c1d95'}
];
let myName='', myPick=null;
const socket = io();

socket.on('state', s => render(s));
socket.on('err',   d => showErr(d.msg));

function showErr(m){
  const e=document.getElementById('errBox');
  e.textContent=m; e.style.display='block';
  clearTimeout(showErr._t);
  showErr._t=setTimeout(()=>e.style.display='none',3500);
}

function ini(n){return n.slice(0,2).toUpperCase()}

function render(s){
  show('sLobby',   s.phase==='lobby');
  show('sBattle',  s.phase==='battle');
  show('sChamp',   s.phase==='champion');
  if(s.phase==='lobby')     rLobby(s);
  if(s.phase==='battle')    rBattle(s);
  if(s.phase==='champion')  rChamp(s);
  rLog(s.logs,'log');
  rLog(s.logs,'log2');
}

function show(id,v){document.getElementById(id).classList.toggle('hidden',!v)}

function rLobby(s){
  const ap=s.players.filter(p=>!p.eliminated);
  document.getElementById('lCount').textContent=ap.length;
  document.getElementById('lList').innerHTML=ap.map((p,i)=>{
    const c=AV[i%5];
    return `<div class="prow">
      <div style="display:flex;align-items:center">
        <div class="av" style="background:${c.bg};color:${c.tx}">${ini(p.name)}</div>
        ${p.name}${p.name===myName?'<span class="you">tú</span>':''}
      </div>
      <span class="badge bw">Listo</span></div>`;
  }).join('');
  document.getElementById('btnStart').disabled=ap.length<2;
}

function rBattle(s){
  const ap=s.active||[];
  if(ap.length<2) return;
  const pA=ap[s.currentA], pB=ap[s.currentB];
  if(!pA||!pB) return;
  document.getElementById('vsLbl').textContent=`${pA.name}  vs  ${pB.name}`;
  document.getElementById('rNum').textContent=s.round;
  const fighter=myName===pA.name||myName===pB.name;
  const picked=s.picked.includes(myName);
  ['Piedra','Papel','Tijera'].forEach(o=>{
    const b=document.getElementById('b'+o);
    b.classList.toggle('off',!fighter||picked);
    b.classList.toggle('sel', myPick===o.toLowerCase()&&fighter);
  });
  document.getElementById('pickMsg').textContent=
    !fighter ? '👀 Eres espectador en este duelo.' :
    picked   ? '✅ Ya elegiste. Esperando al rival...' :
               '⚔️ ¡Es tu turno! Elige tu arma.';
  rBracket(s);
}

function rBracket(s){
  const el=document.getElementById('bracket');
  const ap=s.active||[];
  const elim=(s.players||[]).filter(p=>p.eliminated);
  el.innerHTML=ap.map((p,i)=>{
    const c=AV[i%5], f=i===s.currentA||i===s.currentB;
    return `<div class="prow">
      <div style="display:flex;align-items:center">
        <div class="av" style="background:${c.bg};color:${c.tx}">${ini(p.name)}</div>
        ${p.name}${p.name===myName?'<span class="you">tú</span>':''}
      </div>
      <span class="badge ${f?'bf':'bw'}">${f?'En duelo':'Espera'}</span></div>`;
  }).join('')+elim.map(p=>
    `<div class="prow" style="opacity:.4">
      <div style="display:flex;align-items:center">
        <div class="av" style="background:#eee;color:#999">${ini(p.name)}</div>${p.name}
      </div>
      <span class="badge be">Eliminado</span></div>`
  ).join('');
}

function rChamp(s){
  document.getElementById('champName').textContent=s.champion||'';
}

function rLog(logs,id){
  const el=document.getElementById(id);
  if(!el) return;
  el.innerHTML=(logs||[]).map(l=>`<div class="lm ${l.kind}">${l.msg}</div>`).join('');
  el.scrollTop=el.scrollHeight;
}

function doJoin(){
  const name=document.getElementById('iName').value.trim();
  const cmd =document.getElementById('iCmd').value.trim();
  if(!name&&!cmd){showErr('Escribe tu nombre.');return}
  myName=name||myName; myPick=null;
  socket.emit('join',{name,cmd,sid:socket.id});
  document.getElementById('iName').value='';
  document.getElementById('iCmd').value='';
}
function doStart(){socket.emit('start')}
function doPick(opt,el){
  if(el.classList.contains('off')) return;
  myPick=opt;
  ['Piedra','Papel','Tijera'].forEach(o=>document.getElementById('b'+o).classList.remove('sel'));
  el.classList.add('sel');
  socket.emit('pick',{name:myName,choice:opt});
}
function doReset(){myName='';myPick=null;socket.emit('reset')}
</script>
</body>
</html>"""

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    socketio.run(app, host="0.0.0.0", port=port)
