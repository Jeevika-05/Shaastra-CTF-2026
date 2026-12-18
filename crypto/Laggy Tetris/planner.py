"""Greedy Tetris placement planner (Yiyuan Lee heuristic weights) + window packing."""
import engine

A_HEIGHT = -0.510066
B_LINES = 0.760666
C_HOLES = -0.35663
D_BUMP = -0.184483


def board_metrics(board):
    W = engine.W
    H = engine.H
    heights = [0] * W
    holes = 0
    for x in range(W):
        seen_block = False
        for y in range(H):
            if board[y][x] != 0:
                if not seen_block:
                    heights[x] = H - y
                    seen_block = True
            else:
                if seen_block:
                    holes += 1
    agg_height = sum(heights)
    bump = sum(abs(heights[i] - heights[i + 1]) for i in range(W - 1))
    return agg_height, holes, bump


def gen_candidates(scratch, budget):
    """Yield (score, cost, action_str, resulting_game) for placing scratch.cur."""
    out = []
    seen_final = set()
    variants = [('', 0)]
    variants += [('X' * n, n) for n in (1, 2, 3)]
    variants += [('Z' * n, n) for n in (1, 2, 3)]
    for rot_str, rot_cost in variants:
        base = scratch.clone()
        ok = True
        for ch in rot_str:
            base.act(ch)
            if base.status != 'playing':
                ok = False
                break
        if not ok:
            continue
        key0 = (base.cur.kind, base.cur.rot, base.cur.x, base.cur.y)
        for dx in range(-9, 10):
            cost = rot_cost + abs(dx) + 1
            if cost > budget:
                continue
            sim = base.clone()
            step = 1 if dx > 0 else -1
            moved_full = True
            for _ in range(abs(dx)):
                if not sim.try_move(step, 0):
                    moved_full = False
                    break
            if not moved_full:
                continue
            finalkey = (key0, sim.cur.x)
            if finalkey in seen_final:
                continue
            seen_final.add(finalkey)
            lines_before = sim.lines
            sim.act('H')
            lines_cleared = sim.lines - lines_before
            if sim.status == 'lost':
                score = -1e9
            else:
                agg_h, holes, bump = board_metrics(sim.board)
                score = (A_HEIGHT * agg_h + B_LINES * lines_cleared * 10
                         + C_HOLES * holes + D_BUMP * bump)
            action_str = rot_str + ('R' if dx > 0 else 'L') * abs(dx) + 'H'
            out.append((score, cost, action_str, sim))
    out.sort(key=lambda t: (-t[0], t[1]))
    return out


def best_1ply(scratch, budget):
    cands = gen_candidates(scratch, budget)
    if not cands:
        return None
    return cands[0]


def pick_move(scratch, budget, lookahead_k=6):
    """2-ply pruned search: top-K candidates for current piece, scored by the
    best achievable next-piece outcome (next piece known exactly, since we
    cracked the RNG). Falls back to 1-ply if budget is small or no candidates."""
    cands = gen_candidates(scratch, budget)
    if not cands:
        return None
    if len(cands) == 1 or scratch.status != 'playing':
        return cands[0]
    best = None
    for score, cost, action_str, newg in cands[:lookahead_k]:
        if newg.status != 'playing':
            combined = score
        else:
            nxt = best_1ply(newg, budget - cost)
            combined = score + (nxt[0] if nxt else 0.0)
        if best is None or combined > best[0]:
            best = (combined, cost, action_str, newg)
    return (best[0], best[1], best[2], best[3])


def plan_window(g, max_actions=64, lookahead_k=6):
    """Build one window's action string from game state g (not mutated)."""
    scratch = g.clone()
    window_str = ''
    budget = max_actions
    while scratch.status == 'playing' and budget > 0:
        picked = pick_move(scratch, budget, lookahead_k)
        if picked is None:
            break
        score, cost, action_str, newg = picked
        window_str += action_str
        budget -= cost
        scratch = newg
    return window_str


def plan_game(g, max_windows=engine.MAX_WINDOWS):
    """Run the planner for up to max_windows windows on the real game object g (mutated in place).
    Returns list of window strings."""
    windows = []
    for _ in range(max_windows):
        if g.status != 'playing':
            break
        w = plan_window(g)
        g.apply_window(w)
        windows.append(w)
        if g.status != 'playing':
            break
    return windows
