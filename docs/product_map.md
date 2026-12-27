# Ingredient to product map (2026-12-27)

Status: **all matches approved by the team on 2026-12-27. The app uses these package sizes and the
real prices of these products** in the three Talpiot branches (`backend/data/branch_prices.json`). The data is `backend/data/product_map.csv`; the codes are also in `backend/data/catalogue.csv`.

53 ingredients can be on the shopping list; oil, salt and spices cannot, so they are not mapped.
50 of 53 have a product in all three branches (94%). Branches: Talpiot, one per chain (`docs/price_spike.md`).

## How products were chosen
1. The same barcode in all three chains when there is one at a normal price.
2. Otherwise the closest regular product in each chain, usually the cheapest.
3. Sold in the 14 days before the file date. A product that has not sold for longer is probably not on the
   shelf. This replaced 21 products of the first candidate list, for example pitas last sold in October.
4. "Package" is the amount you can use: drained weight for cans.

Prices below are the shelf prices in the files of 2026-12-27, without promotions, for checking the match only.

## How the app uses it
- Each chain rounds up to its own package, so the same week can be 2 packs of 12 eggs in one chain and 1 pack
  of 18 in another. A chain's total is what you would pay at its till for the same meals.
- Products sold by weight are not rounded: the list shows "about 850 g" and the price is for that weight.
  A packed tray of chicken will not match the weight exactly.
- Cans show the drained weight, which is smaller than the weight printed in large on some labels.
- A chain with no product shows "no matching product", and the item is left out of every total (rule 6).
- The screen shows each chain's branch and the date of its price file, and warns when a file is over 7 days old.

## Refreshing the prices
From `backend/` (setup is at the top of `scripts/fetch_branch_prices.py`):

```bash
../.venv-prices/bin/python -m scripts.update_branch_prices
```

It takes about 10 seconds and rewrites `data/branch_prices.json`. Commit and deploy that file: the server reads
it and does not download anything itself. **Nothing refreshes it automatically yet**, so it must be run at least
once a week.
- If a chain's file is missing, over 7 days old or incomplete (under 80% of its products), the chain keeps its
  last valid prices and their date.
- If a product is gone, or its size or by-weight flag changed, it becomes "price unknown" until a person fixes the map.
- Lines marked CHECK are for a person. On 2026-12-27 there was one: chickpea flour at Rami Levy was last sold on
  2026-12-04, and there is no other.

## Known differences, approved
1. **Tuna:** Shufersal is another brand and can size than the other two.
2. **Tomato sauce** is mapped to crushed tomatoes (800 g). The first list had a concentrate, which does not
   fit the amounts in the recipes. Rami Levy lists 600 g for the same barcode, the other two 800 g.
3. **Eggs at Osher Ad:** only packs of 18 were sold recently, so that chain's basket pays for more eggs.
4. **Walnuts and sunflower seeds at Osher Ad** are sold loose by weight; the other two sell bags.
5. **Ground beef at Osher Ad** is a 1.2 kg pack; the other two are 500 g. The kind of beef also differs.
6. **Chicken and salmon** are each chain's own cut and supplier. Fresh chicken breast, frozen salmon fillet.
7. **Parsley** has no weight in the files; 50 g a bunch is an assumption.
8. **Allergens and kashrut** of these exact products were not checked. The files do not contain them: read the labels.

## Before other branches are added
- The map was checked for one branch per chain. Another branch may not carry the same products or codes,
  especially produce, meat and house brands.

