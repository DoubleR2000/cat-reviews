"""The two lessons on t (docs/learn/quant/t-value.md and t-traps.md): the sums done by hand, the simulations behind it, the experiments in the
reader's browser (docs/js/t_value.js), and that every number on the pages is one of theirs."""
import csv
import importlib.util
import itertools
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
HERE = ROOT / "learn" / "t_value"
JS = ROOT / "docs" / "js" / "t_value.js"
PAGE = (ROOT / "docs" / "learn" / "quant" / "t-value.md").read_text(encoding="utf-8")
TRAPS = (ROOT / "docs" / "learn" / "quant" / "t-traps.md").read_text(encoding="utf-8")
FLAT = " ".join(TRAPS.split())                   # a sentence may run over a line end
N = json.loads((HERE / "numbers.json").read_text(encoding="utf-8"))


def _load(name):
    spec = importlib.util.spec_from_file_location(f"t_value_{name}", HERE / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


sims, my_t = _load("sims"), _load("my_t")
one_in = lambda share: f"1 in {round(1 / share):,}"  # noqa: E731
pct = lambda x, d=2: f"{x * 100:.{d}f}%"  # noqa: E731


# ── the sums ──────────────────────────────────────────────────────────

def test_t_is_the_one_scipy_gives():
    x = np.random.default_rng(1).normal(0.1, 1, 57)
    assert sims.t_of(x) == pytest.approx(stats.ttest_1samp(x, 0).statistic, rel=1e-12)


def test_the_nine_trades_by_hand():
    r = sims.nine_trades()
    assert (r["average"], r["scatter"], round(r["swing"], 2), r["t"]) == (1, 2, 0.67, pytest.approx(1.5))
    assert "+3, −1, +3, −1, +1, +3, −1, +3, −1" in PAGE and "**1 ÷ 0.67 = 1.5**" in PAGE
    assert f"{one_in(r['chance']).replace('1 in', '1 time in')}**" in PAGE


def test_a_bigger_winner_lowers_t():
    r = sims.nine_trades((12, *sims.NINE[1:]))
    assert r["average"] == 2 and r["t"] < 1.5
    assert f"from 1.50 to {r['t']:.2f}" in PAGE and f"from 2% to {r['scatter']:.2f}%" in PAGE


def test_the_example_account_gives_the_pages_numbers_both_ways():
    s = my_t.steps(my_t.read(HERE / "returns.csv"))
    assert s["t"] == pytest.approx(s["t_direct"], abs=1e-9)
    for shown in (f"{s['average']:.4%}", f"{s['scatter']:.4%}", f"{s['yearly_average']:.2%}", f"{s['yearly_scatter']:.2%}",
                  f"{s['sharpe']:.2f}", f"**{s['t']:.2f}**"):
        assert f"| {shown} |" in PAGE, shown
    daily = s["average"] / s["scatter"]
    assert f"{daily:.4f} × √{s['rows']:,} = {s['t']:.2f}" in PAGE and round(s["sharpe"] * s["rows"] ** 0.5) == 25


def test_the_two_sharpe_ratios():
    s = my_t.steps(my_t.read(HERE / "returns.csv"))
    with open(HERE / "returns.csv", encoding="utf-8") as f:
        whole = my_t.steps([float(r["return"]) for r in csv.DictReader(f)])
    assert f"(7% − 2%) ÷ 10% | **{s['sharpe']:.2f}** | {s['t']:.2f} |" in PAGE
    assert f"{whole['yearly_average']:.0%} ÷ {whole['yearly_scatter']:.0%} | **{whole['sharpe']:.2f}** | {whole['t']:.2f} |" in PAGE
    assert 4.5 / 1 == 4.5 and (4.5 - 4) / 1 == 0.5


def test_the_spreadsheet_ranges_cover_the_file():
    with open(HERE / "returns.csv", encoding="utf-8") as f:
        rows = list(csv.reader(f))
    assert rows[0] == ["date", "return", "cash"] and set(re.findall(r"D2:D(\d+)", PAGE)) == {str(len(rows))}


def test_the_coin_and_its_squares():
    """One more toss adds exactly 1 to the average square, wherever you stand; so n tosses end √n away."""
    for d in (0, 3, 5, 17):
        assert ((d + 1) ** 2 + (d - 1) ** 2) / 2 == d ** 2 + 1
    ends = lambda n: np.array([sum(p) for p in itertools.product((1, -1), repeat=n)])  # noqa: E731
    assert [(ends(n) ** 2).mean() for n in (1, 4, 9, 16)] == [1, 4, 9, 16]
    assert (np.abs(ends(4)) == 4).mean() == 1 / 8 and "Only 1 time in 8." in PAGE
    assert np.abs(ends(4)).mean() == 1.5 and np.abs(ends(16)).mean() == pytest.approx(3.14, abs=0.005)
    assert "$1.50 for four tosses and $3.14 for sixteen" in PAGE


def test_sixteen_years():
    assert 0.05 / (0.10 / 16 ** 0.5) == pytest.approx(2) and 0.5 * 16 ** 0.5 == pytest.approx(2)
    for sharpe, years in re.findall(r"^\| ([\d.]+) \| (\d+) \|$", PAGE, re.M):
        assert round((2 / float(sharpe)) ** 2) == int(years)


def test_my_t_warns_when_the_file_is_in_percent(tmp_path, capsys):
    f = tmp_path / "r.csv"
    f.write_text("return\n1.2\n-0.8\n0.5\n", encoding="utf-8")
    my_t.main([str(f)])
    assert "Careful" in capsys.readouterr().out


def test_my_t_refuses_a_file_without_returns(tmp_path):
    (tmp_path / "r.csv").write_text("profit\n1\n", encoding="utf-8")
    with pytest.raises(SystemExit):
        my_t.read(tmp_path / "r.csv")


# ── the simulations and the page ──────────────────────────────────────

def test_numbers_json_is_what_the_code_gives():
    fresh = json.loads(json.dumps({name: f() for name, f in sims.SIMS.items()}))
    assert fresh.keys() == N.keys()
    for name in N:
        flat = isinstance(N[name], dict) and not any(isinstance(v, dict) for v in N[name].values())
        assert fresh[name] == (pytest.approx(N[name], rel=1e-9) if flat else N[name]), name


def test_a_bare_run_writes_nothing():
    before = (HERE / "numbers.json").read_bytes(), (HERE / "returns.csv").read_bytes()
    subprocess.run([sys.executable, str(HERE / "sims.py")], check=True, capture_output=True)
    assert before == ((HERE / "numbers.json").read_bytes(), (HERE / "returns.csv").read_bytes())


def test_every_simulated_number_on_the_page():
    w, sq, lv, sy, oc = (N[k] for k in ("worthless_lines", "sqrt_n", "levels", "sharpe_years", "one_clock"))
    listed = lambda d: ", ".join(pct(v) for v in list(d.values())[:3]) + " and " + pct(list(d.values())[3])  # noqa: E731
    expected = [f"**{w['as_good']}** of them", f"the {w['lines'] - w['as_good']} dull ones",
                f"**${round(w['best_money'], -2):,.0f}**", f"{round(w['theory'] * 1000)} in 1,000, or about {one_in(w['theory'])}",
                listed(sq["swing"]), listed(sq["formula"]),
                f"**{one_in(lv['theory']['1'])}** reaches a t of 1", f"**{one_in(lv['theory']['2'])}** reaches 2",
                f"**1 in {round(1 / lv['theory']['4'], -3):,.0f}** reaches 4",
                *(f"{lv['thrown'][t]:,} reached {t}" for t in "124"),
                f"**{sy['runs']:,}** real strategies", f"**{sy['reached']:,}** of them reached 2",
                f"days give t = {oc['t_days']:.2f}, the months {oc['t_months']:.2f}", f"{one_in(stats.norm.sf(1.5)).split()[-1]}."]
    flat = " ".join(PAGE.split())                # a list of numbers may run over a line end
    assert [x for x in expected if x not in flat] == []


@pytest.mark.parametrize("page, experiments", [(PAGE, ["lines", "sqrtn", "spiral", "calc", "dead"]),
                                               (TRAPS, ["baserate", "streaks", "seller", "card"])], ids=["t-value", "t-traps"])
def test_each_experiment_on_the_page_exists(page, experiments):
    used = re.findall(r'data-sim="(\w+)"', page)
    known = re.search(r"const WIDGETS = \{(.*?)\};", JS.read_text(encoding="utf-8"), re.S)[1]
    assert used == experiments and all(f"{u}: " in known for u in used)


# ── page 3: When Mister t gets it wrong ───────────────────────────────────

def missing(*expected):
    return [x for x in expected if x not in FLAT]


def test_traps_passed_is_not_real():
    two, high = N["base_rate"]["two"], N["base_rate"]["bar"]
    fake = lambda r: r["fake"] / (r["fake"] + r["real"])  # noqa: E731
    mixes = N["base_rate_mixes"]
    assert missing(f"about **{two['fake'] + two['real']:.0f}** pass. **{two['real']:.0f}** of those are real and **{two['fake']:.0f}**",
                   f"about **{fake(two) * 10:.0f} in 10**", f"22 ÷ (22 + 50) = {22 / 72:.2f}", f"a t of {high['level']:.2f}",
                   f"about {high['fake']:.0f}. But only about {high['real']:.0f} of", f"| 500 | about {one_in(fake(mixes['500']))} |") == []
    dead, good = round(two["fake"]), round(two["real"])
    assert missing(f"| **Worthless** | **{dead}** | {900 - dead} | **900** | | **Real** | {good} | {100 - good} | 100 | "
                   f"| **All** | **{dead + good}** | {1000 - dead - good} | 1,000 |", f"{dead} ÷ 900 is about {one_in(dead / 900)},") == []
    assert fake(mixes["10"]) == pytest.approx(5 / 6, abs=0.01) and fake(mixes["100"]) == fake(two)


def test_traps_many_tries():
    t = N["tries"]
    assert missing(*(f"| {int(k):,} | {t[k]['typical']:.1f} |" for k in ("10", "50", "1000")),
                   f"After 10 tries we ask for {t['10']['bar']:.2f}, after 50 for {t['50']['bar']:.2f}",
                   f"| 1 | 0 | {one_in(stats.norm.sf(2)).replace('1 in', '1 time in')} |",
                   f"| 10 | 1.5 | {one_in(t['10']['passed']).replace('1 in', '1 time in')} |",
                   f"about 1 time in {round(1 / stats.norm.sf(3.23), -2):,.0f}") == []
    assert t["50"]["passed"] == pytest.approx(2 / 3, abs=0.02) and t["1000"]["passed"] > 0.9995
    assert abs(t["1"]["typical"]) < 0.05 and 3160 * 2 * 2 * 2 > 25_000           # Harvey's versions, as he counts them


def test_traps_copies_and_streaks():
    c, g, s = N["copies"], N["streak_grid"], N["streaks"]
    assert missing(f"(**{c['t']:.1f}** to be precise", f"about 1 time in {round(1 / c['chance'], -2):.0f}",
                   f"about **{one_in(g['0.3']['passed']).replace('1 in', '1 time in')}**, not 1 in 44",
                   f"If each day keeps only 10%, it's {one_in(g['0.1']['passed'])}.", f"about **{one_in(g['0.3']['monthly'])}**",
                   f"about {one_in(s['theory']).replace('1 in', '1 time in')}.",
                   f"The made-up account gives {N['carry_of_example']['carry']:.2f}") == []
    assert (1.3 / 0.7) ** 0.5 == pytest.approx(1.36, abs=0.005) and 2 / 1.36 == pytest.approx(1.47, abs=0.005)


def test_traps_crashes():
    c, f, d, b = (N[k] for k in ("crash_seller", "fat_tails", "daily_crash", "bad_day"))
    assert c["passed"] == c["quiet"] and c["passed_with_crash"] == d["passed_with_crash"] == 0
    assert 97 * 1 - 3 * 35 == -8 and c["true_mean"] == pytest.approx(-0.0008)
    assert missing(f"In **{c['passed']:,}** of them", f"Of the {c['runs'] - c['quiet']:,} who met a crash", f"which is **{c['no_crash']:.2f}**",
                   f"about {one_in(f['fat']).replace('1 in', '1 time in')}. Without the extreme results, it was {one_in(f['bell'])}",
                   f"about **{one_in(d['passed']).replace('1 in', '1 time in')}**", f"a tiny {d['gain_a_day']:.4%}",
                   f"falls to **{b['after']:.2f}**") == []
    assert 1259 * 0.000159 == pytest.approx(0.20, abs=0.0005)
    rows = re.findall(r"^\| −(\d+)% \| .* \| (\d+) \| 1 time in (\d+) \|$", TRAPS, re.M)
    assert [tuple(map(int, r)) for r in rows] == [(round(g["crash"] * 100), g["years"], round(1 / g["passed"])) for g in N["crash_grid"]]


def test_traps_one_day_is_what_the_review_says():
    review = " ".join((ROOT / "docs" / "reviews" / "I-041.md").read_text(encoding="utf-8").split())
    for fact in ("80 trades, t = 3.52", "for a loss of 1.55%", "closed at 56.25", "Tradeable: edge ≥ +0.20% and t ≥ 2.39", "closed 0.32% lower", "until 25 March, for a loss of 21.9%",
                 "edge is then +0.44% and t = 1.27"):
        assert fact in review, fact
    assert missing("There were 80 trades. On average they made 0.69% more", "a t of **3.52**", "at least 2.39", "a loss of 1.55%", "the RSI was 56.25",
                   "closed **0.32%** lower", "until the 25th, and lost **21.9%**", "fell from 0.69% to 0.44%, and t fell from 3.52 to **1.27**") == []
    assert 0.69 - (21.9 - 1.55) / 80 == pytest.approx(0.44, abs=0.005)
    assert (0.69 / 3.52, 0.44 / 1.27) == pytest.approx((0.20, 0.35), abs=0.005)


def test_traps_dead_or_alive():
    d = N["died_halfway"]
    assert missing(f"typical t is **{d['median_t_whole']:.1f}**", f"({d['median_t_first']:.1f} + 0) ÷ 1.41 = {d['median_t_whole']:.1f}",
                   f"| Still alive | {d['alive_second_median']:.1f} | about {one_in(d['alive_second_below_1']).replace('1 in', '1 time in')} |") == []
    assert d["passed_whole"] == pytest.approx(0.9, abs=0.01) and abs(d["median_t_second"]) < 0.05
    assert d["dead_second_below_1"] == pytest.approx(17 / 20, abs=0.01) and d["alive_second_below_2"] > 1 / 3


def test_traps_costs_and_the_market():
    assert N["costs"] == {"before": pytest.approx(5), "after": pytest.approx(-5)} and "t = **5**" in FLAT and "t is **−5**" in FLAT
    assert 6 / (12 / 16 ** 0.5) == 2 and 1 / (1 / 60 ** 0.5) == pytest.approx(7.7, abs=0.05)


# ── the browser's experiments teach what the Python teaches ───────────

needs_node = pytest.mark.skipif(shutil.which("node") is None, reason="Node is needed to run the page's experiments")


def node(expression):
    script = f"const L = require({json.dumps(str(JS))}); console.log(JSON.stringify({expression}));"
    return json.loads(subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True).stdout)


