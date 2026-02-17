(() => {
  const WIDTH = 400;
  const BOARD_H = 400;
  const STATUS_H = 100;
  const CELL = WIDTH / 3;

  const canvas = document.getElementById('game');
  /** @type {CanvasRenderingContext2D} */
  const ctx = canvas.getContext('2d');

  let ws = null;

  const state = {
    role: null, // 'x' | 'o'
    roomId: null,
    board: Array(9).fill(null),
    turn: 'x',
    winner: null,
    isDraw: false,
    winningLine: null, // [a,b,c]
    status: 'Connecting…',
    connected: { x: false, o: false },
  };

  function cellCenter(index) {
    const row = Math.floor(index / 3);
    const col = index % 3;
    const cx = col * CELL + CELL / 2;
    const cy = row * CELL + CELL / 2;
    return [cx, cy];
  }

  function drawGrid() {
    ctx.strokeStyle = '#000000';
    ctx.lineWidth = 7;

    ctx.beginPath();
    ctx.moveTo(CELL, 0);
    ctx.lineTo(CELL, BOARD_H);
    ctx.moveTo(CELL * 2, 0);
    ctx.lineTo(CELL * 2, BOARD_H);

    ctx.moveTo(0, CELL);
    ctx.lineTo(WIDTH, CELL);
    ctx.moveTo(0, CELL * 2);
    ctx.lineTo(WIDTH, CELL * 2);
    ctx.stroke();
  }

  function drawMarks() {
    const padding = 18;
    ctx.strokeStyle = '#000000';
    ctx.lineWidth = 6;

    for (let i = 0; i < 9; i++) {
      const mark = state.board[i];
      if (!mark) continue;

      const row = Math.floor(i / 3);
      const col = i % 3;
      const x0 = col * CELL + padding;
      const y0 = row * CELL + padding;
      const x1 = (col + 1) * CELL - padding;
      const y1 = (row + 1) * CELL - padding;

      if (mark === 'x') {
        ctx.beginPath();
        ctx.moveTo(x0, y0);
        ctx.lineTo(x1, y1);
        ctx.moveTo(x0, y1);
        ctx.lineTo(x1, y0);
        ctx.stroke();
      } else {
        const cx = col * CELL + CELL / 2;
        const cy = row * CELL + CELL / 2;
        const r = CELL / 2 - padding;
        ctx.beginPath();
        ctx.arc(cx, cy, r, 0, Math.PI * 2);
        ctx.stroke();
      }
    }
  }

  function drawWinLine() {
    if (!state.winningLine || state.winningLine.length !== 3) return;

    const [a, , c] = state.winningLine;
    const [sx, sy] = cellCenter(a);
    const [ex, ey] = cellCenter(c);

    ctx.strokeStyle = '#fa0000';
    ctx.lineWidth = 6;
    ctx.beginPath();
    ctx.moveTo(sx, sy);
    ctx.lineTo(ex, ey);
    ctx.stroke();
  }

  function drawStatus() {
    ctx.fillStyle = '#000000';
    ctx.fillRect(0, BOARD_H, WIDTH, STATUS_H);

    ctx.fillStyle = '#ffffff';
    ctx.font = '24px sans-serif';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';

    let message = state.status;

    // Add minimal multiplayer context without extra UI.
    if (!state.connected.x || !state.connected.o) {
      message = state.role
        ? `You are ${state.role.toUpperCase()}. Waiting for opponent…`
        : 'Waiting for opponent…';
    } else if (state.role) {
      const you = state.role.toUpperCase();
      if (!state.winner && !state.isDraw) {
        const turn = state.turn.toUpperCase();
        const suffix = state.turn === state.role ? ' (your turn)' : '';
        message = `You are ${you}. ${turn}'s Turn${suffix}`;
      }
    }

    ctx.fillText(message, WIDTH / 2, BOARD_H + STATUS_H / 2);
  }

  function render() {
    ctx.clearRect(0, 0, WIDTH, BOARD_H + STATUS_H);
    ctx.fillStyle = '#ffffff';
    ctx.fillRect(0, 0, WIDTH, BOARD_H);

    drawGrid();
    drawMarks();
    drawWinLine();
    drawStatus();
  }

  function sendMove(index) {
    if (!ws || ws.readyState !== WebSocket.OPEN) return;
    ws.send(JSON.stringify({ type: 'move', index }));
  }

  canvas.addEventListener('click', (ev) => {
    const rect = canvas.getBoundingClientRect();
    const x = (ev.clientX - rect.left) * (canvas.width / rect.width);
    const y = (ev.clientY - rect.top) * (canvas.height / rect.height);

    if (y >= BOARD_H) return;
    if (!state.role) return;
    if (state.winner || state.isDraw) return;
    if (!state.connected.x || !state.connected.o) return;
    if (state.turn !== state.role) return;

    const col = Math.floor(x / CELL);
    const row = Math.floor(y / CELL);
    const idx = row * 3 + col;
    if (state.board[idx]) return;

    sendMove(idx);
  });

  function connect() {
    const proto = location.protocol === 'https:' ? 'wss' : 'ws';
    ws = new WebSocket(`${proto}://${location.host}/ws`);

    ws.addEventListener('open', () => {
      state.status = 'Connected';
      render();
    });

    ws.addEventListener('message', (ev) => {
      let msg;
      try {
        msg = JSON.parse(ev.data);
      } catch {
        return;
      }

      if (msg.type === 'hello') {
        state.role = msg.role;
        state.roomId = msg.roomId;
        render();
        return;
      }

      if (msg.type === 'state') {
        state.board = msg.board;
        state.turn = msg.turn;
        state.winner = msg.winner;
        state.isDraw = msg.isDraw;
        state.winningLine = msg.winningLine;
        state.status = msg.status;
        state.connected = msg.connected;
        render();
      }
    });

    ws.addEventListener('close', () => {
      state.status = 'Disconnected. Refresh to reconnect.';
      state.connected = { x: false, o: false };
      render();
    });

    ws.addEventListener('error', () => {
      state.status = 'Connection error.';
      render();
    });
  }

  render();
  connect();
})();