## Same barcode in all three (24)
| Ingredient | Hebrew | Barcode | Name at Shufersal | Shufersal | Rami Levy | Osher Ad | Note |
|---|---|---|---|---|---|---|---|
| Garlic | שום | 7290000000411 | שום יבש | 5.90 · 190 g | 2.90 · 190 g | 4.90 · 190 g | Pack of 4 heads; 190 g is from the Shufersal file, the others give no weight |
| White rice | אורז לבן | 7290000211442 | אורז פרסי קלאסי 1קג סוגת | 11.90 · 1000 g | 10.90 · 1000 g | 11.70 · 1000 g |  |
| Pasta | פסטה | 7290000060248 | פסטה תלתלים 500 גרם אסם | 6.50 · 500 g | 4.90 · 500 g | 4.90 · 500 g |  |
| Wheat noodles | אטריות | 7290000060163 | אטריות דקות 400 גרם | 7.90 · 400 g | 5.80 · 400 g | 5.80 · 400 g |  |
| Sliced bread | לחם פרוס | 7290018500361 | לחם אחיד פרוס 900 גרם | 10.05 · 900 g | 8.30 · 900 g | 8.30 · 900 g |  |
| Pita | פיתה | 7290018540329 | פיתה פיתה 8*110ג אנגל | 14.90 · 8 units | 13.90 · 8 units | 13.90 · 8 units | 8 pitas of 100-110 g |
| Wheat tortilla | טורטייה | 8697826469092 | טורטייה מקמח חיטה 450גרם | 12.50 · 10 units | 11.90 · 10 units | 11.90 · 10 units | 10 tortillas of 45 g |
| Canned chickpeas | חומוס שימורים | 7290112357113 | גרגרי חומוס 380 גרם | 8.90 · 230 g | 6.90 · 230 g | 6.90 · 230 g | Drained weight; Shufersal and Osher Ad list the full weight |
| Canned kidney beans | שעועית אדומה | 7290112357106 | שעועית אדומה 380 גרם | 8.90 · 230 g | 6.90 · 230 g | 6.90 · 230 g | Drained weight; Shufersal and Osher Ad list the full weight |
| Canned corn | תירס | 7290000208329 | גרעיני תירס מתוק יכין550 | 10.00 · 335 g | 8.90 · 335 g | 8.90 · 335 g | Drained weight; Shufersal and Osher Ad list the full weight |
| Tomato sauce | רוטב עגבניות | 7290000208022 | עגבניות מרוסקות800ג יכין | 10.90 · 800 g | 9.90 · 800 g | 9.90 · 800 g | Crushed tomatoes, not concentrate; Rami Levy lists 600 g for the same barcode |
| Olives | זיתים | 7290113192324 | זיתים ירוקים בינוני 560ג | 12.90 · 340 g | 9.30 · 340 g | 9.90 · 340 g | Drained weight; Shufersal and Osher Ad list the full weight |
| Milk | חלב | 7290004131074 | חלב בקרטון 3% שומן 1 ל | 7.35 · 1000 ml | 7.20 · 1000 ml | 7.20 · 1000 ml |  |
| Cottage cheese | גבינת קוטג' | 7290004127329 | קוטג 5% 250 גרם בעלז | 6.10 · 250 g | 5.90 · 250 g | 5.90 · 250 g |  |
| White cheese 5% | גבינה לבנה | 7290000048185 | גבינה לבנה 5% שומן 250 ג | 5.87 · 250 g | 5.80 · 250 g | 5.80 · 250 g |  |
| Plain yogurt | יוגורט | 7290000057149 | יוגורט ביו 3% 200ג תנובה | 3.90 · 200 g | 3.60 · 200 g | 3.60 · 200 g |  |
| Grated mozzarella | מוצרלה מגורדת | 7290000554600 | גבי.מוצרלה מגורדת22% 300 | 28.90 · 300 g | 27.30 · 300 g | 22.90 · 300 g |  |
| Bulgarian cheese | גבינה בולגרית | 7290002107798 | בולגרית מעודנת 5% 250 גר | 25.90 · 250 g | 24.70 · 250 g | 24.70 · 250 g |  |
| Cooking cream | שמנת לבישול | 7290105362339 | שמנת לבישול 15% 250 מ"ל | 8.60 · 250 ml | 8.00 · 250 ml | 8.00 · 250 ml |  |
| Tofu | טופו | 7290003726615 | טופו קשה טבעי300 ויילר | 12.90 · 300 g | 10.90 · 300 g | 10.90 · 300 g |  |
| Ready hummus | חומוס מוכן | 7290106576537 | חומוס מסעדה צבר 700גרם | 11.90 · 700 g | 10.80 · 700 g | 7.90 · 700 g |  |
| Peanut butter | חמאת בוטנים | 7290113197169 | חמאת בוטנים טבעית 510גרם | 15.90 · 510 g | 13.90 · 510 g | 13.90 · 510 g |  |
| Soy sauce | רוטב סויה | 7290116534244 | רוטב סויה סגנון סיני300מ | 13.90 · 300 ml | 11.90 · 300 ml | 11.90 · 300 ml | 300 ml; Rami Levy lists 370 for the same barcode, probably grams |
| Rice cakes | פריכיות אורז | 7290000068343 | פריכונים מאורז מלא 140גר | 9.90 · 140 g | 6.90 · 140 g | 6.90 · 140 g |  |

