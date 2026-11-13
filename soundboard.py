import os
import sys
import json
import uuid
import threading

import pygame
import webview
from pynput import keyboard

APP_DIR = os.path.dirname(sys.executable) if getattr(sys, "frozen", False) else os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(APP_DIR, "soundboard_data.json")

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
header{display:flex;align-items:center;gap:14px;padding:18px 26px;border-bottom:1px solid var(--border);background:rgba(18,21,28,.7);backdrop-filter:blur(10px)}
.brand{display:flex;align-items:center;gap:12px;flex:1}
.logo{width:38px;height:38px;border-radius:11px;background:linear-gradient(135deg,var(--accent),var(--accent2));display:grid;place-items:center;box-shadow:0 6px 24px rgba(124,92,255,.45)}
.logo svg{width:20px;height:20px;fill:#fff}
.brand h1{font-size:18px;font-weight:700;letter-spacing:.2px}
.brand p{font-size:12px;color:var(--muted);margin-top:2px}
.btn{border:1px solid var(--border);background:var(--tile);color:var(--text);padding:10px 16px;border-radius:12px;font:600 13px inherit;font-family:inherit;cursor:pointer;display:inline-flex;align-items:center;gap:8px;transition:transform .12s ease,background .2s ease,border-color .2s ease,box-shadow .2s ease}
.btn:hover{background:var(--tile-hi);border-color:#3a4258;box-shadow:0 0 0 3px rgba(124,92,255,.12)}
.btn:active{transform:scale(.95)}
.btn.primary{background:linear-gradient(135deg,var(--accent),#5b8cff);border-color:transparent;color:#fff;padding:11px 22px;font-size:14px;box-shadow:0 8px 26px rgba(124,92,255,.4)}
.btn.primary:hover{box-shadow:0 10px 34px rgba(124,92,255,.65);filter:brightness(1.08)}
.btn.danger{color:var(--danger);border-color:rgba(255,77,109,.35);background:rgba(255,77,109,.08)}
.btn.danger:hover{background:rgba(255,77,109,.18);border-color:var(--danger);box-shadow:0 0 0 3px rgba(255,77,109,.15)}
.btn svg{width:15px;height:15px;fill:currentColor}
main{flex:1;overflow-y:auto;padding:26px}
main::-webkit-scrollbar{width:10px}
main::-webkit-scrollbar-thumb{background:#262c3b;border-radius:10px}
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
.empty{display:grid;place-items:center;height:60vh;text-align:center;color:var(--muted)}
.empty h2{color:var(--text);font-size:20px;margin-bottom:8px}
.overlay{position:fixed;inset:0;background:rgba(5,7,10,.62);backdrop-filter:blur(6px);display:grid;place-items:center;opacity:0;visibility:hidden;transition:opacity .25s ease,visibility 0s linear .25s;z-index:50}
.overlay.open{opacity:1;visibility:visible;transition:opacity .25s ease,visibility 0s}
.modal{width:min(480px,92vw);background:linear-gradient(170deg,#181c27,#12151c);border:1px solid var(--border);border-radius:22px;padding:26px;box-shadow:0 30px 80px rgba(0,0,0,.6),0 0 0 1px rgba(124,92,255,.12);transform:scale(.88) translateY(14px);opacity:0;transition:transform .3s cubic-bezier(.2,.9,.3,1.2),opacity .25s ease}
.overlay.open .modal{transform:none;opacity:1}
.modal h2{font-size:19px;margin-bottom:20px}
.field{margin-bottom:18px}
.field label{display:block;font-size:11px;font-weight:700;letter-spacing:.9px;text-transform:uppercase;color:var(--muted);margin-bottom:8px}
.row{display:flex;gap:10px;align-items:center}
input[type=text],input[type=number]{width:100%;background:#0c0f15;border:1px solid var(--border);color:var(--text);padding:11px 13px;border-radius:12px;font:500 14px inherit;font-family:inherit;outline:none;transition:border-color .2s ease,box-shadow .2s ease;user-select:text}
input:focus{border-color:var(--accent);box-shadow:0 0 0 3px rgba(124,92,255,.2)}
.file-path{flex:1;min-width:0;background:#0c0f15;border:1px solid var(--border);border-radius:12px;padding:11px 13px;font-size:13px;color:var(--muted);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.file-path.set{color:var(--text)}
.capture{width:100%;height:58px;border-radius:14px;background:#0c0f15;border:1.5px dashed #3a4258;color:var(--muted);font:700 18px "Cascadia Mono",Consolas,monospace;cursor:pointer;transition:all .2s ease}
.capture:hover{border-color:var(--accent)}
.capture.set{color:var(--accent2);border-style:solid;border-color:var(--border)}
.capture.listening{border-color:var(--accent2);color:var(--accent2);animation:pulse 1s ease-in-out infinite;font-size:14px}
input[type=range]{flex:1;-webkit-appearance:none;height:6px;border-radius:6px;background:#262c3b;outline:none}
input[type=range]::-webkit-slider-thumb{-webkit-appearance:none;width:18px;height:18px;border-radius:50%;background:linear-gradient(135deg,var(--accent),var(--accent2));cursor:pointer;box-shadow:0 0 12px rgba(124,92,255,.7);transition:transform .15s ease}
input[type=range]::-webkit-slider-thumb:hover{transform:scale(1.2)}
.dur-num{width:92px!important;flex:none}
.hint{font-size:12px;color:var(--muted);margin-top:7px}
.actions{display:flex;gap:10px;margin-top:8px}
.actions .btn{flex:1;justify-content:center;padding:13px}
.actions .ghost{flex:0 0 auto}
.toast{position:fixed;bottom:24px;left:50%;transform:translate(-50%,30px);background:#1d2230;border:1px solid var(--border);padding:12px 20px;border-radius:14px;font-size:13px;font-weight:600;opacity:0;transition:all .3s ease;z-index:100;pointer-events:none}
.toast.show{opacity:1;transform:translate(-50%,0)}
.hidden{display:none!important}
</style>
</head>
<body>
<div class="app">
  <header>
    <div class="brand">
      <div class="logo"><svg viewBox="0 0 24 24"><path d="M3 10v4h4l5 4V6L7 10H3zm13.5 2a4.5 4.5 0 0 0-2.5-4.03v8.05A4.5 4.5 0 0 0 16.5 12zM14 3.23v2.06a7 7 0 0 1 0 13.42v2.06a9 9 0 0 0 0-17.54z"/></svg></div>
      <div><h1>Dumbpad Soundboard</h1><p id="count">0 sounds</p></div>
    </div>
    <button class="btn" id="btnStop"><svg viewBox="0 0 24 24"><path d="M6 6h12v12H6z"/></svg>Stop All</button>
    <button class="btn" id="btnImport"><svg viewBox="0 0 24 24"><path d="M5 20h14v-2H5v2zm7-18-5.5 5.5 1.41 1.41L11 5.83V16h2V5.83l3.09 3.08 1.41-1.41L12 2z" transform="rotate(180 12 12)"/></svg>Import</button>
    <button class="btn" id="btnExport"><svg viewBox="0 0 24 24"><path d="M5 20h14v-2H5v2zm7-18-5.5 5.5 1.41 1.41L11 5.83V16h2V5.83l3.09 3.08 1.41-1.41L12 2z"/></svg>Export</button>
    <button class="btn primary" id="btnAdd"><svg viewBox="0 0 24 24"><path d="M19 13h-6v6h-2v-6H5v-2h6V5h2v6h6v2z"/></svg>Add</button>
  </header>
  <main>
    <div class="grid" id="grid"></div>
    <div class="empty hidden" id="empty"><div><h2>No sounds yet</h2><p>Press Add to bind your first sound to a Dumbpad key.</p></div></div>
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
      <label>Playback Duration (seconds)</label>
      <div class="row">
        <input type="range" id="inRange" min="0.1" max="10" step="0.1" value="10">
        <input type="number" class="dur-num" id="inDur" min="0.1" step="0.1" value="10">
      </div>
      <div class="hint" id="durHint">Select a file to see its length.</div>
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
  toast.t = setTimeout(() => t.classList.remove("show"), 2400);
}

function esc(s){
  return String(s).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
}

function render(){
  const grid = $("grid");
  grid.innerHTML = "";
  $("empty").classList.toggle("hidden", tiles.length > 0);
  $("count").textContent = tiles.length + (tiles.length === 1 ? " sound" : " sounds");
  tiles.forEach((t, i) => {
    const el = document.createElement("div");
    el.className = "tile" + (t.missing ? " missing" : "");
    el.dataset.id = t.id;
    el.style.animationDelay = (i * 25) + "ms";
    const eff = t.length ? Math.min(t.duration || t.length, t.length) : (t.duration || 0);
    const meta = t.missing ? "File missing" : fmt(eff) + (t.length && eff < t.length - 0.05 ? " / " + fmt(t.length) : "");
    el.innerHTML =
      '<div class="tile-top"><div class="key' + (t.key ? "" : " none") + '">' + esc(t.keyLabel || "—") + '</div>' +
      '<div class="play" title="Preview"><svg viewBox="0 0 24 24"><path d="M8 5v14l11-7z"/></svg></div></div>' +
      '<div class="tile-bottom"><div class="tile-name">' + esc(t.name) + '</div><div class="tile-meta">' + meta + '</div></div>';
    el.addEventListener("click", () => openModal(t.id));
    el.querySelector(".play").addEventListener("click", e => { e.stopPropagation(); api().preview(t.id); });
    grid.appendChild(el);
  });
}

function setTiles(list){
  tiles = list;
  render();
}

function onPlay(id, ms){
  const el = document.querySelector('.tile[data-id="' + id + '"]');
  if(!el) return;
  clearTimeout(timers[id]);
  el.classList.remove("playing");
  void el.offsetWidth;
  el.classList.add("playing");
  timers[id] = setTimeout(() => el.classList.remove("playing"), ms);
}

function onStopAll(){
  Object.keys(timers).forEach(k => clearTimeout(timers[k]));
  document.querySelectorAll(".tile.playing").forEach(e => e.classList.remove("playing"));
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
  $("inRange").max = max;
  $("inDur").max = max;
  if(draft.duration > max || draft.duration <= 0) draft.duration = max;
  $("inRange").value = draft.duration;
  $("inDur").value = Math.round(draft.duration * 10) / 10;
  $("durHint").textContent = draft.length > 0 ? "Clip length " + fmt(draft.length) + ". Playback stops at the chosen duration." : "Select a file to see its length.";
}

function updateKeyUI(){
  const b = $("btnCapture");
  b.classList.remove("listening");
  if(draft.key){
    b.textContent = draft.keyLabel;
    b.classList.add("set");
  } else {
    b.textContent = "Click to bind a key";
    b.classList.remove("set");
  }
}

function openModal(id){
  editingId = id || null;
  const t = id ? tiles.find(x => x.id === id) : null;
  draft = t ? Object.assign({}, t) : {name:"", path:"", key:"", keyLabel:"", duration:0, length:0};
  $("modalTitle").textContent = t ? "Edit Sound" : "Add Sound";
  $("btnSave").textContent = t ? "Save" : "Add";
  $("btnDelete").classList.toggle("hidden", !t);
  $("inName").value = draft.name;
  if(draft.duration <= 0) draft.duration = draft.length;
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
  draft.path = r.path;
  draft.length = r.length;
  draft.duration = r.length;
  if(!$("inName").value.trim()) $("inName").value = r.name;
  updateFileUI();
};

$("btnCapture").onclick = async () => {
  if(capturing){
    await api().cancel_capture();
    capturing = false;
    updateKeyUI();
    return;
  }
  capturing = true;
  const b = $("btnCapture");
  b.textContent = "Press a Dumbpad key…";
  b.classList.add("listening");
  await api().start_capture();
};

function onCapture(k){
  capturing = false;
  draft.key = k.key;
  draft.keyLabel = k.label;
  updateKeyUI();
}

$("inRange").addEventListener("input", e => {
  draft.duration = parseFloat(e.target.value);
  $("inDur").value = Math.round(draft.duration * 10) / 10;
});

$("inDur").addEventListener("input", e => {
  let v = parseFloat(e.target.value);
  if(isNaN(v) || v <= 0) return;
  const max = draft.length > 0 ? draft.length : Infinity;
  if(v > max) v = max;
  draft.duration = v;
  $("inRange").value = v;
});

$("btnSave").onclick = async () => {
  if(!draft.path){ toast("Select an audio file first"); return; }
  if(!draft.key){ toast("Bind a Dumbpad key first"); return; }
  draft.name = $("inName").value.trim();
  draft.id = editingId;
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
  if(r && r.ok){ setTiles(r.tiles); toast("Imported " + r.tiles.length + " sounds"); }
  else if(r && r.error) toast(r.error);
};

window.addEventListener("keydown", e => {
  if(e.key === "Escape" && $("overlay").classList.contains("open") && !capturing) closeModal();
  if(capturing) e.preventDefault();
});

window.addEventListener("pywebviewready", async () => {
  setTiles(await api().get_tiles());
});
</script>
</body>
</html>
"""

NUMPAD_VK = {96 + i: ("num" + str(i), "Num " + str(i)) for i in range(10)}
NUMPAD_VK.update({
    106: ("num*", "Num *"),
    107: ("num+", "Num +"),
    109: ("num-", "Num -"),
    110: ("num.", "Num ."),
    111: ("num/", "Num /"),
})


def describe_key(key):
    if isinstance(key, keyboard.Key):
        return "key:" + key.name, key.name.replace("_", " ").title()
    vk = getattr(key, "vk", None)
    if sys.platform == "win32" and vk is not None:
        if vk in NUMPAD_VK:
            return NUMPAD_VK[vk]
        if 48 <= vk <= 57 or 65 <= vk <= 90:
            return chr(vk).lower(), chr(vk)
    char = getattr(key, "char", None)
    if char and char.isprintable():
        return char.lower(), char.upper()
    if vk is not None:
        return "vk:" + str(vk), "Key " + str(vk)
    return None, None


class State:
    def __init__(self):
        self.tiles = []
        self.sounds = {}
        self.channels = {}
        self.pressed = set()
        self.capturing = False
        self.lock = threading.RLock()
        self.window = None


state = State()


def init_audio():
    pygame.mixer.pre_init(44100, -16, 2, 512)
    pygame.mixer.init()
    pygame.mixer.set_num_channels(48)


def load_sound(path):
    cached = state.sounds.get(path)
    if cached is not None:
        return cached
    try:
        snd = pygame.mixer.Sound(path)
    except Exception:
        return None
    state.sounds[path] = snd
    return snd


def clip_length(path):
    snd = load_sound(path)
    return round(snd.get_length(), 3) if snd else 0.0


def refresh_tile(tile):
    length = clip_length(tile.get("path", ""))
    tile["length"] = length
    tile["missing"] = length <= 0
    return tile


def persist():
    try:
        with open(DATA_PATH, "w", encoding="utf-8") as f:
            json.dump(state.tiles, f, indent=2, ensure_ascii=False)
    except Exception:
        pass


def restore():
    if not os.path.exists(DATA_PATH):
        return
    try:
        with open(DATA_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        state.tiles = [sanitize(t) for t in data if isinstance(t, dict)]
    except Exception:
        state.tiles = []


def sanitize(raw):
    path = str(raw.get("path", ""))
    tile = {
        "id": str(raw.get("id") or uuid.uuid4().hex[:10]),
        "name": str(raw.get("name") or os.path.splitext(os.path.basename(path))[0] or "Sound"),
        "path": path,
        "key": str(raw.get("key", "")),
        "keyLabel": str(raw.get("keyLabel", "")),
        "duration": 0.0,
    }
    try:
        tile["duration"] = max(0.0, float(raw.get("duration", 0)))
    except (TypeError, ValueError):
        tile["duration"] = 0.0
    refresh_tile(tile)
    if tile["length"] > 0 and (tile["duration"] <= 0 or tile["duration"] > tile["length"]):
        tile["duration"] = tile["length"]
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
    snd = load_sound(tile["path"])
    if snd is None:
        return
    length = snd.get_length()
    duration = tile["duration"] if tile["duration"] > 0 else length
    duration = min(duration, length)
    previous = state.channels.pop(tile["id"], None)
    if previous is not None:
        previous.stop()
    channel = snd.play(maxtime=int(duration * 1000))
    if channel is not None:
        state.channels[tile["id"]] = channel
    push("onPlay(%s,%d)" % (json.dumps(tile["id"]), int(duration * 1000)))


def on_press(key):
    ident, label = describe_key(key)
    if ident is None:
        return
    with state.lock:
        if state.capturing:
            state.capturing = False
            payload = json.dumps({"key": ident, "label": label})
            push("onCapture(%s)" % payload)
            state.pressed.add(ident)
            return
        if ident in state.pressed:
            return
        state.pressed.add(ident)
        matches = [t for t in state.tiles if t["key"] == ident]
    for tile in matches:
        play_tile(tile)


def on_release(key):
    ident, _ = describe_key(key)
    if ident is not None:
        with state.lock:
            state.pressed.discard(ident)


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
    def get_tiles(self):
        with state.lock:
            for t in state.tiles:
                refresh_tile(t)
            return state.tiles

    def pick_file(self):
        result = state.window.create_file_dialog(
            dialog_type("OPEN"),
            allow_multiple=False,
            file_types=("Audio Files (*.mp3;*.wav;*.ogg;*.flac)", "All files (*.*)"),
        )
        path = first_path(result)
        if not path:
            return None
        length = clip_length(path)
        if length <= 0:
            return None
        return {
            "path": path,
            "length": length,
            "name": os.path.splitext(os.path.basename(path))[0],
        }

    def start_capture(self):
        with state.lock:
            state.capturing = True
        return True

    def cancel_capture(self):
        with state.lock:
            state.capturing = False
        return True

    def save_tile(self, data):
        path = str(data.get("path", ""))
        if clip_length(path) <= 0:
            return {"error": "Could not load that audio file"}
        with state.lock:
            tile_id = data.get("id")
            raw = dict(data)
            raw["id"] = tile_id or uuid.uuid4().hex[:10]
            tile = sanitize(raw)
            replaced = False
            for i, existing in enumerate(state.tiles):
                if existing["id"] == tile["id"]:
                    state.tiles[i] = tile
                    replaced = True
                    break
            if not replaced:
                state.tiles.append(tile)
            persist()
            return {"tiles": state.tiles}

    def delete_tile(self, tile_id):
        with state.lock:
            state.tiles = [t for t in state.tiles if t["id"] != tile_id]
            channel = state.channels.pop(tile_id, None)
            if channel is not None:
                channel.stop()
            persist()
            return {"tiles": state.tiles}

    def preview(self, tile_id):
        with state.lock:
            tile = next((t for t in state.tiles if t["id"] == tile_id), None)
        if tile:
            play_tile(tile)
        return True

    def stop_all(self):
        pygame.mixer.stop()
        state.channels.clear()
        push("onStopAll()")
        return True

    def export_config(self):
        result = state.window.create_file_dialog(
            dialog_type("SAVE"),
            save_filename="config.json",
            file_types=("JSON (*.json)",),
        )
        path = first_path(result)
        if not path:
            return None
        if not path.lower().endswith(".json"):
            path += ".json"
        try:
            export = [
                {k: t[k] for k in ("id", "name", "path", "key", "keyLabel", "duration")}
                for t in state.tiles
            ]
            with open(path, "w", encoding="utf-8") as f:
                json.dump({"version": 1, "tiles": export}, f, indent=2, ensure_ascii=False)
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
            items = data.get("tiles", []) if isinstance(data, dict) else data
            tiles = [sanitize(t) for t in items if isinstance(t, dict)]
        except Exception as exc:
            return {"error": "Import failed: " + str(exc)}
        with state.lock:
            state.tiles = tiles
            state.channels.clear()
            persist()
            return {"ok": True, "tiles": state.tiles}


def main():
    init_audio()
    restore()
    listener = keyboard.Listener(on_press=on_press, on_release=on_release)
    listener.daemon = True
    listener.start()
    state.window = webview.create_window(
        "Dumbpad Soundboard",
        html=HTML,
        js_api=Api(),
        width=1100,
        height=720,
        min_size=(760, 520),
        background_color="#0b0d12",
    )
    webview.start()
    listener.stop()
    pygame.mixer.quit()


if __name__ == "__main__":
    main()
