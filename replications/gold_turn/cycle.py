"""Main-cycle delivery months: the liquid contracts of each futures root (PLAN.md, data rules)."""

MONTH_CODES = "FGHJKMNQUVXZ"
MAIN_CYCLE = {"PL": "FJNV", "PA": "HMUZ"}       # platinum Jan/Apr/Jul/Oct; palladium Mar/Jun/Sep/Dec


def main_cycle(delivery_months, root):
    """The delivery months (first-of-month dates) that belong to the root's main cycle."""
    codes = MAIN_CYCLE[root]
    return [m for m in delivery_months if MONTH_CODES[m.month - 1] in codes]
