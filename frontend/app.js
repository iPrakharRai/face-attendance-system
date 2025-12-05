// frontend/app.js (updated for new layout & styles)
const apiBase = "http://127.0.0.1:8000";

// DOM elements (match updated HTML)
const video = document.getElementById('video');
const videoWrap = document.getElementById('videoWrap');
const markBtn = document.getElementById('markBtn');
const snapBtn = document.getElementById('snapBtn');
const studentsBtn = document.getElementById('studentsBtn');
const downloadBtn = document.getElementById('downloadBtn');
const toggleAutoBtn = document.getElementById('toggleAuto');
const dateLabel = document.getElementById('dateLabel');
const statusEl = document.getElementById('status');

const recentList = document.getElementById('recentList');
const presentList = document.getElementById('presentList');

let autoMode = false;
let autoInterval = null;

// set date label if present
if (dateLabel) dateLabel.textContent = new Date().toISOString().slice(0,10);

// status helper
function setStatus(text, temporary = false) {
  if (statusEl) statusEl.textContent = `Status: ${text}`;
  console.log("[Status] " + text);
  if (temporary) {
    setTimeout(() => {
      if (statusEl) statusEl.textContent = "Status: ready";
    }, 3000);
  }
}

// small neon flash animation on match
function neonFlash() {
  if (!videoWrap) return;
  videoWrap.classList.add('neon-flash');
  // remove after short duration
  setTimeout(() => videoWrap.classList.remove('neon-flash'), 700);
}

// append recent item
function addRecent(name, distance) {
  if (!recentList) return;
  const item = document.createElement('div');
  item.className = 'item';
  const time = new Date().toLocaleTimeString();
  item.innerHTML = `<div>${name || '-- Unknown --'}</div><div class="small">${distance ? distance.toFixed(3) : ''} · ${time}</div>`;
  recentList.prepend(item);
  // limit recent list
  while (recentList.children.length > 20) recentList.removeChild(recentList.lastChild);
}

// append present list item (unique)
function addPresent(name) {
  if (!presentList) return;
  // don't duplicate
  const exists = Array.from(presentList.children).some(ch => ch.textContent.includes(name));
  if (exists) return;
  const item = document.createElement('div');
  item.className = 'item';
  item.innerHTML = `<div>${name}</div><div class="badge">Present</div>`;
  presentList.prepend(item);
  // limit present list length
  while (presentList.children.length > 40) presentList.removeChild(presentList.lastChild);
}

// camera start
async function startCamera(){
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: "user" } });
    video.srcObject = stream;
    await video.play();
    setStatus("camera ready");
  } catch (e) {
    console.error("Camera error:", e);
    setStatus("camera error", true);
    if (videoWrap) videoWrap.innerHTML = "<div class='small'>Camera unavailable</div>";
  }
}

// capture a frame to base64 data URL
function captureToDataURL() {
  if (!video || !video.videoWidth) {
    throw new Error("Video not ready");
  }
  const canvas = document.createElement('canvas');
  canvas.width = video.videoWidth;
  canvas.height = video.videoHeight;
  const ctx = canvas.getContext('2d');
  ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
  return canvas.toDataURL('image/jpeg', 0.8);
}

// send snapshot to backend
async function sendSnapshot(mark = true) {
  setStatus("scanning...", false);
  let b64;
  try {
    b64 = captureToDataURL();
  } catch (err) {
    console.error("capture error", err);
    setStatus("video not ready", true);
    return;
  }

  const form = new FormData();
  form.append('b64', b64);
  form.append('mark_present', mark ? 'true' : 'false');

  try {
    const resp = await fetch(apiBase + '/recognize', { method: 'POST', body: form });
    if (!resp.ok) {
      const txt = await resp.text();
      throw new Error(`HTTP ${resp.status} - ${txt}`);
    }
    const json = await resp.json();
    handleResults(json);
  } catch (err) {
    console.error("recognize error", err);
    setStatus("recognition failed", true);
  }
}

// handle server results and update UI
function handleResults(json) {
  if (!json || !json.results) {
    setStatus("no response", true);
    return;
  }

  let anyMatch = false;
  json.results.forEach(r => {
    const name = r.name || "-- Unknown --";
    addRecent(name, r.distance);
    if (r.name) {
      anyMatch = true;
      addPresent(r.name);
    }
  });

  if (anyMatch) {
    neonFlash();
    setStatus("match found", true);
  } else {
    setStatus("no match", true);
  }
}

// list students (fetch from backend)
async function listStudentsToResult() {
  try {
    setStatus("fetching students...");
    const r = await fetch(apiBase + '/students');
    if (!r.ok) throw new Error("students fetch failed: " + r.status);
    const j = await r.json();
    // show in recentList for quick view
    if (recentList) recentList.innerHTML = ""; // clear
    if (j.students && j.students.length) {
      j.students.forEach(s => {
        const item = document.createElement('div');
        item.className = 'item';
        item.textContent = s;
        recentList.appendChild(item);
      });
      setStatus(`found ${j.students.length} students`, true);
    } else {
      if (recentList) recentList.innerHTML = "<div class='small'>No students</div>";
      setStatus("no students", true);
    }
  } catch (err) {
    console.error(err);
    setStatus("list failed", true);
  }
}

// download attendance (open in new tab)
function downloadAttendance() {
  const url = apiBase + '/download_attendance';
  window.open(url, '_blank');
}

// toggle auto mode
function toggleAuto() {
  autoMode = !autoMode;
  if (toggleAutoBtn) toggleAutoBtn.textContent = autoMode ? 'Auto: On' : 'Auto: Off';
  if (autoMode) {
    autoInterval = setInterval(() => sendSnapshot(true), 3500);
    setStatus("auto mode on");
  } else {
    clearInterval(autoInterval);
    autoInterval = null;
    setStatus("auto mode off", true);
  }
}

// attach listeners (safe checks)
if (markBtn) markBtn.addEventListener('click', () => sendSnapshot(true));
if (snapBtn) snapBtn.addEventListener('click', () => sendSnapshot(false));
if (studentsBtn) studentsBtn.addEventListener('click', listStudentsToResult);
if (downloadBtn) downloadBtn.addEventListener('click', downloadAttendance);
if (toggleAutoBtn) toggleAutoBtn.addEventListener('click', toggleAuto);

// small CSS for neon flash — inject to ensure it exists even if CSS not updated
(function injectFlashStyle(){
  const styleId = "neon-flash-style";
  if (document.getElementById(styleId)) return;
  const s = document.createElement('style');
  s.id = styleId;
  s.textContent = `
    .neon-flash { animation: neonFlashAnim 700ms ease; }
    @keyframes neonFlashAnim {
      0% { box-shadow: 0 0 0px rgba(236,223,204,0.0); }
      30% { box-shadow: 0 0 28px rgba(236,223,204,0.22); transform: translateY(-2px); }
      100% { box-shadow: 0 0 0px rgba(236,223,204,0.0); transform: translateY(0); }
    }
  `;
  document.head.appendChild(s);
})();

// start camera automatically
startCamera();
