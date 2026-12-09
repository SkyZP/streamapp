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
import urllib.request
import webbrowser
import subprocess

APP_DIR = os.path.dirname(sys.executable) if getattr(sys, "frozen", False) else os.path.dirname(os.path.abspath(__file__))
RES_DIR = getattr(sys, "_MEIPASS", APP_DIR)
DATA_PATH = os.path.join(APP_DIR, "soundboard_data.json")

# URL UNTUK AUTO-UPDATE DARI GITHUB ANDA
GITHUB_REPO = "SkyZP/DumbpadSoundboard"

def get_current_version():
    v_path = os.path.join(RES_DIR, "version.txt")
    if os.path.exists(v_path):
        with open(v_path, "r", encoding="utf-8") as f:
            return f.read().strip()
    return "v1.0.0"

APP_VERSION = get_current_version()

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
.brand h1{font-size:18px;font-weight:700;letter-spacing:.2px; display:flex; align-items:center;}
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
.layers { display: flex; gap: 8px; flex-wrap: wrap; }
.layer-btn { background: transparent; border: 1px solid transparent; color: var(--muted); padding: 6px 14px; border-radius: 8px; cursor: pointer; font-size: 13px; font-weight: 700; transition: all 0.2s; }
.layer-btn:hover { color: var(--text); background: rgba(255,255,255,0.05); }
.layer-btn.active { background: rgba(124,92,255,0.2); color: #fff; border-color: rgba(124,92,255,0.5); }
.tools-group { display: flex; gap: 10px; align-items: center; }

main{flex:1;overflow-y:auto;padding:26px}
main::-webkit-scrollbar{width:10px}
main::-webkit-scrollbar-thumb{background:#262c3b;border-radius:10px}

.dumbpad-section { display: flex; flex-direction: column; align-items: center; justify-content: center; margin-bottom: 30px; position: relative; margin-top: 15px; }
.pad-wrapper { perspective: 1000px; padding: 20px; }
.pad-3d { display: block; background: #dbccc0; padding: 16px; border-radius: 12px; transform: rotateX(10deg) scale(1.05); transform-style: preserve-3d; box-shadow: 0px 20px 30px rgba(0,0,0,0.7), inset -2px -2px 10px rgba(0,0,0,0.1), inset 2px 2px 10px rgba(255,255,255,0.8); transition: box-shadow 0.3s ease; position: relative;}
.pad-3d::before { content: ""; position: absolute; top: 10px; left: 10px; right: 10px; bottom: 10px; background: #252322; border-radius: 8px; transform: translateZ(1px); box-shadow: inset 0 5px 15px rgba(0,0,0,0.9); pointer-events: none;}
.pad-key { position: absolute; background: #232221; border: 1px solid #1a1919; border-radius: 5px; transform: translateZ(10px); display: flex; flex-direction: column; align-items: center; justify-content: center; color: #dfcdc0; box-shadow: 0px 4px 6px rgba(0,0,0,0.8), inset 0 1px 2px rgba(255,255,255,0.15); transition: all 0.15s ease; z-index: 2; cursor: pointer; user-select: none; }
.pad-key::after { content: ""; position: absolute; inset: -4px; background: var(--accent); filter: blur(10px); opacity: 0; z-index: -1; transform: translateZ(-5px); border-radius: 8px; transition: all 0.3s ease; }
.pad-key:hover { transform: translateZ(13px); background: #2c2a29; }
.pad-key:active { transform: translateZ(3px); box-shadow: 0px 1px 3px rgba(0,0,0,0.8); }
.pad-key.playing { background: var(--accent); color: #fff; text-shadow: 0 0 5px rgba(0,0,0,0.5); }
.pad-key.playing::after { opacity: 1; filter: blur(15px); inset: -6px; }

.key-label { font-size: 11px; font-weight: 800; opacity: 0.9; }
.sound-label { font-size: 9px; color: var(--accent2); margin-top: 3px; max-width: 90%; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.pad-key.playing .sound-label { color: #fff; }

.grid-title { margin-bottom: 16px; font-size: 16px; color: var(--text); border-bottom: 1px solid var(--border); padding-bottom: 8px; display:flex; justify-content:space-between; align-items: center;}
.grid-hint { font-size:12px; color:var(--muted); font-weight:normal; }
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
.capture.listening{border-color:var(--accent2);color:var(--accent2);animation:pulse 1s ease-in-out infinite;font-size:14px}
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
      <div>
        <h1>Dumbpad Soundboard <span id="appVersion" style="font-size:11px; color:var(--accent2); background:rgba(34,211,238,0.1); padding:2px 6px; border-radius:4px; margin-left:6px;"></span></h1>
        <p id="count">0 sounds</p>
      </div>
    </div>
    <div class="tools-group">
      <button class="btn hidden" id="btnUpdate" style="background: linear-gradient(135deg, #34d399, #059669); color:#fff; border:none; box-shadow:0 0 15px rgba(52,211,153,0.4);">🚀 New Update</button>
      <button class="btn" id="btnImportLayout" title="Ganti Bentuk 3D / Auto-Bind dari VIA JSON">⌨️ Layout/Keymap VIA</button>
      <button class="btn" id="btnImportSet" title="Import Settingan Backup">📂 Import</button>
      <button class="btn" id="btnExportSet" title="Export Settingan Backup">💾 Export</button>
      <button class="btn" id="btnStop"><svg viewBox="0 0 24 24"><path d="M6 6h12v12H6z"/></svg>Stop All</button>
    </div>
  </header>
  
  <div class="toolbar">
    <div class="layers" id="profileTabs"></div>
    <div style="display:flex; gap: 8px;">
      <button class="btn btn-sm" id="btnAddProfile" style="font-size: 12px; background: rgba(255,255,255,0.05);">+ Add</button>
      <button class="btn btn-sm danger" id="btnDeleteProfile" title="Delete Current Profile" style="font-size: 12px; padding: 6px 10px;">
        <svg viewBox="0 0 24 24" style="width:14px;height:14px;margin:0;"><path d="M6 19c0 1.1.9 2 2 2h8c1.1 0 2-.9 2-2V7H6v12zM19 4h-3.5l-1-1h-5l-1 1H5v2h14V4z"/></svg>
      </button>
    </div>
  </div>

  <main>
    <div class="dumbpad-section">
       <div class="pad-wrapper">
          <div class="pad-3d" id="dumbpad3d"></div>
       </div>
    </div>
    <div class="grid-title">
      <span id="gridTitle">Profile Sounds</span>
      <span class="grid-hint">Custom Bindings per Profile</span>
    </div>
    <div class="grid" id="grid"></div>
    <div class="empty hidden" id="empty">
       <div><h2>No sounds here</h2><p>Click any physical slot on the 3D model above to map a custom key & sound.</p></div>
    </div>
  </main>
</div>

<div class="overlay" id="overlay">
  <div class="modal" id="modal">
    <h2 id="modalTitle">Custom Bind Sound</h2>
    <div class="field">
      <label>Label / Sound Name</label>
      <input type="text" id="inName" placeholder="Tulis nama efek suara" maxlength="60">
    </div>
    <div class="field">
      <label>Audio File</label>
      <div class="row">
        <div class="file-path" id="filePath">No file selected</div>
        <button class="btn" id="btnBrowse">Browse</button>
      </div>
    </div>
    <div class="field">
      <label>Custom Key Trigger</label>
      <button class="capture" id="btnCapture" title="Click this, then press your Dumbpad key!">Click to set Custom Key</button>
      <div class="hint" style="color:var(--accent2); font-weight:bold;">Klik tombol di atas, lalu tekan tombol fisik di Dumbpad Anda untuk mengaitkannya!</div>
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
let profiles = [];
let customLayout = []; 
let currentProfile = "";
let draft = null;
let editingId = null;
let capturing = false;
const timers = {};

// ID Default yang sinkron dengan index list array di VIA
const DEFAULT_LAYOUT = [
  {id: "0,1", x: 1, y: 0, w: 1, h: 1}, {id: "0,2", x: 2, y: 0, w: 1, h: 1}, {id: "0,3", x: 3, y: 0, w: 1, h: 1}, {id: "0,4", x: 4, y: 0, w: 1, h: 1},
  {id: "1,1", x: 1, y: 1, w: 1, h: 1}, {id: "1,2", x: 2, y: 1, w: 1, h: 1}, {id: "1,3", x: 3, y: 1, w: 1, h: 1}, {id: "1,4", x: 4, y: 1, w: 1, h: 1},
  {id: "2,1", x: 1, y: 2, w: 1, h: 1}, {id: "2,2", x: 2, y: 2, w: 1, h: 1}, {id: "2,3", x: 3, y: 2, w: 1, h: 1}, {id: "2,4", x: 4, y: 2, w: 1, h: 1},
  {id: "3,0", x: 0, y: 3, w: 1, h: 1}, {id: "3,1", x: 1, y: 3, w: 1, h: 1}, {id: "3,2", x: 2, y: 3, w: 1, h: 1}, {id: "3,3", x: 3, y: 3, w: 1, h: 1}, {id: "3,4", x: 4, y: 3, w: 1, h: 1}
];

const api = () => window.pywebview.api;
function fmt(s){ return (Math.round(s * 10) / 10).toFixed(1) + "s"; }

function toast(msg){
  const t = $("toast"); t.textContent = msg; t.classList.add("show");
  clearTimeout(toast.t); toast.t = setTimeout(() => t.classList.remove("show"), 2600);
}
function esc(s){ return String(s).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c])); }

function renderProfiles() {
  const container = $("profileTabs");
  container.innerHTML = "";
  profiles.forEach(p => {
    const btn = document.createElement("button");
    btn.className = "layer-btn" + (p === currentProfile ? " active" : "");
    btn.textContent = p;
    btn.onclick = () => switchProfile(p);
    container.appendChild(btn);
  });
}

function switchProfile(p) {
  currentProfile = p;
  renderProfiles();
  $("gridTitle").textContent = p + " Sounds";
  renderAll();
}

$("btnAddProfile").onclick = async () => {
  const name = prompt("Masukkan nama Profile baru:");
  if(name && name.trim() !== "" && !profiles.includes(name.trim())) {
    profiles.push(name.trim());
    await api().save_profiles(profiles);
    switchProfile(name.trim());
  }
};

$("btnDeleteProfile").onclick = async () => {
  if (profiles.length <= 1) {
    toast("Tidak bisa menghapus profil terakhir!");
    return;
  }
  if (confirm(`Yakin ingin menghapus profil "${currentProfile}" beserta semua suaranya?`)) {
    const res = await api().delete_profile(currentProfile);
    if (res && res.ok) {
      tiles = res.tiles;
      profiles = res.profiles;
      switchProfile(profiles[0]);
      toast("Profil dihapus!");
    }
  }
};

function parseKLE(layoutData) {
  let parsed = [];
  let cx = 0, cy = 0, r = 0, c = 0;
  layoutData.forEach(row => {
    if (Array.isArray(row)) {
      cx = 0; c = 0;
      let w = 1, h = 1;
      row.forEach(item => {
        if (typeof item === 'object') {
          if (item.x) cx += item.x;
          if (item.y) cy += item.y;
          if (item.w) w = item.w;
          if (item.h) h = item.h;
        } else if (typeof item === 'string') {
          parsed.push({ id: r + "," + c, x: cx, y: cy, w: w, h: h });
          cx += w; w = 1; h = 1; c++;
        }
      });
      cy += 1; r++;
    }
  });
  return parsed;
}

$("btnImportLayout").onclick = async () => {
  const fileData = await api().open_via_json();
  if (fileData) {
    if (fileData.layouts && fileData.layouts.keymap) {
      const parsed = parseKLE(fileData.layouts.keymap);
      if (parsed.length > 0) {
         customLayout = parsed;
         await api().save_layout(customLayout);
         renderAll();
         toast("Layout 3D Custom Dimuat!");
      }
    } 
    else if (fileData.layers && Array.isArray(fileData.layers)) {
      alert("INFO: Aplikasi akan mengimpor tombol dari file Backup VIA ke Profil Anda!");
      const QMK_MAP = {
        "KC_F1": { key: "key:f1", label: "F1", vk: 112 }, "KC_F2": { key: "key:f2", label: "F2", vk: 113 }, "KC_F3": { key: "key:f3", label: "F3", vk: 114 }, "KC_F4": { key: "key:f4", label: "F4", vk: 115 },
        "KC_F5": { key: "key:f5", label: "F5", vk: 116 }, "KC_F6": { key: "key:f6", label: "F6", vk: 117 }, "KC_F7": { key: "key:f7", label: "F7", vk: 118 }, "KC_F8": { key: "key:f8", label: "F8", vk: 119 },
        "KC_F9": { key: "key:f9", label: "F9", vk: 120 }, "KC_F10": { key: "key:f10", label: "F10", vk: 121 }, "KC_F11": { key: "key:f11", label: "F11", vk: 122 }, "KC_F12": { key: "key:f12", label: "F12", vk: 123 },
        "KC_F13": { key: "key:f13", label: "F13", vk: 124 }, "KC_F14": { key: "key:f14", label: "F14", vk: 125 }, "KC_F15": { key: "key:f15", label: "F15", vk: 126 }, "KC_F16": { key: "key:f16", label: "F16", vk: 127 },
        "KC_F17": { key: "key:f17", label: "F17", vk: 128 }, "KC_F18": { key: "key:f18", label: "F18", vk: 129 }, "KC_F19": { key: "key:f19", label: "F19", vk: 130 }, "KC_F20": { key: "key:f20", label: "F20", vk: 131 },
        "KC_F21": { key: "key:f21", label: "F21", vk: 132 }, "KC_F22": { key: "key:f22", label: "F22", vk: 133 }, "KC_F23": { key: "key:f23", label: "F23", vk: 134 }, "KC_F24": { key: "key:f24", label: "F24", vk: 135 },
        "KC_MUTE": { key: "vk:173", label: "Mute", vk: 173 }, "KC_VOLD": { key: "vk:174", label: "Vol-", vk: 174 }, "KC_VOLU": { key: "vk:175", label: "Vol+", vk: 175 }, "KC_MPLY": { key: "vk:179", label: "Play", vk: 179 }
      };

      fileData.layers.forEach((layerArray, layerIndex) => {
         const profileName = profiles[layerIndex] || ("Profile " + (layerIndex + 1));
         if (!profiles.includes(profileName)) profiles.push(profileName);

         layerArray.forEach((keycode, i) => {
            if (keycode !== "KC_NO" && keycode !== "KC_TRNS" && !keycode.startsWith("TG(") && !keycode.startsWith("RGB_")) {
               const r = Math.floor(i / 5); const c = i % 5; const slotId = r + "," + c;
               let trigger = QMK_MAP[keycode];
               if (!trigger && keycode.startsWith("KC_")) {
                  const clean = keycode.replace("KC_", "");
                  trigger = { key: "key:" + clean.toLowerCase(), label: clean, vk: 0 };
               }
               if (trigger) {
                  let t = tiles.find(x => x.slotId === slotId && x.profile === profileName);
                  if (!t) {
                     t = { id: Math.random().toString(36).substring(2, 12), name: "Sound " + trigger.label, path: "", start:0, end:10, duration:10, length:10, profile: profileName, slotId: slotId };
                     tiles.push(t);
                  }
                  t.key = trigger.key; t.keyLabel = trigger.label; t.vk = trigger.vk;
               }
            }
         });
      });
      await api().save_profiles(profiles);
      await api().save_tiles_bulk(tiles);
      switchProfile(profiles[0]);
      toast("Keybinds otomatis terpasang!");

    } else {
      toast("Format File tidak didukung.");
    }
  }
};

$("btnExportSet").onclick = async () => {
  const res = await api().export_config();
  if (res && res.ok) toast("Settings Exported!");
};
$("btnImportSet").onclick = async () => {
  const res = await api().import_config();
  if (res && res.ok) {
     tiles = res.tiles; profiles = res.profiles;
     if(res.layout && res.layout.length > 0) customLayout = res.layout;
     switchProfile(profiles[0]); toast("Settings Imported!");
  }
};

function describeEventKey(e){
  const vk = e.keyCode || e.which || 0;
  if(!vk || [16,17,18,91,92].includes(vk)) return null;
  const code = e.code || "";
  if(code.startsWith("Numpad")){ return {vk, key: "num" + code.slice(6).toLowerCase(), label: "Num " + code.slice(6)}; }
  if(/^F\d+$/.test(code)){ return {vk, key: "key:" + code.toLowerCase(), label: code}; }
  const clean = (e.key && e.key.trim()) ? e.key : (code || ("Key " + vk));
  const label = clean.length === 1 ? clean.toUpperCase() : clean.replace(/^Arrow/, "");
  return {vk, key: "vk:" + vk, label};
}

function render3DPad() {
  const container = $("dumbpad3d");
  container.innerHTML = "";
  const layoutToUse = (customLayout && customLayout.length > 0) ? customLayout : DEFAULT_LAYOUT;
  
  let maxX = 0, maxY = 0;
  layoutToUse.forEach(k => {
     if(k.x + k.w > maxX) maxX = k.x + k.w;
     if(k.y + k.h > maxY) maxY = k.y + k.h;
  });
  
  const U = 54; const GAP = 8;
  container.style.width = (32 + maxX * U - GAP) + "px";
  container.style.height = (32 + maxY * U - GAP) + "px";

  layoutToUse.forEach(k => {
    const el = document.createElement("div");
    el.className = "pad-key";
    el.style.left = (16 + k.x * U) + "px";
    el.style.top = (16 + k.y * U) + "px";
    el.style.width = (k.w * U - GAP) + "px";
    el.style.height = (k.h * U - GAP) + "px";
    
    const tile = tiles.find(t => t.slotId === k.id && t.profile === currentProfile);
    if (tile) {
       el.innerHTML = `<div class="key-label">${esc(tile.keyLabel)}</div><div class="sound-label">${esc(tile.name)}</div>`;
       el.dataset.id = tile.id;
    } else {
       el.innerHTML = `<div class="key-label" style="opacity:0.3; font-size: 15px;">+</div><div class="sound-label" style="color:var(--muted)">Custom</div>`;
    }
    el.onclick = () => openModal(tile ? tile.id : null, k.id);
    container.appendChild(el);
  });
}

function renderGrid(){
  const grid = $("grid"); grid.innerHTML = "";
  const layerTiles = tiles.filter(t => t.profile === currentProfile);
  $("empty").classList.toggle("hidden", layerTiles.length > 0);
  $("count").textContent = layerTiles.length + " sounds";
  
  layerTiles.forEach((t, i) => {
    const el = document.createElement("div");
    el.className = "tile" + (t.missing ? " missing" : "");
    el.dataset.id = t.id; el.style.animationDelay = (i * 25) + "ms";

    el.innerHTML =
      '<div class="tile-top"><div class="key">' + esc(t.keyLabel || "—") + '</div>' +
      '<div class="play"><svg viewBox="0 0 24 24"><path d="M8 5v14l11-7z"/></svg></div></div>' +
      '<div class="tile-bottom"><div class="tile-name">' + esc(t.name) + '</div></div>';
    
    el.addEventListener("click", () => openModal(t.id, t.slotId));
    el.querySelector(".play").addEventListener("click", e => { e.stopPropagation(); api().preview(t.id); });
    grid.appendChild(el);
  });
}

function renderAll() { render3DPad(); renderGrid(); }

function onPlay(id, ms){
  const t = tiles.find(x => x.id === id);
  if (t && t.profile !== undefined && t.profile !== currentProfile) switchProfile(t.profile);
  clearTimeout(timers[id]);
  document.querySelectorAll(`[data-id="${id}"]`).forEach(el => { el.classList.remove("playing"); void el.offsetWidth; el.classList.add("playing"); });
  timers[id] = setTimeout(() => document.querySelectorAll(`[data-id="${id}"]`).forEach(el => el.classList.remove("playing")), ms);
}
function onStop(id){ clearTimeout(timers[id]); document.querySelectorAll(`[data-id="${id}"]`).forEach(el => el.classList.remove("playing")); }
function onStopAll(){ Object.keys(timers).forEach(k => clearTimeout(timers[k])); document.querySelectorAll(".playing").forEach(e => e.classList.remove("playing")); }

function updateKeyUI(){
  const b = $("btnCapture");
  b.classList.remove("listening");
  if(draft.vk || draft.key){ b.textContent = draft.keyLabel || draft.key; b.classList.add("set"); } 
  else { b.textContent = "Click to set Custom Key"; b.classList.remove("set"); }
}

function openModal(id, slotCoord){
  editingId = id || null;
  const t = id ? tiles.find(x => x.id === id) : null;
  if(t){ draft = Object.assign({}, t); } 
  else { draft = { name:"", path:"", key:"", keyLabel:"", vk:0, start:0, end:10, duration:10, length:10, profile: currentProfile, slotId: slotCoord }; }
  
  $("modalTitle").textContent = t ? "Edit Custom Bind" : "Set Custom Bind";
  $("btnSave").textContent = "Save"; $("btnDelete").classList.toggle("hidden", !t);
  $("inName").value = draft.name; 
  updateKeyUI();
  
  const fp = $("filePath");
  if(draft.path){ fp.textContent = draft.path; fp.classList.add("set"); } 
  else { fp.textContent = "No file selected"; fp.classList.remove("set"); }
  
  $("overlay").classList.add("open");
}

function closeModal(){ 
  if(capturing){ api().cancel_capture(); capturing = false; }
  $("overlay").classList.remove("open"); 
}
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

$("btnCapture").onclick = async () => {
  if(capturing){ await api().cancel_capture(); capturing = false; updateKeyUI(); return; }
  capturing = true;
  $("btnCapture").textContent = "Mendengarkan... Tekan tombol Dumbpad!"; $("btnCapture").classList.add("listening");
  await api().start_capture();
};

$("btnSave").onclick = async () => {
  if(!draft.path){ toast("Pilih Audio File dulu!"); return; }
  if(!draft.vk && !draft.key){ toast("Atur Custom Key Trigger dulu!"); return; }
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

// IN-PLACE UPDATE LOGIC
function showUpdate(ver, url) {
  const btn = $("btnUpdate"); 
  btn.textContent = "🚀 New Update [" + ver + "]";
  btn.classList.remove("hidden");
  
  btn.onclick = async () => {
     btn.textContent = "⏳ Downloading...";
     btn.style.pointerEvents = "none";
     const res = await api().download_and_update(url);
     if (res && res.error) {
         toast("Gagal Update: " + res.error);
         btn.textContent = "🚀 New Update [" + ver + "]";
         btn.style.pointerEvents = "auto";
     }
  };
}

window.addEventListener("keydown", async e => {
  if(capturing){
    e.preventDefault(); e.stopPropagation();
    const info = describeEventKey(e); if(!info) return;
    capturing = false; draft.vk = info.vk; draft.key = info.key; draft.keyLabel = info.label;
    updateKeyUI(); await api().cancel_capture(); return;
  }
  if(e.key === "Escape" && $("overlay").classList.contains("open")) closeModal();
}, true);

window.addEventListener("pywebviewready", async () => {
  const state = await api().get_state();
  tiles = state.tiles; 
  profiles = state.profiles || ["Profile 1"];
  currentProfile = profiles[0];
  customLayout = state.layout || [];
  $("appVersion").textContent = state.version;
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
for _i in range(1, 25): KEY_TO_VK["f" + str(_i)] = 111 + _i

def resolve_vk(tile):
    vk = tile.get("vk")
    if isinstance(vk, int) and vk > 0: return vk
    key = str(tile.get("key", "")).strip().lower()
    if not key: return None
    if key.startswith("vk:"):
        try: return int(key[3:])
        except ValueError: return None
    if key.startswith("key:"): key = key[4:]
    if key in KEY_TO_VK: return KEY_TO_VK[key]
    if len(key) == 1:
        if "0" <= key <= "9": return ord(key)
        if "a" <= key <= "z": return ord(key.upper())
    return None

class State:
    def __init__(self):
        self.tiles = []
        self.profiles = ["Profile 1"]
        self.custom_layout = []
        self.sounds = {}
        self.mci_stops = {}
        self.channels = {}
        self.capturing = False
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

def stop_hotkeys():
    if sys.platform == "win32" and state.hk_thread_id:
        try: ctypes.windll.user32.PostThreadMessageW(state.hk_thread_id, WM_QUIT, 0, 0)
        except Exception: pass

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
            if state.capturing: return
            vks = sorted({vk for t in state.tiles if (vk := resolve_vk(t)) is not None})
        for idx, vk in enumerate(vks, start=1):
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
                    if state.capturing: continue
                    matches = [t for t in state.tiles if resolve_vk(t) == vk]
                for tile in matches: play_tile(tile)
    for hk_id in list(registered.keys()): user32.UnregisterHotKey(None, hk_id)

def init_audio():
    try: pygame.mixer.pre_init(44100, -16, 2, 512); pygame.mixer.init(); pygame.mixer.set_num_channels(48)
    except Exception: pass

def persist():
    try:
        with open(DATA_PATH, "w", encoding="utf-8") as f: 
            json.dump({"version": 7, "profiles": state.profiles, "tiles": state.tiles, "layout": state.custom_layout}, f, indent=2)
    except: pass

def restore():
    if os.path.exists(DATA_PATH):
        try:
            with open(DATA_PATH, "r", encoding="utf-8") as f: d = json.load(f)
            state.tiles = d.get("tiles", []) if isinstance(d, dict) else d
            state.profiles = d.get("profiles", ["Profile 1"]) if isinstance(d, dict) else ["Profile 1"]
            state.custom_layout = d.get("layout", []) if isinstance(d, dict) else []
            for t in state.tiles:
                if "layer" in t and "profile" not in t: t["profile"] = f"Layer {t['layer']}"
        except: 
            state.tiles, state.profiles, state.custom_layout = [], ["Profile 1"], []
    else:
        state.profiles, state.tiles, state.custom_layout = ["Profile 1"], [], []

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
    
    try:
        if path not in state.sounds: state.sounds[path] = pygame.mixer.Sound(path)
        snd = state.sounds[path]
        ch = snd.play()
        if ch: state.channels[tile["id"]] = ch
        push("onPlay(%s, %d)" % (json.dumps(tile["id"]), 3000))
    except: pass

class Api:
    def get_state(self):
        return {"tiles": state.tiles, "profiles": state.profiles, "layout": state.custom_layout, "version": APP_VERSION}
    
    def save_profiles(self, profiles):
        with state.lock: state.profiles = profiles; persist()
        return True
        
    def delete_profile(self, profile_name):
        with state.lock:
            if len(state.profiles) <= 1: return {"error": "Cannot delete last profile"}
            if profile_name in state.profiles:
                state.profiles.remove(profile_name)
            state.tiles = [t for t in state.tiles if t.get("profile") != profile_name]
            persist()
        trigger_hotkey_sync()
        return {"ok": True, "profiles": state.profiles, "tiles": state.tiles}
    
    def save_layout(self, layout):
        with state.lock: state.custom_layout = layout; persist()
        return True

    def save_tiles_bulk(self, tiles_data):
        with state.lock:
            state.tiles = [dict(t) for t in tiles_data]
            persist()
        trigger_hotkey_sync()
        return {"ok": True}

    def export_config(self):
        ft = getattr(webview, "FileDialog", None)
        dialog = getattr(ft, "SAVE") if ft else getattr(webview, "SAVE_DIALOG")
        res = state.window.create_file_dialog(dialog, save_filename="soundboard_backup.json", file_types=("JSON (*.json)",))
        p = res[0] if isinstance(res, (list, tuple)) and res else res
        if not p: return None
        if not p.lower().endswith(".json"): p += ".json"
        try:
            with open(p, "w", encoding="utf-8") as f: 
                json.dump({"version": 7, "profiles": state.profiles, "tiles": state.tiles, "layout": state.custom_layout}, f, indent=2)
            return {"ok": True}
        except: return {"error": "Failed to export"}

    def import_config(self):
        ft = getattr(webview, "FileDialog", None)
        dialog = getattr(ft, "OPEN") if ft else getattr(webview, "OPEN_DIALOG")
        res = state.window.create_file_dialog(dialog, allow_multiple=False, file_types=("JSON (*.json)", "All files (*.*)"))
        p = res[0] if isinstance(res, (list, tuple)) and res else res
        if not p: return None
        try:
            with open(p, "r", encoding="utf-8") as f: d = json.load(f)
            with state.lock:
                state.tiles = d.get("tiles", [])
                state.profiles = d.get("profiles", ["Profile 1"])
                state.custom_layout = d.get("layout", [])
                persist()
            trigger_hotkey_sync()
            return {"ok": True, "tiles": state.tiles, "profiles": state.profiles, "layout": state.custom_layout}
        except: return {"error": "Failed to import"}

    def open_via_json(self):
        ft = getattr(webview, "FileDialog", None)
        dialog = getattr(ft, "OPEN") if ft else getattr(webview, "OPEN_DIALOG")
        res = state.window.create_file_dialog(dialog, allow_multiple=False, file_types=("JSON (*.json)", "All files (*.*)"))
        p = res[0] if isinstance(res, (list, tuple)) and res else res
        if not p: return None
        try:
            with open(p, "r", encoding="utf-8") as f: return json.load(f)
        except: return None

    def check_updates(self):
        def fetch():
            if GITHUB_REPO == "NamaGithubAnda/NamaRepoAnda": return
            try:
                url = f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest"
                req = urllib.request.Request(url, headers={'User-Agent': 'DumbpadSoundboard'})
                with urllib.request.urlopen(req, timeout=5) as resp:
                    data = json.loads(resp.read().decode())
                    latest = data.get("tag_name", "")
                    
                    download_url = ""
                    for asset in data.get("assets", []):
                        if asset.get("name", "").endswith(".exe"):
                            download_url = asset.get("browser_download_url")
                            break
                    
                    if latest and latest != APP_VERSION and download_url:
                        push(f"showUpdate({json.dumps(latest)}, {json.dumps(download_url)})")
            except: pass
        threading.Thread(target=fetch, daemon=True).start()

    def download_and_update(self, download_url):
        if not getattr(sys, 'frozen', False):
            return {"error": "Fitur In-Place Update hanya bekerja di file EXE hasil build (bukan script Python)."}
            
        current_exe = sys.executable
        base_dir = os.path.dirname(current_exe)
        new_exe_path = os.path.join(base_dir, "DumbpadSoundboard_update.exe")
        bat_path = os.path.join(base_dir, "updater.bat")
        
        try:
            req = urllib.request.Request(download_url, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req) as response, open(new_exe_path, 'wb') as out_file:
                out_file.write(response.read())
            
            bat_content = f"""@echo off
timeout /t 2 /nobreak > NUL
del "{current_exe}"
ren "{new_exe_path}" "{os.path.basename(current_exe)}"
start "" "{current_exe}"
del "%~f0"
"""
            with open(bat_path, "w", encoding="utf-8") as f:
                f.write(bat_content)
            
            subprocess.Popen([bat_path], shell=True, creationflags=0x08000000)
            os._exit(0)
            
        except Exception as e:
            return {"error": str(e)}

    def open_url(self, url): webbrowser.open(url)
    
    def pick_file(self):
        ft = getattr(webview, "FileDialog", None)
        dialog = getattr(ft, "OPEN") if ft else getattr(webview, "OPEN_DIALOG")
        res = state.window.create_file_dialog(dialog, allow_multiple=False)
        p = res[0] if isinstance(res, (list, tuple)) and res else res
        if not p: return None
        return {"path": p, "length": 10, "name": os.path.splitext(os.path.basename(p))[0]}

    def start_capture(self):
        with state.lock: state.capturing = True
        trigger_hotkey_sync(); return True

    def cancel_capture(self):
        with state.lock: state.capturing = False
        trigger_hotkey_sync(); return True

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
    set_app_id(); init_audio(); restore()
    t = threading.Thread(target=hotkey_worker, daemon=True); t.start(); state.hk_ready.wait(2.0)
    state.window = webview.create_window("Dumbpad Soundboard", html=HTML, js_api=Api(), width=1100, height=800, min_size=(760, 560), background_color="#0b0d12")
    start_kwargs = {}
    if ICON_PATH and "icon" in inspect.signature(webview.start).parameters: start_kwargs["icon"] = ICON_PATH
    webview.start(**start_kwargs); stop_hotkeys(); t.join(1.0)

if __name__ == "__main__": main()
