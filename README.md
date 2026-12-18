# Queen's Gambit Trainer

A free, offline-capable web app for mastering the Queen's Gambit (1.d4 d5 2.c4), from either side.

## What's in it

- **Explore the lines.** Every position the masters reach after 1.d4 d5 2.c4, to twelve moves deep. For each one you see what was played and how often, how it scored (White win / draw / Black win), and Stockfish's evaluation of the position and of each reply. Arrow keys step back and forward; *Show best move* draws Stockfish's choice.
- **Drill your repertoire.** Pick White or Black (top right) and a line (the whole gambit, or the Slav, Declined, Accepted and so on). You play your side from memory; the trainer answers the way masters do, choosing replies by how often they're played and leaning towards lines you need to practise.
  - A move counts as right if masters play it often (8% or more of games, or it is the most played move) and Stockfish doesn't rate it more than half a pawn worse than the best book move.
  - Spaced repetition: each of your positions is a card. A miss brings it back in the next lines; a right answer pushes it out to 1, 3, 7, 16 and then 35 days. *Learned* counts the positions answered right at least twice running.
  - *Hint* shows which piece to move; *Show the move* shows the masters' moves (both count as a miss).
- **Master games.** About 200 complete games from the masters database: the strongest game in each line, the oldest games in the database, and the highest-rated games overall. Each has Stockfish's evaluation after every move, an evaluation graph, and mistake/blunder notes. *Guess the moves* lets you play one side and compare with the master.
- **Play Stockfish.** A full game against Stockfish 19 (running in your browser), starting after 1.d4 d5 2.c4, from the initial position, or from any position in Explore (*Play from here*). Strength runs from beginner (skill level 0) through 1,350–3,000 Elo to full strength. While the game is in the masters book, Stockfish sometimes plays a popular master move so openings vary, and each move is labelled as book or not. *Take back*, *Resign* and an optional evaluation bar. When the game ends, every one of your moves is analysed and inaccuracies (0.5+ pawns lost), mistakes (1+) and blunders (3+) are listed with the better move.
- **Plans and traps.** Short lessons on the ideas behind the moves, each with a line to step through: why 2.c4, the Declined, the minority attack in the Carlsbad structure, the isolated queen's pawn, the Slav bishop, the Accepted with ...c5, and three traps (the ...b5 trap in the Accepted, the Elephant Trap, the Lasker Trap in the Albin).

The home screen shows what to do next (start, review the positions due, or drill), your streak and learned count, a game to continue, and your side (tap to switch). Settings: sound and vibration, coordinates, the evaluation bar, backing progress up to a file and loading it on another device, and reset. Pieces can be tapped or dragged; a pawn reaching the last rank asks which piece to promote to. Keyboard: ← → step through moves, Enter for the next drill line, H for a hint, S to show the move, R to retry the line, Esc to go back. The screen stays awake on the training screens, and an installed app shows the number of positions due on its icon (where the system supports it).

Moves slide on the board. The drill has Retry line, a list of your trickiest positions, and Drill from here in Explore. Playing Stockfish: a Hint button, the opening name as you play, and Copy PGN after the game. Lessons have Play from here.

**Play Stockfish** opens on a setup step: choose your side, the strength and where to start, then press Start game. Starting over before you have made a move never counts as a loss.

**My games:** enter a Lichess and/or Chess.com username (no sign-in) to fetch your recent public games: up to 300 from each site, Chess.com from the last 12 months. The trainer keeps the games where the Queen's Gambit was played, by you or against you, including transpositions (a game counts once it reaches a position of the trainer's tree). For each it shows where you left the master book and what masters play there, or where your opponent did, with a summary by line and the positions where you leave the book most. A results card explains what leaving the book means and offers "Practise N positions as White / as Black": the drill then sets up each of those positions in turn, says what you played there and against whom, and asks for the master move. The positions also stay in your drill for review. Open any game in the game viewer, and run Stockfish over it on your device. Games are kept on the device only.

