"""Recover xorshift128+ initial state from the 4 leaked (next()>>12) scores.
Verifies by forward-simulating the opening 6 bags and comparing to the
observed 'deal' string.
"""
import sys
from z3 import BitVec, BitVecVal, LShR, Solver, sat, Or

MASK64 = (1 << 64) - 1


def crack(scores):
    s0 = BitVec('s0', 64)
    s1 = BitVec('s1', 64)
    solver = Solver()
    cur0, cur1 = s0, s1
    for i, sc in enumerate(scores):
        old0, old1 = cur0, cur1
        new0 = old1
        t = old0 ^ (old0 << 23)
        new1 = t ^ old1 ^ LShR(t, 18) ^ LShR(old1, 5)
        out = new1 + new0
        solver.add(LShR(out, 12) == BitVecVal(sc, 64))
        cur0, cur1 = new0, new1
    res = solver.check()
    if res != sat:
        return None
    m = solver.model()
    return m[s0].as_long(), m[s1].as_long()


if __name__ == "__main__":
    import engine
    scores = [4116791707500572, 4191001720530840, 3594347780191466, 3986062627373097]
    deal_expected = "OTZJSILJSLTZOISZITJLOJTOZLISZLSITJOIOJTZSL"
    sol = crack(scores)
    print("candidate state:", sol)
    rng = engine.Rng(*sol)
    g, deal, sc = engine.Game.new(rng)
    print("got scores:", sc)
    print("want scores:", scores)
    print("got deal:  ", deal.decode())
    print("want deal: ", deal_expected)
    print("MATCH" if deal.decode() == deal_expected else "NO MATCH")
