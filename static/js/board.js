const $ = id => document.getElementById(id);
const ctx = $("canvas").getContext("2d");
const socket = io();
const newId = () => Math.random().toString(36).slice(2) + Date.now().toString(36);
const userId = newId();
let strokes = [], active = null, pending = [], erasing = false;

// Draw a stroke from point number `from` onwards (the eraser paints white).
function draw(s, from = 0) {
  ctx.strokeStyle = ctx.fillStyle = s.color;
  ctx.lineWidth = s.size;
  ctx.lineCap = ctx.lineJoin = "round";
  ctx.beginPath();
  if (s.points.length === 1) {
    ctx.arc(...s.points[0], s.size / 2, 0, Math.PI * 2);
    ctx.fill();
    return;
  }
  const part = s.points.slice(Math.max(0, from - 1));
  ctx.moveTo(...part[0]);
  part.slice(1).forEach(p => ctx.lineTo(...p));
  ctx.stroke();
}

function redraw() {
  ctx.clearRect(0, 0, 1600, 900);
  strokes.forEach(s => draw(s));
}

// Screen position to board position, so all screen sizes match.
function position(e) {
  const r = $("canvas").getBoundingClientRect();
  const clamp = (v, max) => Math.round(Math.min(max, Math.max(0, v)));
  return [clamp((e.clientX - r.left) * 1600 / r.width, 1600),
          clamp((e.clientY - r.top) * 900 / r.height, 900)];
}

// Send points in small batches instead of one message per movement.
function flush() {
  if (active && pending.length && socket.connected)
    socket.emit("move", {id: active.id, points: pending.splice(0, 200)});
}
setInterval(flush, 30);

$("canvas").addEventListener("pointerdown", e => {
  if (!socket.connected || active || e.button !== 0) return;
  $("canvas").setPointerCapture(e.pointerId);
  active = {id: newId(), color: erasing ? "#ffffff" : $("color").value,
            size: Number($("size").value), points: [position(e)]};
  strokes.push(active);
  draw(active);
  socket.emit("start", active);
});
$("canvas").addEventListener("pointermove", e => {
  if (!active) return;
  const p = position(e);
  active.points.push(p);
  pending.push(p);
  draw(active, active.points.length - 1);
});
function finish() {
  while (pending.length && socket.connected) flush();
  active = null;
  pending = [];
}
["pointerup", "pointercancel", "lostpointercapture"].forEach(n => $("canvas").addEventListener(n, finish));

socket.on("connect", () => {
  $("status").textContent = "🟢 Connected";
  $("message").textContent = "";
  socket.emit("join", {room: document.body.dataset.room, user: userId});
});
socket.on("disconnect", () => { $("status").textContent = "🔴 Reconnecting…"; finish(); });
socket.on("connect_error", () => $("status").textContent = "🔴 Cannot reach server");
socket.on("users", n => $("users").textContent = n);
socket.on("problem", text => $("message").textContent = text);
socket.on("state", all => {
  strokes = all;
  // Keep drawing into the server's copy of an unfinished stroke.
  if (active) active = strokes.find(s => s.id === active.id) || null;
  redraw();
});
socket.on("start", s => { strokes.push(s); draw(s); });
socket.on("move", data => {
  const s = strokes.find(x => x.id === data.id);
  if (!s) return;
  const from = s.points.length;
  s.points.push(...data.points);
  draw(s, from);
});

function setTool(eraser) {
  erasing = eraser;
  $("eraser").classList.toggle("on", eraser);
  $("pencil").classList.toggle("on", !eraser);
}
$("pencil").onclick = () => setTool(false);
$("eraser").onclick = () => setTool(true);
$("color").oninput = () => setTool(false);
$("size").oninput = () => $("sizeOut").value = $("size").value;
const send = name => { if (socket.connected) socket.emit(name, {}); };
$("undo").onclick = () => send("undo");
$("redo").onclick = () => send("redo");
$("clear").onclick = () => { if (confirm("Clear the board for everyone?")) send("clear"); };
$("copy").onclick = () => navigator.clipboard?.writeText(location.href)
  .then(() => $("copy").textContent = "Copied")
  .catch(() => $("message").textContent = "Copy the link from the address bar.");
document.addEventListener("keydown", e => {
  if (!(e.ctrlKey || e.metaKey)) return;
  const key = e.key.toLowerCase();
  if (key === "z") { e.preventDefault(); send(e.shiftKey ? "redo" : "undo"); }
  if (key === "y") { e.preventDefault(); send("redo"); }
});
