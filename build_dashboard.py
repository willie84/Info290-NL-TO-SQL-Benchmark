#!/usr/bin/env python3
"""Build a self-contained HTML page that shows what each memory system held.

Reads one run folder (results.jsonl, memory_notebook.json,
memory_version_aware.json) and writes one HTML file with the data embedded.
The page needs no server: open it in a browser, or serve it with GitHub Pages.

    python3 build_dashboard.py runs/2026-11-30_claude-sonnet-5-5
    python3 build_dashboard.py runs/2026-11-30_claude-sonnet-5-5 --out docs/index.html
"""
import argparse
import html
import json
import os

PAGE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Two ways to remember: notebook vs version-aware memory</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Atkinson+Hyperlegible:wght@400;700&family=Caveat:wght@600;700&display=swap" rel="stylesheet">
<style>
  :root {
    --desk: #dfe7f3; --paper: #fbfcfe; --ink: #1b2a4a; --soft: #5a6a8a;
    --rule: #b8ccec; --margin: #e0475b; --hi: #ffe45c; --board: #c9d8ef;
    --hand: "Caveat", "Comic Sans MS", cursive;
    --body: "Atkinson Hyperlegible", "Helvetica Neue", Arial, sans-serif;
    --mono: ui-monospace, "SF Mono", Menlo, Consolas, monospace;
  }
  * { box-sizing: border-box; }
  body { margin: 0; background: var(--desk); color: var(--ink); font-family: var(--body); font-size: 16px; line-height: 1.5; }
  main { max-width: 1200px; margin: 0 auto; padding: 36px 20px 72px; }
  h1 { font-family: var(--hand); font-size: clamp(44px, 7vw, 76px); line-height: .95; margin: 0; font-weight: 700; }
  .lede { max-width: 62ch; margin: 14px 0 30px; font-size: 18px; }

  /* version track */
  .track { position: relative; display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; margin: 0 0 14px; }
  .track::before { content: ""; position: absolute; left: 6%; right: 6%; top: 27px; border-top: 3px dashed var(--soft); }
  .stop { position: relative; background: none; border: 0; padding: 0; cursor: pointer; font: inherit; color: var(--ink); text-align: center; }
  .stop .dot { width: 56px; height: 56px; margin: 0 auto; border-radius: 50%; display: grid; place-items: center;
               background: var(--paper); border: 3px solid var(--ink); font-family: var(--hand); font-size: 30px; font-weight: 700; }
  .stop .what { display: block; margin-top: 8px; font-size: 14.5px; color: var(--soft); padding: 0 6px; }
  .stop[aria-pressed="true"] .dot { background: var(--hi); transform: scale(1.12) rotate(-4deg); }
  .stop[aria-pressed="true"] .what { color: var(--ink); font-weight: 700; }
  .stop.past .dot { background: var(--ink); color: var(--paper); }
  .stop:focus-visible .dot, .play:focus-visible, summary:focus-visible { outline: 3px solid var(--margin); outline-offset: 3px; }
  .play { font: inherit; font-weight: 700; color: var(--paper); background: var(--ink); border: 0; border-radius: 6px;
          padding: 10px 18px; cursor: pointer; margin: 6px 0 30px; }
  .play:hover { background: #2b3f6b; }

  .desks { display: grid; grid-template-columns: 1fr 1fr; gap: 26px; align-items: start; }
  @media (max-width: 860px) { .desks { grid-template-columns: 1fr; } .stop .what { font-size: 13px; } }
  h2 { font-family: var(--hand); font-size: 40px; line-height: 1; margin: 0; font-weight: 700; }
  .how { margin: 4px 0 12px; color: var(--soft); }
  .count { font-size: 18px; margin: 0 0 6px; }
  .count b { font-family: var(--hand); font-size: 34px; line-height: 1; }

  /* answers as dots */
  .score { margin: 0 0 16px; }
  .score p { margin: 0 0 6px; font-size: 14.5px; }
  .dots { display: flex; flex-wrap: wrap; gap: 5px; }
  .dots i { width: 13px; height: 13px; border-radius: 50%; background: var(--ink); display: block; }
  .dots i.miss { background: transparent; border: 2.5px solid var(--margin); }

  /* the notebook: ruled paper, nothing is ever erased */
  .notebook { background-color: var(--paper);
    background-image: linear-gradient(90deg, transparent 51px, var(--margin) 51px, var(--margin) 53px, transparent 53px),
                      repeating-linear-gradient(var(--paper) 0 31px, var(--rule) 31px 32px);
    border-radius: 4px 14px 14px 4px; box-shadow: 3px 4px 0 #b9c6dc; padding: 32px 22px 32px 70px; position: relative; min-height: 220px; }
  .notebook::before { content: ""; position: absolute; left: 14px; top: 20px; bottom: 20px; width: 20px;
    background: radial-gradient(circle at 10px 16px, var(--desk) 7px, transparent 8px) 0 0 / 20px 64px repeat-y; }
  .entry { margin: 0 0 32px; line-height: 32px; }
  .entry .who { font-family: var(--hand); font-size: 23px; color: var(--soft); }
  .entry .text mark { background: linear-gradient(transparent 12%, var(--hi) 12% 88%, transparent 88%); color: inherit; padding: 0 2px; }
  .entry details, .card details { line-height: 32px; }
  summary { cursor: pointer; color: var(--soft); width: fit-content; }
  pre { font-family: var(--mono); font-size: 12.5px; white-space: pre-wrap; overflow-wrap: anywhere; margin: 0; }
  .entry pre { line-height: 32px; }

  /* version-aware: a board of cards, outdated ones get stamped */
  .board { background: var(--board); border-radius: 14px; padding: 22px 18px 8px; min-height: 220px; box-shadow: inset 0 0 0 3px #b5c7e4; }
  .card { position: relative; background: var(--paper); padding: 14px 16px 12px; margin: 0 0 18px; border-radius: 3px;
          box-shadow: 2px 3px 0 #a9bbd8; transform: rotate(var(--tilt, 0deg)); }
  .card .who { font-family: var(--hand); font-size: 23px; color: var(--soft); line-height: 1.1; padding-right: 150px; }
  .card.sent::before { content: "sent to the agent"; position: absolute; top: -9px; right: 14px; background: var(--hi);
          font-size: 13px; font-weight: 700; padding: 1px 10px; transform: rotate(2deg); box-shadow: 1px 1px 0 #d9bd2c; }
  .card.retired { background: #eef1f6; }
  .card.retired .text { text-decoration: line-through; color: var(--soft); }
  .card.retired mark { background: none; }
  .stamp { position: absolute; top: 8px; right: 10px; font-family: var(--hand); font-size: 24px; font-weight: 700; line-height: 1;
           color: var(--margin); border: 3px double var(--margin); border-radius: 6px; padding: 3px 10px 5px; transform: rotate(-7deg);
           background: rgba(251, 252, 254, .7); }
  .why { background: var(--hi); margin: 10px 0 2px; padding: 8px 12px; font-size: 14.5px; transform: rotate(-.4deg); }
  .why b { font-family: var(--hand); font-size: 21px; margin-right: 4px; }
  .card pre { line-height: 1.5; margin-top: 4px; }
  .card details { line-height: 1.6; margin-top: 4px; }
  .blank { font-family: var(--hand); font-size: 26px; color: var(--soft); margin: 0; line-height: 32px; }

  @keyframes slam { 0% { transform: rotate(-7deg) scale(2.6); opacity: 0; } 70% { transform: rotate(-7deg) scale(.94); opacity: 1; } 100% { transform: rotate(-7deg) scale(1); } }
  .stamp.fresh { animation: slam .38s cubic-bezier(.2, .9, .3, 1.1) both; }
  @media (prefers-reduced-motion: reduce) { .stamp.fresh { animation: none; } .stop[aria-pressed="true"] .dot { transform: none; } }
  footer { margin-top: 34px; color: var(--soft); font-size: 14.5px; max-width: 70ch; }
</style>
</head>
<body>
<main>
  <h1>Two ways to remember</h1>
  <p class="lede">One agent answered the same questions while a retail database changed four times. One memory keeps every
  note it is given. The other retires notes it judges outdated. Step through the versions to watch both fill up.</p>

  <div class="track" id="track" role="group" aria-label="Database version"></div>
  <button class="play" id="play" type="button">Play all four versions</button>

  <div class="desks">
    <section aria-labelledby="h-notebook">
      <h2 id="h-notebook">Notebook</h2>
      <p class="how">Writes down every correction and sends all of it with each question.</p>
      <div id="top-notebook"></div>
      <div class="notebook" id="notes-notebook"></div>
    </section>
    <section aria-labelledby="h-version_aware">
      <h2 id="h-version_aware">Version-aware</h2>
      <p class="how">Stamps outdated notes as retired, says why, and sends only the rest.</p>
      <div id="top-version_aware"></div>
      <div class="board" id="notes-version_aware"></div>
    </section>
  </div>
  <footer>Run __TITLE__. Each dot is one held-out question the agent was never corrected on, asked again after
  feedback: filled means right, a red ring means wrong. Notes and reasons are shown exactly as stored in the run's memory files.</footer>
</main>
<script id="data" type="application/json">__DATA__</script>
<script>
const DATA = JSON.parse(document.getElementById('data').textContent);
const WHAT = { 1: 'Start: "active" means 90 days', 2: 'Rule changes to 30 days', 3: 'Column amount is renamed', 4: 'A new order status appears' };
let current = 0, timer = null;

function el(tag, cls, text) { const e = document.createElement(tag); if (cls) e.className = cls; if (text !== undefined) e.textContent = text; return e; }
function retiredBy(n, v) { return n.retired_at !== null && n.retired_at <= v; }

function body(n) {
  const frag = document.createDocumentFragment();
  const m = n.content.match(/^Question: (.*?) Correct SQL: (.*)$/s);
  const text = el('div', 'text');
  if (m) {
    text.append(el('mark', '', m[1]));
    const d = el('details'); d.append(el('summary', '', 'Show the SQL'), el('pre', '', m[2]));
    frag.append(text, d);
  } else { text.append(el('mark', '', n.content)); frag.append(text); }
  return frag;
}
function who(n) { return n.id + ', ' + n.kind.replace('_', ' ') + ', learned at V' + n.learned_at; }

function summary(system, v, notes) {
  const box = document.getElementById('top-' + system); box.replaceChildren();
  const gone = notes.filter(n => system === 'version_aware' && retiredBy(n, v)).length;
  const p = el('p', 'count');
  const add = (num, label) => { p.append(el('b', '', String(num)), document.createTextNode(' ' + label + ' ')); };
  add(notes.length, notes.length === 1 ? 'note,' : 'notes,'); add(notes.length - gone, 'sent');
  if (system === 'version_aware') { p.append(document.createTextNode('and ')); add(gone, 'retired'); }
  box.append(p);
  const answers = DATA.answers[system + '|' + v + '|retest'] || [];
  const right = answers.filter(a => a[1]).length;
  const score = el('div', 'score');
  score.append(el('p', '', 'Held-out questions after feedback: ' + right + ' of ' + answers.length + ' right'));
  const dots = el('div', 'dots'); dots.setAttribute('role', 'img');
  dots.setAttribute('aria-label', right + ' of ' + answers.length + ' held-out questions right');
  for (const [id, ok] of answers) { const i = el('i', ok ? '' : 'miss'); i.title = id + (ok ? ': right' : ': wrong'); dots.append(i); }
  score.append(dots); box.append(score);
}

function render(v) {
  const prev = current; current = v;
  for (const b of document.querySelectorAll('.stop')) {
    const bv = Number(b.dataset.v);
    b.setAttribute('aria-pressed', String(bv === v)); b.classList.toggle('past', bv < v);
  }
  // notebook
  const nb = DATA.memory.notebook.filter(n => n.learned_at <= v);
  summary('notebook', v, nb);
  const page = document.getElementById('notes-notebook'); page.replaceChildren();
  if (!nb.length) page.append(el('p', 'blank', 'Nothing written yet.'));
  for (const n of nb) { const e = el('div', 'entry'); e.append(el('div', 'who', who(n)), body(n)); page.append(e); }
  // version-aware
  const va = DATA.memory.version_aware.filter(n => n.learned_at <= v);
  summary('version_aware', v, va);
  const board = document.getElementById('notes-version_aware'); board.replaceChildren();
  if (!va.length) board.append(el('p', 'blank', 'No cards yet.'));
  va.forEach((n, i) => {
    const gone = retiredBy(n, v);
    const card = el('div', 'card ' + (gone ? 'retired' : 'sent'));
    card.style.setProperty('--tilt', (i % 2 ? .5 : -.6) + 'deg');
    card.append(el('div', 'who', who(n)), body(n));
    if (gone) {
      const stamp = el('div', 'stamp' + (n.retired_at === v && prev < v && prev > 0 ? ' fresh' : ''), 'Retired at V' + n.retired_at);
      const why = el('div', 'why'); why.append(el('b', '', 'Why:'), document.createTextNode(n.retire_reason +
        (n.replaced_by ? ' Replaced by ' + n.replaced_by + '.' : '')));
      card.append(stamp, why);
    }
    board.append(card);
  });
}

const track = document.getElementById('track');
for (const v of DATA.versions) {
  const b = el('button', 'stop'); b.type = 'button'; b.dataset.v = v;
  b.append(el('span', 'dot', 'V' + v), el('span', 'what', WHAT[v] || ''));
  b.addEventListener('click', () => { stop(); render(v); });
  track.append(b);
}
const playBtn = document.getElementById('play');
function stop() { if (timer) { clearInterval(timer); timer = null; playBtn.textContent = 'Play all four versions'; } }
playBtn.addEventListener('click', () => {
  if (timer) { stop(); return; }
  const vs = DATA.versions; let i = 0; render(vs[0]); playBtn.textContent = 'Stop';
  timer = setInterval(() => { i += 1; render(vs[i]); if (i >= vs.length - 1) stop(); }, 2600);
});
render(DATA.versions[DATA.versions.length - 1]);
</script>
</body>
</html>
"""


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("run_dir", help="folder with results.jsonl and the two memory files")
    p.add_argument("--out", default=None, help="output file (default: RUN_DIR/memory_dashboard.html)")
    args = p.parse_args()

    memory = {}
    for system in ("notebook", "version_aware"):
        with open(os.path.join(args.run_dir, f"memory_{system}.json")) as fh:
            memory[system] = json.load(fh)

    answers, versions = {}, set()
    with open(os.path.join(args.run_dir, "results.jsonl")) as fh:
        for line in fh:
            r = json.loads(line)
            versions.add(r["version"])
            key = f"{r['system']}|{r['version']}|{r.get('phase', 'test')}"
            answers.setdefault(key, []).append([r["question_id"], int(bool(r["correct"]))])

    data = {"memory": memory, "answers": answers, "versions": sorted(versions)}
    title = html.escape(os.path.basename(os.path.normpath(args.run_dir)))
    payload = json.dumps(data).replace("</", "<\\/")
    out = args.out or os.path.join(args.run_dir, "memory_dashboard.html")
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with open(out, "w") as fh:
        fh.write(PAGE.replace("__TITLE__", title).replace("__DATA__", payload))
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
