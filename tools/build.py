"""Build the Queen's Gambit data from Lichess (free, no account needed).

1. Opening tree: every position after 1.d4 d5 2.c4, from the Lichess masters database
   (over-the-board games of players rated 2200+), keeping moves played often enough to matter.
2. Stockfish: the Lichess cloud evaluation of each tree position (deep, shared analysis).
3. Master games: a curated set of the strongest and most historic games in the tree,
   exported from Lichess with its Stockfish evaluation after every move.

Writes data/tree.json and data/games.json. Responses are cached in tools/.cache so a rerun is quick.
Usage: py -3 tools/build.py [max_nodes] [max_games]
"""
import json, os, sys, time, urllib.request, urllib.parse, urllib.error
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from chess import Pos, uci, START

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(ROOT, 'tools', '.cache')
os.makedirs(CACHE, exist_ok=True)
UA = {'User-Agent': 'QueensGambit-trainer/1.0 (opening data builder)'}
MAX_NODES = int(sys.argv[1]) if len(sys.argv) > 1 else 4000
MAX_GAMES = int(sys.argv[2]) if len(sys.argv) > 2 else 200
MAX_PLY = 26          # 13 moves each
MIN_GAMES = 25        # a move must have this many master games...
MIN_SHARE = 0.03      # ...and this share of the position's games


EVAL_OFF = False  # set once Lichess keeps refusing evaluations

def get(url, kind):
    global EVAL_OFF
    key = os.path.join(CACHE, kind + '_' + str(abs(hash(url)) % 10**12) + '.txt')
    # hash() is salted per run; use a stable name instead
    import hashlib
    key = os.path.join(CACHE, kind + '_' + hashlib.sha1(url.encode()).hexdigest()[:16] + '.txt')
    if os.path.exists(key):
        return open(key, encoding='utf-8').read()
    waits = 0
    if kind == 'eval' and EVAL_OFF and not os.path.exists(key):
        return ''
    for attempt in range(12):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                body = r.read().decode('utf-8')
            open(key, 'w', encoding='utf-8').write(body)
            time.sleep(1.5 if kind == 'eval' else 0.6)
            return body
        except urllib.error.HTTPError as e:
            if e.code == 404:
                open(key, 'w', encoding='utf-8').write('')
                return ''
            if e.code == 429:
                if kind == 'eval' and waits >= 2:  # still refused after 65 s and 130 s: skip the remaining evaluations
                    EVAL_OFF = True
                    print('  evaluations rate limited; the rest are left to the app', flush=True)
                    return ''
                w = min(600, 65 * 2 ** waits); waits += 1
                print(f'  rate limited, waiting {w} s', flush=True); time.sleep(w); continue
            print('  http', e.code, url, flush=True); time.sleep(5)
        except Exception as e:
            print('  error', e, flush=True); time.sleep(5)
    if kind == 'eval':  # an evaluation is optional: leave this position without one
        print('  skipped (no evaluation)', url, flush=True)
        return ''
    raise SystemExit('giving up on ' + url)


def key(p):
    return ' '.join(p.fen().split()[:4])


def build_tree():
    p = Pos()
    line = []
    for u in ('d2d4', 'd7d5', 'c2c4'):
        line.append(u); p = p.push(p.parse_uci(u))
    # most-played positions first, so the main lines go deep before rare side lines are explored
    import heapq, itertools
    tie = itertools.count()
    nodes, queue = {}, [(-10**9, next(tie), p, line)]
    # the two moves before the gambit are nodes too, so the app can start from move 1
    pre = Pos()
    for u in ('d2d4', 'd7d5'):
        nodes[key(pre)] = None; pre = pre.push(pre.parse_uci(u))
    while queue and len([n for n in nodes.values() if n]) < MAX_NODES:
        _, _, p, line = heapq.heappop(queue)
        k = key(p)
        if nodes.get(k):
            continue
        url = 'https://explorer.lichess.ovh/masters?' + urllib.parse.urlencode({'play': ','.join(line), 'moves': 12, 'topGames': 15})
        d = json.loads(get(url, 'masters') or '{}')
        total = d.get('white', 0) + d.get('draws', 0) + d.get('black', 0)
        node = {'fen': p.fen(), 'ply': len(line), 'n': total, 'w': d.get('white', 0), 'd': d.get('draws', 0), 'b': d.get('black', 0),
                'eco': (d.get('opening') or {}).get('eco'), 'name': (d.get('opening') or {}).get('name'), 'moves': [], 'games': []}
        for m in d.get('moves', []):
            n = m['white'] + m['draws'] + m['black']
            mv = p.parse_uci(fix_castle(p, m['uci']))
            q = p.push(mv)
            node['moves'].append({'u': uci(mv), 's': p.san(mv), 'n': n, 'w': m['white'], 'd': m['draws'], 'b': m['black'], 'to': key(q)})
            if n >= MIN_GAMES and total and n / total >= MIN_SHARE and len(line) < MAX_PLY and not nodes.get(key(q)):
                heapq.heappush(queue, (-n, next(tie), q, line + [uci(mv)]))
        for g in d.get('topGames', [])[:15 if len(line) <= 12 else 6]:  # fewer stored games deep in the tree keeps the file small
            node['games'].append({'id': g['id'], 'w': g['white']['name'], 'we': g['white'].get('rating'), 'b': g['black']['name'],
                                  'be': g['black'].get('rating'), 'y': g.get('year'), 'r': g.get('winner')})
        nodes[k] = node
        if len([n for n in nodes.values() if n]) % 50 == 0:
            print(f'  {len([n for n in nodes.values() if n])} positions, queue {len(queue)}', flush=True)
    # the pre-gambit nodes: 1.d4 and 1...d5, pointing at the next step only
    pre = Pos(); line = []
    for u in ('d2d4', 'd7d5', 'c2c4'):
        mv = pre.parse_uci(u); q = pre.push(mv)
        if not nodes.get(key(pre)):
            nodes[key(pre)] = {'fen': pre.fen(), 'ply': len(line), 'n': 0, 'w': 0, 'd': 0, 'b': 0, 'eco': None,
                               'name': 'Start' if not line else "Queen's Pawn Game", 'moves': [{'u': u, 's': pre.san(mv), 'n': 0, 'w': 0, 'd': 0, 'b': 0, 'to': key(q)}], 'games': []}
        line.append(u); pre = q
    return {k: v for k, v in nodes.items() if v}