@needs_node
def test_browser_worthless_lines():
    assert node("L.asGood(1, 40000)") == pytest.approx(N["worthless_lines"]["theory"], abs=0.004)


@needs_node
def test_browser_opening_lines_are_as_described():
    """Dice's line ends higher, and both have the scatter and roughly the yearly average the page gives them."""
    dice, real = node("[[L.LINES.dice, 0], [L.LINES.real, L.LINES.made]].map(([s, y]) => L.monthsOf(L.mulberry32(s), y))")
    assert np.prod(1 + np.array(dice)) > np.prod(1 + np.array(real))
    for r in map(np.array, (dice, real)):
        assert len(r) == 120 and r.std(ddof=1) * 12 ** 0.5 == pytest.approx(0.10, abs=0.005)
        assert 0.045 < r.mean() * 12 < 0.065


@needs_node
def test_browser_worthless_trades():
    assert node("L.deadShare(7, 20000, 80, 0.03, null)") == pytest.approx(stats.t.sf(2, 79), abs=0.004)
    assert node("L.deadShare(7, 20000, 80, 0.03, 3)") == pytest.approx(N["fat_tails"]["fat"], abs=0.005)


@needs_node
@pytest.mark.parametrize("n", [5, 20, 80, 320])
def test_browser_averages_shrink_with_the_root(n):
    assert node(f"L.spreadOfAverages(11, {n}, 4000, 0.03)") == pytest.approx(0.03 / n ** 0.5, rel=0.06)