## Similar products (16)
| Ingredient | Hebrew | Shufersal | Rami Levy | Osher Ad | Note |
|---|---|---|---|---|---|
| Parsley | פטרוזיליה | 7290016334579 פטרוזיליה ארוזה (ק)<br>3.90 · 50 g | 7290122182002 פטרוזיליה רמי לוי<br>4.90 · 50 g | 7290016334579 פטרוזיליה בוסתן<br>4.90 · 50 g | One bunch or bag; 50 g is an assumption, the files give no weight |
| Mushrooms | פטריות שמפיניון | 7290013215925 צמד פטריות שמפניון 600 ג<br>21.90 · 600 g | 7290013215925 דואט פטריות שמפניון<br>21.90 · 600 g | 7290020174918 צמד פטריות שמפיניון<br>21.90 · 600 g |  |
| Spinach leaves | עלי תרד | 7296073320395 עלי תרד בייבי 200 גר (ק)<br>11.90 · 200 g | 7290106723689 עלי תרד בייבי 200 גר<br>11.90 · 200 g | 7290003996742 עלי תרד שטופים 200 ג<br>13.90 · 200 g |  |
| Broccoli | ברוקולי קפוא | 7296073692621 ברוקולי מוקפא 800 גרם<br>17.90 · 800 g | 7290018564172 ברוקולי 800גר רמי לו<br>13.90 · 800 g | 7290019981855 פרחי ברוקולי קפואים<br>14.90 · 600 g |  |
| Bulgur | בורגול | 7290100700419 בורגול 1 ק"ג סוגת<br>9.90 · 1000 g | 7290020238283 בורגול 1 ק"ג רמי לוי<br>7.90 · 1000 g | 835811000150 בורגול הנמל 1.2 ק"ג<br>9.90 · 1200 g |  |
| Oats | שיבולת שועל | 7296073732426 קוואקר דק 500ג MONRO<br>7.90 · 500 g | 7290119670819 שיבולת שועל עבה 500<br>4.60 · 500 g | 7290015347952 שיבולת שועל עבה אינד<br>6.90 · 750 g |  |
| Coconut milk or cream | קרם קוקוס | 7290122590685 קרם קוקוס שקדיה 400 מ"ל<br>6.90 · 400 ml | 7290015603546 שימורי קרם קוקוס 400<br>8.40 · 400 ml | 7290015603546 קרם קוקוס 17-19% מזר<br>8.50 · 400 ml | Coconut cream; Shufersal is another brand |
| Canned tuna | טונה בקופסה | 7290015039338 טונה במי מלח4*160ג<br>23.90 · 448 g | 7290002603016 טונה ויליגר 392 גרם<br>17.90 · 392 g | 7290002603016 טונה במים ויליגר 4*1<br>17.90 · 392 g | 4 cans in water, drained weight. Shufersal is another brand and can size; its drained weight is from the Rami Levy file |
| Eggs | ביצים | 7290001201589 12 ביצי משק טריות L לסר<br>14.54 · 12 units | 742259241901 ביצים 12 יח גדול L<br>14.50 · 12 units | 7290011778422 ביצים 18 יח' גדול מן<br>21.70 · 18 units | Eggs, size L; no regular 12-pack was sold recently at Osher Ad |
| Tahini | טחינה | 7296073734345 טחינה גולמית 500ג המערה<br>14.90 · 500 g | 7290020030290 טחינה גולמית 500 גרם<br>9.90 · 500 g | 7290104066566 טחינה אחלה 500 גרם<br>14.90 · 500 g |  |
| Honey | דבש | 7296073179863 דבש טבעי לחיץ 250 גרם<br>15.90 · 250 g | 7290015834483 דבש לחיץ רמי לוי 250<br>13.10 · 250 g | 7290012359613 דבש לחיץ מן הטבע עמק<br>19.90 · 500 g |  |
| Date syrup (silan) | סילאן | 7290113190863 סילאן שקדיה 100% טבעי385<br>14.90 · 385 g | 7290122591224 סילאן טבעי לחיץ 400<br>11.90 · 400 g | 7290113190863 סילאן טבעי לחיץ שקדי<br>11.90 · 385 g |  |
| Walnuts | אגוזי מלך | 7296073705895 אגוזי מלך קלופים 200 גרם<br>15.90 · 200 g | 7290018566206 אגוז מלך קלופים 150<br>12.50 · 150 g | 7290001970485 אגוז מלך רבעים שקיל<br>49.00 · per kg |  |
| Sunflower seeds | גרעיני חמנייה קלופים | 7296073706304 חמניות קלופות 250 גרם<br>11.90 · 250 g | 7290018566336 גרעיני *חמניה קלוף 2<br>5.10 · 200 g | 7290009068955 גרעין חמניה קלוף טבע<br>39.00 · per kg |  |
| Ground coconut | קוקוס טחון | 7290002319061 קוקוס טחון 100 גרם<br>5.90 · 100 g | 7290119670420 קוקוס טחון 120גר רמי<br>4.80 · 120 g | 7290015347068 קוקוס מיה 250 גרם<br>9.90 · 250 g |  |
| Ground beef | בשר בקר טחון | 7296073747574 בשר בקר טחון קפוא500 נתח<br>28.90 · 500 g | 7290119951291 טחון בקר אנגוס 500 ג<br>28.20 · 500 g | 7290008761925 בקר טחון עטרה 1.2 ק"<br>44.90 · 1200 g |  |

