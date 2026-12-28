# Real-Time Collaborative Whiteboard

## Structure
    app.py               pages and server start-up
    board/store.py       in-memory boards and input checks
    board/events.py      Socket.IO events
    templates/           join page and board page
    static/              CSS and JavaScript
    requirements.txt

## Run (Windows 11, PowerShell, Python 3.13)
    py -3.13 -m venv venv
    venv\Scripts\python -m pip install -r requirements.txt
    venv\Scripts\python app.py

Open http://127.0.0.1:5000, create a board and open the same link in a second window.

To join from other devices on your Wi-Fi, run `$env:HOST="0.0.0.0"` before starting,
allow Python through the firewall, and share http://YOUR-IPV4:5000/board/CODE
(find the address with `ipconfig`).

## Limits
Boards are lost when the server restarts. Anyone with a room code can draw or clear.
Uses Flask's development server: run one process, and do not expose it to the internet.
The page loads the Socket.IO client from cdnjs, so browsers need internet access.