@needs_node
def test_browser_spiral_is_the_square_root():
    assert [np.hypot(*p) for p in node("L.spiral(16)")] == pytest.approx([n ** 0.5 for n in range(17)])


@needs_node
def test_browser_calculator():
    assert node("L.tOf(0.01, 0.02, 9)") == pytest.approx(1.5)
    assert node("[L.tOf(0.006, 0.03, 80), L.tOf(0.003, 0.03, 320)]") == pytest.approx([2 * node("L.tOf(0.003, 0.03, 80)")] * 2)
    assert node("L.tradesFor(0.003, 0.03, 2)") == 400


@needs_node
@pytest.mark.parametrize("carry, read_as", [(0.3, "passed"), (0.3, "monthly"), (0.1, "passed"), (0.0, "passed")])
def test_browser_streaks(carry, read_as):
    share = node(f"L.streakShare(3, 10000, {carry}, {str(read_as == 'monthly').lower()})")
    assert share == pytest.approx(N["streak_grid"][str(carry)][read_as], abs=0.009)


@needs_node
def test_browser_crash_seller_and_thousand_ideas():
    assert node("L.sellerShare(5, 10000)") == pytest.approx(N["crash_seller"]["passed"] / N["crash_seller"]["runs"], abs=0.015)
    assert node("L.BAR") == pytest.approx(sims.OUR_BAR, abs=0.005)
    for level, key in (("2", "two"), ("L.BAR", "bar")):
        assert node(f"L.baseRate(9, 200, {level})") == pytest.approx({k: N["base_rate"][key][k] for k in ("fake", "real")}, abs=1.5)


