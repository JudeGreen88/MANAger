# Recipe list (2026-12-27)

Status: **in the app as test data** (`backend/data/recipes.json`): 69 recipes, 56 ingredients.
#61-63 were added and approved on 2026-12-30; #64-71 were approved on 2026-12-27.
Numbers are those of the list the team reviewed. Decisions of 2026-12-27: #11 and #12 removed as
duplicates, #33 (salmon) and the expensive recipes kept (#29, #33, #37, #38 cost more than 12 ILS a portion),
gluten-free breakfasts added (#49-55), non-kosher recipes added (#56-60) and shown only to users who
answer that kashrut is not a factor for them.

## Still to check by a person
1. **Allergen and kashrut tags.** The app filters by the questionnaire answers, but only as well as
   these tags. Claude wrote them; they are not checked against product labels. Watch processed items:
   soy sauce, spice mix, tomato sauce, ready hummus, rice cakes, noodles, tortillas, chickpea flour.
2. **Nutrition values.** Estimates typed in as test data, not from an official source (none chosen yet).
3. **Cooking.** Nobody has cooked the recipes from these amounts and steps.
4. **Product matches** in `docs/product_map.md`, before real prices are connected.

## How the numbers were made
- **Rules, in code:** at most 30 minutes and 8 ingredients. "Diet", "Contains" and "Kosher rule" come from
  the app's filter code. Kosher rule: no meat with dairy, no non-kosher category; product
  certification is not checked. #51 and #55 need at least 2 hours in the fridge on top of the working minutes.
- **Availability:** each ingredient was matched by hand to a product in the 2026-12-27 price file of one
  Talpiot branch per chain (`docs/price_spike.md`). A price in the file does not prove it is on the shelf.
- **ILS:** cost of the amount used in one portion, average of the chains that have the product, without
  promotions, oil, salt or spices. The checkout total is higher because whole packages are bought.

## A. Recipes that were already in the app
| # | Recipe | Meals | Min | Ingredients per person | Diet | Contains | Kosher rule | ILS |
|---|---|---|---|---|---|---|---|---|
| 1 | Milk porridge with peanut butter | breakfast | 10 | 60 g oats, 250 ml milk, 20 g peanut butter | vegetarian | dairy, gluten, nuts | yes | 3.1 |
| 2 | Scrambled eggs on toast | breakfast, dinner | 12 | 2 eggs, 80 g sliced bread, 120 g tomato, 5 ml olive oil, 1 g salt | vegetarian | eggs, gluten | yes | 4.2 |
| 3 | Cottage cheese toast with vegetables | breakfast, dinner | 7 | 90 g sliced bread, 125 g cottage cheese, 120 g cucumber, 120 g tomato | vegetarian | dairy, gluten | yes | 6.2 |
| 4 | Tahini toast with vegetables | breakfast | 7 | 90 g sliced bread, 30 g raw tahini, 100 g cucumber, 100 g tomato | vegan | gluten, sesame | yes | 3.6 |
| 5 | Chickpea and tomato pan | breakfast, lunch, dinner | 15 | 200 g canned chickpeas, 200 g tomato, 60 g onion, 8 ml olive oil, 2 g salt | vegan | none | yes | 8.6 |
| 6 | Tofu scramble | breakfast, dinner | 15 | 150 g tofu, 50 g onion, 120 g tomato, 8 ml olive oil, 2 g salt | vegan | soy | yes | 7.1 |
| 7 | Rice with chickpeas and tahini | lunch, dinner | 30 | 80 g white rice, 150 g canned chickpeas, 25 g raw tahini, 60 g onion, 5 ml olive oil, 2 g salt | vegan | sesame | yes | 6.9 |
| 8 | Tofu and vegetable rice | lunch, dinner | 30 | 80 g white rice, 150 g tofu, 60 g onion, 120 g tomato, 8 ml olive oil, 2 g salt | vegan | soy | yes | 8.1 |
| 9 | Chicken with rice and salad | lunch, dinner | 30 | 150 g chicken breast, 80 g white rice, 100 g cucumber, 100 g tomato, 8 ml olive oil, 2 g salt | meat | none | yes | 8.3 |
| 10 | Chicken and tomato pasta | lunch, dinner | 25 | 90 g pasta, 120 g chicken breast, 200 g tomato, 50 g onion, 8 ml olive oil, 2 g salt | meat | gluten | yes | 7.3 |
| 13 | Chickpea salad | lunch, dinner | 10 | 240 g canned chickpeas, 150 g cucumber, 150 g tomato, 30 g onion, 10 ml olive oil, 2 g salt | vegan | none | yes | 11.0 |
| 14 | Pasta with tomato and cottage cheese | lunch, dinner | 20 | 90 g pasta, 125 g cottage cheese, 200 g tomato, 5 ml olive oil, 2 g salt | vegetarian | dairy, gluten | yes | 5.7 |

## B. Team recipes (branch `refonte-design-reco`)
Translated from French, those of 30 minutes or less. Mozzarella and grated cheese are one item.

| # | Recipe | Meals | Min | Ingredients per person | Diet | Contains | Kosher rule | ILS |
|---|---|---|---|---|---|---|---|---|
| 15 | Shakshuka with pita | breakfast, dinner | 25 | 240 g tomato, 55 g onion, 80 g red pepper, 5 g garlic, 2 eggs, 10 ml olive oil, 3 g spice mix, 1 pita | vegetarian | eggs, gluten | yes | 7.3 |
| 16 | Pasta with tomato sauce and cheese | lunch, dinner | 20 | 120 g pasta, 80 g tomato sauce, 55 g onion, 5 g garlic, 30 g grated mozzarella, 10 ml olive oil | vegetarian | dairy, gluten | yes | 5.4 |
| 17 | Chickpea tabbouleh | lunch, dinner | 20 | 70 g bulgur, 120 g tomato, 150 g cucumber, 25 g parsley, 50 g lemon, 10 ml olive oil, 80 g canned chickpeas | vegan | gluten | yes | 8.6 |
| 18 | Homemade hummus with pita | breakfast, lunch, dinner | 10 | 150 g canned chickpeas, 30 g raw tahini, 50 g lemon, 5 g garlic, 2 pitas, 10 ml olive oil | vegan | gluten, sesame | yes | 9.8 |
| 19 | Zucchini omelette with salad | breakfast, dinner | 15 | 2 eggs, 200 g zucchini, 55 g onion, 10 ml olive oil, 120 g tomato, 150 g cucumber | vegetarian | eggs | yes | 7.4 |
| 20 | Tuna pasta with tomato sauce | lunch, dinner | 17 | 120 g pasta, 80 g canned tuna, 60 g tomato sauce, 5 g garlic, 10 ml olive oil | fish | fish, gluten | yes | 6.0 |
| 21 | Bulgarian cheese salad with pita | lunch, dinner | 10 | 120 g tomato, 150 g cucumber, 80 g red pepper, 60 g bulgarian cheese, 10 ml olive oil, 1 pita | vegetarian | dairy, gluten | yes | 11.0 |
| 22 | Chicken with peppers and rice | lunch, dinner | 30 | 150 g chicken breast, 80 g white rice, 160 g red pepper, 55 g onion, 5 g garlic, 10 ml olive oil | meat | none | yes | 7.9 |
| 23 | Pita with white cheese and vegetables | breakfast, dinner | 5 | 2 pitas, 100 g white cheese 5%, 120 g tomato, 150 g cucumber, 100 g plain yogurt | vegetarian | dairy, gluten | yes | 10.4 |
| 24 | Vegetable and egg fried rice | lunch, dinner | 25 | 80 g white rice, 80 g carrot, 100 g zucchini, 1 egg, 10 ml olive oil, 55 g onion | vegetarian | eggs | yes | 3.8 |
| 25 | Chickpea coconut curry with rice | lunch, dinner | 30 | 100 g canned chickpeas, 80 ml coconut milk or cream, 80 g tomato sauce, 55 g onion, 4 g spice mix, 70 g white rice | vegan | none | yes | 7.0 |
| 26 | Tofu and broccoli noodles | lunch, dinner | 25 | 90 g wheat noodles, 100 g tofu, 90 g broccoli, 80 g carrot, 20 ml soy sauce, 10 ml olive oil | vegan | gluten, soy | yes | 8.5 |
| 27 | Chicken and hummus wrap | lunch, dinner | 20 | 2 tortillas, 120 g chicken breast, 80 g red pepper, 75 g cucumber, 50 g ready hummus, 5 ml olive oil | meat | gluten, sesame | yes | 8.9 |
| 28 | Creamy mushroom pasta | lunch, dinner | 20 | 100 g pasta, 120 g mushrooms, 60 ml cooking cream, 3 g garlic, 10 g parsley, 5 ml olive oil | vegetarian | dairy, gluten | yes | 8.4 |
| 29 | Spinach and Bulgarian cheese omelette | breakfast, dinner | 15 | 3 eggs, 80 g spinach leaves, 40 g bulgarian cheese, 55 g onion, 5 ml olive oil | vegetarian | dairy, eggs | yes | 13.0 |
| 30 | Rice with kidney beans and corn | lunch, dinner | 30 | 80 g white rice, 100 g canned kidney beans, 50 g canned corn, 120 g tomato, 55 g onion, 3 g spice mix | vegan | none | yes | 6.9 |
| 31 | Cheese and corn quesadilla | lunch, dinner | 15 | 2 tortillas, 60 g grated mozzarella, 40 g canned corn, 80 g red pepper | vegetarian | dairy, gluten | yes | 9.4 |
| 32 | Tuna, corn and tomato salad | lunch, dinner | 10 | 80 g canned tuna, 50 g canned corn, 120 g tomato, 75 g cucumber, 10 ml olive oil, 25 g lemon | fish | fish | yes | 7.3 |
| 33 | Salmon with rice and broccoli | lunch, dinner | 25 | 150 g salmon fillet, 70 g white rice, 120 g broccoli, 25 g lemon, 5 ml olive oil | fish | fish | yes | 14.8 |
| 34 | Pita pizza | lunch, dinner | 15 | 2 pitas, 60 g tomato sauce, 60 g grated mozzarella, 20 g olives, 48 g red pepper | vegetarian | dairy, gluten | yes | 10.6 |
| 35 | Hummus and chickpea bowl | lunch, dinner | 10 | 100 g ready hummus, 80 g canned chickpeas, 75 g cucumber, 120 g tomato, 1 pita, 20 g olives, 10 g parsley | vegan | gluten, sesame | yes | 9.3 |
| 36 | Bulgur with vegetables and Bulgarian cheese | lunch, dinner | 25 | 80 g bulgur, 100 g zucchini, 120 g tomato, 50 g bulgarian cheese, 10 ml olive oil, 10 g parsley | vegetarian | dairy, gluten | yes | 8.6 |
| 37 | Tofu and spinach in coconut milk | lunch, dinner | 25 | 120 g tofu, 100 g spinach leaves, 80 ml coconut milk or cream, 70 g white rice, 55 g onion, 4 g spice mix | vegan | soy | yes | 13.6 |
| 38 | Spinach and Bulgarian cheese pasta | lunch, dinner | 17 | 100 g pasta, 100 g spinach leaves, 50 g bulgarian cheese, 3 g garlic, 10 ml olive oil | vegetarian | dairy, gluten | yes | 12.5 |
| 39 | Chickpea and spinach soup | lunch, dinner | 30 | 100 g canned chickpeas, 60 g spinach leaves, 55 g onion, 80 g carrot, 3 g spice mix, 5 ml olive oil | vegan | none | yes | 7.7 |
| 40 | Tuna and egg pita | lunch, dinner | 20 | 2 pitas, 60 g canned tuna, 1 egg, 60 g tomato, 30 g canned corn, 25 g lemon | fish | eggs, fish, gluten | yes | 9.2 |
| 41 | Teriyaki-style chicken bowl | lunch, dinner | 30 | 150 g chicken breast, 70 g white rice, 120 g broccoli, 80 g carrot, 20 ml soy sauce, 10 g honey | meat | gluten, soy | yes | 10.5 |
| 42 | Peanut noodles | lunch, dinner | 20 | 100 g wheat noodles, 30 g peanut butter, 15 ml soy sauce, 75 g cucumber, 80 g carrot | vegan | gluten, nuts, soy | yes | 4.3 |

## C. Breakfasts proposed by Claude
#46 now uses gluten-free oats.

| # | Recipe | Meals | Min | Ingredients per person | Diet | Contains | Kosher rule | ILS |
|---|---|---|---|---|---|---|---|---|
| 43 | Peanut butter and banana toast | breakfast | 5 | 90 g sliced bread, 30 g peanut butter, 100 g banana | vegan | gluten, nuts | yes | 2.6 |
| 44 | Banana and tahini oats (no milk) | breakfast | 10 | 60 g oats, 120 g banana, 20 g raw tahini, 1 g salt | vegan | gluten, sesame | yes | 2.2 |
| 45 | Yogurt with oats and banana | breakfast | 10 | 200 g plain yogurt, 40 g oats, 100 g banana | vegetarian | dairy, gluten | yes | 5.0 |
| 46 | Banana oat pancakes | breakfast | 20 | 2 eggs, 120 g banana, 40 g gluten-free oats, 5 ml olive oil, 1 g spice mix | vegetarian | eggs | yes | 4.9 |
| 47 | Coconut rice porridge with banana | breakfast | 30 | 60 g white rice, 100 ml coconut milk or cream, 100 g banana, 1 g salt | vegan | none | yes | 3.5 |
| 48 | Boiled eggs with vegetables and tahini | breakfast, dinner | 15 | 2 eggs, 120 g cucumber, 120 g tomato, 25 g raw tahini, 25 g lemon, 1 g salt | vegetarian | eggs, sesame | yes | 5.6 |

## D. Gluten-free breakfasts
#49-52 are the team's ideas. The team's feta and spinach scramble is #29 and its banana pancakes are #46.
#53-55 were added by Claude.

| # | Recipe | Meals | Min | Ingredients per person | Diet | Contains | Kosher rule | ILS |
|---|---|---|---|---|---|---|---|---|
| 49 | Egg and cheese muffins | breakfast, dinner | 30 | 2 eggs, 25 g cottage cheese, 25 g grated mozzarella, 40 g canned corn, 1 g salt | vegetarian | dairy, eggs | yes | 6.3 |
| 50 | Chickpea flour omelette with vegetables | breakfast, dinner | 15 | 60 g chickpea flour, 100 g zucchini, 10 g parsley, 5 ml olive oil, 1 g salt, 1 g spice mix | vegan | none | yes | 4.0 |
| 51 | Chia pudding with yogurt and banana (make ahead) | breakfast | 5 | 30 g chia seeds, 240 ml milk, 150 g plain yogurt, 8 g date syrup (silan), 80 g banana | vegetarian | dairy | yes | 6.9 |
| 52 | Yogurt with pan-toasted nuts and seeds | breakfast | 10 | 200 g plain yogurt, 25 g walnuts, 10 g sunflower seeds, 8 g ground coconut, 8 g date syrup (silan), 1 g spice mix | vegetarian | dairy, nuts | yes | 6.5 |
| 53 | Rice cakes with hummus and vegetables | breakfast | 5 | 40 g rice cakes, 80 g ready hummus, 100 g cucumber, 100 g tomato | vegan | sesame | yes | 5.4 |
| 54 | Rice cakes with peanut butter and banana | breakfast | 5 | 40 g rice cakes, 30 g peanut butter, 100 g banana | vegan | nuts | yes | 3.9 |
| 55 | Coconut chia pudding with banana (make ahead) | breakfast | 5 | 30 g chia seeds, 100 ml coconut milk or cream, 100 g banana, 8 g date syrup (silan) | vegan | none | yes | 4.5 |

- **#49:** Heat the oven to 180 degrees. Mix everything, pour into a greased muffin tin and bake for about 20 minutes, until golden. Makes about 3 muffins. They keep for the next morning.
- **#50:** Mix the flour with the same volume of water until smooth. Grate and squeeze the zucchini, chop the parsley and mix them in with the seasoning. Fry in the oil in a non-stick pan for about 3 minutes on each side.
- **#51:** Mix the chia, milk and date syrup in a jar and chill for at least 2 hours or overnight. Top with the yogurt and sliced banana.
- **#52:** Toast the chopped walnuts, seeds and coconut with the date syrup and cinnamon in a dry pan for 2 to 3 minutes. Cool for a minute and sprinkle over the yogurt.
- **#53:** Spread the hummus on the rice cakes and top with sliced cucumber and tomato.
- **#54:** Spread the peanut butter on the rice cakes and top with sliced banana.
- **#55:** Mix the chia, coconut milk and date syrup with half a glass of water in a jar. Chill for at least 2 hours or overnight and top with sliced banana.

## E. Not kosher (only when kashrut is not a factor)
Meat with dairy. No pork or seafood: none was found in the three branch files.

| # | Recipe | Meals | Min | Ingredients per person | Diet | Contains | Kosher rule | ILS |
|---|---|---|---|---|---|---|---|---|
| 56 | Creamy chicken and mushroom pasta | lunch, dinner | 25 | 90 g pasta, 120 g chicken breast, 80 g mushrooms, 60 ml cooking cream, 5 g garlic, 5 ml olive oil, 1 g salt | meat | dairy, gluten | no | 10.3 |
| 57 | Chicken and cheese quesadilla | lunch, dinner | 20 | 2 tortillas, 100 g chicken breast, 40 g grated mozzarella, 80 g red pepper, 5 ml olive oil | meat | dairy, gluten | no | 10.1 |
| 58 | Cheeseburger in a pita | lunch, dinner | 20 | 1 pita, 130 g ground beef, 25 g grated mozzarella, 80 g tomato, 30 g onion, 1 g salt, 1 g spice mix | meat | dairy, gluten | no | 11.4 |
| 59 | Pasta bolognese with cheese | lunch, dinner | 30 | 90 g pasta, 100 g ground beef, 100 g tomato sauce, 55 g onion, 5 g garlic, 20 g grated mozzarella, 1 g spice mix | meat | dairy, gluten | no | 9.5 |
| 60 | Yogurt chicken with rice and cucumber | lunch, dinner | 30 | 150 g chicken breast, 100 g plain yogurt, 70 g white rice, 100 g cucumber, 25 g lemon, 5 g garlic, 5 ml olive oil, 3 g spice mix | meat | dairy | no | 9.5 |

- **#56:** Cook the pasta as the package says. Fry the diced chicken in the oil until cooked through, add the sliced mushrooms for 5 minutes and the garlic for 1 minute. Add the cream, simmer for 3 minutes and mix with the drained pasta.
- **#57:** Cut the chicken and pepper into small pieces and fry in the oil until the chicken is cooked through. Put them on a tortilla with the cheese, close with a second tortilla and cook in a dry pan for 2 minutes on each side.
- **#58:** Shape the beef into a flat patty, season it and fry in a non-stick pan until cooked through. Sprinkle the cheese on top for the last minute. Serve in the pita with sliced tomato and onion.
- **#59:** Brown the beef with the chopped onion and garlic in a non-stick pan. Add the tomato sauce and spices and simmer for 15 minutes. Cook the pasta as the package says, mix and sprinkle the cheese on top.
- **#60:** Cook the rice, covered, for 15 minutes. Fry the diced chicken in the oil with the spices until cooked through. Mix the yogurt with the lemon juice, crushed garlic and diced cucumber and serve on the chicken and rice.

## F. Ground beef without dairy (added and approved 2026-12-30)
Until then the only ground beef recipes had cheese, so users who keep kashrut had none.

| # | Recipe | Meals | Min | Ingredients per person | Diet | Contains | Kosher rule | ILS |
|---|---|---|---|---|---|---|---|---|
| 61 | Pasta bolognese | lunch, dinner | 30 | 90 g pasta, 100 g ground beef, 100 g tomato sauce, 55 g onion, 5 g garlic, 1 g spice mix | meat | gluten | yes | 7.8 |
| 62 | Rice with ground beef and vegetables | lunch, dinner | 30 | 80 g white rice, 100 g ground beef, 80 g carrot, 100 g zucchini, 55 g onion, 1 g spice mix, 1 g salt | meat | none | yes | 7.7 |
| 63 | Beef patties in a pita with tahini | lunch, dinner | 20 | 1 pita, 120 g ground beef, 80 g tomato, 75 g cucumber, 30 g onion, 15 g tahini, 10 g lemon, 1 g spice mix | meat | gluten, sesame | yes | 10.0 |

## G. Vegan and gluten-free, added after the first list
Approved by the team and added on 2026-12-27. Eight vegan and gluten-free recipes, for the users with the fewest choices. They use only ingredients that are already
in the catalogue and have a price in all three Talpiot branches. Written by Claude; nobody has cooked them. Same rules
and calculations as above.

| # | Recipe | Meals | Min | Ingredients per person | Diet | Contains | Kosher rule | ILS |
|---|---|---|---|---|---|---|---|---|
| 64 | Rice cakes with tahini, banana and date syrup | breakfast | 5 | 40 g rice cakes, 20 g raw tahini, 100 g banana, 10 g date syrup (silan) | vegan | sesame | yes | 4.2 |
| 65 | Rice cakes with crushed chickpeas and tomato | breakfast, dinner | 10 | 40 g rice cakes, 115 g canned chickpeas, 100 g tomato, 15 g lemon, 5 ml olive oil, 1 g spice mix | vegan | none | yes | 7.4 |
| 66 | Kidney bean, corn and pepper salad | lunch, dinner | 10 | 230 g canned kidney beans, 80 g canned corn, 120 g red pepper, 30 g onion, 20 g lemon, 10 ml olive oil, 1 g salt | vegan | none | yes | 11.6 |
| 67 | Chickpeas and broccoli with garlic and lemon on rice | lunch, dinner | 25 | 70 g white rice, 150 g canned chickpeas, 150 g broccoli, 5 g garlic, 20 g lemon, 8 ml olive oil, 1 g salt | vegan | none | yes | 9.6 |
| 68 | Tofu in sweet tomato sauce on rice | lunch, dinner | 30 | 70 g white rice, 150 g tofu, 120 g red pepper, 80 g carrot, 80 g tomato sauce, 10 g date syrup (silan), 5 g garlic, 8 ml olive oil | vegan | soy | yes | 9.8 |
| 69 | Vegetable rice with peanut sauce | lunch, dinner | 25 | 75 g white rice, 80 g carrot, 120 g zucchini, 80 g red pepper, 35 g peanut butter, 15 g lemon, 5 g garlic, 5 ml olive oil | vegan | nuts | yes | 4.6 |
| 70 | One-pot tomato rice with chickpeas and olives | lunch, dinner | 30 | 75 g white rice, 120 g tomato sauce, 120 g zucchini, 115 g canned chickpeas, 25 g olives, 55 g onion, 5 g garlic, 2 g spice mix | vegan | none | yes | 9.1 |
| 71 | Thick bean and carrot soup | lunch, dinner | 30 | 150 g canned kidney beans, 150 g tomato sauce, 100 g carrot, 40 g white rice, 55 g onion, 5 g garlic, 5 ml olive oil, 2 g spice mix | vegan | none | yes | 8.7 |

- **#64:** Spread the tahini on the rice cakes, top with sliced banana and pour the date syrup over.
- **#65:** Drain the chickpeas and crush them with a fork with the lemon juice, oil and spices. Spread on the rice cakes and top with sliced tomato.
- **#66:** Drain and rinse the beans and corn. Dice the pepper and onion and mix everything with the lemon juice, oil and salt.
- **#67:** Cook the rice, covered, for 15 minutes. Fry the broccoli in small florets in the oil for 8 minutes with a little water. Add the garlic and drained chickpeas for 4 minutes, then the lemon juice and salt. Serve on the rice.
- **#68:** Cook the rice, covered, for 15 minutes. Fry the diced tofu in the oil until golden, about 8 minutes. Add the sliced pepper and carrot for 6 minutes, then the garlic, tomato sauce and date syrup, and simmer for 5 minutes. Serve on the rice.
- **#69:** Cook the rice, covered, for 15 minutes. Fry the carrot, zucchini and pepper in thin strips in the oil for 8 minutes, with the garlic for the last minute. Mix the peanut butter, lemon juice and 3 tablespoons of hot water, and stir into the vegetables and rice.
- **#70:** Cook the chopped onion, zucchini and garlic in a non-stick pot for 5 minutes. Add the rice, tomato sauce, spices and 200 ml of water, cover and cook on low heat for 18 minutes. Add the drained chickpeas and olives for the last 3 minutes.
- **#71:** Fry the chopped onion and grated carrot in the oil for 5 minutes. Add the garlic, spices, tomato sauce, rice and 400 ml of water, cover and simmer for 18 minutes. Add the drained beans for the last 5 minutes.

**Effect**, measured on 2026-12-27, before the beef recipes and the "Varied weeks" rule; code's own plan, three meals a day: meals of the second week that were also in the first, and the cheapest
Talpiot basket of the second week.

| User | Before | With the eight |
|---|---|---|
| No gluten | 1 of 21, 322 ILS | 0 of 21, 233 ILS |
| Vegan | 2 of 21, 250 ILS | 0 of 21, 262 ILS |
| Vegetarian and no gluten | 8 of 21, 306 ILS | 0 of 21, 232 ILS |
| Vegan and no gluten | 17 of 21, 264 ILS | 2 of 21, 250 ILS |
| Keeps kashrut, no other limit | 0 of 21, 205 ILS | 0 of 21, 249 ILS |

The last row costs more because the planner counts new ingredients, not shekels. The budget ceiling still holds.

## Variety
Counted on 2026-12-30, with all 69 recipes.
Number of recipes for breakfast / lunch / dinner. All rows but the first also keep kashrut.

| User | Recipes |
|---|---|
| Kashrut not a factor | 26 / 45 / 56 |
| Keeps kashrut | 26 / 40 / 51 |
| Vegetarian | 26 / 28 / 39 |
| Vegan | 13 / 19 / 22 |
| No gluten | 16 / 20 / 27 |
| No dairy | 18 / 32 / 39 |
| No nuts | 22 / 38 / 49 |
| No eggs | 19 / 38 / 43 |
| No soy | 25 / 34 / 44 |
| No fish | 26 / 36 / 47 |
| No sesame | 20 / 35 / 45 |
| Vegan and no gluten | 9 / 14 / 17 |
| No gluten and no dairy | 12 / 20 / 25 |

## Ingredients
The product of each chain, its package and what still needs a decision are in `docs/product_map.md`.
Three have no product in the Osher Ad branch file: gluten-free oats, chickpea flour and chia. A basket with
one of them shows it as "price unknown" and leaves it out of every total (rule 6).
