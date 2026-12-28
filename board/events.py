"""Socket.IO events. Each browser joins one room."""
from functools import wraps
from flask import request
from flask_socketio import SocketIO, emit, join_room
from . import store

socketio = SocketIO(max_http_buffer_size=100_000)
clients = {}  # socket id -> (room code, user id)

def safe(handler):
    """Lock the shared data and report bad input instead of crashing."""
    @wraps(handler)
    def inner(data=None):
        try:
            with store.lock:
                handler(data)
        except (KeyError, TypeError, ValueError, IndexError) as error:
            emit("problem", str(error))
    return inner

def current():
    code, user = clients[request.sid]
    return code, user, store.rooms[code]

def send_state(code, room, **kwargs):
    emit("state", room["strokes"], to=code, **kwargs)

@socketio.on("join")
@safe
def join(data):
    if request.sid in clients:
        return
    code, user = str(data["room"])[:30], str(data["user"])[:40]
    room = store.get_room(code)
    room["members"].add(request.sid)
    clients[request.sid] = (code, user)
    join_room(code)
    emit("state", room["strokes"])
    emit("users", len(room["members"]), to=code)

@socketio.on("disconnect")
def disconnect(reason=None):
    with store.lock:
        info = clients.pop(request.sid, None)
        if info and info[0] in store.rooms:
            members = store.rooms[info[0]]["members"]
            members.discard(request.sid)
            emit("users", len(members), to=info[0])

@socketio.on("start")
@safe
def start(data):
    code, user, room = current()
    if len(room["strokes"]) >= store.MAX_STROKES:
        raise ValueError("Board is full. Clear it to keep drawing.")
    stroke = store.clean_stroke(data, user)
    room["strokes"].append(stroke)
    room["redo"].pop(user, None)
    emit("start", stroke, to=code, include_self=False)

@socketio.on("move")
@safe
def move(data):
    code, user, room = current()
    points = store.clean_points(data["points"])
    for stroke in reversed(room["strokes"]):
        if stroke["id"] == data["id"] and stroke["user"] == user:
            if len(stroke["points"]) + len(points) <= store.MAX_POINTS:
                stroke["points"] += points
                emit("move", {"id": stroke["id"], "points": points}, to=code, include_self=False)
            return

@socketio.on("undo")
@safe
def undo(data):
    code, user, room = current()
    for i in range(len(room["strokes"]) - 1, -1, -1):
        if room["strokes"][i]["user"] == user:
            room["redo"].setdefault(user, []).append(room["strokes"].pop(i))
            send_state(code, room)
            return

@socketio.on("redo")
@safe
def redo(data):
    code, user, room = current()
    if room["redo"].get(user):
        room["strokes"].append(room["redo"][user].pop())
        send_state(code, room)

@socketio.on("clear")
@safe
def clear(data):
    code, user, room = current()
    room["strokes"].clear()
    room["redo"].clear()
    send_state(code, room)
