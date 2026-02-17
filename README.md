# Tic Tac Toe (Pygame)

Standalone Tic Tac Toe built with Pygame.

**Dimensions:** 400×500 (400×400 board + 100px status bar)

## Features

- Always-visible status bar (turn / win / draw)
- Red win-line drawn through the centers of the 3 winning cells
- Auto-resets 10 seconds after a win or a draw

## Requirements

- Python 3.12+ recommended

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

## Run

```bash
python tictactoe.py
```

## Play In A Browser (URL)

This repo also includes a small Python web server + WebSocket backend that serves a 400×500 canvas Tic Tac Toe you can play in a browser.

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

Start the server:

```bash
python -m uvicorn server:app --host 0.0.0.0 --port 8000
```

Open:

- http://localhost:8000/

Multiplayer notes:

- Open the URL in two browser windows/tabs (or two devices) to get matched as X and O.
- The game auto-resets 10 seconds after a win or draw.