import asyncio
import json
import uuid
from dataclasses import dataclass, field
from typing import Any

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles


BOARD_SIZE = 3
RESET_DELAY_SECONDS = 10


def _winning_line(board: list[str | None]) -> list[int] | None:
    lines: list[list[int]] = []

    # Rows
    for r in range(BOARD_SIZE):
        lines.append([r * 3 + 0, r * 3 + 1, r * 3 + 2])

    # Cols
    for c in range(BOARD_SIZE):
        lines.append([0 * 3 + c, 1 * 3 + c, 2 * 3 + c])

    # Diagonals
    lines.append([0, 4, 8])
    lines.append([2, 4, 6])

    for a, b, c in lines:
        if board[a] is not None and board[a] == board[b] == board[c]:
            return [a, b, c]

    return None


def _is_draw(board: list[str | None]) -> bool:
    return all(cell is not None for cell in board)


@dataclass
class Room:
    id: str
    players: dict[str, WebSocket] = field(default_factory=dict)  # role -> ws
    board: list[str | None] = field(default_factory=lambda: [None] * 9)
    turn: str = "x"
    winner: str | None = None
    is_draw: bool = False
    winning_line: list[int] | None = None
    resetting: bool = False

    def snapshot_for(self, role: str | None) -> dict[str, Any]:
        if self.winner is not None:
            status = f"{self.winner.upper()} won!"
        elif self.is_draw:
            status = "Game Draw!"
        else:
            status = f"{self.turn.upper()}'s Turn"

        if role is None:
            role_label = None
        else:
            role_label = role

        return {
            "type": "state",
            "roomId": self.id,
            "role": role_label,
            "board": self.board,
            "turn": self.turn,
            "winner": self.winner,
            "isDraw": self.is_draw,
            "winningLine": self.winning_line,
            "status": status,
            "connected": {
                "x": "x" in self.players,
                "o": "o" in self.players,
            },
        }


app = FastAPI()
app.mount("/static", StaticFiles(directory="web"), name="static")


waiting_room_id: str | None = None
rooms: dict[str, Room] = {}


@app.get("/")
def index() -> FileResponse:
    return FileResponse("web/index.html")


async def _send(ws: WebSocket, message: dict[str, Any]) -> None:
    await ws.send_text(json.dumps(message))


async def _broadcast(room: Room) -> None:
    for role, ws in list(room.players.items()):
        try:
            await _send(ws, room.snapshot_for(role))
        except Exception:
            # Ignore send errors; disconnect handler will clean up.
            pass


async def _schedule_reset(room: Room) -> None:
    if room.resetting:
        return
    room.resetting = True
    await asyncio.sleep(RESET_DELAY_SECONDS)

    # Room may have been deleted.
    if room.id not in rooms:
        return

    room.board = [None] * 9
    room.turn = "x"
    room.winner = None
    room.is_draw = False
    room.winning_line = None
    room.resetting = False
    await _broadcast(room)


def _assign_room() -> tuple[Room, str]:
    global waiting_room_id

    if waiting_room_id is None or waiting_room_id not in rooms:
        room_id = uuid.uuid4().hex
        room = Room(id=room_id)
        rooms[room_id] = room
        waiting_room_id = room_id
        return room, "x"

    room = rooms[waiting_room_id]
    # If X is missing, give X; else O.
    if "x" not in room.players:
        return room, "x"

    # Fill O and stop waiting.
    if "o" not in room.players:
        waiting_room_id = None
        return room, "o"

    # Room full; create a new waiting room.
    waiting_room_id = None
    return _assign_room()


@app.websocket("/ws")
async def ws_endpoint(ws: WebSocket) -> None:
    await ws.accept()

    room, role = _assign_room()
    room.players[role] = ws

    await _send(ws, {"type": "hello", "role": role, "roomId": room.id})
    await _broadcast(room)

    try:
        while True:
            raw = await ws.receive_text()
            try:
                msg = json.loads(raw)
            except json.JSONDecodeError:
                continue

            if msg.get("type") != "move":
                continue

            index = msg.get("index")
            if not isinstance(index, int) or index < 0 or index > 8:
                continue

            if room.winner is not None or room.is_draw:
                continue

            if role != room.turn:
                continue

            if room.board[index] is not None:
                continue

            room.board[index] = role

            line = _winning_line(room.board)
            if line is not None:
                room.winner = role
                room.winning_line = line
                await _broadcast(room)
                asyncio.create_task(_schedule_reset(room))
                continue

            if _is_draw(room.board):
                room.is_draw = True
                await _broadcast(room)
                asyncio.create_task(_schedule_reset(room))
                continue

            room.turn = "o" if room.turn == "x" else "x"
            await _broadcast(room)

    except WebSocketDisconnect:
        pass
    finally:
        # Remove player from room.
        for r, sock in list(room.players.items()):
            if sock is ws:
                del room.players[r]

        # If room is empty, delete it; also adjust waiting room pointer.
        if not room.players:
            rooms.pop(room.id, None)
            global waiting_room_id
            if waiting_room_id == room.id:
                waiting_room_id = None
        else:
            await _broadcast(room)
