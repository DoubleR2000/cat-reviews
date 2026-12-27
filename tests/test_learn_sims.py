"""Each teaching simulation must find the answer we built into it (learn/sims.py)."""
import importlib.util
import math
import re
from pathlib import Path
from statistics import NormalDist

import pytest

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("sims", ROOT / "learn" / "sims.py")
sims = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(sims)


def test_dead_strategies_clear_t2_about_one_time_in_forty_four():
    assert sims.t_value(runs=4000)["share_t2"] == pytest.approx(0.0228, abs=0.008)


def test_a_rule_picked_on_noise_looks_good_in_sample_and_not_after():
    r = sims.out_of_sample(runs=1000)
    assert r["share_t2_in"] > 0.08 and r["share_t2_out"] == pytest.approx(0.0228, abs=0.015)


def test_random_entries_in_a_rising_market_beat_zero_but_not_the_baseline():
    r = sims.baseline(runs=400)
    assert r["share_t2_vs_zero"] > 0.5 and r["share_t2_vs_baseline"] < 0.06


def test_the_best_of_fifty_dead_ideas_clears_2_often_and_the_bonferroni_bar_one_time_in_twenty():
    r = sims.rising_bar(runs=2000)
    assert r["share_best_t2"] == pytest.approx(1 - 0.9772 ** 50, abs=0.04)
    assert r["share_best_bar"] == pytest.approx(0.05, abs=0.015)


def test_each_dead_idea_at_its_own_bar_lets_luck_through_more_than_one_time_in_twenty():
    known = 1 - math.prod(1 - (1 - NormalDist().cdf(sims.bar.tradeable_t(k))) for k in range(1, 51))
    assert sims.rising_bar(runs=2000)["share_any_own_bar"] == pytest.approx(known, abs=0.03) and known > 0.15


def test_power_matches_its_formula():
    r = sims.power(runs=4000)
    assert r["share_clears"] == pytest.approx(r["formula"], abs=0.02)


def test_overlap_fools_the_plain_t_and_newey_west_mends_most_of_it():
    r = sims.overlap(runs=300)
    assert r["share_naive"] > 0.25 and r["share_nw_long"] < r["share_nw"] < 0.12


def test_worst_fills_cost_about_the_average_bar_range():
    r = sims.worst_fills()
    assert r["edge_close"] == pytest.approx(r["true_edge"], abs=0.002) and r["edge_worst"] < 0


def test_one_lucky_trade_carries_the_profit():
    r = sims.concentration()
    assert r["share_best_1"] > 0.5 and r["t_without_best"] < r["t_all"]


def test_no_profit_has_no_share():
    with pytest.raises(ValueError, match="no profit"):
        sims.concentration(lucky=-0.5)


def test_tools_page_and_its_guide_quote_what_each_try_it_gives():
    flat = lambda *path: re.sub(r"\s+", " ", ROOT.joinpath(*path).read_text(encoding="utf-8"))  # noqa: E731
    page, guide = flat("docs", "learn", "quant", "tools.md"), flat("learn", "README.md")
    tv, oos, base, pw = (sims.t_value(trades=800, days=2500), sims.out_of_sample(rules=50), sims.baseline(drift=0), sims.power(trades=436))
    ov, wf, co = (sims.overlap(hold=1), sims.worst_fills(sd=0.005, gap=0.001, wick=0.001), sims.concentration(lucky=0.10))
    rb, few = sims.rising_bar(ideas=100), sims.rising_bar(trades=20)
    slow, century = sims.baseline(drift=0.0002), sims.overlap(days=25200)
    more = sims.baseline(runs=20000)
    in_ten = lambda share: round(share * 10)  # noqa: E731
    on_page = [f"still about 1 in {round(1 / tv['share_t2'])}", f"still looks gifted in 1 run in {round(1 / slow['share_t2_vs_zero'])}",
               f"settles at 1 in {round(1 / more['share_t2_vs_baseline'])}",
               f"{round(base['share_t2_vs_zero'] * base['runs'])} runs in 2,000", f"lets through 1 batch in {round(1 / few['share_best_bar'])}",
               f"still gives about 1 in {round(1 / century['share_nw'])}, and 79 days gives 1 in {round(1 / century['share_nw_long'])}",
               f"about {in_ten(oos['share_t2_in'])} times in 10", f"1 run in {round(1 / base['share_t2_vs_zero'])}",
               f"about {in_ten(pw['share_clears'])} times in 10", f"about {in_ten(rb['share_best_t2'])} times in 10. The bar rises to {rb['bar']:.2f}",
               f"about 1 batch in {round(1 / rb['share_best_bar'])}", f"honest again, at 1 in {round(1 / ov['share_naive'])}",
               f"move {wf['mean_range']:.2%} a day", f"just: {wf['edge_worst']:+.2%}", f"still {co['share_best_1']:.0%} of the story"]
    in_guide = [f"`share_t2_vs_baseline` {more['share_t2_vs_baseline']:.4f}", f"`share_t2_vs_zero` {slow['share_t2_vs_zero']:.4f}", f"`share_best_bar` {few['share_best_bar']:.3f}",
                f"`share_nw` {century['share_nw']:.3f}, `share_nw_long` {century['share_nw_long']:.3f}",
                f"`share_t2` {tv['share_t2']:.4f}", f"`share_t2_in` {oos['share_t2_in']:.3f}", f"`share_t2_vs_zero` {base['share_t2_vs_zero']:.3f}",
                f"`share_best_t2` {rb['share_best_t2']:.4f}, `bar` {rb['bar']:.2f}, `share_best_bar` {rb['share_best_bar']:.4f}", f"`share_clears` {pw['share_clears']:.3f}", f"`share_naive` {ov['share_naive']:.3f}", f"`edge_worst` {wf['edge_worst']:.4f}, `mean_range` {wf['mean_range']:.4f}",
                f"`share_best_1` {co['share_best_1']:.3f}"]
    assert [x for x in on_page if x not in page] + [x for x in in_guide if x not in guide] == []


def test_the_page_says_how_few_trades_loosen_the_bar():
    """The box in section 4: with 20 or 30 trades, how often luck beats the bell curve's bar, against how often it should."""
    stats = pytest.importorskip("scipy.stats")
    times = {(k, n): stats.t.sf(sims.bar.tradeable_t(k), n - 1) / (0.05 / k) for k in (12, 50) for n in (20, 30)}
    assert 1.4 < times[12, 30] < times[12, 20] < 2.1 and 2 < times[50, 30] < times[50, 20] < 3.1


def test_the_simulations_repeat_exactly():
    assert sims.t_value(runs=200) == sims.t_value(runs=200)
