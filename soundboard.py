import ctypes
import ctypes.wintypes
import inspect
import json
import os
import sys
import threading
import time
import uuid
import pygame
import webview

try:
    import hid
except ImportError:
    hid = None

APP_DIR = os.path.dirname(sys.executable) if getattr(sys, "frozen", False) else os.path.dirname(os.path.abspath(__file__))
RES_DIR = getattr(sys, "_MEIPASS", APP_DIR)
DATA_PATH = os.path.join(APP_DIR, "soundboard_data.json")

def find_icon():
    for name in ("app_icon.ico", "icon.ico"):
        candidate = os.path.join(RES_DIR, name)
        if os.path.exists(candidate): return candidate
    return None

ICON_PATH = find_icon()
WM_HOTKEY = 0x0312
WM_APP_SYNC = 0x8001
WM_QUIT = 0x0012
MOD_NOREPEAT = 0x4000

HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Dumbpad Soundboard</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
:root{
  --bg:#0b0d12;--panel:#12151c;--tile:#171b24;--tile-hi:#1d2230;--border:#262c3b;
  --text:#e8ebf3;--muted:#7d869c;--accent:#7c5cff;--accent2:#22d3ee;--danger:#ff4d6d;
}
*{box-sizing:border-box;margin:0;padding:0}
html,body{height:100%}
body{background:radial-gradient(1200px 600px at 10% -10%,#1a1440 0%,transparent 60%),radial-gradient(900px 500px at 110% 10%,#06303a 0%,transparent 55%),var(--bg);color:var(--text);font-family:"Segoe UI Variable","Segoe UI",Inter,system-ui,sans-serif;overflow:hidden;user-select:none}
.app{display:flex;flex-direction:column;height:100vh}

header{display:flex;align-items:center;gap:14px;padding:18px 26px;border-bottom:1px solid var(--border);background:rgba(18,21,28,.7);backdrop-filter:blur(10px)}
.brand{display:flex;align-items:center;gap:12px;flex:1}
.logo{width:38px;height:38px;border-radius:11px;background:linear-gradient(180deg,#5b6ef5,#1b1f3b);display:grid;place-items:center;box-shadow:0 6px 24px rgba(91,110,245,.4)}
.logo svg{width:22px;height:22px;fill:#fff}
.brand h1{font-size:18px;font-weight:700;letter-spacing:.2px}
.brand p{font-size:12px;color:var(--muted);margin-top:2px}
.btn{border:1px solid var(--border);background:var(--tile);color:var(--text);padding:10px 16px;border-radius:12px;font:600 13px inherit;cursor:pointer;display:inline-flex;align-items:center;gap:8px;transition:all .2s ease}
.btn:hover{background:var(--tile-hi);border-color:#3a4258;}
.btn:active{transform:scale(.95)}
.btn.primary{background:linear-gradient(135deg,var(--accent),#5b8cff);border-color:transparent;color:#fff;box-shadow:0 8px 26px rgba(124,92,255,.4)}
.btn.primary:hover{box-shadow:0 10px 34px rgba(124,92,255,.65);filter:brightness(1.08)}
.btn.danger{color:var(--danger);border-color:rgba(255,77,109,.35);background:rgba(255,77,109,.08)}
.btn.danger:hover{background:rgba(255,77,109,.18);border-color:var(--danger)}
.btn svg{width:15px;height:15px;fill:currentColor}

.toolbar { display: flex; justify-content: space-between; align-items: center; padding: 10px 26px; border-bottom: 1px solid var(--border); background: rgba(12, 15, 21, 0.8); }
.layers { display: flex; gap: 8px; }
.layer-btn { background: transparent; border: 1px solid transparent; color: var(--muted); padding: 6px 14px; border-radius: 8px; cursor: pointer; font-size: 13px; font-weight: 700; transition: all 0.2s; }
.layer-btn:hover { color: var(--text); background: rgba(255,255,255,0.05); }
.layer-btn.active { background: rgba(124,92,255,0.2); color: #fff; border-color: rgba(124,92,255,0.5); }

main{flex:1;overflow-y:auto;padding:26px}
main::-webkit-scrollbar{width:10px}
main::-webkit-scrollbar-thumb{background:#262c3b;border-radius:10px}

.dumbpad-section { display: flex; flex-direction: column; align-items: center; justify-content: center; margin-bottom: 30px; position: relative; margin-top: 15px; }
.pad-wrapper { perspective: 1000px; padding: 20px; }
.pad-3d { display: grid; grid-template-columns: repeat(5, 54px); grid-template-rows: repeat(4, 54px); gap: 8px; background: #dbccc0; padding: 16px; border-radius: 12px; transform: rotateX(10deg) scale(1.05); transform-style: preserve-3d; box-shadow: 0px 20px 30px rgba(0,0,0,0.7), inset -2px -2px 10px rgba(0,0,0,0.1), inset 2px 2px 10px rgba(255,255,255,0.8); transition: box-shadow 0.3s ease; position: relative;}
.pad-3d::before { content: ""; position: absolute; top: 10px; left: 10px; right: 10px; bottom: 10px; background: #252322; border-radius: 8px; transform: translateZ(1px); box-shadow: inset 0 5px 15px rgba(0,0,0,0.9); }
.pad-key { background: #232221; border: 1px solid #1a1919; border-radius: 5px; transform: translateZ(10px); display: flex; flex-direction: column; align-items: center; justify-content: center; color: #dfcdc0; box-shadow: 0px 4px 6px rgba(0,0,0,0.8), inset 0 1px 2px rgba(255,255,255,0.15); transition: all 0.15s ease; position: relative; z-index: 2; cursor: pointer; user-select: none; }
.pad-key::after { content: ""; position: absolute; inset: -4px; background: var(--accent); filter: blur(10px); opacity: 0; z-index: -1; transform: translateZ(-5px); border-radius: 8px; transition: all 0.3s ease; }
.pad-key.empty { visibility: hidden; pointer-events: none; }
.pad-key:hover { transform: translateZ(13px); background: #2c2a29; }
.pad-key:active { transform: translateZ(3px); box-shadow: 0px 1px 3px rgba(0,0,0,0.8); }
.pad-key.playing { background: var(--accent); color: #fff; text-shadow: 0 0 5px rgba(0,0,0,0.5); }
.pad-key.playing::after { opacity: 1; filter: blur(15px); inset: -6px; }

.key-label { font-size: 11px; font-weight: 800; opacity: 0.9; }
.sound-label { font-size: 9px; color: var(--accent2); margin-top: 3px; max-width: 90%; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.pad-key.playing .sound-label { color: #fff; }

.grid-title { margin-bottom: 16px; font-size: 16px; color: var(--text); border-bottom: 1px solid var(--border); padding-bottom: 8px; display:flex; justify-content:space-between; align-items: center;}
.grid-hint { font-size:12px; color:var(--ok); font-weight:bold; display:flex; align-items:center; gap:6px;}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(176px,1fr));gap:16px}
.tile{position:relative;aspect-ratio:1/0.92;border-radius:18px;background:linear-gradient(160deg,var(--tile-hi),var(--tile));border:1px solid var(--border);padding:14px;display:flex;flex-direction:column;justify-content:space-between;cursor:pointer;overflow:hidden;transition:transform .14s ease,border-color .2s ease;animation:pop .35s ease both}
.tile:hover{border-color:rgba(124,92,255,.7);box-shadow:0 0 0 1px rgba(124,92,255,.35),0 10px 34px rgba(124,92,255,.25)}
.tile.playing{border-color:var(--accent);animation:pulse 1s ease-in-out infinite}
.tile.missing{border-style:dashed;border-color:rgba(255,77,109,.5)}
@keyframes pop{from{opacity:0;transform:scale(.9) translateY(8px)}to{opacity:1;transform:none}}
@keyframes pulse{0%,100%{box-shadow:0 0 0 0 rgba(34,211,238,.3),0 0 18px rgba(34,211,238,.1)}50%{box-shadow:0 0 0 4px rgba(34,211,238,0),0 0 25px rgba(34,211,238,.4)}}

.tile-top{display:flex;justify-content:space-between;align-items:flex-start;position:relative;z-index:1}
.key{min-width:34px;height:34px;padding:0 10px;border-radius:10px;background:#0c0f15;border:1px solid var(--border);border-bottom-width:3px;display:grid;place-items:center;font:700 13px monospace;color:var(--accent2)}
.play{width:32px;height:32px;border-radius:50%;border:1px solid var(--border);background:rgba(255,255,255,.04);display:grid;place-items:center;cursor:pointer;}
.play:hover{background:var(--accent);border-color:var(--accent);}
.play svg{width:12px;height:12px;fill:currentColor;margin-left:2px}
.tile-bottom{position:relative;z-index:1}
.tile-name{font-weight:700;font-size:15px;line-height:1.25;overflow:hidden;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;word-break:break-word}
.tile-meta{margin-top:6px;font-size:12px;color:var(--muted)}
.empty{display:grid;place-items:center;text-align:center;color:var(--muted); padding: 40px;}
.empty h2{color:var(--text);font-size:18px;margin-bottom:8px}

.overlay{position:fixed;inset:0;background:rgba(5,7,10,.62);backdrop-filter:blur(6px);display:grid;place-items:center;opacity:0;visibility:hidden;transition:opacity .25s ease,visibility 0s linear .25s;z-index:50}
.overlay.open{opacity:1;visibility:visible;transition:opacity .25s ease,visibility 0s}
.modal{width:min(480px,92vw);background:linear-gradient(170deg,#181c27,#12151c);border:1px solid var(--border);border-radius:22px;padding:26px;box-shadow:0 30px 80px rgba(0,0,0,.6);transform:scale(.88) translateY(14px);opacity:0;transition:transform .3s cubic-bezier(.2,.9,.3,1.2),opacity .25s ease;max-height:92vh;overflow-y:auto}
.overlay.open .modal{transform:none;opacity:1}
.modal h2{font-size:19px;margin-bottom:20px}
.field{margin-bottom:18px}
.field label{display:block;font-size:11px;font-weight:700;letter-spacing:.9px;text-transform:uppercase;color:var(--muted);margin-bottom:8px}
.row{display:flex;gap:10px;align-items:center}
input[type=text],input[type=number]{width:100%;background:#0c0f15;border:1px solid var(--border);color:var(--text);padding:11px 13px;border-radius:12px;font:500 14px inherit;outline:none;}
input:focus{border-color:var(--accent);box-shadow:0 0 0 3px rgba(124,92,255,.2)}
.file-path{flex:1;min-width:0;background:#0c0f15;border:1px solid var(--border);border-radius:12px;padding:11px 13px;font-size:13px;color:var(--muted);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.file-path.set{color:var(--text)}
.capture{width:100%;height:54px;border-radius:14px;background:#0c0f15;border:1.5px dashed #3a4258;color:var(--muted);font:700 17px monospace;cursor:pointer;transition:all .2s ease}
.capture:hover{border-color:var(--accent)}
.capture.set{color:var(--accent2);border-style:solid;border-color:var(--border)}
input[type=range]{flex:1;-webkit-appearance:none;height:6px;border-radius:6px;background:#262c3b;outline:none}
input[type=range]::-webkit-slider-thumb{-webkit-appearance:none;width:18px;height:18px;border-radius:50%;background:linear-gradient(135deg,var(--accent),var(--accent2));cursor:pointer;}
.dur-num{width:88px!important;flex:none;text-align:center}
.actions{display:flex;gap:10px;margin-top:8px}
.actions .btn{flex:1;justify-content:center;padding:13px}
.actions .ghost{flex:0 0 auto; background: transparent;}
.toast{position:fixed;bottom:24px;left:50%;transform:translate(-50%,30px);background:#1d2230;border:1px solid var(--border);padding:12px 20px;border-radius:14px;font-size:13px;font-weight:600;opacity:0;transition:all .3s ease;z-index:100;pointer-events:none}
.toast.show{opacity:1;transform:translate(-50%,0)}
.hidden{display:none!important}
</style>
</head>
<body>
<div class="app">
  <header>
    <div class="brand">
      <div class="logo"><svg viewBox="0 0 24 24"><rect x="3" y="3" width="7.5" height="7.5" rx="2"/><rect x="13.5" y="3" width="7.5" height="7.5" rx="2"/><rect x="3" y="13.5" width="7.5" height="7.5" rx="2"/><rect x="13.5" y="13.5" width="7.5" height="7.5" rx="2"/></svg></div>
      <div><h1>Dumbpad Soundboard</h1><p id="count">0 sounds</p></div>
    </div>
    <button class="btn" id="btnStop"><svg viewBox="0 0 24 24"><path d="M6 6h12v12H6z"/></svg>Stop All</button>
    <button class="btn" id="btnSync"><svg viewBox="0 0 24 24"><path d="M12 4V1L8 5l4 4V6c3.31 0 6 2.69 6 6 0 1.01-.25 1.97-.7 2.8l1.46 1.46C19.54 15.03 20 13.57 20 12c0-4.42-3.58-8-8-8zm0 14c-3.31 0-6-2.69-6-6 0-1.01.25-1.97.7-2.8L5.24 7.74C4.46 8.97 4 10.43 4 12c0 4.42 3.58 8 8 8v3l4-4-4-4v3z"/></svg>Sync EEPROM</button>
  </header>
  
  <div class="toolbar">
    <div class="layers" id="layerTabs">
       <button class="layer-btn active" data-layer="0">Layer 0</button>
       <button class="layer-btn" data-layer="1">Layer 1</button>
       <button class="layer-btn" data-layer="2">Layer 2</button>
       <button class="layer-btn" data-layer="3">Layer 3</button>
    </div>
  </div>

  <main>
    <div class="dumbpad-section">
       <div class="pad-wrapper">
          <div class="pad-3d" id="dumbpad3d"></div>
       </div>
    </div>
    <div class="grid-title">
      <span id="gridTitle">Layer 0 Sounds</span>
      <span class="grid-hint" id="syncStatus">
        <svg style="width:16px;height:16px;fill:currentColor" viewBox="0 0 24 24"><path d="M9 16.17L4.83 12l-1.42 1.41L9 19 21 7l-1.41-1.41z"/></svg> Hardware VIA Synced
      </span>
    </div>
    <div class="grid" id="grid"></div>
    <div class="empty hidden" id="empty">
       <div><h2>No sounds here</h2><p>Click a physical slot on the 3D model above to add a sound.</p></div>
    </div>
  </main>
</div>

<div class="overlay" id="overlay">
  <div class="modal" id="modal">
    <h2 id="modalTitle">Bind Sound</h2>
    <div class="field">
      <label>Label</label>
      <input type="text" id="inName" placeholder="Sound name" maxlength="60">
    </div>
    <div class="field">
      <label>Audio File</label>
      <div class="row">
        <div class="file-path" id="filePath">No file selected</div>
        <button class="btn" id="btnBrowse">Browse</button>
      </div>
    </div>
    <div class="field">
      <label>Hardware Key (Auto Synced from VIA)</label>
      <button class="capture set" id="btnCapture" style="pointer-events:none;"></button>
    </div>
    <div class="field">
      <label>Start Time (s)</label>
      <div class="row">
        <input type="range" id="inStartRange" min="0" max="9.9" step="0.1" value="0">
        <input type="number" class="dur-num" id="inStart" min="0" step="0.1" value="0">
      </div>
    </div>
    <div class="field">
      <label>End Time (s)</label>
      <div class="row">
        <input type="range" id="inEndRange" min="0.1" max="10" step="0.1" value="10">
        <input type="number" class="dur-num" id="inEnd" min="0.1" step="0.1" value="10">
      </div>
    </div>
    <div class="actions">
      <button class="btn ghost" id="btnCancel">Cancel</button>
      <button class="btn danger hidden" id="btnDelete">Delete</button>
      <button class="btn primary" id="btnSave">Save</button>
    </div>
  </div>
</div>
<div class="toast" id="toast"></div>

<script>
const $ = id => document.getElementById(id);
let tiles = [];
let eepromMap = {}; // Format: "layer_row_col": "KeycodeLabel"
let draft = null;
let currentLayer = 0;
const timers = {};

// Posisi fisik baris dan kolom (sama persis dengan Dumbpad)
const PAD_LAYOUT = [
  [null,    "0_1", "0_2", "0_3", "0_4"],
  [null,    "1_1", "1_2", "1_3", "1_4"],
  [null,    "2_1", "2_2", "2_3", "2_4"],
  ["3_0",   "3_1", "3_2", "3_3", "3_4"]
];

const api = () => window.pywebview.api;
function fmt(s){ return (Math.round(s * 10) / 10).toFixed(1) + "s"; }

function toast(msg){
  const t = $("toast"); t.textContent = msg; t.classList.add("show");
  clearTimeout(toast.t); toast.t = setTimeout(() => t.classList.remove("show"), 2600);
}

function esc(s){ return String(s).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c])); }

function switchLayer(l) {
  currentLayer = parseInt(l);
  document.querySelectorAll(".layer-btn").forEach(btn => btn.classList.toggle("active", parseInt(btn.dataset.layer) === currentLayer));
  $("gridTitle").textContent = "Layer " + currentLayer + " Sounds";
  renderAll();
}

document.querySelectorAll(".layer-btn").forEach(btn => btn.onclick = () => switchLayer(btn.dataset.layer));

function getSlotKeyLabel(slotCoord) {
  const code = currentLayer + "_" + slotCoord;
  return eepromMap[code] || "Empty";
}

function render3DPad() {
  const container = $("dumbpad3d");
  container.innerHTML = "";
  for (let r = 0; r < 4; r++) {
    for (let c = 0; c < 5; c++) {
      const slotCoord = PAD_LAYOUT[r][c];
      const el = document.createElement("div");
      if (!slotCoord) {
        el.className = "pad-key empty";
      } else {
        el.className = "pad-key";
        const keyLabel = getSlotKeyLabel(slotCoord);
        const tile = tiles.find(t => t.slotId === slotCoord && (t.layer || 0) === currentLayer);
        
        el.innerHTML = `<div class="key-label">${esc(keyLabel)}</div>`;
        if (tile) {
           el.innerHTML += `<div class="sound-label">${esc(tile.name)}</div>`;
           el.dataset.id = tile.id;
        } else {
           el.innerHTML += `<div class="sound-label" style="color:var(--muted)">+ Add</div>`;
        }
        el.onclick = () => openModal(tile ? tile.id : null, slotCoord, keyLabel);
      }
      container.appendChild(el);
    }
  }
}

function renderGrid(){
  const grid = $("grid"); grid.innerHTML = "";
  const layerTiles = tiles.filter(t => (t.layer || 0) === currentLayer);
  $("empty").classList.toggle("hidden", layerTiles.length > 0);
  $("count").textContent = layerTiles.length + " sounds";
  
  layerTiles.forEach((t, i) => {
    const el = document.createElement("div");
    el.className = "tile" + (t.missing ? " missing" : "");
    el.dataset.id = t.id; el.style.animationDelay = (i * 25) + "ms";
    const keyDisplay = getSlotKeyLabel(t.slotId);

    el.innerHTML =
      '<div class="tile-top"><div class="key">' + esc(keyDisplay) + '</div>' +
      '<div class="play"><svg viewBox="0 0 24 24"><path d="M8 5v14l11-7z"/></svg></div></div>' +
      '<div class="tile-bottom"><div class="tile-name">' + esc(t.name) + '</div></div>';
    
    el.addEventListener("click", () => openModal(t.id, t.slotId, keyDisplay));
    el.querySelector(".play").addEventListener("click", e => { e.stopPropagation(); api().preview(t.id); });
    grid.appendChild(el);
  });
}

function renderAll() { render3DPad(); renderGrid(); }

function onPlay(id, ms){
  const t = tiles.find(x => x.id === id);
  if (t && t.layer !== undefined && t.layer !== currentLayer) switchLayer(t.layer);
  clearTimeout(timers[id]);
  document.querySelectorAll(`[data-id="${id}"]`).forEach(el => { el.classList.remove("playing"); void el.offsetWidth; el.classList.add("playing"); });
  timers[id] = setTimeout(() => document.querySelectorAll(`[data-id="${id}"]`).forEach(el => el.classList.remove("playing")), ms);
}
function onStop(id){ clearTimeout(timers[id]); document.querySelectorAll(`[data-id="${id}"]`).forEach(el => el.classList.remove("playing")); }
function onStopAll(){ Object.keys(timers).forEach(k => clearTimeout(timers[k])); document.querySelectorAll(".playing").forEach(e => e.classList.remove("playing")); }

function openModal(id, slotCoord, keyLabel){
  editingId = id || null;
  const t = id ? tiles.find(x => x.id === id) : null;
  if(t){ draft = Object.assign({}, t); } 
  else { draft = { name:"", path:"", start:0, end:10, duration:10, length:10, layer: currentLayer, slotId: slotCoord }; }
  
  $("modalTitle").textContent = t ? "Edit Sound" : "Bind Sound";
  $("btnSave").textContent = "Save"; $("btnDelete").classList.toggle("hidden", !t);
  $("inName").value = draft.name; 
  $("btnCapture").textContent = keyLabel || "Unmapped in VIA";
  
  const fp = $("filePath");
  if(draft.path){ fp.textContent = draft.path; fp.classList.add("set"); } 
  else { fp.textContent = "No file selected"; fp.classList.remove("set"); }
  
  $("overlay").classList.add("open");
}

function closeModal(){ $("overlay").classList.remove("open"); }
$("btnCancel").onclick = closeModal;
$("overlay").addEventListener("mousedown", e => { if(e.target === $("overlay")) closeModal(); });

$("btnBrowse").onclick = async () => {
  const r = await api().pick_file();
  if(!r) return;
  if(r.error){ toast(r.error); return; }
  draft.path = r.path; draft.length = r.length; draft.start = 0; draft.end = r.length; draft.duration = r.length;
  if(!$("inName").value.trim()) $("inName").value = r.name;
  $("filePath").textContent = r.path; $("filePath").classList.add("set");
};

$("btnSave").onclick = async () => {
  if(!draft.path){ toast("Select an audio file first"); return; }
  draft.name = $("inName").value.trim(); draft.id = editingId;
  const r = await api().save_tile(draft);
  if(r && r.error){ toast(r.error); return; }
  tiles = r.tiles; renderAll(); closeModal(); toast(editingId ? "Updated" : "Added");
};

$("btnDelete").onclick = async () => {
  if(!editingId) return;
  const r = await api().delete_tile(editingId);
  tiles = r.tiles; renderAll(); closeModal(); toast("Deleted");
};

$("btnStop").onclick = () => api().stop_all();
$("btnSync").onclick = async () => {
  $("syncStatus").innerHTML = "Syncing with hardware...";
  $("syncStatus").style.color = "var(--muted)";
  const r = await api().sync_eeprom();
  if(r.ok) { eepromMap = r.map; renderAll(); $("syncStatus").innerHTML = `<svg style="width:16px;height:16px;fill:currentColor" viewBox="0 0 24 24"><path d="M9 16.17L4.83 12l-1.42 1.41L9 19 21 7l-1.41-1.41z"/></svg> Hardware VIA Synced`; $("syncStatus").style.color = "var(--ok)"; toast("EEPROM Synced!"); }
  else { $("syncStatus").innerHTML = "Sync Failed (Not connected)"; $("syncStatus").style.color = "var(--danger)"; toast("Hardware not found"); }
};

window.addEventListener("pywebviewready", async () => {
  const state = await api().get_state();
  tiles = state.tiles; eepromMap = state.eepromMap; renderAll();
});
</script>
</body>
</html>
"""

# QMK VIA Keycode Translation Map
QMK_TO_VK = {
    0x04: (65, "A"), 0x05: (66, "B"), 0x06: (67, "C"), 0x07: (68, "D"), 0x08: (69, "E"), 0x09: (70, "F"),
    0x0A: (71, "G"), 0x0B: (72, "H"), 0x0C: (73, "I"), 0x0D: (74, "J"), 0x0E: (75, "K"), 0x0F: (76, "L"),
    0x10: (77, "M"), 0x11: (78, "N"), 0x12: (79, "O"), 0x13: (80, "P"), 0x14: (81, "Q"), 0x15: (82, "R"),
    0x16: (83, "S"), 0x17: (84, "T"), 0x18: (85, "U"), 0x19: (86, "V"), 0x1A: (87, "W"), 0x1B: (88, "X"),
    0x1C: (89, "Y"), 0x1D: (90, "Z"), 0x1E: (49, "1"), 0x1F: (50, "2"), 0x20: (51, "3"), 0x21: (52, "4"),
    0x22: (53, "5"), 0x23: (54, "6"), 0x24: (55, "7"), 0x25: (56, "8"), 0x26: (57, "9"), 0x27: (48, "0"),
    0x28: (13, "Enter"), 0x29: (27, "Esc"), 0x2A: (8, "Bksp"), 0x2B: (9, "Tab"), 0x2C: (32, "Space"),
    0x3A: (112, "F1"), 0x3B: (113, "F2"), 0x3C: (114, "F3"), 0x3D: (115, "F4"), 0x3E: (116, "F5"), 0x3F: (117, "F6"),
    0x40: (118, "F7"), 0x41: (119, "F8"), 0x42: (120, "F9"), 0x43: (121, "F10"), 0x44: (122, "F11"), 0x45: (123, "F12"),
    0x46: (44, "Print"), 0x4C: (46, "Del"), 0x4F: (39, "Right"), 0x50: (37, "Left"), 0x51: (40, "Down"), 0x52: (38, "Up"),
    0x59: (97, "Num 1"), 0x5A: (98, "Num 2"), 0x5B: (99, "Num 3"), 0x5C: (100, "Num 4"), 0x5D: (101, "Num 5"),
    0x5E: (102, "Num 6"), 0x5F: (103, "Num 7"), 0x60: (104, "Num 8"), 0x61: (105, "Num 9"), 0x62: (96, "Num 0"),
    0x68: (124, "F13"), 0x69: (125, "F14"), 0x6A: (126, "F15"), 0x6B: (127, "F16"), 0x6C: (128, "F17"),
    0x6D: (129, "F18"), 0x6E: (130, "F19"), 0x6F: (131, "F20"), 0x70: (132, "F21"), 0x71: (133, "F22"),
    0x72: (134, "F23"), 0x73: (135, "F24"), 0x7F: (173, "Mute"), 0x80: (175, "Vol+"), 0x81: (174, "Vol-"),
    0xE8: (179, "Play")
}

def translate_keycode(kc):
    # QMK Layer Toggle MO/TG (0x5100, 0x5200 dll)
    if (kc & 0xFF00) == 0x5100 or (kc & 0xFF00) == 0x5200:
        return (0, f"Layer {(kc & 0x00FF)}")
    if kc in QMK_TO_VK:
        return QMK_TO_VK[kc]
    return (0, f"0x{kc:04X}")

class State:
    def __init__(self):
        self.tiles = []
        self.sounds = {}
        self.mci_stops = {}
        self.channels = {}
        self.eeprom_map = {} 
        self.lock = threading.RLock()
        self.window = None
        self.hk_thread_id = 0
        self.hk_ready = threading.Event()

state = State()

def set_app_id():
    if sys.platform == "win32": ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Dumbpad.Soundboard")

def trigger_hotkey_sync():
    if sys.platform == "win32" and state.hk_thread_id:
        try: ctypes.windll.user32.PostThreadMessageW(state.hk_thread_id, WM_APP_SYNC, 0, 0)
        except Exception: pass

def read_via_eeprom():
    if not hid: return False
    synced_map = {}
    try:
        for devinfo in hid.enumerate():
            if devinfo.get('usage_page') == 0xFF60:
                dev = hid.device()
                dev.open_path(devinfo['path'])
                dev.set_nonblocking(0)
                
                # Baca layer 0, 1, 2, 3
                for layer in range(4):
                    for r in range(4):
                        for c in range(5):
                            # Skip koordinat yang fisik gak ada di dumbpad
                            if (r == 0 and c == 0) or (r == 1 and c == 0) or (r == 2 and c == 0): continue
                            
                            buf = bytearray([0] * 33)
                            buf[1] = 0x12 # id_dynamic_keymap_get_keycode
                            buf[2] = layer
                            buf[3] = r
                            buf[4] = c
                            dev.write(buf)
                            res = dev.read(32, timeout_ms=100)
                            
                            if res and res[0] == 0x12:
                                keycode = (res[4] << 8) | res[5]
                                vk, label = translate_keycode(keycode)
                                code = f"{layer}_{r}_{c}"
                                synced_map[code] = { "vk": vk, "label": label }
                
                dev.close()
                with state.lock:
                    state.eeprom_map = synced_map
                trigger_hotkey_sync()
                return True
    except Exception as e:
        pass
    return False

def hotkey_worker():
    if sys.platform != "win32": state.hk_ready.set(); return
    user32, kernel32 = ctypes.windll.user32, ctypes.windll.kernel32
    state.hk_thread_id = kernel32.GetCurrentThreadId()
    msg = ctypes.wintypes.MSG()
    user32.PeekMessageW(ctypes.byref(msg), None, 0, 0, 0)
    registered = {}

    def sync():
        for hk_id in list(registered.keys()): user32.UnregisterHotKey(None, hk_id)
        registered.clear()
        with state.lock:
            # Register hotkeys based on EEPROM mapping!
            vks_to_reg = set()
            for t in state.tiles:
                code = f"{t.get('layer', 0)}_{t.get('slotId')}"
                if code in state.eeprom_map and state.eeprom_map[code]["vk"] > 0:
                    vks_to_reg.add(state.eeprom_map[code]["vk"])
            
        for idx, vk in enumerate(sorted(vks_to_reg), start=1):
            if user32.RegisterHotKey(None, idx, MOD_NOREPEAT, vk) or user32.RegisterHotKey(None, idx, 0, vk):
                registered[idx] = vk

    sync()
    state.hk_ready.set()
    while True:
        res = user32.GetMessageW(ctypes.byref(msg), None, 0, 0)
        if res <= 0: break
        if msg.message == WM_APP_SYNC: sync()
        elif msg.message == WM_HOTKEY:
            vk = registered.get(int(msg.wParam))
            if vk is not None:
                with state.lock:
                    # Cari tile mana yang cocok dengan VK dari layer/slot ini
                    for t in state.tiles:
                        code = f"{t.get('layer', 0)}_{t.get('slotId')}"
                        if code in state.eeprom_map and state.eeprom_map[code]["vk"] == vk:
                            play_tile(t)
                            
    for hk_id in list(registered.keys()): user32.UnregisterHotKey(None, hk_id)

def persist():
    try:
        with open(DATA_PATH, "w", encoding="utf-8") as f: json.dump({"version": 4, "tiles": state.tiles}, f, indent=2)
    except: pass

def restore():
    if os.path.exists(DATA_PATH):
        try:
            with open(DATA_PATH, "r", encoding="utf-8") as f: d = json.load(f)
            items = d.get("tiles", []) if isinstance(d, dict) else d
            state.tiles = items
        except: state.tiles = []

def push(js):
    if state.window:
        try: state.window.evaluate_js(js)
        except: pass

def mci_cmd(cmd):
    if sys.platform != "win32": return -1, ""
    buf = ctypes.create_unicode_buffer(512)
    err = ctypes.windll.winmm.mciSendStringW(cmd, buf, 511, None)
    return err, buf.value

def play_mci_worker(tile_id, path, stop_event):
    alias = "ply_" + uuid.uuid4().hex[:12]
    safe_path = path.replace('"', "")
    err, _ = mci_cmd('open "%s" type mpegvideo alias %s' % (safe_path, alias))
    if err != 0: err, _ = mci_cmd('open "%s" alias %s' % (safe_path, alias))
    if err == 0:
        mci_cmd("play %s" % alias)
        deadline = time.monotonic() + 10.0
        while not stop_event.is_set() and time.monotonic() < deadline:
            if mci_cmd("status %s mode" % alias)[1].strip().lower() == "stopped": break
            stop_event.wait(timeout=0.05)
        mci_cmd("stop %s" % alias); mci_cmd("close %s" % alias)
    push("onStop(%s)" % json.dumps(tile_id))

def play_tile(tile):
    path = tile.get("path")
    if not path or not os.path.isfile(path): return
    if tile["id"] in state.channels: state.channels.pop(tile["id"]).stop()
    if tile["id"] in state.mci_stops: state.mci_stops.pop(tile["id"]).set()
    
    if sys.platform == "win32":
        ev = threading.Event()
        state.mci_stops[tile["id"]] = ev
        threading.Thread(target=play_mci_worker, args=(tile["id"], path, ev), daemon=True).start()
        push("onPlay(%s, %d)" % (json.dumps(tile["id"]), 3000))
        return

class Api:
    def get_state(self):
        read_via_eeprom()
        ui_map = {k: v["label"] for k, v in state.eeprom_map.items()}
        return {"tiles": state.tiles, "eepromMap": ui_map}
    
    def sync_eeprom(self):
        ok = read_via_eeprom()
        ui_map = {k: v["label"] for k, v in state.eeprom_map.items()}
        return {"ok": ok, "map": ui_map}

    def pick_file(self):
        ft = getattr(webview, "FileDialog", None)
        dialog = getattr(ft, "OPEN") if ft else getattr(webview, "OPEN_DIALOG")
        res = state.window.create_file_dialog(dialog, allow_multiple=False)
        p = res[0] if isinstance(res, (list, tuple)) and res else res
        if not p: return None
        return {"path": p, "length": 10, "name": os.path.splitext(os.path.basename(p))[0]}

    def save_tile(self, data):
        with state.lock:
            raw = dict(data); raw["id"] = raw.get("id") or uuid.uuid4().hex[:10]
            replaced = False
            for i, ex in enumerate(state.tiles):
                if ex["id"] == raw["id"]: state.tiles[i] = raw; replaced = True; break
            if not replaced: state.tiles.append(raw)
            persist()
        trigger_hotkey_sync(); return {"tiles": state.tiles}

    def delete_tile(self, tile_id):
        with state.lock:
            state.tiles = [t for t in state.tiles if t["id"] != tile_id]
            persist()
        trigger_hotkey_sync(); return {"tiles": state.tiles}

    def preview(self, tile_id):
        with state.lock: tile = next((t for t in state.tiles if t["id"] == tile_id), None)
        if tile: play_tile(tile)
        return True

    def stop_all(self):
        for ev in state.mci_stops.values(): ev.set()
        state.mci_stops.clear(); push("onStopAll()"); return True

def main():
    set_app_id(); restore()
    t = threading.Thread(target=hotkey_worker, daemon=True); t.start(); state.hk_ready.wait(2.0)
    state.window = webview.create_window("Dumbpad Soundboard", html=HTML, js_api=Api(), width=1100, height=800, min_size=(760, 560), background_color="#0b0d12")
    webview.start(); 
    stop_hotkeys(); t.join(1.0)

if __name__ == "__main__": main()
