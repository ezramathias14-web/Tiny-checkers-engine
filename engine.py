import json, os, sys, urllib.request, urllib.error

ENV = os.environ.get("MAKEFUN_ENV_URL") or sys.exit("no env")
RC = [(i // 4, (i % 4) * 2 + (i // 4) % 2) for i in range(32)]
NM = ["abcdefgh"[f] + str(r + 1) for r, f in RC]

def _sq(r, f):
    return r * 4 + f // 2 if 0 <= r < 8 and 0 <= f < 8 and (r + f) % 2 == 0 else -1

NB = [[_sq(r + dr, f + df) for dr, df in ((1, -1), (1, 1), (-1, -1), (-1, 1))] for r, f in RC]
JM = [[(NB[i][d], NB[NB[i][d]][d] if NB[i][d] >= 0 else -1) for d in range(4)] for i in range(32)]

EV = []
for p in (-2, -1, 0, 1, 2):
    t = []
    for i in range(32):
        r, f = RC[i]
        if p == 0:
            v = 0
        elif abs(p) == 1:
            v = 100 + (r * 10 if p > 0 else (7 - r) * 10)
            v += max(0, 6 - abs(f * 2 - 7))
            if (p > 0 and r == 0) or (p < 0 and r == 7):
                v += 8
        else:
            v = 150 + (12 - abs(f * 2 - 7) - abs(r * 2 - 7)) // 2
        t.append(v if p > 0 else -v)
    EV.append(t)

INF = 10 ** 9
LIM = 22000
CNT = [0]
TT = {}

class Abort(Exception):
    pass

def jumps(b, s, i, path, out):
    p = b[i]
    ds = (0, 1, 2, 3) if abs(p) == 2 else ((0, 1) if s > 0 else (2, 3))
    anyj = False
    for d in ds:
        m, l = JM[i][d]
        if m >= 0 and l >= 0 and b[m] * s < 0 and b[l] == 0:
            anyj = True
            nb = b[:]
            nb[i] = 0
            nb[m] = 0
            r = RC[l][0]
            if abs(p) == 1 and r == (7 if s > 0 else 0):
                nb[l] = 2 * s
                out.append((path + [l], nb))
            else:
                nb[l] = p
                jumps(nb, s, l, path + [l], out)
    if not anyj and len(path) > 1:
        out.append((path, b))

def gen(b, s):
    caps = []
    for i, p in enumerate(b):
        if p * s > 0:
            jumps(b, s, i, [i], caps)
    if caps:
        return [("".join(NM[x] for x in path), nb) for path, nb in caps]
    mv = []
    for i, p in enumerate(b):
        if p * s > 0:
            ds = (0, 1, 2, 3) if abs(p) == 2 else ((0, 1) if s > 0 else (2, 3))
            for d in ds:
                j = NB[i][d]
                if j >= 0 and b[j] == 0:
                    nb = b[:]
                    nb[i] = 0
                    r = RC[j][0]
                    nb[j] = 2 * s if abs(p) == 1 and r == (7 if s > 0 else 0) else p
                    mv.append((NM[i] + NM[j], nb))
    return mv

def ev(b):
    t = 0
    for i, p in enumerate(b):
        if p:
            t += EV[p + 2][i]
    return t

def neg(b, s, d, a, be):
    CNT[0] += 1
    if CNT[0] > LIM:
        raise Abort
    key = (tuple(b), s, d)
    ent = TT.get(key)
    if ent is not None:
        v, fl, bm = ent
        if fl == 0:
            return v
        if fl == 1 and v >= be:
            return v
        if fl == 2 and v <= a:
            return v
    ms = gen(b, s)
    if not ms:
        return -100000 - d
    a0 = a
    if d <= 0:
        if len(ms[0][0]) > 4:
            v = -INF
            for _, nb in ms:
                v = max(v, -neg(nb, -s, 0, -be, -a))
                if v > a:
                    a = v
                if a >= be:
                    break
            return v
        return ev(b) * s
    if ent is not None and ent[2] is not None:
        for k in range(len(ms)):
            if ms[k][0] == ent[2]:
                ms.insert(0, ms.pop(k))
                break
    best = -INF
    bestmv = None
    for mv, nb in ms:
        v = -neg(nb, -s, d - 1, -be, -a)
        if v > best:
            best = v
            bestmv = mv
        if v > a:
            a = v
        if a >= be:
            break
    TT[key] = (best, 0 if a0 < best < be else (1 if best >= be else 2), bestmv)
    return best

def choose(b, s):
    ms = gen(b, s)
    if len(ms) == 1:
        return ms[0][0]
    best = ms[0]
    TT.clear()
    for d in range(2, 9):
        CNT[0] = 0
        try:
            cur = None
            bv = -INF
            a = -INF
            for mv, nb in sorted(ms, key=lambda m: (m[0] != best[0], -(ev(m[1]) * s))):
                v = -neg(nb, -s, d - 1, -INF, -a)
                if v > bv:
                    bv = v
                    cur = (mv, nb)
                if v > a:
                    a = v
            best = cur
        except Abort:
            break
    return best[0]

def post(path, body):
    req = urllib.request.Request(ENV + path, data=json.dumps(body).encode(),
                                 headers={"content-type": "application/json"})
    try:
        with urllib.request.urlopen(req) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f"{path}: {e.code} {e.read().decode(errors='replace')}")

def board(pos):
    mp = {".": 0, "b": 1, "B": 2, "w": -1, "W": -2}
    return [mp[c] for c in pos.split()[0]]

while True:
    g = post("/game", {})
    if g["status"] == "done":
        break
    while g["status"] == "your_move":
        b = board(g["position"])
        s = 1 if g["colour"] == "black" else -1
        g = post("/move", {"game": g["game"], "move": choose(b, s)})
    print(f"game {g['game']}: {g['outcome']} by {g['reason']}", file=sys.stderr)
print(f"done: {g.get('wins')} won, {g.get('draws')} drawn, {g.get('losses')} lost", file=sys.stderr)
