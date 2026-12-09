import ctypes
import ctypes.wintypes
import inspect
import json
import os
import subprocess
import sys
import threading
import time
import urllib.request
import uuid

import pygame
import webview

APP_DIR = os.path.dirname(sys.executable) if getattr(sys, "frozen", False) else os.path.dirname(os.path.abspath(__file__))
RES_DIR = getattr(sys, "_MEIPASS", APP_DIR)
DATA_PATH = os.path.join(APP_DIR, "soundboard_data.json")

GITHUB_REPO = "SkyZP/streamapp"


def get_current_version():
    v_path = os.path.join(RES_DIR, "version.txt")
    if os.path.exists(v_path):
        try:
            with open(v_path, "r", encoding="utf-8") as f:
                val = f.read().strip()
                if val:
                    return val
        except Exception:
            pass
    return "v1.0.0"


APP_VERSION = get_current_version()


def find_icon():
    for name in ("app_icon.ico", "icon.ico"):
        candidate = os.path.join(RES_DIR, name)
        if os.path.exists(candidate):
            return candidate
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
  --text:#e8ebf3;--muted:#7d869c;--accent:#7c5cff;--accent2:#22d3ee;--danger:#ff4d6d;--ok:#34d399;
}
*{box-sizing:border-box;margin:0;padding:0}
html,body{height:100%}
body{background:radial-gradient(1200px 600px at 10% -10%,#1a1440 0%,transparent 60%),radial-gradient(900px 500px at 110% 10%,#06303a 0%,transparent 55%),var(--bg);color:var(--text);font-family:"Segoe UI Variable","Segoe UI",Inter,system-ui,sans-serif;overflow:hidden;user-select:none}
.app{display:flex;flex-direction:column;height:100vh}

header{display:flex;align-items:center;gap:14px;padding:18px 26px;border-bottom:1px solid var(--border);background:rgba(18,21,28,.7);-webkit-backdrop-filter:blur(10px);backdrop-filter:blur(10px)}
.brand{display:flex;align-items:center;gap:12px;flex:1}
.logo{width:38px;height:38px;border-radius:11px;background:linear-gradient(180deg,#5b6ef5,#1b1f3b);display:grid;place-items:center;box-shadow:0 6px 24px rgba(91,110,245,.4)}
.logo svg{width:22px;height:22px;fill:#fff}
.brand h1{font-size:18px;font-weight:700;letter-spacing:.2px;display:flex;align-items:center;}
.brand p{font-size:12px;color:var(--muted);margin-top:2px}
.btn{border:1px solid var(--border);background:var(--tile);color:var(--text);padding:10px 16px;border-radius:12px;font:600 13px inherit;font-family:inherit;cursor:pointer;display:inline-flex;align-items:center;gap:8px;transition:transform .12s ease,background .2s ease,border-color .2s ease,box-shadow .2s ease}
.btn:hover{background:var(--tile-hi);border-color:#3a4258;box-shadow:0 0 0 3px rgba(124,92,255,.12)}
.btn:active{transform:scale(.95)}
.btn.primary{background:linear-gradient(135deg,var(--accent),#5b8cff);border-color:transparent;color:#fff;box-shadow:0 8px 26px rgba(124,92,255,.4)}
.btn.primary:hover{box-shadow:0 10px 34px rgba(124,92,255,.65);filter:brightness(1.08)}
.btn.danger{color:var(--danger);border-color:rgba(255,77,109,.35);background:rgba(255,77,109,.08)}
.btn.danger:hover{background:rgba(255,77,109,.18);border-color:var(--danger);box-shadow:0 0 0 3px rgba(255,77,109,.15)}
.btn svg{width:15px;height:15px;fill:currentColor}

.toolbar{display:flex;justify-content:space-between;align-items:center;padding:10px 26px;border-bottom:1px solid var(--border);background:rgba(12,15,21,.8)}
.profiles{display:flex;gap:8px;flex-wrap:wrap;align-items:center}
.profile-btn{background:transparent;border:1px solid transparent;color:var(--muted);padding:6px 14px;border-radius:8px;cursor:pointer;font-size:13px;font-weight:700;font-family:inherit;transition:all .2s ease}
.profile-btn:hover{color:var(--text);background:rgba(255,255,255,.05)}
.profile-btn.active{background:rgba(124,92,255,.2);color:#fff;border-color:rgba(124,92,255,.5)}
.tools-group{display:flex;gap:10px;align-items:center}

main{flex:1;overflow-y:auto;padding:26px}
main::-webkit-scrollbar{width:10px}
main::-webkit-scrollbar-thumb{background:#262c3b;border-radius:10px}

.grid-title{margin-bottom:16px;font-size:16px;color:var(--text);border-bottom:1px solid var(--border);padding-bottom:8px;display:flex;justify-content:space-between;align-items:center}
.grid-hint{font-size:12px;color:var(--muted);font-weight:normal}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(176px,1fr));gap:16px}
.tile{position:relative;aspect-ratio:1/0.92;border-radius:18px;background:linear-gradient(160deg,var(--tile-hi),var(--tile));border:1px solid var(--border);padding:14px;display:flex;flex-direction:column;justify-content:space-between;cursor:pointer;overflow:hidden;transition:transform .14s ease,border-color .2s ease,box-shadow .25s ease,background .25s ease;animation:pop .35s ease both}
.tile::before{content:"";position:absolute;inset:0;background:radial-gradient(circle at 50% 0%,rgba(124,92,255,.22),transparent 65%);opacity:0;transition:opacity .25s ease}
.tile:hover{border-color:rgba(124,92,255,.7);box-shadow:0 0 0 1px rgba(124,92,255,.35),0 10px 34px rgba(124,92,255,.25)}
.tile:hover::before{opacity:1}
.tile:active{transform:scale(.95)}
.tile.playing{border-color:var(--accent2);animation:pulse 1s ease-in-out infinite}
.tile.playing::before{opacity:1;background:radial-gradient(circle at 50% 0%,rgba(34,211,238,.3),transparent 65%)}
.tile.missing{border-style:dashed;border-color:rgba(255,77,109,.5)}
@keyframes pop{from{opacity:0;transform:scale(.9) translateY(8px)}to{opacity:1;transform:none}}
@keyframes pulse{0%,100%{box-shadow:0 0 0 0 rgba(34,211,238,.55),0 0 18px rgba(34,211,238,.35)}50%{box-shadow:0 0 0 6px rgba(34,211,238,0),0 0 38px rgba(34,211,238,.75)}}

.tile-top{display:flex;justify-content:space-between;align-items:flex-start;position:relative;z-index:1}
.key{min-width:34px;height:34px;padding:0 10px;border-radius:10px;background:#0c0f15;border:1px solid var(--border);border-bottom-width:3px;display:grid;place-items:center;font:700 13px "Cascadia Mono",Consolas,monospace;color:var(--accent2)}
.key.none{color:var(--muted)}
.play{width:32px;height:32px;border-radius:50%;border:1px solid var(--border);background:rgba(255,255,255,.04);color:var(--text);display:grid;place-items:center;cursor:pointer;transition:transform .12s ease,background .2s ease,box-shadow .2s ease}
.play:hover{background:var(--accent);border-color:var(--accent);box-shadow:0 0 16px rgba(124,92,255,.7)}
.play:active{transform:scale(.85)}
.play svg{width:12px;height:12px;fill:currentColor;margin-left:2px}
.tile-bottom{position:relative;z-index:1}
.tile-name{font-weight:700;font-size:15px;line-height:1.25;overflow:hidden;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;word-break:break-word}
.tile-meta{margin-top:6px;font-size:12px;color:var(--muted)}
.tile.missing .tile-meta{color:var(--danger)}
.empty{display:grid;place-items:center;height:52vh;text-align:center;color:var(--muted);padding:40px}
.empty h2{color:var(--text);font-size:20px;margin-bottom:8px}

.overlay{position:fixed;inset:0;background:rgba(5,7,10,.62);-webkit-backdrop-filter:blur(6px);backdrop-filter:blur(6px);display:grid;place-items:center;opacity:0;visibility:hidden;transition:opacity .25s ease,visibility 0s linear .25s;z-index:50}
.overlay.open{opacity:1;visibility:visible;transition:opacity .25s ease,visibility 0s}
.modal{width:min(480px,92vw);background:linear-gradient(170deg,#181c27,#12151c);border:1px solid var(--border);border-radius:22px;padding:26px;box-shadow:0 30px 80px rgba(0,0,0,.6),0 0 0 1px rgba(124,92,255,.12);transform:scale(.88) translateY(14px);opacity:0;transition:transform .3s cubic-bezier(.2,.9,.3,1.2),opacity .25s ease;max-height:92vh;overflow-y:auto}
.overlay.open .modal{transform:none;opacity:1}
.modal h2{font-size:19px;margin-bottom:20px}
.field{margin-bottom:18px}
.field label{display:block;font-size:11px;font-weight:700;letter-spacing:.9px;text-transform:uppercase;color:var(--muted);margin-bottom:8px}
.row{display:flex;gap:10px;align-items:center}
input[type=text],input[type=number]{width:100%;background:#0c0f15;border:1px solid var(--border);color:var(--text);padding:11px 13px;border-radius:12px;font:500 14px inherit;font-family:inherit;outline:none;transition:border-color .2s ease,box-shadow .2s ease;user-select:text}
input:focus{border-color:var(--accent);box-shadow:0 0 0 3px rgba(124,92,255,.2)}
.file-path{flex:1;min-width:0;background:#0c0f15;border:1px solid var(--border);border-radius:12px;padding:11px 13px;font-size:13px;color:var(--muted);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.file-path.set{color:var(--text)}
.capture{width:100%;height:54px;border-radius:14px;background:#0c0f15;border:1.5px dashed #3a4258;color:var(--muted);font:700 17px "Cascadia Mono",Consolas,monospace;cursor:pointer;transition:all .2s ease}
.capture:hover{border-color:var(--accent)}
.capture.set{color:var(--accent2);border-style:solid;border-color:var(--border)}
.capture.listening{border-color:var(--accent2);color:var(--accent2);animation:pulse 1s ease-in-out infinite;font-size:14px}
input[type=range]{flex:1;-webkit-appearance:none;appearance:none;height:6px;border-radius:6px;background:#262c3b;outline:none}
input[type=range]::-webkit-slider-thumb{-webkit-appearance:none;appearance:none;width:18px;height:18px;border-radius:50%;background:linear-gradient(135deg,var(--accent),var(--accent2));cursor:pointer;box-shadow:0 0 12px rgba(124,92,255,.7);transition:transform .15s ease}
input[type=range]::-webkit-slider-thumb:hover{transform:scale(1.2)}
.dur-num{width:88px!important;flex:none;text-align:center}
.hint{font-size:12px;color:var(--muted);margin-top:8px;line-height:1.4}
.actions{display:flex;gap:10px;margin-top:8px}
.actions .btn{flex:1;justify-content:center;padding:13px}
.actions .ghost{flex:0 0 auto;background:transparent}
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
      <div>
        <h1>Dumbpad Soundboard <span id="appVersion" style="font-size:11px;color:var(--accent2);background:rgba(34,211,238,.1);padding:2px 6px;border-radius:4px;margin-left:6px;"></span></h1>
        <p id="count">0 sounds</p>
      </div>
    </div>
    <div class="tools-group">
      <button class="btn hidden" id="btnUpdate" style="background:linear-gradient(135deg,#34d399,#059669);color:#fff;border:none;box-shadow:0 0 15px rgba(52,211,153,.4);">🚀 New Update</button>
      <button class="btn" id="btnStop"><svg viewBox="0 0 24 24"><path d="M6 6h12v12H6z"/></svg>Stop All</button>
      <button class="btn" id="btnImport"><svg viewBox="0 0 24 24"><path d="M5 20h14v-2H5v2zm7-18-5.5 5.5 1.41 1.41L11 5.83V16h2V5.83l3.09 3.08 1.41-1.41L12 2z" transform="rotate(180 12 12)"/></svg>Import</button>
      <button class="btn" id="btnExport"><svg viewBox="0 0 24 24"><path d="M5 20h14v-2H5v2zm7-18-5.5 5.5 1.41 1.41L11 5.83V16h2V5.83l3.09 3.08 1.41-1.41L12 2z"/></svg>Export</button>
      <button class="btn primary" id="btnAdd"><svg viewBox="0 0 24 24"><path d="M19 13h-6v6h-2v-6H5v-2h6V5h2v6h6v2z"/></svg>Add</button>
    </div>
  </header>

  <div class="toolbar">
    <div class="profiles" id="profileTabs"></div>
    <div style="display:flex;gap:8px;">
      <button class="btn" id="btnAddProfile" style="font-size:12px;padding:6px 12px;background:rgba(255,255,255,.05);">+ Add</button>
      <button class="btn danger" id="btnDeleteProfile" title="Delete Current Profile" style="font-size:12px;padding:6px 10px;">
        <svg viewBox="0 0 24 24" style="width:14px;height:14px;margin:0;"><path d="M6 19c0 1.1.9 2 2 2h8c1.1 0 2-.9 2-2V7H6v12zM19 4h-3.5l-1-1h-5l-1 1H5v2h14V4z"/></svg>
      </button>
    </div>
  </div>

  <main>
    <div class="grid-title">
      <span id="gridTitle">Sounds</span>
      <span class="grid-hint">Click a tile to edit · Click play icon to preview</span>
    </div>
    <div class="grid" id="grid"></div>
    <div class="empty hidden" id="empty">
      <div><h2>No sounds yet</h2><p>Press Add to bind your first sound to a Dumbpad key, or Import your JSON config.</p></div>
    </div>
  </main>
</div>

<div class="overlay" id="overlay">
  <div class="modal" id="modal">
    <h2 id="modalTitle">Add Sound</h2>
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
      <label>Dumbpad Key</label>
      <button class="capture" id="btnCapture">Click to bind a key</button>
    </div>
    <div class="field">
      <label>Start Time / Potong Depan (seconds)</label>
      <div class="row">
        <input type="range" id="inStartRange" min="0" max="9.9" step="0.1" value="0">
        <input type="number" class="dur-num" id="inStart" min="0" step="0.1" value="0">
      </div>
    </div>
    <div class="field">
      <label>End Time / Potong Belakang (seconds)</label>
      <div class="row">
        <input type="range" id="inEndRange" min="0.1" max="10" step="0.1" value="10">
        <input type="number" class="dur-num" id="inEnd" min="0.1" step="0.1" value="10">
      </div>
      <div class="hint" id="durHint">Select a file to trim start & end.</div>
    </div>
    <div class="actions">
      <button class="btn ghost" id="btnCancel">Cancel</button>
      <button class="btn danger hidden" id="btnDelete">Delete</button>
      <button class="btn primary" id="btnSave">Add</button>
    </div>
  </div>
</div>
<div class="toast" id="toast"></div>

<script>
const $ = id => document.getElementById(id);
let tiles = [];
let profiles = ["P1"];
let currentProfile = "P1";
let draft = null;
let editingId = null;
let capturing = false;
const timers = {};

const api = () => window.pywebview.api;
function fmt(s){ return (Math.round(s * 10) / 10).toFixed(1) + "s"; }

function toast(msg){
  const t = $("toast");
  t.textContent = msg;
  t.classList.add("show");
  clearTimeout(toast.t);
  toast.t = setTimeout(() => t.classList.remove("show"), 2600);
}

function esc(s){
  return String(s).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
}

function describeEventKey(e){
  const vk = e.keyCode || e.which || 0;
  if(!vk || [16,17,18,91,92].includes(vk)) return null;
  const code = e.code || "";
  if(code.startsWith("Numpad")){
    const suffix = code.slice(6);
    const map = {Multiply:"*",Add:"+",Subtract:"-",Decimal:".",Divide:"/",Enter:"Enter"};
    const tail = map[suffix] || suffix;
    return {vk, key: "num" + tail.toLowerCase(), label: "Num " + tail};
  }
  if(code.startsWith("Digit")){
    const d = code.slice(5);
    return {vk, key: d, label: d};
  }
  if(code.startsWith("Key")){
    const ch = code.slice(3);
    return {vk, key: ch.toLowerCase(), label: ch.toUpperCase()};
  }
  if(/^F\d+$/.test(code)){
    return {vk, key: "key:" + code.toLowerCase(), label: code};
  }
  const clean = (e.key && e.key.trim()) ? e.key : (code || ("Key " + vk));
  const label = clean.length === 1 ? clean.toUpperCase() : clean.replace(/^Arrow/, "");
  return {vk, key: "vk:" + vk, label};
}

function renderProfiles(){
  const container = $("profileTabs");
  container.innerHTML = "";
  const list = profiles.length ? profiles : ["P1"];
  list.forEach(p => {
    const btn = document.createElement("button");
    btn.className = "profile-btn" + (p === currentProfile ? " active" : "");
    btn.textContent = p;
    btn.onclick = () => switchProfile(p);
    container.appendChild(btn);
  });
}

function switchProfile(p){
  currentProfile = p;
  renderProfiles();
  $("gridTitle").textContent = p + " Sounds";
  render();
}

$("btnAddProfile").onclick = async () => {
  const name = prompt("Masukkan nama Profile baru:");
  if(!name) return;
  const clean = name.trim();
  if(!clean || profiles.includes(clean)) return;
  profiles.push(clean);
  await api().save_profiles(profiles);
  switchProfile(clean);
};

$("btnDeleteProfile").onclick = async () => {
  if(profiles.length <= 1){
    toast("Tidak bisa menghapus profil terakhir!");
    return;
  }
  if(confirm('Yakin ingin menghapus profil "' + currentProfile + '" beserta suaranya?')){
    const res = await api().delete_profile(currentProfile);
    if(res && res.ok){
      tiles = res.tiles;
      profiles = res.profiles;
      switchProfile(profiles[0]);
      toast("Profil dihapus");
    }
  }
};

function belongsToCurrent(t){
  const p = t.profile;
  if(!p) return currentProfile === (profiles[0] || "P1");
  return p === currentProfile;
}

function render(){
  const grid = $("grid");
  grid.innerHTML = "";
  const visibleTiles = tiles.filter(belongsToCurrent);
  $("empty").classList.toggle("hidden", visibleTiles.length > 0);
  $("count").textContent = visibleTiles.length + (visibleTiles.length === 1 ? " sound" : " sounds");

  visibleTiles.forEach((t, i) => {
    const el = document.createElement("div");
    el.className = "tile" + (t.missing ? " missing" : "");
    el.dataset.id = t.id;
    el.style.animationDelay = (i * 25) + "ms";

    const start = t.start || 0;
    const end = t.end > 0 ? t.end : (t.duration > 0 ? t.duration : t.length);
    const playDur = Math.max(0.1, end - start);

    let meta = "";
    if(t.missing){
      meta = "File missing";
    } else if(start > 0.05 || (t.length > 0 && end < t.length - 0.08)){
      meta = fmt(playDur) + " (" + fmt(start) + "–" + fmt(end) + ")";
    } else {
      meta = fmt(playDur);
    }

    el.innerHTML =
      '<div class="tile-top"><div class="key' + (t.keyLabel ? "" : " none") + '">' + esc(t.keyLabel || "—") + '</div>' +
      '<div class="play" title="Preview"><svg viewBox="0 0 24 24"><path d="M8 5v14l11-7z"/></svg></div></div>' +
      '<div class="tile-bottom"><div class="tile-name">' + esc(t.name) + '</div><div class="tile-meta">' + meta + '</div></div>';
    el.addEventListener("click", () => openModal(t.id));
    el.querySelector(".play").addEventListener("click", e => { e.stopPropagation(); api().preview(t.id); });
    grid.appendChild(el);
  });
}

function setTiles(list){
  tiles = list || [];
  render();
}

function onPlay(id, ms){
  const t = tiles.find(x => x.id === id);
  if(t && t.profile && t.profile !== currentProfile){
    switchProfile(t.profile);
  }
  const el = document.querySelector('.tile[data-id="' + id + '"]');
  if(!el) return;
  clearTimeout(timers[id]);
  el.classList.remove("playing");
  void el.offsetWidth;
  el.classList.add("playing");
  timers[id] = setTimeout(() => el.classList.remove("playing"), ms);
}

function onStop(id){
  clearTimeout(timers[id]);
  const el = document.querySelector('.tile[data-id="' + id + '"]');
  if(el) el.classList.remove("playing");
}

function onStopAll(){
  Object.keys(timers).forEach(k => clearTimeout(timers[k]));
  document.querySelectorAll(".tile.playing").forEach(e => e.classList.remove("playing"));
}

function updateTrimHint(){
  if(draft.length > 0){
    const activeDur = Math.max(0.1, draft.end - draft.start);
    $("durHint").textContent = "Original: " + fmt(draft.length) + " · Playing: " + fmt(activeDur) + " (" + fmt(draft.start) + " to " + fmt(draft.end) + ")";
  } else {
    $("durHint").textContent = "Select a file to trim start & end.";
  }
}

function updateFileUI(){
  const fp = $("filePath");
  if(draft.path){
    fp.textContent = draft.path;
    fp.title = draft.path;
    fp.classList.add("set");
  } else {
    fp.textContent = "No file selected";
    fp.classList.remove("set");
  }
  const max = draft.length > 0 ? draft.length : 10;
  $("inStartRange").max = $("inStart").max = Math.max(0, max - 0.1);
  $("inEndRange").max = $("inEnd").max = max;
  if(draft.end > max || draft.end <= 0) draft.end = max;
  if(draft.start < 0 || draft.start >= draft.end) draft.start = 0;
  $("inStartRange").value = draft.start;
  $("inStart").value = Math.round(draft.start * 10) / 10;
  $("inEndRange").value = draft.end;
  $("inEnd").value = Math.round(draft.end * 10) / 10;
  updateTrimHint();
}

function updateKeyUI(){
  const b = $("btnCapture");
  b.classList.remove("listening");
  if(draft.vk || draft.key){
    b.textContent = draft.keyLabel || draft.key;
    b.classList.add("set");
  } else {
    b.textContent = "Click to bind a key";
    b.classList.remove("set");
  }
}

function openModal(id){
  editingId = id || null;
  const t = id ? tiles.find(x => x.id === id) : null;
  if(t){
    draft = Object.assign({}, t);
    if(draft.start === undefined) draft.start = 0;
    if(!draft.end || draft.end <= 0) draft.end = draft.duration > 0 ? draft.duration : draft.length;
  } else {
    draft = {name:"", path:"", key:"", keyLabel:"", vk:0, start:0, end:0, duration:0, length:0, profile: currentProfile};
  }
  $("modalTitle").textContent = t ? "Edit Sound" : "Add Sound";
  $("btnSave").textContent = t ? "Save" : "Add";
  $("btnDelete").classList.toggle("hidden", !t);
  $("inName").value = draft.name;
  updateFileUI();
  updateKeyUI();
  $("overlay").classList.add("open");
}

function closeModal(){
  if(capturing){ api().cancel_capture(); capturing = false; }
  $("overlay").classList.remove("open");
}

$("btnAdd").onclick = () => openModal(null);
$("btnCancel").onclick = closeModal;
$("overlay").addEventListener("mousedown", e => { if(e.target === $("overlay")) closeModal(); });

$("btnBrowse").onclick = async () => {
  const r = await api().pick_file();
  if(!r) return;
  if(r.error){ toast(r.error); return; }
  draft.path = r.path;
  draft.length = r.length;
  draft.start = 0;
  draft.end = r.length;
  draft.duration = r.length;
  if(!$("inName").value.trim()) $("inName").value = r.name;
  updateFileUI();
};

$("btnCapture").onclick = async () => {
  if(capturing){ await api().cancel_capture(); capturing = false; updateKeyUI(); return; }
  capturing = true;
  const b = $("btnCapture");
  b.textContent = "Press a Dumbpad key…";
  b.classList.add("listening");
  await api().start_capture();
};

$("inStartRange").addEventListener("input", e => {
  let v = parseFloat(e.target.value);
  if(v >= draft.end - 0.1) v = Math.max(0, draft.end - 0.1);
  draft.start = Math.round(v * 10) / 10;
  $("inStartRange").value = draft.start;
  $("inStart").value = draft.start;
  updateTrimHint();
});
$("inStart").addEventListener("input", e => {
  let v = parseFloat(e.target.value);
  if(isNaN(v) || v < 0) v = 0;
  if(v >= draft.end - 0.1) v = Math.max(0, draft.end - 0.1);
  draft.start = Math.round(v * 10) / 10;
  $("inStartRange").value = draft.start;
  updateTrimHint();
});
$("inEndRange").addEventListener("input", e => {
  let v = parseFloat(e.target.value);
  if(v <= draft.start + 0.1) v = Math.min(draft.length || 10, draft.start + 0.1);
  draft.end = Math.round(v * 10) / 10;
  $("inEndRange").value = draft.end;
  $("inEnd").value = draft.end;
  updateTrimHint();
});
$("inEnd").addEventListener("input", e => {
  let v = parseFloat(e.target.value);
  if(isNaN(v) || v <= 0) return;
  const max = draft.length > 0 ? draft.length : Infinity;
  if(v > max) v = max;
  if(v <= draft.start + 0.1) v = Math.min(max, draft.start + 0.1);
  draft.end = Math.round(v * 10) / 10;
  $("inEndRange").value = draft.end;
  updateTrimHint();
});

$("btnSave").onclick = async () => {
  if(!draft.path){ toast("Select an audio file first"); return; }
  if(!draft.vk && !draft.key){ toast("Bind a Dumbpad key first"); return; }
  draft.name = $("inName").value.trim();
  draft.id = editingId;
  draft.profile = draft.profile || currentProfile;
  if(draft.length > 0 && Math.abs(draft.end - draft.length) < 0.08) draft.end = draft.length;
  draft.duration = Math.max(0.1, Math.round((draft.end - draft.start) * 1000) / 1000);
  const r = await api().save_tile(draft);
  if(r && r.error){ toast(r.error); return; }
  setTiles(r.tiles);
  closeModal();
  toast(editingId ? "Sound updated" : "Sound added");
};

$("btnDelete").onclick = async () => {
  if(!editingId) return;
  const r = await api().delete_tile(editingId);
  setTiles(r.tiles);
  closeModal();
  toast("Sound deleted");
};

$("btnStop").onclick = () => api().stop_all();

$("btnExport").onclick = async () => {
  const r = await api().export_config();
  if(r && r.ok) toast("Exported to " + r.path);
  else if(r && r.error) toast(r.error);
};

$("btnImport").onclick = async () => {
  const r = await api().import_config();
  if(r && r.ok){
    tiles = r.tiles;
    profiles = r.profiles && r.profiles.length ? r.profiles : ["P1"];
    switchProfile(profiles[0]);
    toast("Imported " + tiles.length + " sounds");
  } else if(r && r.error){
    toast(r.error);
  }
};

function showUpdate(ver, url){
  const btn = $("btnUpdate");
  btn.textContent = "🚀 New Update [" + ver + "]";
  btn.classList.remove("hidden");
  btn.onclick = async () => {
    btn.textContent = "⏳ Downloading...";
    btn.style.pointerEvents = "none";
    const res = await api().download_and_update(url);
    if(res && res.error){
      toast("Gagal Update: " + res.error);
      btn.textContent = "🚀 New Update [" + ver + "]";
      btn.style.pointerEvents = "auto";
    }
  };
}

window.addEventListener("keydown", async e => {
  if(capturing){
    e.preventDefault();
    e.stopPropagation();
    const info = describeEventKey(e);
    if(!info) return;
    capturing = false;
    draft.vk = info.vk;
    draft.key = info.key;
    draft.keyLabel = info.label;
    updateKeyUI();
    await api().cancel_capture();
    return;
  }
  if(e.key === "Escape" && $("overlay").classList.contains("open")) closeModal();
}, true);

window.addEventListener("pywebviewready", async () => {
  const st = await api().get_state();
  tiles = st.tiles || [];
  profiles = (st.profiles && st.profiles.length) ? st.profiles : ["P1"];
  currentProfile = profiles[0];
  $("appVersion").textContent = st.version || "";
  switchProfile(currentProfile);
  api().check_updates();
});
</script>
</body>
</html>
"""

KEY_TO_VK = {
    "num0": 96, "num1": 97, "num2": 98, "num3": 99, "num4": 100, "num5": 101, "num6": 102,
    "num7": 103, "num8": 104, "num9": 105, "num*": 106, "num+": 107, "num-": 109, "num.": 110,
    "num/": 111, "numenter": 13, "space": 32, "enter": 13, "tab": 9, "backspace": 8,
    "delete": 46, "insert": 45, "home": 36, "end": 35, "page_up": 33, "page_down": 34,
    "up": 38, "down": 40, "left": 37, "right": 39, "esc": 27, ";": 186, "=": 187, ",": 188,
    "-": 189, ".": 190, "/": 191, "`": 192, "[": 219, "\\": 220, "]": 221, "'": 222,
}
for _i in range(1, 25):
    KEY_TO_VK["f" + str(_i)] = 111 + _i


def resolve_vk(tile):
    vk = tile.get("vk")
    if isinstance(vk, int) and vk > 0:
        return vk
    key = str(tile.get("key", "")).strip().lower()
    if not key:
        return None
    if key.startswith("vk:"):
        try:
            val = int(key[3:])
            return val if val > 0 else None
        except ValueError:
            return None
    if key.startswith("key:"):
        key = key[4:]
    if key in KEY_TO_VK:
        return KEY_TO_VK[key]
    if len(key) == 1:
        if "0" <= key <= "9":
            return ord(key)
        if "a" <= key <= "z":
            return ord(key.upper())
    return None


class State:
    def __init__(self):
        self.tiles = []
        self.profiles = ["P1"]
        self.sounds = {}
        self.mci_lengths = {}
        self.channels = {}
        self.mci_stops = {}
        self.capturing = False
        self.lock = threading.RLock()
        self.window = None
        self.hk_thread_id = 0
        self.hk_ready = threading.Event()


state = State()


def set_app_id():
    if sys.platform == "win32":
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Dumbpad.Soundboard.Utility.1")
        except Exception:
            pass


def apply_window_icon(window):
    if sys.platform != "win32" or not ICON_PATH or window is None:
        return
    try:
        user32 = ctypes.windll.user32
        hwnd = 0
        native = getattr(window, "native", None)
        if native is not None and getattr(native, "Handle", None) is not None:
            hwnd = int(native.Handle.ToInt64())
        if not hwnd:
            hwnd = user32.FindWindowW(None, "Dumbpad Soundboard")
        if hwnd:
            hicon = user32.LoadImageW(None, ICON_PATH, 1, 0, 0, 0x00000010 | 0x00008000)
            if hicon:
                user32.SendMessageW(hwnd, 0x0080, 0, hicon)
                user32.SendMessageW(hwnd, 0x0080, 1, hicon)
    except Exception:
        pass


def trigger_hotkey_sync():
    if sys.platform == "win32" and state.hk_thread_id:
        try:
            ctypes.windll.user32.PostThreadMessageW(state.hk_thread_id, WM_APP_SYNC, 0, 0)
        except Exception:
            pass


def stop_hotkeys():
    if sys.platform == "win32" and state.hk_thread_id:
        try:
            ctypes.windll.user32.PostThreadMessageW(state.hk_thread_id, WM_QUIT, 0, 0)
        except Exception:
            pass


def hotkey_worker():
    if sys.platform != "win32":
        state.hk_ready.set()
        return
    user32 = ctypes.windll.user32
    kernel32 = ctypes.windll.kernel32
    state.hk_thread_id = kernel32.GetCurrentThreadId()
    msg = ctypes.wintypes.MSG()
    user32.PeekMessageW(ctypes.byref(msg), None, 0, 0, 0)
    registered = {}

    def sync():
        for hk_id in list(registered.keys()):
            user32.UnregisterHotKey(None, hk_id)
        registered.clear()
        with state.lock:
            if state.capturing:
                return
            vks = sorted({vk for t in state.tiles if (vk := resolve_vk(t)) is not None})
        for idx, vk in enumerate(vks, start=1):
            if user32.RegisterHotKey(None, idx, MOD_NOREPEAT, vk) or user32.RegisterHotKey(None, idx, 0, vk):
                registered[idx] = vk

    sync()
    state.hk_ready.set()
    while True:
        res = user32.GetMessageW(ctypes.byref(msg), None, 0, 0)
        if res <= 0:
            break
        if msg.message == WM_APP_SYNC:
            sync()
        elif msg.message == WM_HOTKEY:
            vk = registered.get(int(msg.wParam))
            if vk is not None:
                with state.lock:
                    if state.capturing:
                        continue
                    matches = [t for t in state.tiles if resolve_vk(t) == vk]
                for tile in matches:
                    play_tile(tile)
    for hk_id in list(registered.keys()):
        user32.UnregisterHotKey(None, hk_id)


def init_audio():
    try:
        pygame.mixer.pre_init(44100, -16, 2, 512)
        pygame.mixer.init()
        pygame.mixer.set_num_channels(48)
    except Exception:
        pass


def hydrate_file(path):
    if not path or not os.path.isfile(path):
        return False
    try:
        with open(path, "rb") as f:
            f.read(64)
        return True
    except Exception:
        return False


def mci_cmd(cmd):
    if sys.platform != "win32":
        return -1, ""
    buf = ctypes.create_unicode_buffer(512)
    err = ctypes.windll.winmm.mciSendStringW(cmd, buf, 511, None)
    return err, buf.value


def probe_mci_length(path):
    if sys.platform != "win32" or not hydrate_file(path):
        return 0.0
    alias = "prb_" + uuid.uuid4().hex[:12]
    safe_path = path.replace('"', "")
    err, _ = mci_cmd('open "%s" type mpegvideo alias %s' % (safe_path, alias))
    if err != 0:
        err, _ = mci_cmd('open "%s" alias %s' % (safe_path, alias))
    if err != 0:
        return 0.0
    try:
        mci_cmd("set %s time format milliseconds" % alias)
        err_len, val = mci_cmd("status %s length" % alias)
        if err_len == 0 and val.strip().isdigit():
            ms = int(val.strip())
            if ms > 0:
                return round(ms / 1000.0, 3)
        return 5.0
    finally:
        mci_cmd("close %s" % alias)


def play_mci_worker(tile_id, path, start_sec, end_sec, full_length, stop_event):
    alias = "ply_" + uuid.uuid4().hex[:12]
    safe_path = path.replace('"', "")
    err, _ = mci_cmd('open "%s" type mpegvideo alias %s' % (safe_path, alias))
    if err != 0:
        err, _ = mci_cmd('open "%s" alias %s' % (safe_path, alias))
    if err != 0:
        return False
    try:
        mci_cmd("set %s time format milliseconds" % alias)
        start_ms = max(0, int(round(start_sec * 1000)))
        is_trimmed_end = (full_length > 0) and (end_sec < full_length - 0.08)

        if is_trimmed_end:
            end_ms = max(start_ms + 50, int(round(end_sec * 1000)))
            duration = (end_ms - start_ms) / 1000.0
            err_play, _ = mci_cmd("play %s from %d to %d" % (alias, start_ms, end_ms))
            if err_play != 0:
                mci_cmd("play %s from %d" % (alias, start_ms))
            stop_event.wait(timeout=max(0.05, duration))
        else:
            mci_cmd("play %s from %d" % (alias, start_ms))
            max_wait = max(0.5, (full_length - start_sec) + 1.5)
            deadline = time.monotonic() + max_wait
            while not stop_event.is_set() and time.monotonic() < deadline:
                err_st, mode = mci_cmd("status %s mode" % alias)
                if err_st == 0 and mode.strip().lower() == "stopped":
                    break
                stop_event.wait(timeout=0.05)

        mci_cmd("stop %s" % alias)
        push("onStop(%s)" % json.dumps(tile_id))
        return True
    finally:
        mci_cmd("close %s" % alias)


def load_sound(path):
    if not hydrate_file(path):
        return None
    cached = state.sounds.get(path)
    if cached is not None:
        return cached
    try:
        snd = pygame.mixer.Sound(path)
        state.sounds[path] = snd
        return snd
    except Exception:
        return None


def clip_length(path):
    if not hydrate_file(path):
        state.sounds.pop(path, None)
        state.mci_lengths.pop(path, None)
        return 0.0
    if sys.platform == "win32":
        cached_mci = state.mci_lengths.get(path)
        if cached_mci is not None and cached_mci > 0:
            return cached_mci
        mci_len = probe_mci_length(path)
        if mci_len > 0:
            state.mci_lengths[path] = mci_len
            return mci_len
    snd = load_sound(path)
    if snd is not None:
        return round(snd.get_length(), 3)
    return 0.0


def refresh_tile(tile):
    length = clip_length(tile.get("path", ""))
    tile["length"] = length
    tile["missing"] = length <= 0
    return tile


def persist():
    try:
        with open(DATA_PATH, "w", encoding="utf-8") as f:
            json.dump({"version": 8, "profiles": state.profiles, "tiles": state.tiles}, f, indent=2, ensure_ascii=False)
    except Exception:
        pass


def parse_config_payload(data, fallback_profiles=None):
    base_profiles = list(fallback_profiles) if fallback_profiles else ["P1"]
    if not base_profiles:
        base_profiles = ["P1"]

    if isinstance(data, list):
        raw_items = data
        loaded_profiles = base_profiles
    elif isinstance(data, dict):
        raw_items = data.get("tiles", [])
        prof_raw = data.get("profiles")
        if isinstance(prof_raw, list) and all(isinstance(x, str) and x.strip() for x in prof_raw):
            loaded_profiles = [x.strip() for x in prof_raw]
        else:
            loaded_profiles = base_profiles
    else:
        return ["P1"], []

    default_prof = loaded_profiles[0]
    parsed_tiles = []
    for t in raw_items:
        if isinstance(t, dict):
            item = sanitize(t, default_profile=default_prof)
            if item["profile"] not in loaded_profiles:
                loaded_profiles.append(item["profile"])
            parsed_tiles.append(item)
    return loaded_profiles, parsed_tiles


def restore():
    if not os.path.exists(DATA_PATH):
        state.profiles = ["P1"]
        state.tiles = []
        return
    try:
        with open(DATA_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        profs, items = parse_config_payload(data, ["P1"])
        state.profiles = profs
        state.tiles = items
    except Exception:
        state.profiles = ["P1"]
        state.tiles = []


def sanitize(raw, default_profile="P1"):
    path = str(raw.get("path", ""))
    vk_val = 0
    try:
        vk_val = int(raw.get("vk", 0))
    except (TypeError, ValueError):
        vk_val = 0

    prof_val = str(raw.get("profile") or default_profile or "P1").strip() or "P1"

    tile = {
        "id": str(raw.get("id") or uuid.uuid4().hex[:10]),
        "name": str(raw.get("name") or os.path.splitext(os.path.basename(path))[0] or "Sound"),
        "path": path,
        "key": str(raw.get("key", "")),
        "keyLabel": str(raw.get("keyLabel", "")),
        "vk": vk_val,
        "start": 0.0,
        "end": 0.0,
        "duration": 0.0,
        "profile": prof_val,
    }
    if not tile["vk"]:
        resolved = resolve_vk(tile)
        if resolved:
            tile["vk"] = resolved
    try:
        tile["start"] = max(0.0, float(raw.get("start", 0)))
    except (TypeError, ValueError):
        tile["start"] = 0.0
    try:
        tile["end"] = max(0.0, float(raw.get("end", 0)))
    except (TypeError, ValueError):
        tile["end"] = 0.0
    try:
        tile["duration"] = max(0.0, float(raw.get("duration", 0)))
    except (TypeError, ValueError):
        tile["duration"] = 0.0

    refresh_tile(tile)
    if tile["length"] > 0:
        if tile["end"] <= 0 or tile["end"] > tile["length"] or abs(tile["end"] - tile["length"]) < 0.08:
            tile["end"] = tile["length"]
        if tile["start"] >= tile["end"]:
            tile["start"] = 0.0
        tile["duration"] = round(tile["end"] - tile["start"], 3)
    return tile


def push(js):
    window = state.window
    if window is None:
        return
    try:
        window.evaluate_js(js)
    except Exception:
        pass


def play_tile(tile):
    path = tile["path"]
    previous = state.channels.pop(tile["id"], None)
    if previous is not None:
        previous.stop()
    prev_stop = state.mci_stops.pop(tile["id"], None)
    if prev_stop is not None:
        prev_stop.set()

    length = clip_length(path)
    if length <= 0:
        return

    start_sec = max(0.0, float(tile.get("start", 0)))
    end_sec = float(tile.get("end", 0))
    if end_sec <= 0 or end_sec > length or abs(end_sec - length) < 0.08:
        end_sec = length
    if start_sec >= end_sec:
        start_sec = 0.0

    play_dur = max(0.05, end_sec - start_sec)

    if sys.platform == "win32":
        stop_event = threading.Event()
        state.mci_stops[tile["id"]] = stop_event
        threading.Thread(
            target=play_mci_worker,
            args=(tile["id"], path, start_sec, end_sec, length, stop_event),
            daemon=True,
        ).start()
        push("onPlay(%s,%d)" % (json.dumps(tile["id"]), int((play_dur + 0.3) * 1000)))
        return

    snd = load_sound(path)
    if snd is not None:
        channel = snd.play(maxtime=int(play_dur * 1000))
        if channel is not None:
            state.channels[tile["id"]] = channel
        push("onPlay(%s,%d)" % (json.dumps(tile["id"]), int(play_dur * 1000)))


def first_path(result):
    if not result:
        return None
    if isinstance(result, (list, tuple)):
        return result[0] if result else None
    return result


def dialog_type(kind):
    file_dialog = getattr(webview, "FileDialog", None)
    if file_dialog is not None:
        return getattr(file_dialog, kind)
    return getattr(webview, kind + "_DIALOG")


class Api:
    def get_state(self):
        with state.lock:
            for t in state.tiles:
                refresh_tile(t)
            return {"tiles": state.tiles, "profiles": state.profiles, "version": APP_VERSION}

    def save_profiles(self, profiles):
        with state.lock:
            clean = [str(p).strip() for p in (profiles or []) if str(p).strip()]
            state.profiles = clean if clean else ["P1"]
            persist()
        return True

    def delete_profile(self, profile_name):
        with state.lock:
            if len(state.profiles) <= 1:
                return {"error": "Cannot delete last profile"}
            if profile_name in state.profiles:
                state.profiles.remove(profile_name)
            state.tiles = [t for t in state.tiles if t.get("profile") != profile_name]
            persist()
        trigger_hotkey_sync()
        return {"ok": True, "profiles": state.profiles, "tiles": state.tiles}

    def pick_file(self):
        result = state.window.create_file_dialog(
            dialog_type("OPEN"),
            allow_multiple=False,
            file_types=("Audio Files (*.mp3;*.wav;*.ogg;*.flac;*.m4a;*.aac;*.wma)", "All files (*.*)"),
        )
        path = first_path(result)
        if not path:
            return None
        length = clip_length(path)
        if length <= 0:
            return {"error": "Unsupported or unreadable audio file"}
        return {
            "path": path,
            "length": length,
            "name": os.path.splitext(os.path.basename(path))[0],
        }

    def start_capture(self):
        with state.lock:
            state.capturing = True
        trigger_hotkey_sync()
        return True

    def cancel_capture(self):
        with state.lock:
            state.capturing = False
        trigger_hotkey_sync()
        return True

    def save_tile(self, data):
        path = str(data.get("path", ""))
        if clip_length(path) <= 0:
            return {"error": "Could not load that audio file"}
        with state.lock:
            tile_id = data.get("id")
            raw = dict(data)
            raw["id"] = tile_id or uuid.uuid4().hex[:10]
            default_p = state.profiles[0] if state.profiles else "P1"
            tile = sanitize(raw, default_profile=default_p)
            if tile["profile"] not in state.profiles:
                state.profiles.append(tile["profile"])
            replaced = False
            for i, existing in enumerate(state.tiles):
                if existing["id"] == tile["id"]:
                    state.tiles[i] = tile
                    replaced = True
                    break
            if not replaced:
                state.tiles.append(tile)
            persist()
        trigger_hotkey_sync()
        return {"tiles": state.tiles}

    def delete_tile(self, tile_id):
        with state.lock:
            state.tiles = [t for t in state.tiles if t["id"] != tile_id]
            channel = state.channels.pop(tile_id, None)
            if channel is not None:
                channel.stop()
            stop_ev = state.mci_stops.pop(tile_id, None)
            if stop_ev is not None:
                stop_ev.set()
            persist()
        trigger_hotkey_sync()
        return {"tiles": state.tiles}

    def preview(self, tile_id):
        with state.lock:
            tile = next((t for t in state.tiles if t["id"] == tile_id), None)
        if tile:
            play_tile(tile)
        return True

    def stop_all(self):
        try:
            pygame.mixer.stop()
        except Exception:
            pass
        state.channels.clear()
        for stop_ev in list(state.mci_stops.values()):
            stop_ev.set()
        state.mci_stops.clear()
        push("onStopAll()")
        return True

    def export_config(self):
        result = state.window.create_file_dialog(
            dialog_type("SAVE"),
            save_filename="soundboard_data.json",
            file_types=("JSON (*.json)",),
        )
        path = first_path(result)
        if not path:
            return None
        if not path.lower().endswith(".json"):
            path += ".json"
        try:
            keys = ("id", "name", "path", "key", "keyLabel", "vk", "start", "end", "duration", "profile")
            export = [{k: t[k] for k in keys if k in t} for t in state.tiles]
            with open(path, "w", encoding="utf-8") as f:
                json.dump({"version": 8, "profiles": state.profiles, "tiles": export}, f, indent=2, ensure_ascii=False)
        except Exception as exc:
            return {"error": "Export failed: " + str(exc)}
        return {"ok": True, "path": os.path.basename(path)}

    def import_config(self):
        result = state.window.create_file_dialog(
            dialog_type("OPEN"),
            allow_multiple=False,
            file_types=("JSON (*.json)", "All files (*.*)"),
        )
        path = first_path(result)
        if not path:
            return None
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            profs, parsed = parse_config_payload(data, state.profiles)
        except Exception as exc:
            return {"error": "Import failed: " + str(exc)}
        with state.lock:
            state.profiles = profs
            state.tiles = parsed
            state.channels.clear()
            for stop_ev in list(state.mci_stops.values()):
                stop_ev.set()
            state.mci_stops.clear()
            persist()
        trigger_hotkey_sync()
        return {"ok": True, "profiles": state.profiles, "tiles": state.tiles}

    def check_updates(self):
        def fetch():
            if not GITHUB_REPO or GITHUB_REPO == "NamaGithubAnda/NamaRepoAnda":
                return
            try:
                url = f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest"
                req = urllib.request.Request(url, headers={"User-Agent": "DumbpadSoundboard"})
                with urllib.request.urlopen(req, timeout=5) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                    latest = data.get("tag_name", "")
                    download_url = ""
                    for asset in data.get("assets", []):
                        if asset.get("name", "").endswith(".exe"):
                            download_url = asset.get("browser_download_url", "")
                            break
                    if latest and latest != APP_VERSION and download_url:
                        push(f"showUpdate({json.dumps(latest)}, {json.dumps(download_url)})")
            except Exception:
                pass

        threading.Thread(target=fetch, daemon=True).start()

    def download_and_update(self, download_url):
        if not getattr(sys, "frozen", False):
            return {"error": "In-Place Update hanya berjalan pada file EXE hasil build."}
        current_exe = sys.executable
        base_dir = os.path.dirname(current_exe)
        new_exe_path = os.path.join(base_dir, "DumbpadSoundboard_update.exe")
        bat_path = os.path.join(base_dir, "updater.bat")
        try:
            req = urllib.request.Request(download_url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req) as response, open(new_exe_path, "wb") as out_file:
                out_file.write(response.read())
            bat_content = (
                "@echo off\n"
                "timeout /t 2 /nobreak > NUL\n"
                f'del "{current_exe}"\n'
                f'ren "{new_exe_path}" "{os.path.basename(current_exe)}"\n'
                f'start "" "{current_exe}"\n'
                'del "%~f0"\n'
            )
            with open(bat_path, "w", encoding="utf-8") as f:
                f.write(bat_content)
            subprocess.Popen([bat_path], shell=True, creationflags=0x08000000)
            os._exit(0)
        except Exception as exc:
            return {"error": str(exc)}


def main():
    set_app_id()
    init_audio()
    restore()
    hk_thread = threading.Thread(target=hotkey_worker, daemon=True)
    hk_thread.start()
    state.hk_ready.wait(timeout=2.0)
    state.window = webview.create_window(
        "Dumbpad Soundboard",
        html=HTML,
        js_api=Api(),
        width=1100,
        height=720,
        min_size=(760, 520),
        background_color="#0b0d12",
    )
    start_kwargs = {"func": lambda: apply_window_icon(state.window)}
    if ICON_PATH and "icon" in inspect.signature(webview.start).parameters:
        start_kwargs["icon"] = ICON_PATH
    webview.start(**start_kwargs)
    stop_hotkeys()
    hk_thread.join(timeout=1.0)
    try:
        pygame.mixer.quit()
    except Exception:
        pass


if __name__ == "__main__":
    main()
