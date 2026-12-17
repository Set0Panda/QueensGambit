"""Minimal chess rules for the data builder: FEN, legal moves, SAN in and out, UCI.

Squares are 0..63 with a1 = 0, h1 = 7, a8 = 56. Pieces are 'PNBRQK' (white) and 'pnbrqk' (black).
Checked with perft (see __main__), which counts every legal move tree to a fixed depth.
"""
FILES = 'abcdefgh'
N_OFF = (17, 15, 10, 6, -6, -10, -15, -17)
K_OFF = (1, -1, 8, -8, 9, 7, -7, -9)
DIAG = (9, 7, -7, -9)
ORTH = (1, -1, 8, -8)
START = 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1'


def sq(name):
    return FILES.index(name[0]) + 8 * (int(name[1]) - 1)


def name(s):
    return FILES[s % 8] + str(s // 8 + 1)


def step_ok(a, b, off):
    """b = a + off stays on the board without wrapping round a file edge."""
    if not 0 <= b < 64:
        return False
    return abs((a % 8) - (b % 8)) <= 2


class Pos:
    def __init__(self, fen=START):
        parts = fen.split()
        self.b = [None] * 64
        r, f = 7, 0
        for ch in parts[0]:
            if ch == '/':
                r -= 1; f = 0
            elif ch.isdigit():
                f += int(ch)
            else:
                self.b[r * 8 + f] = ch; f += 1
        self.turn = parts[1]
        self.castle = '' if parts[2] == '-' else parts[2]
        self.ep = None if parts[3] == '-' else sq(parts[3])
        self.half = int(parts[4]) if len(parts) > 4 else 0
        self.full = int(parts[5]) if len(parts) > 5 else 1

    def copy(self):
        p = Pos.__new__(Pos)
        p.b = self.b[:]; p.turn = self.turn; p.castle = self.castle
        p.ep = self.ep; p.half = self.half; p.full = self.full
        return p

    def fen(self, counters=True):
        rows = []
        for r in range(7, -1, -1):
            row, e = '', 0
            for f in range(8):
                c = self.b[r * 8 + f]
                if c:
                    if e: row += str(e); e = 0
                    row += c
                else:
                    e += 1
            if e: row += str(e)
            rows.append(row)
        s = '/'.join(rows) + ' ' + self.turn + ' ' + (self.castle or '-') + ' ' + (name(self.ep) if self.ep is not None else '-')
        return s + (f' {self.half} {self.full}' if counters else '')

    def white(self, c):
        return c is not None and c.isupper()

    def mine(self, c):
        return c is not None and (c.isupper() == (self.turn == 'w'))

    def attacked(self, s, by_white):
        """Is square s attacked by the given colour?"""
        b = self.b
        # pawns
        if by_white:
            for off in (-7, -9):
                a = s + off
                if step_ok(s, a, off) and b[a] == 'P': return True
        else:
            for off in (7, 9):
                a = s + off
                if step_ok(s, a, off) and b[a] == 'p': return True
        n, k = ('N', 'K') if by_white else ('n', 'k')
        for off in N_OFF:
            a = s + off
            if step_ok(s, a, off) and b[a] == n: return True
        for off in K_OFF:
            a = s + off
            if step_ok(s, a, off) and b[a] == k: return True
        bq, rq = (('B', 'Q'), ('R', 'Q')) if by_white else (('b', 'q'), ('r', 'q'))
        for dirs, hit in ((DIAG, bq), (ORTH, rq)):
            for off in dirs:
                a, prev = s + off, s
                while step_ok(prev, a, off) and abs((prev % 8) - (a % 8)) <= 1:
                    if b[a]:
                        if b[a] in hit: return True
                        break
                    prev, a = a, a + off
        return False

    def king(self, white):
        return self.b.index('K' if white else 'k')

    def in_check(self):
        return self.attacked(self.king(self.turn == 'w'), self.turn == 'b')

    def pseudo(self):
        """(from, to, promo) moves ignoring whether the king is left in check."""
        b, w, out = self.b, self.turn == 'w', []
        for s in range(64):
            c = b[s]
            if not self.mine(c): continue
            t = c.upper()
            if t == 'P':
                fwd = 8 if w else -8
                last = 7 if w else 0
                start = 1 if w else 6
                a = s + fwd
                if 0 <= a < 64 and b[a] is None:
                    self._pawn(out, s, a, last)
                    if s // 8 == start and b[a + fwd] is None:
                        out.append((s, a + fwd, None))
                for off in ((7, 9) if w else (-7, -9)):
                    a = s + off
                    if not step_ok(s, a, off) or abs((s % 8) - (a % 8)) != 1: continue
                    if (b[a] is not None and not self.mine(b[a])) or a == self.ep:
                        self._pawn(out, s, a, last)
            elif t in 'NK':
                for off in (N_OFF if t == 'N' else K_OFF):
                    a = s + off
                    if step_ok(s, a, off) and not self.mine(b[a]):
                        if t == 'K' and abs((s % 8) - (a % 8)) > 1: continue
                        out.append((s, a, None))
                if t == 'K':
                    self._castles(out, s, w)
            else:
                dirs = DIAG if t == 'B' else ORTH if t == 'R' else DIAG + ORTH
                for off in dirs:
                    a, prev = s + off, s
                    while step_ok(prev, a, off) and abs((prev % 8) - (a % 8)) <= 1:
                        if b[a] is None:
                            out.append((s, a, None))
                        else:
                            if not self.mine(b[a]): out.append((s, a, None))
                            break
                        prev, a = a, a + off
        return out

    def _pawn(self, out, s, a, last):
        if a // 8 == last:
            for p in 'qrbn': out.append((s, a, p))
        else:
            out.append((s, a, None))

    def _castles(self, out, s, w):
        b, home = self.b, (4 if w else 60)
        if s != home or self.attacked(s, not w): return
        k, q = ('K', 'Q') if w else ('k', 'q')
        if k in self.castle and b[s + 1] is None and b[s + 2] is None and b[s + 3] == ('R' if w else 'r') \
                and not self.attacked(s + 1, not w) and not self.attacked(s + 2, not w):
            out.append((s, s + 2, None))
        if q in self.castle and b[s - 1] is None and b[s - 2] is None and b[s - 3] is None and b[s - 4] == ('R' if w else 'r') \
                and not self.attacked(s - 1, not w) and not self.attacked(s - 2, not w):
            out.append((s, s - 2, None))

    def push(self, m):
        """Return the position after move m = (from, to, promo)."""
        f, t, pr = m
        p = self.copy(); b = p.b; c = b[f]; w = self.turn == 'w'
        cap = b[t]
        b[t] = (pr.upper() if w else pr) if pr else c
        b[f] = None
        if c.upper() == 'P' and t == self.ep and cap is None:
            b[t - 8 if w else t + 8] = None; cap = 'p'
        if c.upper() == 'K' and abs(t - f) == 2:
            if t > f: b[f + 1], b[f + 3] = b[f + 3], None
            else: b[f - 1], b[f - 4] = b[f - 4], None
        p.ep = (f + t) // 2 if c.upper() == 'P' and abs(t - f) == 16 else None
        for s_, ch in ((4, 'KQ'), (60, 'kq'), (0, 'Q'), (7, 'K'), (56, 'q'), (63, 'k')):
            if f == s_ or t == s_:
                p.castle = ''.join(x for x in p.castle if x not in ch)
        p.half = 0 if c.upper() == 'P' or cap else self.half + 1
        if not w: p.full += 1
        p.turn = 'b' if w else 'w'
        return p

    def legal(self):
        out = []
        for m in self.pseudo():
            q = self.push(m)
            if not q.attacked(q.king(self.turn == 'w'), self.turn == 'b'):
                out.append(m)
        return out

    def san(self, m):
        f, t, pr = m
        c = self.b[f].upper()
        if c == 'K' and abs(t - f) == 2:
            s = 'O-O' if t > f else 'O-O-O'
        else:
            cap = self.b[t] is not None or (c == 'P' and t == self.ep)
            if c == 'P':
                s = (FILES[f % 8] + 'x' if cap else '') + name(t) + ('=' + pr.upper() if pr else '')
            else:
                others = [o for o in self.legal() if o[1] == t and o[0] != f and self.b[o[0]].upper() == c]
                dis = ''
                if others:
                    if all(o[0] % 8 != f % 8 for o in others): dis = FILES[f % 8]
                    elif all(o[0] // 8 != f // 8 for o in others): dis = str(f // 8 + 1)
                    else: dis = name(f)
                s = c + dis + ('x' if cap else '') + name(t)
        q = self.push(m)
        if q.in_check():
            s += '#' if not q.legal() else '+'
        return s

    def parse_san(self, s):
        s = s.rstrip('+#!?')
        for m in self.legal():
            if self.san(m).rstrip('+#') == s:
                return m
        raise ValueError(f'illegal or ambiguous move {s} in {self.fen()}')

    def parse_uci(self, u):
        m = (sq(u[:2]), sq(u[2:4]), u[4] if len(u) > 4 else None)
        if m not in self.legal():
            raise ValueError(f'illegal move {u} in {self.fen()}')
        return m


def uci(m):
    return name(m[0]) + name(m[1]) + (m[2] or '')


def perft(p, d):
    if d == 0: return 1
    return sum(perft(p.push(m), d - 1) for m in p.legal())


if __name__ == '__main__':
    # standard perft counts (chessprogramming.org): start position and "Kiwipete"
    assert perft(Pos(), 3) == 8902, perft(Pos(), 3)
    kiwi = Pos('r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1')
    assert perft(kiwi, 2) == 2039, perft(kiwi, 2)
    pos3 = Pos('8/2p5/3p4/KP5r/1R3p1k/8/4P1P1/8 w - - 0 1')
    assert perft(pos3, 3) == 2812, perft(pos3, 3)
    pos4 = Pos('r3k2r/Pppp1ppp/1b3nbN/nP6/BBP1P3/q4N2/Pp1P2PP/R2Q1RK1 w kq - 0 1')
    assert perft(pos4, 2) == 264, perft(pos4, 2)
    print('perft ok')