def fix_castle(p, u):
    """The explorer writes castling as king-takes-rook (e1h1); turn it into king-two-squares (e1g1)."""
    alt = {'e1h1': 'e1g1', 'e1a1': 'e1c1', 'e8h8': 'e8g8', 'e8a8': 'e8c8'}
    if u in alt and p.b[{'e1': 4, 'e8': 60}[u[:2]]] in ('K', 'k'):
        return alt[u]
    return u


def add_evals(nodes):
    done = 0
    for k, node in nodes.items():
        body = get('https://lichess.org/api/cloud-eval?' + urllib.parse.urlencode({'fen': node['fen']}), 'eval')
        if body:
            d = json.loads(body)
            pv = d['pvs'][0]
            node['ev'] = {'cp': pv.get('cp'), 'mate': pv.get('mate'), 'best': pv['moves'].split()[0], 'depth': d.get('depth')}
        done += 1
        if done % 100 == 0:
            print(f'  evals {done}/{len(nodes)}', flush=True)


def pick_games(nodes):
    seen = {}
    for node in nodes.values():
        for g in node['games']:
            g2 = seen.setdefault(g['id'], dict(g, eco=node['eco'], name=node['name'], ply=node['ply']))
            if node['ply'] > g2['ply']:  # the deepest tree position the game reaches names its line best
                g2.update(eco=node['eco'], name=node['name'], ply=node['ply'])
    games = list(seen.values())
    strength = lambda g: (g['we'] or 0) + (g['be'] or 0)
    # a spread of lines (one strongest game per line first), then the strongest overall, and the classics
    chosen, by_line = {}, {}
    for g in sorted(games, key=strength, reverse=True):
        by_line.setdefault(g['name'], g)
    for g in by_line.values():
        chosen[g['id']] = g
    for g in sorted(games, key=lambda g: g['y'] or 9999)[:40]:
        chosen.setdefault(g['id'], g)
    for g in sorted(games, key=strength, reverse=True):
        if len(chosen) >= MAX_GAMES: break
        chosen.setdefault(g['id'], g)
    return list(chosen.values())[:MAX_GAMES]


def fetch_game(g):
    pgn = get(f'https://lichess.org/game/export/{g["id"]}?evals=true&clocks=false&literate=false', 'game')
    if not pgn:
        return None
    tags = {}
    for line in pgn.splitlines():
        if line.startswith('['):
            k, v = line[1:-1].split(' ', 1); tags[k] = v.strip('"')
    body = ' '.join(l for l in pgn.splitlines() if l and not l.startswith('['))
    # tokens: move numbers, SAN, { [%eval x] } comments, result
    import re
    toks = re.findall(r'\{[^}]*\}|\S+', body)
    p, moves, evals = Pos(), [], []
    for t in toks:
        if t.startswith('{'):
            m = re.search(r'%eval (#?-?[\d.]+)', t)
            if m and evals:
                v = m.group(1)
                evals[-1] = ('#' + str(int(v[1:]))) if v.startswith('#') else round(float(v) * 100)
            continue
        if re.match(r'^\d+\.+$', t) or t in ('1-0', '0-1', '1/2-1/2', '*'):
            continue
        t = re.sub(r'^\d+\.+', '', t)
        if not t: continue
        mv = p.parse_san(t)
        moves.append(uci(mv)); evals.append(None); p = p.push(mv)
    return {'id': g['id'], 'w': tags.get('White'), 'b': tags.get('Black'), 'we': tags.get('WhiteElo'), 'be': tags.get('BlackElo'),
            'date': tags.get('Date'), 'event': tags.get('Event'), 'r': tags.get('Result'), 'eco': tags.get('ECO') or g.get('eco'),
            'name': g.get('name') or tags.get('Opening'), 'm': ' '.join(moves), 'ev': evals if any(e is not None for e in evals) else None}


def main():
    os.makedirs(os.path.join(ROOT, 'data'), exist_ok=True)
    print('opening tree...', flush=True)
    nodes = build_tree()
    print(f'{len(nodes)} positions; Stockfish evaluations...', flush=True)
    add_evals(nodes)
    json.dump(nodes, open(os.path.join(ROOT, 'data', 'tree.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print('master games...', flush=True)
    games = []
    for i, g in enumerate(pick_games(nodes)):
        try:
            x = fetch_game(g)
        except ValueError as e:
            print('  skipped', g['id'], e, flush=True); continue
        if x: games.append(x)
        if (i + 1) % 25 == 0: print(f'  games {i + 1}', flush=True)
    json.dump(games, open(os.path.join(ROOT, 'data', 'games.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    ev = sum(1 for n in nodes.values() if n.get('ev'))
    print(f'done: {len(nodes)} positions ({ev} with Stockfish), {len(games)} games ({sum(1 for g in games if g["ev"])} with evals)')


if __name__ == '__main__':
    main()
