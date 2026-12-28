"""Board data kept in memory, plus input checks."""
import re
from threading import RLock

MAX_ROOMS, MAX_STROKES, MAX_POINTS = 100, 3000, 5000
lock = RLock()
rooms = {}    # code -> {"strokes": [], "redo": {user: []}, "members": set()}

def get_room(code):
    if code not in rooms:
        if len(rooms) >= MAX_ROOMS:
            empty = next((c for c, r in rooms.items() if not r["members"]), None)
            if empty is None:
                raise ValueError("The server is full. Try again later.")
            del rooms[empty]
        rooms[code] = {"strokes": [], "redo": {}, "members": set()}
    return rooms[code]

def clean_points(points):
    if not isinstance(points, list) or not 1 <= len(points) <= 200:
        raise ValueError("Invalid points")
    result = []
    for p in points:
        x, y = float(p[0]), float(p[1])
        if not (0 <= x <= 1600 and 0 <= y <= 900):
            raise ValueError("Point outside the board")
        result.append([x, y])
    return result

def clean_stroke(data, user):
    color, size = str(data["color"]), int(data["size"])
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", color) or not 1 <= size <= 60:
        raise ValueError("Invalid brush")
    return {"id": str(data["id"])[:40], "user": user, "color": color,
            "size": size, "points": clean_points(data["points"])}
