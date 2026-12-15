"""I-064 gold turn: the futures window is held in a main-cycle contract, never a thin serial month."""
import importlib.util
from datetime import date
from pathlib import Path

REPL = Path(__file__).resolve().parents[1] / "replications"


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


cycle = _load("gold_cycle", REPL / "gold_turn" / "cycle.py")
rules = _load("santa_rules_for_gold", REPL / "santa_rally" / "rules.py")

# Every month listed, as Barchart lists platinum and palladium in recent years
ALL_2026 = [date(2026, m, 1) for m in range(1, 13)]


def test_platinum_window_held_in_april_not_february():
    exit_ = date(2026, 1, 5)
    assert rules.contract_for(exit_, ALL_2026) == date(2026, 2, 1)          # the any-month rule takes the serial
    assert rules.contract_for(exit_, cycle.main_cycle(ALL_2026, "PL")) == date(2026, 4, 1)


def test_palladium_window_held_in_march():
    assert rules.contract_for(date(2026, 1, 5), cycle.main_cycle(ALL_2026, "PA")) == date(2026, 3, 1)


def test_main_cycle_keeps_only_listed_cycle_months():
    assert [m.month for m in cycle.main_cycle(ALL_2026, "PL")] == [1, 4, 7, 10]
    assert [m.month for m in cycle.main_cycle(ALL_2026, "PA")] == [3, 6, 9, 12]