def test_1_in_44_is_worked_out_on_both_pages():
    """Riccardo, 2026-12-30: a number the pages lean on is explained where it appears, by a count and by its own sum."""
    lv, inside = N["levels"], stats.norm.cdf(2) - stats.norm.cdf(-2)
    count = f"{lv['thrown']['2']:,}"
    said = [f"Luck alone took **{count}** of them", f"{lv['runs']:,} ÷ {count} is about {round(lv['runs'] / lv['thrown']['2'])}.",
            f"around {one_in(stats.t.sf(2, 79))}.", f"About {inside:.2%} of worthless", f"= **{1 - inside:.2%}** further out",
            f"{100 * (1 - inside):.2f} ÷ 2 = **{(1 - inside) / 2:.3%}**", f"100 ÷ {50 * (1 - inside):.3f} is about **{round(2 / (1 - inside))}**",
            f"`=1-NORM.S.DIST(2,TRUE)` gives {stats.norm.sf(2):.5f}"]
    assert [x for x in said if x not in " ".join(PAGE.split())] == []
    assert f"made up {lv['runs']:,} worthless strategies, and {count} of them reached a t of 2, which is about {one_in(lv['thrown']['2'] / lv['runs'])}" in TRAPS


def test_the_other_explanations_are_right():
    flat, nine, crash = " ".join(PAGE.split()), N["nine_worthless"], N["daily_crash"]
    assert f"did it {nine['runs']:,} times. In {nine['within_swing']:,} of them" in flat and f"{nine['t_1_5']:,} reached a t of 1.5" in flat
    assert nine["within_swing"] / nine["runs"] == pytest.approx(2 / 3, abs=0.02) and one_in(nine["t_1_5"] / nine["runs"]) == "1 in 12"
    below = stats.norm.cdf(2)
    assert missing(f"which is {below:.3f}", f"ten times and get {below ** 10:.2f}. In the other {1 - below ** 10:.2f}", f"only {round(below, 3) ** 50:.2f} of the time",
                   f"gives {stats.norm.sf(3.23):.5f}", f"adds up to {1 / 0.7:.2f} times", f"is only {(1 / 0.91) ** 0.5:.2f}.",
                   f"2 ÷ 1.36 = {2 / 1.36:.2f}", f"5% ÷ 6 is {5 / 6:.2f}%, and luck reaches {stats.norm.isf(0.05 / 6):.2f}",
                   f"= {1 / (3 / 200 ** 0.5):.1f}. When you add", f"(3% ÷ √400) = {0.5 / (3 / 20):.1f}.") == []
    assert (1 / 0.7) / (1 / 0.91) ** 0.5 == pytest.approx(1.36, abs=0.005) and round(1.43 / 1.05, 2) == 1.36
    assert (1259 / 1260) ** 1512 == pytest.approx(0.30, abs=0.005)
    assert f"gives {100_000 * stats.norm.sf(1):,.0f} and {100_000 * stats.norm.sf(2):,.0f}" in flat
    assert crash["no_crash"] == pytest.approx(0.30, abs=0.01) and crash["passed"] / crash["no_crash"] == pytest.approx(0.5, abs=0.03)


