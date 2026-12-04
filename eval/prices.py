"""USD per 1M tokens (input, output). Source + date in docs/VERIFY.md. Batch = 50% of these."""
PRICES = {
    "claude-fable-5-2": (8.00, 40.00),
    "claude-sonnet-5-5": (2.00, 10.00),
    "claude-haiku-5-5": (0.10, 0.50),
}


def cost(model: str, tin: int, tout: int, batch: bool = False) -> float:
    pi, po = PRICES[model]
    c = (tin * pi + tout * po) / 1e6
    return c * 0.5 if batch else c