## Sold by weight in all three (10)
| Ingredient | Hebrew | Shufersal | Rami Levy | Osher Ad |
|---|---|---|---|---|
| Tomato | עגבנייה | 7290000000022 עגבניה<br>8.90 · per kg | 7290000000100 עגבניה<br>7.90 · per kg | 7290009000122 עגבניה<br>8.90 · per kg |
| Cucumber | מלפפון | 7290000000046 מלפפון<br>11.90 · per kg | 7290000000101 מלפפון<br>9.90 · per kg | 7290009000207 מלפפון<br>10.90 · per kg |
| Onion | בצל | 7290000000480 בצל יבש<br>5.90 · per kg | 7290000000108 בצל יבש<br>4.90 · per kg | 7290009000900 בצל<br>6.90 · per kg |
| Red pepper | פלפל אדום | 7290000000091 פלפל אדום<br>7.90 · per kg | 7290000000104 פלפל אדום<br>6.90 · per kg | 7290009001501 פלפל אדום<br>6.90 · per kg |
| Carrot | גזר | 7290011128005 גזר ארוז<br>4.90 · per kg | 7290000000102 גזר ארוז<br>3.90 · per kg | 7290009000313 גזר<br>4.90 · per kg |
| Zucchini | קישוא | 7290000000824 קישוא ירוק (זוקיני)<br>10.90 · per kg | 7290000000107 קישוא ירוק<br>8.90 · per kg | 7290009001808 קישוא<br>9.90 · per kg |
| Lemon | לימון | 7290000964492 לימון<br>10.90 · per kg | 7290000000117 לימון<br>5.90 · per kg | 7290009005301 לימון<br>7.90 · per kg |
| Banana | בננה | 7290000964775 בננה<br>9.90 · per kg | 7290000000134 בננה<br>6.90 · per kg | 7290009005417 בננות<br>7.90 · per kg |
| Chicken breast | חזה עוף | 7290002684053 חזה עוף טרי שופרסל<br>39.90 · per kg | 7290002684213 חזה שלם עוף טרי כשר<br>34.90 · per kg | 7290002069041 חזה עוף טרי פרימה<br>32.90 · per kg |
| Salmon fillet | פילה סלמון | 7290000939995 פילה סלמון קפוא<br>79.90 · per kg | 7290001464052 פילה סלמון קפוא TRIM<br>74.90 · per kg | 7290001690260 פילה סלמון נורווגי ק<br>69.90 · per kg |