def test_what_round_one_of_the_reviews_added():
    """Few trades, an idea that only just passes, noisier days, crashes in the record, and halves of an ordinary record."""
    flat, just, noise, g, c = " ".join(PAGE.split()), N["just_passed"], N["crash_noise"], N["crash_grid"][1], N["crash_seller"]
    odds = lambda t, n: 1 / stats.t.sf(t, n - 1)  # noqa: E731
    assert (round(odds(2, 9)), round(odds(4, 9), -2), round(odds(4, 60), -3)) == (25, 500, 11_000)
    assert "a t of 2 about 1 time in 25, not 1 in 44, and a t of 4 about 1 time in 500" in flat
    assert round(1 / (1 - stats.norm.cdf(4) ** 100), -1) == 320 and "a t of 4 about 1 time in 320" in flat
    assert f"you get {0.0198 * 252:.2f}%" in flat
    assert 0.5 < just["worthless"] < 0.6 and round(1 / just["real_reaches_3"]) == 6
    half, ordinary = N["healthy_half"], N["streak_grid"]["0.0"]["monthly"]
    assert missing("about 1 time in 11,000 (`=T.DIST.RT(4,59)`)", "more than half of those are worthless", "gets to 3 about 1 time in 6",
                   f"only {one_in(noise['0.006']['passed'])} passes", f"it is {one_in(noise['0.01']['passed'])},",
                   f"Of the {g['passed'] * 10_000:.0f} that passed there, {g['passed_with_crash']} *had* met",
                   f"the highest t among them was {c['best_t_with_crash']:.1f}", f"makes about {10_000 * 0.97 ** 60:,.0f}, and the {c['quiet'] - 1608} more",
                   f"the same months give {one_in(ordinary)}", f"about {100 * half['below_1']:.0f} times in 100", f"0.5 × √5 = {half['typical']:.1f}",
                   f"1 ÷ √252 = {252 ** -0.5:.2f}", f"0.3% ÷ √1,512 = {0.3 / 1512 ** 0.5:.4f}%") == []
    assert g["years"] == 20 and g["crashes_they_met"] == 1 and stats.norm.sf(1) == pytest.approx(1 / 6, abs=0.01)


