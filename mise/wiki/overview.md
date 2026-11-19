---
type: overview
updated: 2026-11-19
---
# Overview

The evolving big picture of this kitchen: what gets cooked, recurring themes, and gaps. The agent revises this page when an ingest or query changes the picture.

## Current state
- 9 cuisines and 30 recipes. Nearly everything is sourced now; the only seed pages left are [[black-bean-tacos]] and [[pasta-aglio-e-olio]].
- **Amma's recipes are the backbone of this wiki.** All 17 PDFs are now ingested, giving 18 of the 29 recipes. They are not one cuisine: Indian home cooking ([[yellow-moong-khichdi]], [[methi-lagaan]], [[killu-bonda]]), Thai from jarred paste, Russian [[borscht]], and a run of American blog-style salads.
- **The recurring move across her recipes is an aromatic order, not a spice blend.** Oil, then garlic for a few seconds, then chili, then onion, then everything else - it opens [[bean-filling]], [[veggie-pasta]], [[thai-curry]] and even [[asparagus-soup]], which is otherwise a Western cream soup. [[saute-to-bite]] and [[frying-curry-paste]] are the two techniques that pattern turns into.
- **Her recipes mostly don't measure.** Eleven of the sixteen new ones state no yield, and several give no quantities at all. Where the wiki had to infer amounts ([[thai-curry]], [[asian-cabbage-salad]]) the page says so in a warning callout - worth trusting the method and your own eye over the numbers.
- [[indian]] is the deepest: two chole recipes ([[chana-masala]], [[instant-pot-chana-masala]]) that differ in method and spicing. The user considers them the same dish but wants to keep both recipes as they are for now (2026-11-14).
- **Tofu is the main protein** outside legumes ([[extra-firm-tofu]], [[silken-tofu]], now [[super-firm-tofu]]); the user substitutes it for meat, and [[soy-sauce]] for [[fish-sauce]] (see [[thai-tofu-salad]]). [[shawarma-spiced-grilled-chicken]] is the first exception - the only meat recipe here, and the only [[chicken-breast]].
- Shared backbone: [[garlic]], [[onion]], [[cilantro]] and [[neutral-oil]] appear across cuisines. [[skillet]] and [[instant-pot]] are the workhorses; [[blooming-spices]] and [[pressure-cooking]] are the most-used techniques.
- **A vegetable set runs through everything:** [[bell-pepper]], [[broccoli]], [[zucchini]], [[carrot]], [[mushroom]], with [[pickled-jalapenos]] for acid and heat. Cabbage, beets and squash joined it with the soups and salads.
- **The pantry is now genuinely South Asian.** [[indian-grocery]] stocks 16 confirmed specialty items - the dals, [[rava]], [[besan]], [[amchur]], [[curry-leaves]], [[tamarind]] - which is a real shopping constraint the grocery list now knows about.
- **[[middle-eastern]] is the newest real section**, and it arrived as a cluster: [[tofu-shawarma]] and [[shawarma-spiced-grilled-chicken]] alongside [[shakshuka]], with [[tahini]], [[sumac]] and [[shawarma-spice-blend]] behind them. The pattern the sources agree on is that shawarma is a spice and a method rather than a meat, which is why a tofu version is ordinary rather than a stretch.
- **Spice blends are now a page type with a precedent problem.** [[taco-seasoning]], [[chili-lime-seasoning]], [[all-purpose-seasoning]] and [[coriander-cumin-powder]] all have a reference brand to anchor them; [[shawarma-spice-blend]] has none, so the page records two sourced formulations side by side instead of picking one.
- **Web clippings are now the second source stream** after Amma's PDFs: 6 of them, all from sites that need a login or return 403 ([[crispy-tofu-shawarma-nyt-cooking]], [[shawarma-spiced-grilled-chicken-nyt-cooking]], [[eggplant-lasagna-nyt-cooking]], [[shawarma-spice-blend-mediterranean-dish]]). The recurring cost is that clipped pages lose their Tips and Notes blocks.
- **[[tinis-mac-and-cheese]] is the first recipe here that is nobody's family cooking and nobody's newspaper recipe** - a food blogger's version of a viral TikTok video. It is also the wiki's first roux ([[making-a-roux]]), first cheese sauce ([[melting-cheese-into-sauce]]), first baked pasta and first dish built to feed twelve, and it brought a cheese-blend vocabulary with it ([[colby-jack]] for melt, [[sharp-cheddar]] for flavour, [[low-moisture-mozzarella]] for stretch). Nothing else in the wiki is built this way.
- **`capture.py` worked unassisted on it**, which is worth noting against the clipping run: a plain food blog with schema.org data still captures cleanly in one command. What the structured data does not carry is the article's tips, FAQ and make-ahead prose, which had to be read separately; the source page says so.
- Every course is covered now: breakfast ([[shakshuka]]), sides, components, a dessert ([[almond-flour-cake]]) and a run of make-ahead salads and soups.

## Gaps & next questions
- **Two sources are incomplete and the wiki says so on the page:** [[killu-bonda]] and [[onion-tomato-chutney]] have reconstructed methods because the PDF gives none, and [[asian-cabbage-salad]] is missing its dressing recipe entirely. Both are queued in `mise/inbox.md` under *Needs the family*.
- House recipes still needing a first draft: chili, kimchi fried rice. ([[bean-filling]] and [[veggie-pasta]] were answered by Amma's PDFs, and shawarma tofu by a clipping, instead of a draft.) **The user's own shawarma is still unrecorded**, though: they described a red-and-white-sauce version served as a gyro, a Greek salad or a rice bowl, and [[tofu-shawarma]] is NYT's rice-bowl version, not theirs.
- **The user adapts [[shakshuka]]**; their changes still need to be recorded on the recipe page.
- Spices still with no pages: cardamom, Mexican oregano, za'atar, caraway. ([[onion-powder]], wanted by two blend pages, now exists.)
- Thin spots now: no breads or doughs made from scratch (the shawarma recipes both want pita or a wrap), and one dessert. **[[american]] now has a visible fault line to split along**: five cold, unmeasured blog salads on one side and a measured baked dairy casserole on the other. One more baked dish and the split is worth making.
- Eleven recipes have estimated servings, which makes `grocery-list` scaling approximate for them.
- Store availability is unconfirmed. Record findings after each trip.