**Account sync (optional):** sign in under Settings to keep drills, records, lessons read, streak and My games in step across devices. Sign-in stays hidden until `config.js` holds a Supabase project's URL and anon key. Setup, once, in your own Supabase project:
1. SQL Editor -> New query -> paste all of `supabase/schema.sql` -> Run (safe to run again). It creates one `qg_progress` row per person, which row-level security lets only its owner read or change.
2. Authentication -> URL Configuration: set Site URL to `https://set0panda.github.io/QueensGambit/` and add it to Redirect URLs (for confirmation and password-reset links).
3. Put the Project URL and the anon public key (Project Settings -> API) in `config.js`. Never the service_role key.
4. Sign-up protection: in Cloudflare Turnstile, use a site whose hostnames include `set0panda.github.io` (Habit Tracker's site already does). Put its site key in `config.js` as `CAPTCHA_SITE_KEY`, and its secret key in Supabase -> Authentication -> Attack Protection with CAPTCHA switched on (provider Turnstile). Sign in, sign up and password reset then show the check.

Merging never loses practice: for each drill position the copy with more attempts wins, records and guess counts keep the higher figure, lessons read combine, and the newer My games fetch wins. Sound, language, side and an unfinished game stay per device. The device remembers which account its progress belongs to: if a different account signs in there, the app asks whether to use only that account's progress or add this device's progress to it, so two people sharing a device never mix progress by accident. The Supabase client (`vendor/supabase.js`, supabase-js, MIT licence) is bundled so nothing loads from a CDN, and only loads when sync is set up.

**Installing:** on a computer, Chrome and Edge install it from the Install button on the home screen, Settings › Install the app, or the install icon in the address bar. It then opens in its own window from the Start menu or desktop, works offline, and its taskbar or right-click menu has shortcuts to Drill, Play Stockfish, Explore and My games. The install window shows the screenshots in `screenshots/`. On phones: Install in Chrome on Android; Share › Add to Home Screen in Safari on iPhone. Settings explains the steps for browsers that have no install button.

**Languages:** English and Spanish (`js/es.js`). Spanish is picked automatically when the device is set to Spanish, with the English / Español button at the top right of the home screen, or in Settings › Language · Idioma. Spanish shows moves with Spanish piece letters (C, A, T, D, R) and translates opening names.

**Phones:** every screen fits without scrolling the page. Board screens keep the board in place and scroll only the panel below it, buttons use short labels (Undo, Eval, Best…), and line and lesson chips swipe sideways.

**Offline:** after the first visit everything (positions, games, lessons and Stockfish) is saved on the device, and the whole app works with no connection; the home screen says "Ready to play offline".

Progress is saved in the browser (`localStorage`, key `qg1`). After one online visit the app works offline (`sw.js`).

## Data

Everything comes from [Lichess](https://lichess.org), free and without an account:

- **Opening tree:** the [Lichess masters database](https://lichess.org/analysis#explorer) (over-the-board games between players rated 2200+). A move is kept when it has at least 25 master games and 3% of the position's games, up to 26 plies (13 moves each). Positions are explored most-played first, so the main lines go deep before rare side lines; about 4,600 positions in all.
- **Stockfish:** the Lichess cloud evaluation of each position (deep shared analysis, often depth 50+). Lichess limits how many evaluations can be fetched, so the builder stops asking once it is refused repeatedly; the remaining positions were evaluated with the app's own Stockfish 19 at depth 20, run in headless Chrome, so every position in the tree has a stored evaluation. The app only analyses on the device what isn't stored (positions you reach outside the tree).
- **Games:** exported from Lichess with its Stockfish evaluation after every move.

The masters database starts in the 1950s, so the classic pre-war Queen's Gambit games (Capablanca, Alekhine, Lasker) aren't in it.

To rebuild (takes about an hour because of Lichess's rate limits; responses are cached in `tools/.cache`):

```
py -3 tools/build.py [max_positions=4000] [max_games=200]
```

## Files

- `index.html`: the app.
- `js/chess.js`: chess rules (legal moves, SAN), a port of `tools/chess.py`.
- `tools/chess.py`, `tools/build.py`: rules and data builder.
- `data/tree.json`, `data/games.json`: the built data.
- `engine/`: [Stockfish.js 19](https://github.com/nmrugg/stockfish.js) lite single-threaded build (GPL-3.0), unmodified release files v19.0.2.
- `fonts/`: Archivo and Inter (SIL Open Font License, see the `OFL-*.txt` files), as in En Prise.
- `sounds/`: the SFX sound set by [Enigmahack](https://github.com/Enigmahack) from [Lichess](https://github.com/lichess-org/lila/tree/master/public/sound/sfx) (AGPLv3+, see lila's `COPYING.md`): Move, Capture, Check, Victory, Defeat and Draw, unmodified. Castling uses the move sound, checkmate the check sound followed by the game result.
- `tests.html`: perft checks for the rules, and checks that every tree move and every game replays legally. Serve the folder over http and open it.

## Licence

GPL-3.0 (see `LICENSE`), because the app includes Stockfish, which is GPL-3.0. Stockfish: https://github.com/official-stockfish/Stockfish, browser build: https://github.com/nmrugg/stockfish.js.