def test_traps_the_spy_rule_against_owning_spy():
    review = (ROOT / "docs" / "reviews" / "I-041.md").read_text(encoding="utf-8")
    rows = {name: re.search(rf"^\| {name} \| 2018 on \| \+([\d.]+%).*\| (\d+%) \|$", review, re.M).groups()
            for name in ("Strategy", "Buy and hold", "Buy and hold, same average capital")}
    (rule, used), (held, _), (same, _) = rows.values()
    assert missing(f"it made {rule} a year after costs, while simply owning SPY made {held}", f"just {used} of its money", f"kept that same {used} in SPY all the time, and the rest in cash, you would have made {same}",
                   "t was 2.88") == [] and "t = 2.88" in review


@pytest.mark.parametrize("text, says", [("return\n0.01\n\"\"\n", "line 3"), ("date;return\n1;0.01\n2;0.02\n", "commas"),
                                        ("return,cash\n0.01,0\n0.02,\n", "column 'cash'"), ("return\n0.01\n", "one row")])
def test_my_t_says_what_is_wrong_with_the_file(tmp_path, text, says):
    (tmp_path / "r.csv").write_text(text, encoding="utf-8")
    with pytest.raises(SystemExit, match=says):
        my_t.read(tmp_path / "r.csv")


def test_what_round_two_of_the_reviews_added():
    """Each number the second round put on the pages, worked out again here or read from the published review."""
    flat, luck = " ".join(PAGE.split()), stats.norm.sf
    assert round(10 * (1 - (1 - luck(2)) ** 100)) == 9 and "reaches a t of 2 about 9 times in 10" in flat
    assert round(1 / stats.t.sf(4, 119), -3) == 18_000 and 5 < 100_000 * stats.t.sf(4, 119) < 6 and "gives 1 in 18,000" in flat
    assert round(100_000 * luck(4)) == 3 and N["levels"]["thrown"]["4"] == 6
    assert (HERE / "returns.csv").read_text(encoding="utf-8").split()[-1].startswith("2025-08-29") and "in August 2025" in flat
    assert round(1 / (1 - np.prod([1 - min(0.05 / k, luck(2)) for k in range(1, 7)]))) == 11 and missing("about 1 time in 11, and not 1 time in 20") == []
    assert round(35 / 65 * 100) == 54 and missing("you need to make 54%") == []
    assert missing("About ten of the sixty months") == [] and round(60 * stats.norm.sf(1)) == 10


