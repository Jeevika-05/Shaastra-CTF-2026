"""Python port of laggy-tetris engine/src/lib.rs. Pure, deterministic."""
from collections import deque

W = 10
H = 20
TARGET_LINES = 50
MAX_WINDOWS = 15
MAX_ACTIONS_PER_WINDOW = 64
GARBAGE_EVERY = 2
OPENING_BAGS = 6
LEAKED_SCORES = 4
WINDOW_MS = 2000
PIECES = b"IJLOSTZ"

MASK64 = (1 << 64) - 1


class Rng:
    __slots__ = ("s0", "s1")

    def __init__(self, s0, s1):
        if s0 == 0 and s1 == 0:
            s0, s1 = 1, 2
        self.s0 = s0 & MASK64
        self.s1 = s1 & MASK64

    def clone(self):
        r = Rng.__new__(Rng)
        r.s0 = self.s0
        r.s1 = self.s1
        return r

    @classmethod
    def from_seed_bytes(cls, seed16: bytes):
        a = int.from_bytes(seed16[0:8], "little")
        b = int.from_bytes(seed16[8:16], "little")
        return cls(a, b)

    def next(self):
        s1 = self.s0
        s0 = self.s1
        self.s0 = s0
        s1 ^= (s1 << 23) & MASK64
        s1 &= MASK64
        self.s1 = (s1 ^ s0 ^ (s1 >> 18) ^ (s0 >> 5)) & MASK64
        return (self.s1 + s0) & MASK64

    def below(self, n):
        return ((self.next() >> 11) * n) >> 53


def base_cells(kind):
    table = [
        ([(0, 1), (1, 1), (2, 1), (3, 1)], 4),  # I
        ([(0, 0), (0, 1), (1, 1), (2, 1)], 3),  # J
        ([(2, 0), (0, 1), (1, 1), (2, 1)], 3),  # L
        ([(1, 0), (2, 0), (1, 1), (2, 1)], 4),  # O
        ([(1, 0), (2, 0), (0, 1), (1, 1)], 3),  # S
        ([(1, 0), (0, 1), (1, 1), (2, 1)], 3),  # T
        ([(0, 0), (1, 0), (1, 1), (2, 1)], 3),  # Z
    ]
    return table[kind]


def cells(kind, rot):
    base, n = base_cells(kind)
    c = list(base)
    if kind == 3:
        return c
    for _ in range(rot % 4):
        c = [(n - 1 - p[1], p[0]) for p in c]
    return c


KICK_JLSTZ = [
    [(0, 0), (-1, 0), (-1, 1), (0, -2), (-1, -2)],
    [(0, 0), (1, 0), (1, 1), (0, -2), (1, -2)],
    [(0, 0), (1, 0), (1, -1), (0, 2), (1, 2)],
    [(0, 0), (1, 0), (1, -1), (0, 2), (1, 2)],
    [(0, 0), (1, 0), (1, 1), (0, -2), (1, -2)],
    [(0, 0), (-1, 0), (-1, 1), (0, -2), (-1, -2)],
    [(0, 0), (-1, 0), (-1, -1), (0, 2), (-1, 2)],
    [(0, 0), (-1, 0), (-1, -1), (0, 2), (-1, 2)],
]
KICK_I = [
    [(0, 0), (-2, 0), (1, 0), (-2, -1), (1, 2)],
    [(0, 0), (-1, 0), (2, 0), (-1, 2), (2, -1)],
    [(0, 0), (-1, 0), (2, 0), (-1, 2), (2, -1)],
    [(0, 0), (2, 0), (-1, 0), (2, 1), (-1, -2)],
    [(0, 0), (2, 0), (-1, 0), (2, 1), (-1, -2)],
    [(0, 0), (1, 0), (-2, 0), (1, -2), (-2, 1)],
    [(0, 0), (1, 0), (-2, 0), (1, -2), (-2, 1)],
    [(0, 0), (-2, 0), (1, 0), (-2, -1), (1, 2)],
]


class Piece:
    __slots__ = ("kind", "rot", "x", "y")

    def __init__(self, kind, rot, x, y):
        self.kind = kind
        self.rot = rot
        self.x = x
        self.y = y

    def copy(self):
        return Piece(self.kind, self.rot, self.x, self.y)


def bag(rng: Rng):
    b = [0, 1, 2, 3, 4, 5, 6]
    for i in range(6, 0, -1):
        j = rng.below(i + 1)
        b[i], b[j] = b[j], b[i]
    return b


