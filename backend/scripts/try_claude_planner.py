"""Ask Claude for weeks for made-up profiles, and report how good, fast and expensive they are.

    ANTHROPIC_API_KEY must be set. From backend/:
    python -m scripts.try_claude_planner 50

Every run is billed. Nothing is saved, and the profiles are test data.
"""
from __future__ import annotations

import itertools
import statistics
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace

import api
from manager import claude_planner
from manager.catalogue import load_catalogue
from manager.neon_services import load_env
from manager.planner import DAYS, slot, weekly_plan
from manager.recipes import load_recipes

AT_ONCE = 5  # requests in parallel


def profiles():
    """Different meals, diets, kashrut answers and eating styles, again and again."""
    meals = (("breakfast", "lunch", "dinner"), ("dinner",), ("lunch", "dinner"))
    answers = itertools.product(meals, ("none", "vegetarian", "vegan"), ("keep", "not_a_factor"), ("healthy", "relaxed"))
    for chosen, diet, kashrut, style in itertools.cycle(answers):
        yield replace(api.DEMO_PROFILE, meals=chosen, diet=diet, kashrut=kashrut, style=style)


def main(count: int) -> None:
    load_env()
    catalogue = load_catalogue()
    recipes = load_recipes(catalogue)

    def ask(profile):
        start = time.monotonic()
        answer = claude_planner.ask(recipes, catalogue, profile, api._serving_costs(recipes, profile))
        return profile, answer, time.monotonic() - start

    with ThreadPoolExecutor(AT_ONCE) as pool:
        results = list(pool.map(ask, itertools.islice(profiles(), count)))
    seconds, dollars, used, asked, price_change, failed = [r[2] for r in results], [], 0, 0, [], 0
    for profile, answer, _ in results:
        if not answer.choices:
            failed += 1
            continue
        dollars.append(answer.usd)
        week, own = weekly_plan(recipes, catalogue, profile, answer.choices), weekly_plan(recipes, catalogue, profile)
        planned = {slot(n, m): r.id for n, day in zip(DAYS, week) for m, r in day.items() if r}
        asked += len(planned)
        used += sum(answer.choices.get(k) == r for k, r in planned.items())
        cost = [min(api._basket(w, profile, catalogue).totals.values()) for w in (week, own)]
        price_change.append(100 * (cost[0] / cost[1] - 1))
    print(f"{count} weeks, {failed} without a usable reply")
    print(f"seconds: median {statistics.median(seconds):.1f}, longest {max(seconds):.1f}")
    if dollars:
        print(f"cost per week: ${statistics.mean(dollars):.5f} on average, ${max(dollars):.5f} at most")
        print(f"choices that passed every rule: {used} of {asked}")
        print(f"basket compared with the code's week: {statistics.mean(price_change):+.0f}% on average")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 3)