def test_the_spy_rule_is_told_as_its_review_tells_it():
    review = (ROOT / "docs" / "reviews" / "I-041.md").read_text(encoding="utf-8")
    words = " ".join(review.split())
    for fact in ("Tradeable, on SPY, and narrowly", "| Each dollar put in once | +0.63% | +0.45% | 1.99 |", "edge +0.59%, t = 2.93", "SPY's trades never overlap one another",
                 "No cost is taken off the ordinary hold", "| Strategy | 2018 on | +4.36% | 7.5% | 0.60 |", "| Buy and hold | 2018 on | +13.80% | 19.1% | 0.77 |",
                 "| Buy and hold, same average capital | 2018 on | +2.14% | 2.8% | 0.77 |"):
        assert fact in words, fact
    assert missing("a narrow pass", "makes 0.45% more than an ordinary trade, and t is **1.99**", "Without them t was 2.93", "costs of 0.10% each",
                   "Its Sharpe ratio was 0.60, and SPY's was 0.77", "a scatter of 7.5%, against 2.8% for the 15% in SPY", "15% of 13.80% is only 2.07%") == []


@needs_node
def test_mister_t_on_the_two_opening_lines():
    """Dice scores higher than the real strategy, as section 6 now says, and the slider can take 80 trades to 320."""
    flat = " ".join(PAGE.split())
    dice, real = (np.array(r) for r in node("[[L.LINES.dice, 0], [L.LINES.real, L.LINES.made]].map(([s, y]) => L.monthsOf(L.mulberry32(s), y))"))
    for r, sharpe, t, one in ((real, "0.49", "1.55", 17), (dice, "0.59", "1.87", 33)):
        measured = r.mean() / r.std(ddof=1)
        assert (f"{measured * 12 ** 0.5:.2f}", f"{measured * 120 ** 0.5:.2f}") == (sharpe, t)
        assert f"t = {sharpe} × √10 = **{t}**. Luck gets that far about 1 time in {one}." in flat and round(1 / stats.norm.sf(float(t))) == one
    assert "300, 320, 400" in JS.read_text(encoding="utf-8")
