# Claude chooses the meals

`backend/manager/claude_planner.py` asks Claude for one recipe per meal of the week. `backend/manager/planner.py`
checks each choice, and chooses by itself whatever is missing.

## What happens
1. Code removes every recipe that conflicts with an allergy, diet, kashrut answer or disliked food.
2. Claude gets the remaining recipes: id, name, minutes, ingredients, and calories, protein and cost per serving
   calculated in code. It also gets the meals to plan, the eating style and the liked foods.
3. Claude returns recipe ids only. An id is used if the recipe is allowed, suits the meal and does not repeat too
   often. Code fills the other meals.
4. Code calculates quantities, nutrition, packages and prices, as before. If Claude's week is over the budget ceiling,
   code replaces one meal at a time by a cheaper one. If the week that fits is one the code built, Claude's choices are
   put back one by one where they stay within the ceiling and add no repeats.
5. The accepted choices are saved with the profile, so the week stays the same until an answer changes
   or the user asks for the next week.

Claude is asked only when the user presses "Plan next week" or saves the questionnaire: after a changed answer, or
when the last week was chosen by the code and no meal was swapped. There are at most two attempts of 20 seconds. With no key, an error, a timeout or an
unusable reply, the code chooses, and the app works as it did before.

## Next week
`POST /plan/next` builds a new week from the same answers. The profile keeps the recipe ids of one week back
(`last_week`), and the planner uses them only when every other recipe that fits was already used. Claude is not told about
them: they are left out of its list for a meal that has at least seven others. If the new week is over the budget
ceiling, code tries, in this order, until a week fits:
1. to replace meals by cheaper ones, still without repeats;
2. to let last week's recipes return one at a time, no more than it takes (`brought_back`);
3. to repeat meals within the week, one more at a time (`repeats`);
4. the rule of before (any recipe up to twice), also with last week's recipes.

Steps 1 and 2 also change a few meals at random when they get stuck (always the same random numbers, so the same answers
give the same week). If no week fits, the cheapest one without repeats stays, with at most a third of its meals from last
week, and the app says it is over budget. The chosen week is saved meal by meal (`week`). The screen says how many
meals came back and why.

Never sent: name, email, neighbourhood, body data, budget, allergies, diet or kashrut answer. The list of recipes that
fit can hint at a diet, but it is not linked to a person. The questionnaire tells the user about this.

## Turn it on
1. In the [Claude Console](https://platform.claude.com), add a small prepaid credit, leave automatic reload off, and
   create an API key with **Scope** set to one workspace (Default); a key for the whole organization is refused. Sign-up to the app is open, so the prepaid amount is what limits the cost.
2. In Railway, open environment `dev`, service `backend`, **Variables**, and add `ANTHROPIC_API_KEY`. Never put the
   key in a file of this repository, a message or a screenshot.
3. Save the questionnaire in the app. The weekly plan says when Claude suggested the meals. The backend log has one
   line per request, with tokens and cost and no personal data.

To turn it off, delete the variable. Weeks that were already chosen stay.

## Cost
`claude-haiku-5-5` costs $0.10 per million input tokens and $0.50 per million output tokens (checked 2026-12-27).
The first real week (21 meals, 2026-12-27) used 7,559 input and 3,103 output tokens: $0.0023. That is one measurement,
not an average. To measure cost, speed, the share of choices that pass the rules, and the price of the
basket compared with the code's own week, run from `backend/` with a key set (billed):

```bash
python -m scripts.try_claude_planner 50
```

## Not checked yet
- Whether Claude's weeks cost more than the code's. The team chose on 2026-12-27 to continue without measuring it. The
  code only changes a week that breaks the budget ceiling.
