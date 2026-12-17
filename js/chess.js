// Minimal chess rules (a port of tools/chess.py): FEN, legal moves, SAN, UCI.
// Squares 0..63 with a1 = 0, h1 = 7, a8 = 56. Pieces 'PNBRQK' white, 'pnbrqk' black.
// Checked with perft in tests.html.
(function (G) {
  const FILES = 'abcdefgh', N = [17, 15, 10, 6, -6, -10, -15, -17], K = [1, -1, 8, -8, 9, 7, -7, -9],
    DI = [9, 7, -7, -9], OR = [1, -1, 8, -8];
  const START = 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1';
  const sq = n => FILES.indexOf(n[0]) + 8 * (+n[1] - 1), name = s => FILES[s & 7] + ((s >> 3) + 1);
  const ok = (a, b) => b >= 0 && b < 64 && Math.abs((a & 7) - (b & 7)) <= 2;
  const isW = c => c && c === c.toUpperCase();

  class Pos {
    constructor(fen = START) {
      const [bd, turn, cs, ep, half, full] = fen.split(' ');
      this.b = Array(64).fill(null); let r = 7, f = 0;
      for (const ch of bd) {
        if (ch === '/') { r--; f = 0 } else if (ch >= '1' && ch <= '8') f += +ch; else this.b[r * 8 + f++] = ch;
      }
      this.turn = turn; this.castle = cs === '-' ? '' : cs; this.ep = ep && ep !== '-' ? sq(ep) : null;
      this.half = +(half || 0); this.full = +(full || 1);
    }
    copy() { const p = Object.create(Pos.prototype); Object.assign(p, this); p.b = this.b.slice(); return p }
    fen(counters = true) {
      const rows = [];
      for (let r = 7; r >= 0; r--) {
        let row = '', e = 0;
        for (let f = 0; f < 8; f++) { const c = this.b[r * 8 + f]; if (c) { if (e) row += e; e = 0; row += c } else e++ }
        if (e) row += e; rows.push(row);
      }
      return rows.join('/') + ` ${this.turn} ${this.castle || '-'} ${this.ep != null ? name(this.ep) : '-'}` + (counters ? ` ${this.half} ${this.full}` : '');
    }
    key() { return this.fen(false) }
    mine(c) { return c && isW(c) === (this.turn === 'w') }
    attacked(s, byW) {
      const b = this.b;
      for (const off of byW ? [-7, -9] : [7, 9]) { const a = s + off; if (ok(s, a) && Math.abs((s & 7) - (a & 7)) === 1 && b[a] === (byW ? 'P' : 'p')) return true }
      for (const off of N) { const a = s + off; if (ok(s, a) && b[a] === (byW ? 'N' : 'n')) return true }
      for (const off of K) { const a = s + off; if (ok(s, a) && Math.abs((s & 7) - (a & 7)) <= 1 && b[a] === (byW ? 'K' : 'k')) return true }
      for (const [dirs, hit] of [[DI, byW ? 'BQ' : 'bq'], [OR, byW ? 'RQ' : 'rq']])
        for (const off of dirs) {
          let prev = s, a = s + off;
          while (ok(prev, a) && Math.abs((prev & 7) - (a & 7)) <= 1) {
            if (b[a]) { if (hit.includes(b[a])) return true; break }
            prev = a; a += off;
          }
        }
      return false;
    }
    king(w) { return this.b.indexOf(w ? 'K' : 'k') }
    inCheck() { return this.attacked(this.king(this.turn === 'w'), this.turn === 'b') }
    pseudo() {
      const b = this.b, w = this.turn === 'w', out = [];
      const pawn = (s, a) => { if ((a >> 3) === (w ? 7 : 0)) for (const p of 'qrbn') out.push([s, a, p]); else out.push([s, a, null]) };
      for (let s = 0; s < 64; s++) {
        const c = b[s]; if (!this.mine(c)) continue; const t = c.toUpperCase();
        if (t === 'P') {
          const fwd = w ? 8 : -8, a = s + fwd;
          if (a >= 0 && a < 64 && !b[a]) { pawn(s, a); if ((s >> 3) === (w ? 1 : 6) && !b[a + fwd]) out.push([s, a + fwd, null]) }
          for (const off of w ? [7, 9] : [-7, -9]) {
            const x = s + off; if (!ok(s, x) || Math.abs((s & 7) - (x & 7)) !== 1) continue;
            if ((b[x] && !this.mine(b[x])) || x === this.ep) pawn(s, x);
          }
        } else if (t === 'N' || t === 'K') {
          for (const off of t === 'N' ? N : K) {
            const a = s + off;
            if (ok(s, a) && !this.mine(b[a]) && !(t === 'K' && Math.abs((s & 7) - (a & 7)) > 1)) out.push([s, a, null]);
          }
          if (t === 'K') this.castles(out, s, w);
        } else {
          for (const off of t === 'B' ? DI : t === 'R' ? OR : DI.concat(OR)) {
            let prev = s, a = s + off;
            while (ok(prev, a) && Math.abs((prev & 7) - (a & 7)) <= 1) {
              if (!b[a]) out.push([s, a, null]); else { if (!this.mine(b[a])) out.push([s, a, null]); break }
              prev = a; a += off;
            }
          }
        }
      }
      return out;
    }
    castles(out, s, w) {
      const b = this.b, home = w ? 4 : 60, R = w ? 'R' : 'r';
      if (s !== home || this.attacked(s, !w)) return;
      if (this.castle.includes(w ? 'K' : 'k') && !b[s + 1] && !b[s + 2] && b[s + 3] === R && !this.attacked(s + 1, !w) && !this.attacked(s + 2, !w)) out.push([s, s + 2, null]);
      if (this.castle.includes(w ? 'Q' : 'q') && !b[s - 1] && !b[s - 2] && !b[s - 3] && b[s - 4] === R && !this.attacked(s - 1, !w) && !this.attacked(s - 2, !w)) out.push([s, s - 2, null]);
    }
    push([f, t, pr]) {
      const p = this.copy(), b = p.b, c = b[f], w = this.turn === 'w', P = c.toUpperCase();
      let cap = b[t];
      b[t] = pr ? (w ? pr.toUpperCase() : pr) : c; b[f] = null;
      if (P === 'P' && t === this.ep && !cap) { b[w ? t - 8 : t + 8] = null; cap = 'p' }
      if (P === 'K' && Math.abs(t - f) === 2) { if (t > f) { b[f + 1] = b[f + 3]; b[f + 3] = null } else { b[f - 1] = b[f - 4]; b[f - 4] = null } }
      p.ep = P === 'P' && Math.abs(t - f) === 16 ? (f + t) / 2 : null;
      for (const [s, ch] of [[4, 'KQ'], [60, 'kq'], [0, 'Q'], [7, 'K'], [56, 'q'], [63, 'k']])
        if (f === s || t === s) p.castle = [...p.castle].filter(x => !ch.includes(x)).join('');
      p.half = P === 'P' || cap ? 0 : this.half + 1; if (!w) p.full++; p.turn = w ? 'b' : 'w';
      return p;
    }
    legal() {
      const w = this.turn === 'w';
      return this.pseudo().filter(m => { const q = this.push(m); return !q.attacked(q.king(w), !w) });
    }
    san([f, t, pr]) {
      const c = this.b[f].toUpperCase(); let s;
      if (c === 'K' && Math.abs(t - f) === 2) s = t > f ? 'O-O' : 'O-O-O';
      else {
        const cap = !!this.b[t] || (c === 'P' && t === this.ep);
        if (c === 'P') s = (cap ? FILES[f & 7] + 'x' : '') + name(t) + (pr ? '=' + pr.toUpperCase() : '');
        else {
          const others = this.legal().filter(o => o[1] === t && o[0] !== f && this.b[o[0]].toUpperCase() === c);
          let dis = '';
          if (others.length) dis = others.every(o => (o[0] & 7) !== (f & 7)) ? FILES[f & 7] : others.every(o => (o[0] >> 3) !== (f >> 3)) ? String((f >> 3) + 1) : name(f);
          s = c + dis + (cap ? 'x' : '') + name(t);
        }
      }
      const q = this.push([f, t, pr]);
      return q.inCheck() ? s + (q.legal().length ? '+' : '#') : s;
    }
    uciMove(u) { const m = [sq(u.slice(0, 2)), sq(u.slice(2, 4)), u[4] || null]; return this.legal().find(x => x[0] === m[0] && x[1] === m[1] && x[2] === m[2]) || null }
    playUci(u) { const m = this.uciMove(u); if (!m) throw new Error('illegal ' + u + ' in ' + this.fen()); return this.push(m) }
  }
  const uci = m => name(m[0]) + name(m[1]) + (m[2] || '');
  const perft = (p, d) => d ? p.legal().reduce((n, m) => n + perft(p.push(m), d - 1), 0) : 1;
  G.Chess = { Pos, START, sq, name, uci, perft };
})(typeof window !== 'undefined' ? window : globalThis);