## Missing in a branch (3)
Left out of every chain's total and shown as "price unknown" (rule 6).

| Ingredient | Hebrew | Shufersal | Rami Levy | Osher Ad |
|---|---|---|---|---|
| Gluten-free oats | שיבולת שועל ללא גלוטן | 7296073497721 שיבולת שועל דק לל"ג500ג<br>18.90 · 500 g | 7290017325798 קוואקר ללא גלוטן אור<br>17.90 · 500 g | not in the file |
| Chickpea flour | קמח חומוס | 7297488098152 קמח חומוס ללא גלוטן500גר<br>18.90 · 500 g | 7297488098152 קמח חומוס 500 גרם דג<br>16.70 · 500 g | not in the file |
| Chia seeds | זרעי צ׳יה | 7296073773696 זרעי ציה 300 גרם<br>10.90 · 300 g | 7290018724804 זרעי ציה נטורלה<br>13.70 · 230 g | not in the file |

## The same product under another code (2026-12-27)
Some branches do not sell the mapped product but do sell the same thing under another code. Approved
codes are in `backend/data/product_alternatives.csv`; `update_branch_prices.py` uses one only where the
mapped product has no usable price, and only with the same package.

**Approved:** fresh chicken breast at the Shufersal Sheli branches (002, 005, 042, 050):
7290000616827 חזה עוף טרי ארוז שלי, 39.90 per kg.

**Waiting for approval**, all sold in these branches in the last 14 days:

| Ingredient | Branches without the mapped product | Proposed product | Price | Package |
|---|---|---|---|---|
| Chicken breast | Rami Levy 003 | 7290004194536 חזה טרי ארוז מחפוד (the name does not say chicken) | 42.90 | per kg |
| Mushrooms | Rami Levy 002, 003, 013 | 7290020174918 צמד פטריות שמפיניון | 21.90 | 600 g, same |
| Bulgarian cheese | Shufersal 002, 245 | 7296073641964 בולגרית מעודנת 5% 250 גר | 24.90 / 23.90 | 250 g, same |
| Coconut milk or cream | Shufersal 002, 005, 042, 050, 114, 245 | 7296073726111 קרם קוקוס 21-22% 400מ FU | 10.90 / 9.50 | 400 ml, same |
| Parsley | Shufersal 005, 042, 050, 002 | 7296073706403 פטרוזיליה ארוזה (ק) | 4.90 | one pack, weight not in the file |
| Peanut butter | Shufersal 042, 050, 245 | 7296073274957 חמאת בוטנים טבעית 510גרם | 16.50 / 14.90 | 510 g, same |
| Ground coconut | Shufersal 042 | 7296073775034 קוקוס טחון 100 גרם | 5.90 | 100 g, same |
| Bulgur | Shufersal 245 | 7296073733287 בורגול 1 ק"ג | 10.90 | 1000 g, same |
| Salmon fillet | Osher Ad 003 | 7290008611763 פילה סלמון נורווגי ב | 69.90 | per kg |

Still without the same package: tortillas (Shufersal, packs of 8 instead of 10), date syrup, canned
chickpeas and kidney beans (Shufersal 245), chia, chickpea flour, ground beef (Rami Levy 003), tuna and
parsley (Osher Ad 003). They stay "price unknown" in those branches.
