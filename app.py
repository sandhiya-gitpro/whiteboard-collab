"""Entry point: web pages and server start-up."""
import os, re, secrets
from flask import Flask, render_template, request, redirect, url_for, abort
from board.events import socketio

ROOM = re.compile(r"[a-z0-9-]{3,30}")

app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY") or secrets.token_hex(32)
socketio.init_app(app)

@app.route("/")
def index():
    code = request.args.get("room", "").strip().lower()
    if ROOM.fullmatch(code):
        return redirect(url_for("board", room=code))
    return render_template("index.html", error=bool(code), new_room=secrets.token_hex(4))

@app.route("/board/<room>")
def board(room):
    if not ROOM.fullmatch(room):
        abort(404)
    return render_template("board.html", room=room)

if __name__ == "__main__":
    # Set HOST=0.0.0.0 to let other devices on your network join.
    socketio.run(app, host=os.getenv("HOST", "127.0.0.1"), port=5000,
                 allow_unsafe_werkzeug=True)
