/* Live experiments for the two lessons on t. No libraries: each widget draws on a canvas in the reader's browser.
   Every press is a new run with its own random numbers, so the counts differ a little from the printed ones,
   which come from learn/t_value/sims.py (seed 2026). tests/test_t_value.py checks these functions against it. */

/* ---------- random numbers ---------- */

function mulberry32(seed) {                      // small seeded generator, so the tests can repeat a run
  let a = seed >>> 0;
  return function () {
    a = (a + 0x6D2B79F5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function normal(rand) {                          // Box–Muller
  let u = 0;
  while (u === 0) u = rand();
  return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * rand());
}

function studentT(rand, df) {                     // a bell-curve draw divided by the root of a chi-square over df
  let chi2 = 0;
  for (let i = 0; i < df; i++) { const z = normal(rand); chi2 += z * z; }
  return normal(rand) / Math.sqrt(chi2 / df);
}

/* ---------- the experiments (the same as learn/t_value/sims.py) ---------- */

function oneSampleT(xs) {
  const n = xs.length;
  let mean = 0;
  for (const x of xs) mean += x;
  mean /= n;
  let ss = 0;
  for (const x of xs) ss += (x - mean) * (x - mean);
  return mean / Math.sqrt(ss / (n - 1) / n);
}

function deadStrategyT(rand, trades, sd, df) {    // one strategy with no edge; df = null for the bell curve
  const scale = df ? sd * Math.sqrt((df - 2) / df) : sd;
  const xs = new Array(trades);
  for (let i = 0; i < trades; i++) xs[i] = (df ? studentT(rand, df) : normal(rand)) * scale;
  return oneSampleT(xs);
}

function deadShare(seed, runs, trades, sd, df) {  // used by the tests: share of dead strategies with t >= 2
  const rand = mulberry32(seed);
  let hits = 0;
  for (let i = 0; i < runs; i++) if (deadStrategyT(rand, trades, sd, df) >= 2) hits++;
  return hits / runs;
}

/* ---------- drawing ---------- */

function colours(el) {
  const css = getComputedStyle(el);
  const v = (name, fallback) => (css.getPropertyValue(name) || "").trim() || fallback;
  return { ink: v("--cat-ink", "#e8edf4"), soft: v("--cat-soft", "#a3afc2"), dim: v("--cat-dim", "#6f7d94"),
           hit: v("--cat-no", "#f2848a"), line: v("--cat-line", "#1e2a40") };
}

function innerWidth(el) {                        // the parent's content box: its width less its padding
  const css = getComputedStyle(el);
  return el.clientWidth - parseFloat(css.paddingLeft) - parseFloat(css.paddingRight);
}

function sizeCanvas(canvas, height) {
  const ratio = window.devicePixelRatio || 1;
  const width = innerWidth(canvas.parentElement);
  canvas.style.width = width + "px";
  canvas.style.height = height + "px";
  canvas.width = Math.round(width * ratio);
  canvas.height = Math.round(height * ratio);
  const ctx = canvas.getContext("2d");
  ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
  return { ctx, width, height };
}

/* ---------- widget: throw 10,000 dead strategies ---------- */

const LO = -4, HI = 4, BIN = 0.1, BINS = Math.round((HI - LO) / BIN);

const binOf = t => Math.floor((Math.min(Math.max(t, LO), HI - 1e-9) - LO) / BIN);

function drawTs(root, canvas, counts) {            // how many strategies landed at each t; 2 and above in red
  const { ctx, width, height } = sizeCanvas(canvas, 220), c = colours(root);
  const pad = 22, top = Math.max(1, ...counts), bw = width / BINS;
  ctx.clearRect(0, 0, width, height);
  counts.forEach((n, i) => {
    const h = (height - pad - 8) * n / top;
    ctx.fillStyle = LO + i * BIN >= 2 - 1e-9 ? c.hit : c.dim;
    ctx.fillRect(i * bw + 0.5, height - pad - h, bw - 1, h);
  });
  const x2 = (2 - LO) / (HI - LO) * width;
  ctx.strokeStyle = c.hit; ctx.lineWidth = 1;
  ctx.beginPath(); ctx.moveTo(x2, 4); ctx.lineTo(x2, height - pad); ctx.stroke();
  ctx.fillStyle = c.soft; ctx.font = "12px Inter, sans-serif"; ctx.textAlign = "center";
  for (let t = LO + 1; t < HI; t++) ctx.fillText(String(t).replace("-", "−"), (t - LO) / (HI - LO) * width, height - 6);
  ctx.textAlign = "left"; ctx.fillStyle = c.hit;
  ctx.fillText("t ≥ 2", x2 + 5, 16);
}

function deadWidget(root) {
  const runs = Number(root.dataset.runs || 10000), trades = 80, sd = 0.03;
  root.innerHTML =
    '<div class="learn-sim-controls">' +
    '<button class="md-button md-button--primary" data-act="throw">Throw ' + runs.toLocaleString("en-GB") +
    " worthless strategies</button>" +
    (root.dataset.fat ? '<label><input type="checkbox" data-act="fat"> fat tails</label>' : "") + "</div>" +
    '<canvas></canvas><p class="learn-sim-count">Each strategy: ' + trades +
    " trades that make nothing on average. Press the button.</p>";
  const canvas = root.querySelector("canvas"), count = root.querySelector(".learn-sim-count");
  const button = root.querySelector('[data-act="throw"]'), fat = root.querySelector('[data-act="fat"]');
  let counts = new Array(BINS).fill(0), thrown = 0, hits = 0, ones = 0, fours = 0, best = -Infinity, running = false;

  const draw = () => drawTs(root, canvas, counts);

  function report(done) {
    const oneIn = k => k ? " (about 1 in " + Math.round(thrown / k).toLocaleString("en-GB") + ")" : "";
    const n = k => "<strong>" + k.toLocaleString("en-GB") + "</strong>";
    count.innerHTML = n(thrown) + " thrown. Reached t of 1 or more: " + n(ones) + oneIn(ones) + " · 2 or more: " + n(hits) +
      oneIn(hits) + " · 4 or more: " + n(fours) +
      (done ? ". The luckiest reached <strong>" + best.toFixed(2) + "</strong>. Not one of them is worth anything." : "");
  }

  function run() {
    if (running) return;
    running = true; button.disabled = true;
    counts = new Array(BINS).fill(0); thrown = hits = ones = fours = 0; best = -Infinity;
    const rand = freshRand(), df = fat && fat.checked ? 3 : null;
    const minPerFrame = Math.round(runs / 150);     // enough to finish in ~2.5 s however fast the device
    (function frame() {
      const start = performance.now();
      for (let i = 0; thrown < runs && (i < minPerFrame || performance.now() - start < 14); i++, thrown++) {
        const t = deadStrategyT(rand, trades, sd, df);
        if (t >= 1) ones++;
        if (t >= 2) hits++;
        if (t >= 4) fours++;
        if (t > best) best = t;
        counts[binOf(t)]++;
      }
      draw(); report(thrown >= runs);
      if (thrown < runs) requestAnimationFrame(frame);
      else { running = false; button.disabled = false; button.textContent = "Throw again"; }
    })();
  }

  button.addEventListener("click", run);
  window.addEventListener("resize", draw);
  draw();
}

/* ---------- shared bits for the other widgets ---------- */

const BAR = 2.64;                                  // the Tradeable bar after 12 ideas (tools/bar.py, sims.OUR_BAR)
const fmtPct = x => (x < 0 ? "−" : "") + Math.abs(x * 100).toFixed(2) + "%";
const freshRand = () => mulberry32((Math.random() * 4294967296) >>> 0);

function shell(root, buttonText, extra) {
  root.innerHTML = '<div class="learn-sim-controls"><button class="md-button md-button--primary" data-act="go">' +
    buttonText + "</button>" + (extra || "") + '</div><canvas></canvas><p class="learn-sim-count"></p>';
  return { canvas: root.querySelector("canvas"), count: root.querySelector(".learn-sim-count"),
           button: root.querySelector('[data-act="go"]') };
}

/* ---------- widget: which line is real? then a thousand worthless ones ---------- */

const LINES = { years: 10, scatter: 0.10, made: 0.05, dice: 1079, real: 30 };   // two fixed lines: the seeds below draw them

function monthsOf(rand, yearly) {                 // ten years of monthly returns; `yearly` is what it truly makes
  const sd = LINES.scatter / Math.sqrt(12);
  return Array.from({ length: LINES.years * 12 }, () => yearly / 12 + normal(rand) * sd);
}
const yearlyAverage = r => r.reduce((a, b) => a + b) / r.length * 12;
const money = r => r.reduce((m, x) => (m.push(m[m.length - 1] * (1 + x)), m), [10000]);

function asGood(seed, lines) {                    // used by the tests: share of worthless lines making 5% a year or more
  const rand = mulberry32(seed);
  let k = 0;
  for (let i = 0; i < lines; i++) if (yearlyAverage(monthsOf(rand, 0)) >= LINES.made) k++;
  return k / lines;
}

function linesWidget(root) {
  root.innerHTML = '<div class="learn-sim-controls">' +
    '<button class="md-button" data-act="A">A is the real one</button><button class="md-button" data-act="B">B is the real one</button>' +
    '<button class="md-button md-button--primary" data-act="fan" hidden>Draw 1,000 worthless ones</button></div>' +
    '<canvas></canvas><p class="learn-sim-count"></p>';
  const at = k => root.querySelector('[data-act="' + k + '"]');
  const canvas = root.querySelector("canvas"), count = root.querySelector(".learn-sim-count");
  const A = money(monthsOf(mulberry32(LINES.dice), 0)), B = money(monthsOf(mulberry32(LINES.real), LINES.made));
  const dollars = v => "$" + (Math.round(v / 100) * 100).toLocaleString("en-GB");
  let fan = [], running = false;
  count.innerHTML = "$10,000 put into each, ten years ago. A ended at <strong>" + dollars(A[A.length - 1]) + "</strong>, B at <strong>" +
    dollars(B[B.length - 1]) + "</strong>. One is real. The other is Dice. Which would you trade?";

  function draw() {
    const { ctx, width, height } = sizeCanvas(canvas, 260), c = colours(root), all = [A, B, ...fan.map(f => f.line)];
    const lo = Math.min(...all.map(l => Math.min(...l))), hi = Math.max(...all.map(l => Math.max(...l)));
    const n = A.length - 1, x = i => 8 + i / n * (width - 30), y = v => 8 + (Math.log(hi) - Math.log(v)) / (Math.log(hi) - Math.log(lo)) * (height - 34);
    const line = (l, colour, w, alpha) => {
      ctx.globalAlpha = alpha; ctx.strokeStyle = colour; ctx.lineWidth = w; ctx.beginPath();
      l.forEach((v, i) => (i ? ctx.lineTo(x(i), y(v)) : ctx.moveTo(x(i), y(v)))); ctx.stroke(); ctx.globalAlpha = 1;
    };
    ctx.clearRect(0, 0, width, height);
    fan.filter(f => !f.good).forEach(f => line(f.line, c.dim, 0.6, 0.22));
    fan.filter(f => f.good).forEach(f => line(f.line, c.hit, 0.8, 0.6));
    line([10000, ...Array(n).fill(10000)], c.line, 1, 1);
    const ok = getComputedStyle(root).getPropertyValue("--cat-pd").trim() || "#7fb0ef";
    [[A, c.ink, "A"], [B, ok, "B"]].forEach(([l, colour, name]) => {
      line(l, colour, 2, 1);
      ctx.fillStyle = colour; ctx.font = "bold 13px Inter, sans-serif"; ctx.textAlign = "left"; ctx.fillText(name, x(n) + 6, y(l[n]) + 4);
    });
    ctx.fillStyle = c.soft; ctx.font = "12px Inter, sans-serif"; ctx.textAlign = "left";
    ctx.fillText("start: $10,000", 8, height - 6); ctx.textAlign = "right"; ctx.fillText("10 years", width - 22, height - 6);
  }

  function guess(pick) {
    count.innerHTML = (pick === "B" ? "Right, B is real. " : "No: A is Dice, buying and selling at random. ") +
      "Did anything on the chart tell you, or did you guess? Now see how often Dice does this.";
    at("A").hidden = at("B").hidden = true; at("fan").hidden = false;
  }

  function throwFan() {
    if (running) return;
    running = true; at("fan").disabled = true; fan = [];
    const rand = freshRand();
    (function frame() {
      for (let k = 0; k < 25; k++) { const r = monthsOf(rand, 0); fan.push({ line: money(r), good: yearlyAverage(r) >= LINES.made }); }
      draw();
      const good = fan.filter(f => f.good).length;
      count.innerHTML = "<strong>" + fan.length.toLocaleString("en-GB") + "</strong> worthless strategies. <strong>" + good +
        "</strong> of them (red) still made 5% a year or more.";
      if (fan.length < 1000) return requestAnimationFrame(frame);
      running = false; at("fan").disabled = false; at("fan").textContent = "Draw another 1,000";
    })();
  }

  at("A").addEventListener("click", () => guess("A"));
  at("B").addEventListener("click", () => guess("B"));
  at("fan").addEventListener("click", throwFan);
  window.addEventListener("resize", draw);
  draw();
}

/* ---------- widget: average more trades (why the root of n) ---------- */

const SIZES = [5, 20, 80, 320];

function averageOf(rand, n, sd) {
  let s = 0;
  for (let i = 0; i < n; i++) s += normal(rand) * sd;
  return s / n;
}

function spreadOfAverages(seed, n, draws, sd) {    // used by the tests: should be sd / sqrt(n)
  const rand = mulberry32(seed), xs = [];
  for (let i = 0; i < draws; i++) xs.push(averageOf(rand, n, sd));
  const m = xs.reduce((a, b) => a + b) / draws;
  return Math.sqrt(xs.reduce((a, b) => a + (b - m) ** 2, 0) / draws);
}

function sqrtnWidget(root) {
  const sd = 0.03, per = 150, span = 0.04;
  const { canvas, count, button } = shell(root, "Average the trades");
  count.textContent = "Each dot is one average of worthless trades. A single trade scatters by 3%. Press the button.";
  let dots = SIZES.map(() => []), running = false;

  function draw() {
    const { ctx, width, height } = sizeCanvas(canvas, 230), c = colours(root);
    const left = 70, right = width - 12, rowH = (height - 30) / SIZES.length;
    const x = v => left + (v + span) / (2 * span) * (right - left);
    ctx.clearRect(0, 0, width, height);
    ctx.strokeStyle = c.line; ctx.beginPath(); ctx.moveTo(x(0), 4); ctx.lineTo(x(0), height - 24); ctx.stroke();
    ctx.font = "12px Inter, sans-serif";
    SIZES.forEach((n, r) => {
      const y = 12 + r * rowH + rowH / 2;
      ctx.fillStyle = c.soft; ctx.textAlign = "left"; ctx.fillText(n + " trades", 0, y + 4);
      ctx.fillStyle = c.ink;
      dots[r].forEach(([v, j]) => { ctx.globalAlpha = 0.55; ctx.fillRect(x(Math.max(-span, Math.min(span, v))) - 1.5, y + j - 1.5, 3, 3); });
      ctx.globalAlpha = 1;
    });
    ctx.fillStyle = c.soft; ctx.textAlign = "center";
    [-0.04, -0.02, 0, 0.02, 0.04].forEach(v => ctx.fillText((v * 100).toFixed(0).replace("-", "−") + "%", x(v), height - 6));
  }

  function report() {
    count.innerHTML = SIZES.map((n, r) => {
      const xs = dots[r].map(d => d[0]);
      if (xs.length < 2) return "";
      const m = xs.reduce((a, b) => a + b) / xs.length;
      const s = Math.sqrt(xs.reduce((a, b) => a + (b - m) ** 2, 0) / xs.length);
      return n + " trades: usually within <strong>" + (s * 100).toFixed(2) + "%</strong>";
    }).filter(Boolean).join(" · ") + (dots[0].length >= per ? ". Four times the trades, half the swing." : "");
  }

  function run() {
    if (running) return;
    running = true; button.disabled = true; dots = SIZES.map(() => []);
    const rand = freshRand();
    (function frame() {
      for (let k = 0; k < 3 && dots[0].length < per; k++)
        SIZES.forEach((n, r) => dots[r].push([averageOf(rand, n, sd), (rand() - 0.5) * 18]));
      draw(); report();
      if (dots[0].length < per) requestAnimationFrame(frame);
      else { running = false; button.disabled = false; button.textContent = "Average again"; }
    })();
  }

  button.addEventListener("click", run);
  window.addEventListener("resize", draw);
  draw();
}

/* ---------- widget: luck steps sideways, profit steps forward ---------- */

function spiral(steps) {                           // each step is 1 long and at a right angle to the line home
  const pts = [[0, 0]];
  let x = 0, y = 0;
  for (let i = 0; i < steps; i++) {
    const d = Math.hypot(x, y), [ux, uy] = d ? [-y / d, x / d] : [1, 0];
    x += ux; y += uy; pts.push([x, y]);
  }
  return pts;
}

function spiralWidget(root) {
  const most = 16;
  const { canvas, count, button } = shell(root, "One more step", '<button class="md-button" data-act="over">Start again</button>');
  let n = 1;

  function draw() {
    const { ctx, width, height } = sizeCanvas(canvas, 300), c = colours(root);
    const ok = getComputedStyle(root).getPropertyValue("--cat-ok").trim() || "#3ccf9a";
    const unit = Math.min((width - 24) / most, 32), top = 26, u = Math.min(unit * 1.4, 30);
    const cx = width / 2, cy = top + 20 + (height - top - 20) / 2, pts = spiral(n).map(([x, y]) => [cx + x * u, cy - y * u]);
    const line = (a, b, colour, w) => { ctx.strokeStyle = colour; ctx.lineWidth = w; ctx.beginPath(); ctx.moveTo(...a); ctx.lineTo(...b); ctx.stroke(); };
    ctx.clearRect(0, 0, width, height);
    for (let i = 0; i < n; i++) {                  // profit: straight on, one tick a step
      line([12 + i * unit, top], [12 + (i + 1) * unit, top], ok, 3);
      line([12 + (i + 1) * unit, top - 5], [12 + (i + 1) * unit, top + 5], ok, 2);
    }
    ctx.font = "12px Inter, sans-serif"; ctx.textAlign = "left";
    ctx.fillStyle = ok; ctx.fillText("profit", 12, top - 10);
    for (let i = 1; i <= n; i++) { ctx.globalAlpha = 0.35; line(pts[0], pts[i], c.dim, 1); ctx.globalAlpha = 1; line(pts[i - 1], pts[i], c.ink, 2.5); }
    line(pts[0], pts[n], c.hit, 2.5);              // the way home
    ctx.fillStyle = c.hit; ctx.beginPath(); ctx.arc(...pts[0], 4, 0, 7); ctx.fill();
    ctx.fillStyle = c.ink; ctx.fillText("luck", 12, top + 32);
    ctx.fillStyle = c.hit; ctx.fillText("the way home", 12, top + 48);
    count.innerHTML = "After <strong>" + n + "</strong> step" + (n > 1 ? "s" : "") + ": profit is <strong>" + n + "</strong> away. Luck is √" + n +
      " = <strong>" + Math.sqrt(n).toFixed(2).replace(/\.00$/, "") + "</strong> away (the red line)." +
      (n === most ? " Sixteen steps, and luck has gone four." : "");
    button.disabled = n >= most;
  }

  button.addEventListener("click", () => { n = Math.min(most, n + 1); draw(); });
  root.querySelector('[data-act="over"]').addEventListener("click", () => { n = 1; draw(); });
  window.addEventListener("resize", draw);
  draw();
}

/* ---------- widget: the t calculator ---------- */

function tOf(edge, spread, trades) { return edge / (spread / Math.sqrt(trades)); }
function tradesFor(edge, spread, t) { return Math.ceil((t * spread / edge) ** 2); }

const TRADE_STEPS = [10, 20, 30, 40, 50, 60, 70, 80, 90, 100, 120, 150, 200, 250, 300, 320, 400, 500, 600, 700,
  800, 1000, 1500, 2000, 3000, 5000];

function calcWidget(root) {
  root.innerHTML =
    `<div class="learn-calc">` +
    '<label>Average <input type="range" data-k="edge" min="0.05" max="1.5" step="0.05" value="0.3"><output></output></label>' +
    '<label>Scatter <input type="range" data-k="spread" min="0.5" max="6" step="0.1" value="3"><output></output></label>' +
    `<label>Trades <input type="range" data-k="trades" min="0" max="${TRADE_STEPS.length - 1}" step="1" value="${TRADE_STEPS.indexOf(80)}"><output></output></label>` +
    '</div><canvas></canvas><p class="learn-sim-count"></p>';
  const canvas = root.querySelector("canvas"), count = root.querySelector(".learn-sim-count");
  const input = k => root.querySelector('[data-k="' + k + '"]');
  const tradesOf = v => TRADE_STEPS[v];

  function update() {
    const edge = input("edge").value / 100, spread = input("spread").value / 100, trades = tradesOf(+input("trades").value);
    input("edge").nextElementSibling.textContent = fmtPct(edge);
    input("spread").nextElementSibling.textContent = (spread * 100).toFixed(1) + "%";
    input("trades").nextElementSibling.textContent = trades.toLocaleString("en-GB");
    const swing = spread / Math.sqrt(trades), t = tOf(edge, spread, trades), need = tradesFor(edge, spread, 2);
    const { ctx, width, height } = sizeCanvas(canvas, 70), c = colours(root), max = 8;
    const x = v => 8 + Math.min(v, max) / max * (width - 16);
    ctx.clearRect(0, 0, width, height);
    ctx.fillStyle = c.line; ctx.fillRect(x(0), 22, x(max) - x(0), 14);
    ctx.fillStyle = t >= 2 ? (getComputedStyle(root).getPropertyValue("--cat-ok").trim() || "#3ccf9a") : c.dim;
    ctx.fillRect(x(0), 22, x(t) - x(0), 14);
    ctx.font = "12px Inter, sans-serif"; ctx.textAlign = "center";
    ctx.strokeStyle = c.hit; ctx.beginPath(); ctx.moveTo(x(2), 16); ctx.lineTo(x(2), 42); ctx.stroke();
    ctx.fillStyle = c.hit; ctx.fillText("t = 2", x(2), 12);
    ctx.fillStyle = c.soft;
    for (let v = 0; v <= max; v += 2) ctx.fillText(v === max ? v + "+" : String(v), Math.min(x(v), width - 14), 60);
    count.innerHTML = "Luck's usual swing: " + (spread * 100).toFixed(1) + "% ÷ √" + trades.toLocaleString("en-GB") + " = " +
      (swing * 100).toFixed(2) + "%. So t = " + fmtPct(edge) + " ÷ " + (swing * 100).toFixed(2) + "% = <strong>" + t.toFixed(2) +
      "</strong>. An average and a scatter like these need <strong>" + need.toLocaleString("en-GB") + "</strong> trades to reach 2.";
  }

  root.querySelectorAll("input").forEach(el => el.addEventListener("input", update));
  window.addEventListener("resize", update);
  update();
}

/* ---------- widget: sell crash insurance ---------- */

const SELLER = { months: 60, premium: 0.01, noise: 0.01, crash: -0.35, p: 0.03 };

function sellerMonths(rand) {
  const r = [];
  for (let m = 0; m < SELLER.months; m++)
    r.push(rand() < SELLER.p ? SELLER.crash : SELLER.premium + normal(rand) * SELLER.noise);
  return r;
}

function sellerShare(seed, runs) {                 // used by the tests: share of five-year runs with t >= 2
  const rand = mulberry32(seed);
  let hits = 0;
  for (let i = 0; i < runs; i++) if (oneSampleT(sellerMonths(rand)) >= 2) hits++;
  return hits / runs;
}

function sellerWidget(root) {
  const { canvas, count, button } = shell(root, "Sell crash insurance for 5 years");
  const trueMean = (1 - SELLER.p) * SELLER.premium + SELLER.p * SELLER.crash;
  let shown = [], runs = 0, passed = 0, passedNoCrash = 0, running = false;
  count.innerHTML = "Most months: about +1%. About 3 months in 100: a loss of 35%. On average that loses " +
    fmtPct(-trueMean).replace("−", "") + " a month. Press the button.";

  function draw() {
    const { ctx, width, height } = sizeCanvas(canvas, 200), c = colours(root);
    let eq = [1];
    shown.forEach(r => eq.push(eq[eq.length - 1] * (1 + r)));
    const lo = Math.min(0.5, ...eq), hi = Math.max(1.9, ...eq);
    const x = i => 8 + i / SELLER.months * (width - 16), y = v => 8 + (hi - v) / (hi - lo) * (height - 30);
    ctx.clearRect(0, 0, width, height);
    ctx.strokeStyle = c.line; ctx.beginPath(); ctx.moveTo(x(0), y(1)); ctx.lineTo(x(SELLER.months), y(1)); ctx.stroke();
    ctx.strokeStyle = c.ink; ctx.lineWidth = 1.6; ctx.beginPath();
    eq.forEach((v, i) => (i ? ctx.lineTo(x(i), y(v)) : ctx.moveTo(x(i), y(v)))); ctx.stroke();
    ctx.fillStyle = c.hit;
    shown.forEach((r, i) => { if (r === SELLER.crash) { ctx.beginPath(); ctx.arc(x(i + 1), y(eq[i + 1]), 4, 0, 7); ctx.fill(); } });
    ctx.fillStyle = c.soft; ctx.font = "12px Inter, sans-serif"; ctx.textAlign = "left";
    ctx.fillText("year " + Math.min(5, Math.floor(shown.length / 12) + (shown.length % 12 ? 1 : 0) || 1), 8, height - 6);
    if (shown.length > 2) {
      ctx.textAlign = "right"; ctx.fillStyle = c.ink;
      ctx.fillText("t so far = " + oneSampleT(shown).toFixed(1), width - 8, height - 6);
    }
  }

  function run() {
    if (running) return;
    running = true; button.disabled = true;
    const months = sellerMonths(freshRand());
    shown = [];
    (function frame() {
      shown.push(months[shown.length]); draw();
      if (shown.length < SELLER.months) return setTimeout(frame, 35);
      const t = oneSampleT(months), crashed = months.includes(SELLER.crash);
      runs++; if (t >= 2) { passed++; if (!crashed) passedNoCrash++; }
      count.innerHTML = "This seller: t = <strong>" + t.toFixed(1) + "</strong>, " +
        (crashed ? "a crash came, and the truth showed." : "no crash came, and nothing in the record warns you.") +
        " True average: <strong>" + fmtPct(trueMean) + "</strong> a month, every time.<br>Your runs: " + runs +
        " · t ≥ 2 in " + passed + (passed ? " · and " + passedNoCrash + " of those never met a crash" : "") + ".";
      running = false; button.disabled = false; button.textContent = "Another 5 years";
    })();
  }

  button.addEventListener("click", run);
  window.addEventListener("resize", draw);
  draw();
}

/* ---------- widget: 1,000 ideas, 100 of them real ---------- */

function ideaT(rand, real, df) {                   // a dead idea's t, or a real one's (shifted by 2)
  let chi2 = 0;
  for (let i = 0; i < df; i++) { const z = normal(rand); chi2 += z * z; }
  return (normal(rand) + (real ? 2 : 0)) / Math.sqrt(chi2 / df);
}

function baseRate(seed, batches, level) {         // used by the tests: average fake and real passes per 1,000
  const rand = mulberry32(seed);
  let fake = 0, real = 0;
  for (let b = 0; b < batches; b++)
    for (let i = 0; i < 1000; i++) {
      const isReal = i < 100;
      if (ideaT(rand, isReal, 79) >= level) isReal ? real++ : fake++;
    }
  return { fake: fake / batches, real: real / batches };
}

function baseRateWidget(root) {
  const { canvas, count, button } = shell(root, "Test all 1,000 ideas",
    '<label><input type="checkbox" data-act="bar"> use our bar (t ≥ ' + BAR + ")</label>");
  const useBar = root.querySelector('[data-act="bar"]');
  let ideas = [], tested = 0, running = false;
  count.innerHTML = "1,000 ideas. 100 have a real edge (blue), 900 have none (grey). You can't tell which is which, " +
    "so you test them all. Press the button.";

  function draw() {
    const cols = 40, rows = 25, cell = Math.min((innerWidth(canvas.parentElement) - 8) / cols, 13), r = cell * 0.32;
    const { ctx, width, height } = sizeCanvas(canvas, Math.ceil(cell * rows + 12)), c = colours(root);
    const x0 = (width - cols * cell) / 2;
    const ok = getComputedStyle(root).getPropertyValue("--cat-pd").trim() || "#7fb0ef";
    ctx.clearRect(0, 0, width, height);
    ideas.forEach((d, i) => {
      const cx = x0 + (i % cols + 0.5) * cell, cy = 6 + (Math.floor(i / cols) + 0.5) * cell;
      ctx.globalAlpha = i < tested && !d.pass ? 0.18 : 0.9;
      ctx.fillStyle = d.real ? ok : c.dim;
      ctx.beginPath(); ctx.arc(cx, cy, r, 0, 7); ctx.fill();
      if (i < tested && d.pass) { ctx.globalAlpha = 1; ctx.strokeStyle = d.real ? ok : c.hit; ctx.lineWidth = 2;
        ctx.beginPath(); ctx.arc(cx, cy, r + 2.2, 0, 7); ctx.stroke(); }
    });
    ctx.globalAlpha = 1;
  }

  function shuffle(rand, xs) {
    for (let i = xs.length - 1; i > 0; i--) { const j = Math.floor(rand() * (i + 1)); [xs[i], xs[j]] = [xs[j], xs[i]]; }
    return xs;
  }

  function report(done) {
    const passed = ideas.slice(0, tested).filter(d => d.pass), fake = passed.filter(d => !d.real).length;
    count.innerHTML = "Passed <strong>" + passed.length + "</strong>: " + (passed.length - fake) + " real, " +
      "<strong>" + fake + " fake</strong> (red rings)" + (done && passed.length ?
      ". So about " + Math.round(fake / passed.length * 10) + " in 10 of the ones that passed are worthless, and " +
      (100 - (passed.length - fake)) + " of the 100 real ideas were missed." : ".");
  }

  function run() {
    if (running) return;
    running = true; button.disabled = true;
    const rand = freshRand(), level = useBar.checked ? BAR : 2;
    ideas = shuffle(rand, Array.from({ length: 1000 }, (_, i) => ({ real: i < 100 })));
    ideas.forEach(d => { d.pass = ideaT(rand, d.real, 79) >= level; });
    tested = 0;
    (function frame() {
      tested = Math.min(1000, tested + 25); draw(); report(tested >= 1000);
      if (tested < 1000) requestAnimationFrame(frame);
      else { running = false; button.disabled = false; button.textContent = "Test 1,000 new ideas"; }
    })();
  }

  button.addEventListener("click", run);
  window.addEventListener("resize", draw);
  ideas = Array.from({ length: 1000 }, (_, i) => ({ real: false }));
  draw();
}

/* ---------- widget: worthless days that run in streaks ---------- */

const STREAK = { days: 6 * 252, month: 21 };       // six years of days

function streakT(rand, carry, monthly) {           // each day keeps `carry` of the day before; t from the days, or from their months
  const xs = [];
  let x = normal(rand) / Math.sqrt(1 - carry * carry), sum = 0;
  for (let i = 0; i < STREAK.days; i++) {
    if (i) x = carry * x + normal(rand);
    if (!monthly) xs.push(x);
    else { sum += x; if ((i + 1) % STREAK.month === 0) { xs.push(sum); sum = 0; } }
  }
  return oneSampleT(xs);
}

function streakShare(seed, runs, carry, monthly) { // used by the tests: share of them with t >= 2
  const rand = mulberry32(seed);
  let hits = 0;
  for (let i = 0; i < runs; i++) if (streakT(rand, carry, monthly) >= 2) hits++;
  return hits / runs;
}

function streaksWidget(root) {
  const runs = 4000;
  const { canvas, count, button } = shell(root, "Throw 4,000 worthless strategies",
    '<label>Each day keeps <select data-act="carry"><option value="0">nothing</option><option value="0.1">10%</option>' +
    '<option value="0.2">20%</option><option value="0.3" selected>30%</option></select> of the day before</label>' +
    '<label><input type="checkbox" data-act="monthly"> read them as months</label>');
  const carry = root.querySelector('[data-act="carry"]'), monthly = root.querySelector('[data-act="monthly"]');
  let counts = new Array(BINS).fill(0), running = false;
  count.textContent = "Each strategy: six years of days that make nothing on average. Press the button.";
  const draw = () => drawTs(root, canvas, counts);

  function run() {
    if (running) return;
    running = true; [button, carry, monthly].forEach(el => { el.disabled = true; });
    counts = new Array(BINS).fill(0);
    let thrown = 0, hits = 0;
    const rand = freshRand(), keep = +carry.value, asMonths = monthly.checked;
    (function frame() {
      for (let i = 0; i < 50 && thrown < runs; i++, thrown++) {
        const t = streakT(rand, keep, asMonths);
        if (t >= 2) hits++;
        counts[binOf(t)]++;
      }
      draw();
      count.innerHTML = "<strong>" + thrown.toLocaleString("en-GB") + "</strong> thrown, read as " + (asMonths ? "months" : "days") +
        ". Reached a t of 2: <strong>" + hits + "</strong>" + (hits ? ", about 1 in " + Math.round(thrown / hits) : "") + "." +
        (thrown >= runs ? " Honest days give about 1 in 44." : "");
      if (thrown < runs) return requestAnimationFrame(frame);
      running = false; [button, carry, monthly].forEach(el => { el.disabled = false; });
      button.textContent = "Throw again";
    })();
  }

  button.addEventListener("click", run);
  window.addEventListener("resize", draw);
  draw();
}

/* ---------- the card: print it alone ---------- */

function cardWidget(root) {                        // the button sits just under the card it prints
  root.innerHTML = '<div class="learn-sim-controls"><button class="md-button">Print this card</button></div>';
  root.querySelector("button").addEventListener("click", () => {
    const copy = document.querySelector(".t-card").cloneNode(true);   // a copy beside the page, so the page takes no paper
    copy.classList.add("md-typeset");
    document.body.append(copy);
    document.body.classList.add("print-card");
    window.print();
    document.body.classList.remove("print-card");
    copy.remove();
  });
}

const WIDGETS = { lines: linesWidget, dead: deadWidget, sqrtn: sqrtnWidget, calc: calcWidget, seller: sellerWidget, baserate: baseRateWidget,
  streaks: streaksWidget, spiral: spiralWidget, card: cardWidget };

if (typeof document !== "undefined") {
  document.addEventListener("DOMContentLoaded", () => {
    document.querySelectorAll(".learn-sim[data-sim]").forEach(el => (WIDGETS[el.dataset.sim] || (() => {}))(el));
  });
}

if (typeof module !== "undefined") module.exports = { mulberry32, normal, studentT, oneSampleT, deadStrategyT, deadShare,
  spreadOfAverages, tOf, tradesFor, sellerShare, baseRate, BAR, streakShare, spiral,
  LINES, monthsOf, yearlyAverage, money, asGood };