class Game:
    def __init__(self, rng: Rng):
        self.board = [[0] * W for _ in range(H)]
        self.rng = rng
        self.queue = deque()
        self.cur = Piece(0, 0, 3, 0)
        self.lines = 0
        self.windows = 0
        self.garbage = 0
        self.locked = 0
        self.status = "playing"
        self.reason = ""

    @classmethod
    def new(cls, rng: Rng):
        scores = [rng.next() >> 12 for _ in range(LEAKED_SCORES)]
        g = cls(rng)
        for _ in range(OPENING_BAGS):
            for p in bag(rng):
                g.queue.append(p)
        deal = bytes(PIECES[k] for k in g.queue)
        g.spawn()
        return g, deal, scores

    def spawn(self):
        if not self.queue:
            for p in bag(self.rng):
                self.queue.append(p)
        kind = self.queue.popleft()
        self.cur = Piece(kind, 0, 3, 0)
        if not self.fits(self.cur):
            self.lose("top-out: no room for the next piece to spawn")

    def lose(self, why):
        self.status = "lost"
        self.reason = why

    def fits(self, p: Piece):
        for (cx, cy) in cells(p.kind, p.rot):
            x, y = p.x + cx, p.y + cy
            if x < 0 or x >= W or y < 0 or y >= H:
                return False
            if self.board[y][x] != 0:
                return False
        return True

    @staticmethod
    def piece_cells(p: Piece):
        c = cells(p.kind, p.rot)
        return [(p.x + c[0][0], p.y + c[0][1]),
                (p.x + c[1][0], p.y + c[1][1]),
                (p.x + c[2][0], p.y + c[2][1]),
                (p.x + c[3][0], p.y + c[3][1])]

    def try_move(self, dx, dy):
        p = self.cur.copy()
        p.x += dx
        p.y += dy
        if self.fits(p):
            self.cur = p
            return True
        return False

    def rotate(self, cw):
        if self.cur.kind == 3:
            return
        frm = self.cur.rot
        to = (frm + 1) % 4 if cw else (frm + 3) % 4
        idx = frm * 2 + (0 if cw else 1)
        table = KICK_I if self.cur.kind == 0 else KICK_JLSTZ
        for (kx, ky) in table[idx]:
            p = Piece(self.cur.kind, to, self.cur.x + kx, self.cur.y - ky)
            if self.fits(p):
                self.cur = p
                return

    def lock(self):
        self.locked += 1
        for (x, y) in Game.piece_cells(self.cur):
            self.board[y][x] = self.cur.kind + 1
        cleared = 0
        y = H - 1
        while y >= 0:
            if all(c != 0 for c in self.board[y]):
                for r in range(y, 0, -1):
                    self.board[r] = self.board[r - 1]
                self.board[0] = [0] * W
                cleared += 1
            else:
                y -= 1
        self.lines += cleared
        if self.lines >= TARGET_LINES:
            self.status = "won"
            return
        self.spawn()

    def add_garbage(self):
        hole = self.rng.below(W)
        if any(c != 0 for c in self.board[0]):
            self.lose("top-out: a garbage row pushed the stack over the top")
            return
        for r in range(0, H - 1):
            self.board[r] = self.board[r + 1]
        row = [8] * W
        row[hole] = 0
        self.board[H - 1] = row
        self.garbage += 1
        if not self.fits(self.cur):
            p = self.cur.copy()
            p.y -= 1
            if self.fits(p):
                self.cur = p
            else:
                self.lose("top-out: a garbage row crushed the active piece")

    def act(self, ch):
        if self.status != "playing":
            return
        if ch == 'L':
            self.try_move(-1, 0)
        elif ch == 'R':
            self.try_move(1, 0)
        elif ch == 'X':
            self.rotate(True)
        elif ch == 'Z':
            self.rotate(False)
        elif ch == 'D':
            self.try_move(0, 1)
        elif ch == 'H':
            while self.try_move(0, 1):
                pass
            self.lock()

    def end_window(self):
        if self.status != "playing":
            return
        if not self.try_move(0, 1):
            self.lock()
            if self.status != "playing":
                return
        self.windows += 1
        if self.windows % GARBAGE_EVERY == 0:
            self.add_garbage()
            if self.status != "playing":
                return
        if self.windows >= MAX_WINDOWS:
            self.lose("timeout: the cabinet got bored (all windows used before reaching the target)")

    def apply_window(self, actions: str):
        for ch in actions:
            self.act(ch)
            if self.status != "playing":
                return
        self.end_window()

    def clone(self):
        g = Game.__new__(Game)
        g.board = [row[:] for row in self.board]
        g.rng = self.rng.clone()
        g.queue = deque(self.queue)
        g.cur = self.cur.copy()
        g.lines = self.lines
        g.windows = self.windows
        g.garbage = self.garbage
        g.locked = self.locked
        g.status = self.status
        g.reason = self.reason
        return g

    def render(self):
        rows = []
        for y in range(H):
            row = ''.join('.' if v == 0 else ('#' if v == 8 else chr(PIECES[v - 1])) for v in self.board[y])
            rows.append(row)
        return rows
