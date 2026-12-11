---
type: log
---
# Log

Append-only. Entry headings: `## [YYYY-MM-DD] <ingest|query|lint|edit> | <title>`.
Last entries: `grep "^## \[" mise/wiki/log.md | tail -5`

## [2026-11-14] edit | Initialize wiki with seed content
- Created the schema, index, overview, and log.
- Seeded 3 cuisines, 3 recipes, 20 ingredients, 3 equipment, 3 techniques, and 2 stores (tagged `seed`, from general knowledge).

## [2026-11-14] edit | schema: rename vault folder vault/ -> mise/
- Updated path references in CLAUDE.md, README, schema, all SKILL.md files, scripts, and .gitignore. "Vault" is still the term in code (`--vault`, `KITCHEN_VAULT`).

## [2026-11-14] edit | schema: capture workflow
- Added `capture.py` (links, YouTube, PDFs/images, pasted text -> raw/), references/capture.md (fallback order, PDF handling), and Web Clipper templates. Raw file naming: `YYYY-MM-DD-<slug>.md`.

## [2026-11-14] edit | schema: verification
- lint.py: body-vs-frontmatter edge check, source sources<->informs reciprocity, dangling frontmatter edges are now errors, unresolved [?] transcription warnings, raw_sha256 stamping (`lint.py --hash`).
- Added a unit test suite in tests/ (`python3 -m unittest discover -s tests`). Fixed parser bugs: apostrophes in unquoted values, comma-separated meal links, backslash round-trip.

## [2026-11-14] edit | schema: servings are first-class
- Recipes require `servings` (optional `yield_unit`). grocery_list.py takes `slug`, `slug@N`, or `slug:X` and states servings for every recipe; fractional count amounts are flagged. suggest.py shows servings as written. Ingest records servings from the source and keeps scaling advice under `### Scaling`.
- grocery_list.py: shared items show each recipe's share (scaled amount + prep note); JSON items carry `by_recipe`.

## [2026-11-14] edit | split cumin -> cumin-seeds, ground-cumin
- Schema rule: one ingredient page per thing you buy (whole vs ground spices, fresh vs dried herbs are separate pages; prep forms stay one page).
- Created [[cumin-seeds]], [[ground-cumin]] and deleted cumin. Relinked [[chana-masala]], [[black-bean-tacos]], [[indian]], [[mexican]], [[indian-grocery]], index, and overview.

## [2026-11-14] edit | schema: clarify ghee/butter and ambiguous aliases
- Rule: only forms made while cooking stay one page; items sold and stored separately (ghee vs butter) are separate pages. Aliases must be unambiguous.
- [[cilantro]]: alias `dhania` changed to `hara dhania` (plain dhania also means ground coriander).

## [2026-11-14] ingest | Recipe book: 4 linked recipes (batch)
From the user's recipe book note, linked recipes only. Unlinked house recipes and Amma's recipes deferred by the user. Shakshuka (themediterraneandish.com) and Instant Pot Mexican rice (tastesbetterfromscratch.com) **not captured**: HTTP 403 from capture.py and web fetch; waiting on a Web Clipper clip or paste.
- Raw: `2026-11-14-thai-beef-salad.md`, `2026-11-14-traditional-chana-masala-recipe-chole.md`, `2026-11-14-instant-pot-chana-masala-punjabi-chole.md`, `2026-11-14-creamy-udon-noodles-with-tofu-high-protein.md`
- Sources created: [[thai-beef-salad]], [[traditional-chana-masala-recipe-chole]], [[instant-pot-chana-masala-punjabi-chole]], [[creamy-udon-noodles-with-tofu-high-protein]]
- Recipes created: [[thai-tofu-salad]] (user makes it with tofu instead of beef), [[instant-pot-chana-masala]], [[creamy-udon-noodles]]. Recipe replaced: [[chana-masala]] (seed version replaced with the sourced traditional recipe; seed tag removed).
- Cuisines created: [[thai]], [[japanese]]. Updated: [[indian]] (spice profile, flavor principles, recipes).
- Ingredients created (34): [[dried-chickpeas]], [[black-tea]], [[ghee]], [[bay-leaf]], [[green-chili]], [[roma-tomato]], [[chana-masala-powder]], [[ground-turmeric]], [[kashmiri-chili-powder]], [[kasoori-methi]], [[ground-coriander]], [[thai-chili]], [[sugar]], [[fish-sauce]], [[extra-firm-tofu]], [[black-pepper]], [[mixed-greens]], [[cherry-tomatoes]], [[red-onion]], [[cucumber]], [[mint]], [[peanuts]], [[silken-tofu]], [[soy-sauce]], [[rice-vinegar]], [[chili-crisp]], [[dark-soy-sauce]], [[tomato-paste]], [[nutritional-yeast]], [[garlic-powder]], [[smoked-paprika]], [[udon-noodles]], [[scallion]], [[sesame-seeds]]
- Ingredients updated: [[onion]], [[garlic]], [[ginger]], [[kosher-salt]], [[cilantro]], [[cumin-seeds]], [[garam-masala]], [[lime]], [[neutral-oil]], [[chickpeas]]; back-references to the old seed chana-masala removed from [[asafoetida]], [[crushed-tomatoes]].
- Equipment created: [[instant-pot]] (owned), [[mortar-and-pestle]], [[blender]] (ownership unknown). Updated: [[skillet]], [[chefs-knife]], [[dutch-oven]].
- Techniques created: [[pressure-cooking]], [[searing]]. Updated: [[blooming-spices]].
- Stores updated: [[indian-grocery]] (stocks), [[trader-joes]] (typically doesn't stock) for [[chana-masala-powder]], [[kashmiri-chili-powder]], [[kasoori-methi]].
- Updated [[overview]] and the index.

## [2026-11-14] edit | user preferences: equipment, chole, fish sauce
- User statements: owns a blender, doesn't own a mortar and pestle; considers chole and chana masala the same dish but keeps both recipes for now; replaces fish sauce.
- [[blender]] `owned: true`, [[mortar-and-pestle]] `owned: false`.
- [[thai-tofu-salad]]: [[fish-sauce]] -> [[soy-sauce]] (now vegan), dressing method uses the knife paste instead of the mortar.
- Updated [[fish-sauce]] (user note, vegan fish sauce substitute), [[soy-sauce]], [[overview]], and the index.

## [2026-11-14] edit | schema: inbox for manual steps
- Added `mise/inbox.md` (outside wiki/, like meals.md): `## Needs capture` for sources the capture fallback order couldn't get, `## Needs a draft` for dishes the user cooks without a written recipe. Done items are checked off with a link to the result.
- kitchen-wiki SKILL.md (ingest), references/capture.md (fallback table, PDFs), schema.md (vault layout), and CLAUDE.md updated.
- Seeded with shakshuka, instant-pot-mexican-rice, Amma's recipes (capture) and chili, bean-filling, kimchi-fried-rice, veggie-pasta, shawarma-tofu (draft). Updated [[overview]].

## [2026-11-15] ingest | Clippings (shakshuka, IP Mexican rice) + Amma's recipes (17 PDFs captured, 2 ingested)
Cleared all three `## Needs capture` inbox items. The user clipped the two 403'd pages with Web Clipper into `mise/clippings/`, and put Amma's Google Drive PDFs in `ammas-recipes/` at the repo root. Both `bean-filling` and `veggie-pasta` were queued under `## Needs a draft`; Amma's PDFs answered them, so they were ingested from the PDFs instead of drafted. Per the user, `pasta-gravy.pdf` is filed as [[veggie-pasta]].
- Raw captured (19): `2026-11-15-shakshuka-recipe-mediterranean-dish.md`, `2026-11-15-instant-pot-authentic-mexican-rice.md` (both `via: clipper`, body taken from the clippings verbatim), and 17 `kind: family` PDF captures from `ammas-recipes/`.
- **15 of Amma's PDFs are captured but not ingested**, awaiting the user's pick: almond-flour-cake, asian-cabbage-salad, asparagus-soup, borscht, killu-bonda, methi-lagaan, paneer-kathi-rolls, pasta-salad, quinoa-salad, tex-mex-salad, thai-coconut-butternut-squash-soup, thai-curry, tomato-mozzarella-panini, tomato-soup, yellow-moong-khichdi. Listed in `mise/inbox.md`.
- Sources created: [[shakshuka-recipe-mediterranean-dish]], [[instant-pot-authentic-mexican-rice]], [[ammas-bean-filling]], [[ammas-pasta-gravy]].
- Recipes created: [[shakshuka]], [[instant-pot-mexican-rice]], [[bean-filling]] (component, `rotation: false`), [[veggie-pasta]].
- Cuisines created: [[mediterranean]], [[middle-eastern]]. Updated: [[mexican]], [[italian]], [[indian]], [[thai]] (common ingredients).
- Ingredients created (19): [[tomato]], [[tomato-sauce]], [[egg]], [[bell-pepper]], [[sweet-paprika]], [[long-grain-white-rice]], [[tomato-bouillon]], [[carrot]], [[frozen-peas]], [[pinto-beans]], [[broccoli]], [[zucchini]], [[mushroom]], [[pickled-jalapenos]], [[sriracha]], [[taco-seasoning]], [[pasta]], [[pasta-sauce]], [[basil]].
- Ingredients updated: [[olive-oil]], [[onion]], [[garlic]], [[ground-coriander]], [[ground-cumin]], [[red-pepper-flakes]], [[kosher-salt]], [[black-pepper]], [[parsley]], [[mint]], [[neutral-oil]], [[black-beans]] (pinto substitute), [[cilantro]].
- Techniques created: [[poaching-eggs-in-sauce]], [[toasting-rice]], [[saute-to-bite]]. Updated: [[blooming-spices]], [[pressure-cooking]].
- Equipment updated: [[skillet]], [[instant-pot]].
- **Decisions made during this ingest:**
  - One [[bell-pepper]] page for all colours rather than per-colour pages; colour is ripeness and the recipes swap them freely. Recipes note the colour as a prep note.
  - Source slugs may differ from the recipe slug they inform, to keep slugs unique: [[shakshuka-recipe-mediterranean-dish]] / [[shakshuka]] and [[instant-pot-authentic-mexican-rice]] / [[instant-pot-mexican-rice]]. The two web clippings were re-captured under the longer slugs so each source page still matches its raw file.
  - [[tomato-bouillon]] carries a `> [!warning]` callout: most brands contain chicken, so [[instant-pot-mexican-rice]] is tagged `gluten-free` but **not** `vegetarian`.
  - `servings` is an estimate on [[bean-filling]] (6) and [[veggie-pasta]] (4); neither source gives a yield. Noted on both pages.
- Updated [[overview]] and the index.

## [2026-11-15] ingest | Amma's recipes: remaining 15 PDFs (batch)
The user asked for all 15 remaining `ammas-recipes` PDFs, captured on 2026-11-15, to be compiled into the wiki. 15 sources produced **16 recipes** — `killu-bonda.pdf` carries a chutney recipe alongside the bondas.

Transcription was fanned out to five subagents, each owning a disjoint set of `raw/` capture notes and barred from `mise/wiki/`; all page writes were then serialized through one generator so the reciprocal edges could be derived rather than hand-maintained. Body prose for the new ingredient, equipment and technique pages was fanned out again, over disjoint files, with frontmatter frozen.

- Sources created (15): [[ammas-yellow-moong-khichdi]], [[ammas-paneer-kathi-rolls]], [[ammas-methi-lagaan]], [[ammas-killu-bonda]], [[ammas-tomato-soup]], [[ammas-thai-curry]], [[ammas-thai-coconut-butternut-squash-soup]], [[ammas-asian-cabbage-salad]], [[ammas-asparagus-soup]], [[ammas-borscht]], [[ammas-tomato-mozzarella-panini]], [[ammas-tex-mex-salad]], [[ammas-quinoa-salad]], [[ammas-pasta-salad]], [[ammas-almond-flour-cake]].
- Recipes created (16): [[yellow-moong-khichdi]], [[paneer-kathi-rolls]], [[methi-lagaan]], [[killu-bonda]], [[onion-tomato-chutney]], [[tomato-soup]], [[thai-curry]], [[thai-coconut-butternut-squash-soup]], [[asian-cabbage-salad]], [[asparagus-soup]], [[borscht]], [[tomato-mozzarella-panini]], [[tex-mex-salad]], [[quinoa-salad]], [[pasta-salad]], [[almond-flour-cake]].
- Cuisines created: [[american]], [[russian-ukrainian]]. Updated: [[indian]], [[thai]], [[mexican]], [[italian]].
- Ingredients created (66). Equipment created: [[saucepan]], [[baking-dish]], [[cake-pan]], [[electric-mixer]], [[slow-cooker]], [[panini-press]].
- Techniques created: [[dry-roasting]], [[deep-frying]], [[caramelizing-onions]], [[frying-curry-paste]], [[toasting-nuts]], [[folding-egg-whites]].
- [[indian-grocery]] now stocks the 16 specialty South Asian items this batch introduced.
- Resolved the pre-existing dangling `[[butter]] <- ghee` link by creating [[butter]].

### Two sources are incomplete, and the wiki says so
- **[[ammas-killu-bonda]] gives no method for either of its recipes** — ingredients only, with the rest of the page verifiably blank, so nothing was lost in capture. [[killu-bonda]] and [[onion-tomato-chutney]] carry a `> [!warning]` callout saying their methods were reconstructed from general knowledge and are not the family's. Queued in `mise/inbox.md`.
- **[[ammas-asian-cabbage-salad]] is an excerpt.** The Ginger Peanut Dressing is listed as an ingredient and called for in the method, but its recipe is absent, as are the cabbage-slicing tips the page promises. [[asian-cabbage-salad]] is not cookable as captured; queued for a re-capture.

### Decisions taken while reconciling five agents' proposals
- Slug collisions resolved centrally: `moong-dal`/`yellow-moong-dal` -> [[yellow-moong-dal]]; `cabbage` split into [[green-cabbage]] and [[red-cabbage]], with the generic name aliased to green; `frozen-corn`/`sweet-corn` -> [[sweet-corn]]; [[all-purpose-flour]] categorised `baking` rather than `grains-pasta`.
- Dropped as one-off alternatives, recorded as recipe prose instead: `frozen-peas-and-carrots` (mapped to [[frozen-peas]] + [[carrot]]), `thai-green-curry-paste`, sunflower seeds, bagged coleslaw, eno, leek, avocado oil, caster sugar.
- Techniques: kept the six that a source actually teaches; dropped `thickening-with-flour`, `yogurt-marinade`, `blending-hot-soup` and `blanching` as single-use or not taught.
- Equipment: dropped `kadai` (use [[dutch-oven]]), `box-grater`, `immersion-blender`.
- **New cuisine [[american]]** was created rather than forcing five Western recipes onto an existing page; the page says plainly that it is a catch-all for this collection's home-cooking register, not a claim about American cuisine. [[tex-mex-salad]] went to [[mexican]] rather than a one-member `tex-mex` page.
- **[[russian-ukrainian]]** names both countries deliberately, though the source says "Russian Soup".
- `servings` is an estimate on 11 of the 16 recipes; every one says so in `## Notes`. Only [[tomato-soup]] (3 bottles), [[paneer-kathi-rolls]] (6) and [[yellow-moong-khichdi]] (2-3) state a yield.
- Quantities on [[thai-curry]] and [[asian-cabbage-salad]] were inferred at ingest; both pages carry a warning callout saying so.
- Updated [[overview]] and the index.

## [2026-11-15] edit | schema: one [[link]] per frontmatter value
- Obsidian reads a frontmatter link from the first `[[` to the last `]]`, so a value holding two links became one junk unresolved node in the graph (`spinach]]: ... in [[methi-lagaan`). Spotted by the user in the graph view.
- Fixed 10 `substitutes` lines: kept the leading substitute link, unbracketed the second cross-reference ([[dill]], [[fenugreek-leaves]], [[green-chutney]], [[roma-tomato]], [[mortar-and-pestle]], [[all-purpose-seasoning]], [[chili-lime-seasoning]], [[coriander-cumin-powder]], [[idli-batter]], [[taco-seasoning]]). The body `## Substitutes` prose keeps the real links, so no graph edge was lost.
- Schema: added the one-link rule to "Frontmatter rules" and to the substitute line format. lint.py warns on any frontmatter value with more than one `[[link]]`; covered by tests/test_lint.py.

## [2026-11-15] ingest | Clippings (tofu shawarma, shawarma spice blend, shawarma-spiced grilled chicken, eggplant lasagna)
Four new Obsidian Web Clipper files in `mise/Clippings/`, all from sites the capture fallback order can't reach - three NYT Cooking recipes (login) and one Mediterranean Dish page (403, the same site and the same reason as [[shakshuka-recipe-mediterranean-dish]]). The user described three of them; the fourth, the eggplant lasagna, was in the folder too and is ingested on the same footing. Open inbox items were the `shawarma-tofu` draft (cleared by this ingest) and the `asian-cabbage-salad` re-capture (still open).

- Raw captured (4), `via: clipper`, bodies taken from the clippings verbatim with a provenance header added: `2026-11-15-crispy-tofu-shawarma-nyt-cooking.md`, `2026-11-15-shawarma-spiced-grilled-chicken-nyt-cooking.md`, `2026-11-15-eggplant-lasagna-nyt-cooking.md`, `2026-11-15-shawarma-spice-blend-mediterranean-dish.md`. All four stamped with `raw_sha256`.
- Sources created (4): [[crispy-tofu-shawarma-nyt-cooking]], [[shawarma-spiced-grilled-chicken-nyt-cooking]], [[eggplant-lasagna-nyt-cooking]], [[shawarma-spice-blend-mediterranean-dish]].
- Recipes created (3): [[tofu-shawarma]], [[shawarma-spiced-grilled-chicken]], [[eggplant-lasagna]]. All three state their own `servings` (4, 6, 6), so none needed an estimate; none of the four pages gives times, so the times are the wiki's and each page says so.
- Ingredients created (16): [[sumac]], [[tahini]], [[shawarma-spice-blend]], [[super-firm-tofu]], [[cornstarch]], [[ground-ginger]], [[ground-allspice]], [[ground-cinnamon]], [[ground-cloves]], [[cayenne-pepper]], [[chicken-breast]], [[eggplant]], [[dried-oregano]], [[frozen-chopped-spinach]], [[ricotta]], [[low-moisture-mozzarella]].
- Equipment created: [[sheet-pan]], [[grill-pan]]. Technique created: [[yogurt-marinade]].
- Cuisines updated: [[middle-eastern]] (two recipes, six spice-profile entries, three common ingredients, and a flavour principle about blend-versus-marinade), [[mediterranean]] (sumac and dried oregano), [[italian]] (the lasagna, its three cheeses and vegetables, and oregano in the spice profile).
- Ingredients updated: [[extra-firm-tofu]] and [[ginger]] (both now point at the new finer-grained pages), [[plain-yogurt]] (now also middle-eastern), plus back-references on 22 existing ingredient pages, [[skillet]], [[chefs-knife]], [[baking-dish]] and [[searing]].
- [[paneer-kathi-rolls]] and its source page gained the [[yogurt-marinade]] edge.

### Decisions made during this ingest
- **The two spice-blend sources are one ingredient page, [[shawarma-spice-blend]], not two.** Both describe the same thing - the ground-spice mix that makes a dish taste of shawarma - and the existing blend pages ([[taco-seasoning]], [[chili-lime-seasoning]], [[all-purpose-seasoning]], [[coriander-cumin-powder]]) set the precedent that a blend is one page per thing you buy or mix, regardless of how many recipes exist for it. Both sources are on it, and its `informs` runs both ways. What made the call non-obvious is that their proportions differ: The Mediterranean Dish mixes a dry, unsalted, jarred blend (five equal parts plus cloves and cayenne), while the NYT chicken mixes a salted, wet marinade set (adding ginger, allspice and cinnamon, dropping garlic powder and cloves). That is a difference of formulation, not a contradiction, so the page carries both in a table with attribution rather than a conflict callout, and says what the overlap is.
- **The chicken recipe lists its seven individual spices, not the blend.** It mixes them to order, so that is what it buys and what a grocery list should buy; the blend page is cross-referenced from its notes instead.
- **Marinara is [[pasta-sauce]], not a new page.** The existing page is "seasoned jarred sauce", already aliases marinara, and a 24 oz jar is the thing you buy. The lasagna's line notes the kind.
- **Three new fine-grained ingredient pages exist because the schema asks for one page per thing you buy:** [[super-firm-tofu]] apart from [[extra-firm-tofu]] (vacuum-packed vs water-packed, and the recipe depends on the difference), [[frozen-chopped-spinach]] apart from [[spinach]], and [[low-moisture-mozzarella]] apart from [[fresh-mozzarella]]. [[ground-ginger]] likewise, which also turned an unbracketed substitute note on [[ginger]] into a real edge.
- **[[yogurt-marinade]] reverses an earlier call.** It was dropped during the Amma batch as single-use; the NYT chicken source teaches the mechanism explicitly (tenderiser, spice carrier, heat shield) and it is now the second recipe to use it after [[paneer-kathi-rolls]], so it earns a page.
- **Only one new technique.** The sumac-onion maceration, the cornstarch crust and the roast-the-eggplant-first step are each taught by exactly one source, so they live in recipe notes and on the ingredient pages instead. The cornstarch crust is noted as a doneness cue on [[searing]], which [[tofu-shawarma]] now links.
- **No store pages were touched.** [[sumac]] is marked `specialty` with no `find_at`, since nothing has been confirmed on a trip.
- **First meat in the wiki** ([[chicken-breast]], [[shawarma-spiced-grilled-chicken]]). Recorded as the source gives it; the recipe notes that the marinade and sauce would carry paneer or tofu, which the source does not say.
- `mise/Clippings/` is left in place and untracked, as the earlier clippings folder was.

### Not captured
- **The NYT tofu recipe's Tips block is missing from the clip**, and the ingredient list points at it three times - for the sumac, the tofu and a homemade blend. [[shawarma-spice-blend]] therefore carries The Mediterranean Dish's proportions, and both the source page and the recipe say so. Queued in `mise/inbox.md`.
- The author's YouTube video of the same recipe is queued as optional; the written recipe is authoritative.
- Updated [[overview]] (middle-eastern as a cluster, clippings as the second source stream, the blend-precedent problem, the user's own shawarma still unwritten) and the index.

## [2026-11-19] ingest | Tini's Mac and Cheese (I'm Hungry For That)
A blog write-up of the viral TikTok mac and cheese, requested by the user with the recipe slug fixed as `tinis-mac-and-cheese`. `capture.py` got it in one command from the page's schema.org Recipe data (exit 0, `via: capture.py/json-ld`) - no fallback needed, which is the first time since the clipping run. Open inbox items at the start of the ingest: the `asian-cabbage-salad` re-capture, six *Needs the family* questions, and the `chili` and `kimchi-fried-rice` drafts. None are touched by this.

- Raw captured: `raw/2026-11-19-tinis-mac-and-cheese.md`, stamped `raw_sha256`. The capture tool derived `tinis-mac-and-cheese-recipe-viral-tiktok-mac-and-cheese` from the page title; it was re-run with `--slug tinis-mac-and-cheese` to match the slug the user asked for, before anything referenced it.
- Source created: [[tinis-mac-and-cheese-im-hungry-for-that]]. The source slug carries the site suffix because `tinis-mac-and-cheese` belongs to the recipe and slugs are unique vault-wide.
- Recipe created: [[tinis-mac-and-cheese]]. `servings: 12` comes straight from the source's recipe card, which also prices its nutrition at 1 cup = 1/12th - no estimate needed.
- Ingredients created (7): [[colby-jack]], [[sharp-cheddar]], [[evaporated-milk]], [[heavy-cream]], [[dijon-mustard]], [[onion-powder]], [[chives]].
- Equipment created: [[box-grater]]. Techniques created (2): [[making-a-roux]], [[melting-cheese-into-sauce]].
- Ingredients updated: [[pasta]] (cavatappi, and the undercook-for-a-bake rule) and [[low-moisture-mozzarella]] (its second job, as the young cheese in a sauce blend) both gained sourced prose and are on the source's `informs`; back-references only on [[kosher-salt]], [[black-pepper]], [[butter]], [[all-purpose-flour]], [[garlic-powder]] and [[smoked-paprika]].
- Equipment updated: [[saucepan]], [[dutch-oven]] and [[baking-dish]] gained the recipe; [[saucepan]] and [[dutch-oven]] gained [[making-a-roux]], [[dutch-oven]] also [[melting-cheese-into-sauce]].
- [[american]] revised substantially - see below. [[overview]] and the index updated.

### Decisions made during this ingest
- **No `cavatappi` page.** [[pasta]] is explicitly the page for short dried shapes and the source itself calls the shape interchangeable (elbows, shells, rotini). Cavatappi is described on [[pasta]] and in the recipe line instead. [[spaghetti]] stays separate because it is a long shape, which is a real difference in use.
- **Three cheese pages, not one `cheese` page, and no `monterey-jack`.** [[colby-jack]], [[sharp-cheddar]] and the existing [[low-moisture-mozzarella]] are three separate blocks you buy, which is what the schema asks for, and the recipe depends on the difference between them: melt, flavour and stretch respectively. Colby Jack is sold as one block and gets one page; splitting it into Colby and Monterey Jack would invent two purchases that nobody makes.
- **[[evaporated-milk]] is not [[milk]].** Separate tin, separate shelf, and the concentrated milk solids are the mechanism that lets the sauce hold 2 1/2 lb of cheese - the reason the recipe works, not a detail.
- **[[box-grater]] reverses an earlier call.** It was dropped during the Amma batch as not worth a page. This source makes shredding from blocks its first tip, the recipe needs 2 1/2 lb of it, and the anti-caking starch on bagged shreds is a real mechanism with a real effect on the sauce. That is enough to earn a page, as [[yogurt-marinade]] did.
- **Two techniques, both genuinely new ground.** [[making-a-roux]] and [[melting-cheese-into-sauce]] are the first flour-thickened sauce and the first cheese sauce in the wiki, and both are failure-prone in ways the source teaches explicitly (lumps, raw flour, splitting above ~165F). The 2-minute broil was left as recipe prose - one use, nothing taught.
- **Filed under [[american]] rather than a new cuisine**, as the user asked and as that page's own framing invites. But the page needed real revision, not just a line: it was five cold, unmeasured blog salads, and this is a measured baked dairy casserole. It now describes **two registers** explicitly, gained a dairy-as-structure flavour principle, a melting-cheese section in common ingredients, and - for the first time - an actual `spice_profile`: [[garlic-powder]], [[onion-powder]] and [[smoked-paprika]], the allium-powder trio that stands in for a soffritto or a tadka in this register.
- **`total_time: 45` is the source's own figure and is wrong**, or at least optimistic: it ignores grating 2 1/2 lb of cheese, the broil and the rest. Recorded as given, with the real figure (about 75 minutes) in `## Notes`, since the schema wants the source's numbers.
- **The serving count is given three different ways** by the same author (12 on the card, 10-12 side or 6-8 main in the FAQ, "about 6 large or 10 smaller" in a comment reply). The card's 12 is recorded; the rest is on the recipe and the source page.
- **Vegetarian with a caveat.** Tagged `vegetarian`, with a note that supermarket cheddar and Colby Jack are often set with animal rennet. Nothing in the source addresses it.

### Not captured
- **The capture is the recipe card only.** `capture.py` builds from structured data, so the article's expert-tips list, its nine-question FAQ and all the make-ahead, storage, reheating and freezing advice are not in the raw file. They were read from the live page at ingest and are used on both pages, and [[tinis-mac-and-cheese-im-hungry-for-that]] says plainly which claims come from that reading rather than from the raw file. Nothing was queued in `mise/inbox.md`: the raw capture is complete and cookable on its own, and re-capturing the same URL would collide with it.
- **The halving and doubling amounts come from the author's replies to readers**, not from the recipe. Marked as comment-sourced on `### Scaling`.
- **The published date disagrees with itself** - 2024-12-02 in the structured data, November 2025 on the rendered page, modified November 2026. The capture keeps the structured-data date and the source page notes the discrepancy.
- Tini's original TikTok is linked from the article but not captured, and the author says he changed the seasoning and the mustard without saying what the original amounts were, so the two cannot be compared.

## [2026-11-19] ingest | Southern Macaroni and Cheese (NYT Cooking)
A second mac and cheese, clipped from NYT Cooking and handed over by the user mid-session with one instruction: keep it separate from [[tinis-mac-and-cheese]]. It is separate on the merits as well - it has no roux and no cheese sauce, and is held together by a milk-and-egg custard. Kiera Wright-Ruiz's write-up of Millie Peartree's family recipe; Peartree runs a fish fry and soul food restaurant in the Bronx and has cooked this since she was a child, for Christmas and Thanksgiving only, because of what the cheese cost.

- Raw captured: `raw/2026-11-19-southern-macaroni-and-cheese-nyt-cooking.md`, `via: clipper`, body taken verbatim from `mise/Clippings/Best Mac and Cheese Recipe  • 4★.md` with a provenance header added, stamped `raw_sha256`. The clipping's own file name is the page title, so the raw file is named from the recipe's URL slug instead, as the other NYT clippings were.
- Source created: [[southern-macaroni-and-cheese-nyt-cooking]].
- Recipe created: [[southern-macaroni-and-cheese]]. `servings: 8` is the lower bound of the source's "8 to 10", noted on the page.
- Techniques created (2): [[setting-a-custard]], [[broiling]].
- **No new ingredient or equipment pages at all** - the dish needs [[pasta]], [[milk]], [[egg]], [[sharp-cheddar]], [[colby-jack]], [[butter]], [[kosher-salt]] and [[black-pepper]], and the two cheese pages created hours earlier for Tini's covered it exactly. Worth noting as evidence the schema's one-page-per-purchase rule is paying off.
- Ingredients updated with sourced prose: [[sharp-cheddar]] (a pound of extra-sharp with nothing young alongside it, and why that is safe here), [[colby-jack]] (its second role as a dry middle layer, and the source's mozzarella substitution), [[egg]] (binding a baked dish), [[milk]] (as the sauce rather than an enrichment), [[pasta]] (the custard-bake boil, and the one case for rinsing pasta). Back-references only on [[butter]], [[kosher-salt]] and [[black-pepper]].
- Equipment updated: [[saucepan]], [[baking-dish]] and [[box-grater]] gained the recipe; [[baking-dish]] gained [[setting-a-custard]] and [[broiling]], [[sheet-pan]] gained [[broiling]], [[searing]] gained [[broiling]] as `related`.
- [[tinis-mac-and-cheese]] gained the [[broiling]] technique, which it was doing in step 7 without a page to point at.
- [[american]] revised again, [[overview]] and the index updated.

### Decisions made during this ingest
- **Two recipes, not one page with two methods**, as the user asked and as the food supports. They share a name, a pan and a broiled top, and nothing else: a flour-and-butter roux with 2 1/2 lb of three cheeses melted into it, against a raw custard of 2 cups milk and two eggs with the cheese stirred in and layered dry. Each recipe's `## Related` points at the other and names the trade-off, which is more useful than a merged page would be.
- **[[broiling]] earns a page because two independent sources warn about it in almost the same words** ("goes from golden to burnt fairly quickly" / "it goes from brown to burnt fast"), and two recipes now use it. It is also the first technique page to contradict an equipment page it links: [[baking-dish]]'s care notes say to keep glass and ceramic out from under the broiler, and both recipes broil in a 9x13 dish. The technique page says so plainly and tells you to use metal or drop the rack.
- **[[setting-a-custard]] is single-use but general**, which is the line the earlier batches drew: the source teaches the mechanism explicitly (it says outright that most recipes start with a roux and this one does not), the failure mode is specific and one-way, and the technique is behind quiche, bread pudding and flan as much as this dish. The same reasoning that gave [[making-a-roux]] a page.
- **Conflict recorded, not resolved, on [[melting-cheese-into-sauce]]** (`> [!warning] Conflict`). The two sources disagree about how fixed a cheese blend is: Tini's treats its three cheeses as the thing not to change, while this one offers mozzarella or a Mexican-style blend for the Colby Jack and builds on a pound of extra-sharp Cheddar with nothing young alongside it. The callout explains why both are right - one is making an emulsion and the other is not - and scopes that page's constraints to the sauce method rather than to the dish.
- **`course: side`.** The source gives 8 to 10 servings and the dish belongs to a holiday table in its own tradition. The recipe notes it serves 4 to 5 as a main. (Tini's is `course: main` at 12 servings, which is the source's framing there.)
- **Filed under [[american]], not a new `southern` page**, following the [[tex-mex-salad]] precedent of not making one-member cuisines. But the lineage is recorded on the recipe and in the page's prose, and both [[american]] and [[overview]] now say the page **should** be split, with the proposed line (blog salads vs. baked casseroles, the latter Southern-leaning and `parent: [[american]]`). Left undone deliberately: that is a restructuring, not an ingest.
- **No `cavatappi`, `elbow-macaroni` or `monterey-jack` pages**, consistent with the call made for Tini's earlier today: [[pasta]] is the page for short dried shapes, and this source explicitly treats elbows as the default rather than as a requirement. [[sharp-cheddar]] gained `extra-sharp cheddar` as an alias rather than splitting - same block, same shelf, longer age.
- **No `colander` page.** Used once, nothing taught about it; the rinse itself is recorded on [[pasta]] and in the recipe, which is where it matters.

### Not captured
- **No Tips or Notes block**, the recurring cost of clipping NYT Cooking - the same gap as [[crispy-tofu-shawarma-nyt-cooking]]. Unlike that case nothing in the method points at missing tips, so nothing is known to be lost and nothing was queued in `mise/inbox.md`.
- **No prep or total time.** The source gives only its stages (4-minute boil, 30 minutes covered, 3-5 minute broil, 10-15 minute rest); the times on the recipe are the wiki's and the page says so.
- Whether to grease the baking dish is not stated.
- The scaling advice on the recipe is the wiki's reasoning about how custards set, not the source's - the source says nothing about halving or doubling. The page does not claim otherwise.

## [2026-11-19] edit | split [[american]]: new [[southern]] cuisine page
The user approved splitting [[american]], which both that page and [[overview]] had flagged as two unrelated things sharing one page. Done as proposed, with one deliberate difference from the proposal.

- **Cuisine created: [[southern]]**, `region: American South`, `parent: "[[american]]"`. The American South and specifically the Black Southern / soul food tradition. The wiki's first cuisine page defined by whose kitchen a dish came from rather than which country.
- **Only [[southern-macaroni-and-cheese]] moved.** Its `cuisine` is now `[[southern]]` alone - the `parent` edge carries the rest, following the schema's own punjabi -> indian example. [[southern-macaroni-and-cheese-nyt-cooking]] now informs [[southern]] instead of [[american]].
- **[[tinis-mac-and-cheese]] stayed on [[american]]**, which is the difference from the proposal. The proposed line was "salads here, casseroles there", but Tini's is not Southern by any reading: it is a food blogger's version of a TikTok video with no regional lineage at all. Moving it would have made [[southern]] mean "baked cheese dish", which is a dish category, not a cuisine. Both recipe pages now say which page they are on and why.
- [[sharp-cheddar]] and [[colby-jack]] are on both cuisines (both recipes use them), so both pages carry them in `common_ingredients`. [[evaporated-milk]], [[heavy-cream]] and the allium-powder trio stayed on [[american]] - they come from Tini's only.
- **[[american]] rewritten rather than trimmed.** It is now explicitly the catch-all for Western food with *no region behind it*, which is a better definition than the apologetic one it had: food-blog salads plus one viral casserole, described as the opposites they are (cold, improvised, vegetable-led against hot, measured, dairy-led). It also names the **viral internet recipe** as a source category to watch, since the original is usually unpublished and there is nothing to check an adaptation against. Its `## Related` points at [[southern]].
- Index and [[overview]] updated: 10 cuisines, and the "should be split" gap replaced with the real one - [[southern]] is now the thinnest page in the wiki.

### Honesty notes on [[southern]]
- The page says outright that it is one recipe deep, that recipe is a side dish, and a tradition this large should not be characterised from one macaroni and cheese. Expect revision, not extension.
- General background (pork fat, long-cooked greens, cornmeal, cane syrup, vinegar hot sauce, frying) is **marked inline as general background, not synthesis from sources here**, so it cannot be mistaken for something a source taught. Not tagged `seed`, since that tag means "written at repo setup" and this page does have a real source for its one recipe.
- `spice_profile` is deliberately left empty: the one recipe seasons with salt and black pepper and nothing else. One recipe is not a profile.
- Named gaps for the next Southern source: cornmeal, buttermilk, collard or mustard greens, black-eyed peas, sweet potato, smoked pork, hot sauce - and a main or a vegetable rather than another casserole.

## [2026-11-19] query | What is actually different about the two mac and cheeses, and which one should I make?
Filed as the wiki's first `analyses/` page, on the user's go-ahead after the [[american]] split. The gap was recorded on [[overview]] at ingest: each recipe's `## Related` carried a two-line version and the conflict callout on [[melting-cheese-into-sauce]] carried the cheese half, but nothing pulled it together.
- Created [[roux-vs-custard-mac-and-cheese]] - [[tinis-mac-and-cheese]] (roux, béchamel, 2 1/2 lb of three cheeses) against [[southern-macaroni-and-cheese]] (no sauce; whole egg in milk, set in the oven). The argument is that one choice of binder decides the rest: how much aged cheese the dish can carry, where and whether it can fail, when the work lands, and why only one of them rinses its pasta. Includes an at-a-glance table, what both sources agree on independently, and a "which one to cook" section.
- The serving counts are not comparable (12 at 1 cup against 8 as one side of many), so the page compares per pound of dry pasta, which both recipes use exactly 1 lb of. The richness figure there is the wiki's own arithmetic from the ingredient lists and is labelled as such.
- No new facts were discovered that belonged on the underlying pages, so none were changed: the page is synthesis of [[making-a-roux]], [[melting-cheese-into-sauce]], [[setting-a-custard]], [[broiling]] and the two recipes. Pointers to it were added to both recipes' and all three techniques' `## Related`.
- Both source pages' `informs` gained the analysis. Updated [[index]] (the `## Analyses` section is no longer empty) and [[overview]], where the gap bullet became a current-state bullet plus a new gap: **neither dish has been cooked here**, so the comparison ends in an open question rather than a verdict.

## [2026-11-30] ingest | Harissa Roasted Cauliflower (Our Nourishing Table)
Captured with `capture.py` (JSON-LD). The raw file has the recipe card only. The swaps, fan setting, storage advice, harissa notes and author's name came from the live article; [[harissa-roasted-cauliflower-our-nourishing-table]] lists them.
- Created [[harissa-roasted-cauliflower]], [[harissa-roasted-cauliflower-our-nourishing-table]], [[harissa-paste]], [[honey]] and [[roasting-vegetables]].
- **Tablespoon size is unresolved.** The author is Australian (20 mL tablespoons) and lists liquids as 40 and 20 mL, but the page's US toggle uses 15 mL and is inconsistent elsewhere. Kept the printed amounts, with the 20 mL equivalents in a warning on the recipe page.
- Page choices: "corn flour" is [[cornstarch]]. Sea salt flakes are on [[kosher-salt]], because the salt is mixed into the marinade and sauce rather than used to finish the dish. Slivered almonds are on [[almonds]], like the sliced ones in [[asian-cabbage-salad]]. Natural or Greek yogurt is on [[plain-yogurt]]. `harissa-paste` is named for the paste because the dry blend is sold separately.
- [[harissa-paste]] is `common`, since the author found it at a supermarket, but that was probably in Australia. No store page was changed.
- Filed under [[middle-eastern]], following the source, though harissa is North African. Added [[harissa-paste]] and [[cumin-seeds]] to its spice profile, and noted harissa as the exception to "warm spice over hot spice".
- [[roasting-vegetables]] also covers [[eggplant-lasagna]]. Updated that recipe, [[eggplant-lasagna-nyt-cooking]] and [[sheet-pan]] to match.
- Added a conflict note to [[tahini]]: 3 days for one source's tahini-yogurt sauce, and 4 days for leftovers of this dish. [[cauliflower]] now limits its 8-10 minute timing to simmering, and [[cornstarch]] has a third use, helping a marinade stick.
- Also updated [[plain-yogurt]], [[almonds]], [[cumin-seeds]], [[lemon]], [[olive-oil]], [[kosher-salt]], [[garlic]], [[cilantro]], [[chefs-knife]], [[skillet]], [[toasting-nuts]], [[index]] and [[overview]].

## [2026-11-30] edit | [[bean-filling]] joins the weekly rotation
- User statement: bean filling belongs in the rotation because it's versatile and makes multiple meals (quesadillas, tacos, enchiladas, etc.).
- Removed `rotation: false` from [[bean-filling]] and replaced the note explaining it. It stays `course: component`. The new note credits tacos to the user and says the ingredients cover only the filling.
- Updated [[index]].

## [2026-11-30] edit | user feedback: shakshuka and meal prep
- User statement: shakshuka is a great one-pot meal, but not the best for weekly meal prep. Added to the notes on [[shakshuka]].
- It stays in the weekly rotation; the user only asked for another suggestion this week. [[index]] needed no change.

## [2026-11-30] ingest | Vegetarian Chili (Love and Lemons)
Captured with `capture.py` (JSON-LD). The raw file is missing the card's note on heat. That note, the article's advice and the authors' replies to comments came from the live page; [[vegetarian-chili-love-and-lemons]] lists them.
- User statement: "we like to add Soy Chorizo to this". Recorded on [[vegetarian-chili]] and [[soy-chorizo]] as a household addition, not as part of the source. The brand, amount and timing weren't given, so the 6 oz, the browning step and starting with less chipotle, adobo and salt are labelled as the wiki's suggestions. It isn't marked optional, so grocery lists include it. The recipe is tagged only `vegetarian` because soy chorizo labels vary.
- Created [[vegetarian-chili]], [[vegetarian-chili-love-and-lemons]], [[soy-chorizo]], [[chipotles-in-adobo]], [[chili-powder]], [[fire-roasted-diced-tomatoes]], [[kidney-beans]] and [[pickled-red-onions]].
- **Checked off the `chili` draft in the inbox.** All five ingredients the user listed on 2026-11-14 are in this recipe, and the user already cooks it. They didn't say it was the same chili, so the inbox calls it a match. The soy chorizo details are still open there.
- [[chili-powder]] is the American blend, separate from [[red-chili-powder]], which is pure chile and much hotter. [[red-chili-powder]] now links to it.
- [[kidney-beans]] covers canned beans, with a warning about boiling dried ones. The source says beans can be cooked from scratch but doesn't mention the risk.
- Filed under [[american]], following the source. That page now has a third group, bean chili, and no longer says nothing is bloomed in fat. Its spice profile gained [[chili-powder]], [[chipotles-in-adobo]] and [[ground-cumin]], and its common ingredients gained [[kidney-beans]] and [[pinto-beans]]. [[mexican]] gained [[chipotles-in-adobo]] as general knowledge.
- [[blooming-spices]] now includes this recipe's 30 seconds with the vegetables already in the pan.
- Also updated [[pinto-beans]], [[jalapeno]], [[olive-oil]], [[onion]], [[bell-pepper]], [[garlic]], [[ground-cumin]], [[vegetable-broth]], [[sweet-corn]], [[kosher-salt]], [[black-pepper]], [[lime]], [[avocado]], [[sour-cream]], [[cilantro]], [[sharp-cheddar]], [[dutch-oven]], [[chefs-knife]], [[index]] and [[overview]].

## [2026-11-30] edit | schema: meat recipes are references and stay out of the rotation
- User statement: the household is vegetarian, so its meal prep recipes will be too. [[shawarma-spiced-grilled-chicken]] is here to inform tofu shawarma, either by using tofu instead of chicken in that recipe or by using its ingredients to change another one.
- Convention: meat and fish recipes always get `rotation: false`, and their notes say what they inform. The user spoke about vegetarian meal prep and this one recipe; applying it to fish and to future recipes is the wiki's reading. Updated the schema's `rotation` row and `CLAUDE.md`.
- Set `rotation: false` on [[shawarma-spiced-grilled-chicken]] and replaced its "only meat recipe" note. [[tofu-shawarma]] now lists both approaches. The examples there are the wiki's and untested, and no new recipe was written.
- [[instant-pot-mexican-rice]] stays in the rotation, since only its bouillon may contain chicken. That page and [[tomato-bouillon]] now say to buy a vegetarian one.
- Also updated [[chicken-breast]], [[index]] and [[overview]].

## [2026-11-30] edit | store update: Trader Joe's
- User statement: they typically get soy chorizo at Trader Joe's, in a 12 oz (340 g) package marked as 6 servings.
- Added [[soy-chorizo]] to `stocked` on [[trader-joes]], with its first confirmed observation, and added the store to `find_at` on [[soy-chorizo]]. This replaces the note that nobody had confirmed it.
- Updated [[vegetarian-chili]], [[overview]] and the inbox. The package size isn't the amount used, so the amount and when it goes in are still open, and 6 oz per batch is still the wiki's estimate. [[index]] needed no change.

## [2026-11-30] edit | soy chorizo amount for the chili
- User statement: they'll use the whole 12 oz package of soy chorizo in this week's double batch (8 servings).
- [[vegetarian-chili]] now lists 6 oz for 4 servings, replacing the wiki's estimate of the same amount, so grocery lists can scale it. It's the plan for this batch, so check it once they've cooked. When it goes in is still open, and the browning step and advice on heat and salt are still the wiki's.
- Updated [[soy-chorizo]], [[overview]] and the inbox. [[index]] needed no change.

## [2026-12-01] ingest | Easy Layered Ratatouille (Elizabeth Rider)
Captured with `capture.py` (JSON-LD). The raw file has the card's ingredients and steps, but not its notes or the article. Storage, make-ahead, swaps and jarred-sauce advice came from the live page; [[easy-layered-ratatouille]] lists what did. The user plans to cook it as written (4-6 servings), alongside the chili. It isn't in `meals.md` because it hasn't been cooked yet.
- Created [[ratatouille]], [[easy-layered-ratatouille]], [[thyme]], [[yellow-squash]], [[yukon-gold-potato]], [[balsamic-vinegar]] and [[mandoline]].
- **Filed under [[mediterranean]].** The source places the dish in the South of France, and there's no French page. One recipe seemed too few to start one, so it's listed as a gap on [[overview]]. [[thyme]] joined the cuisine's spice profile.
- **Conflict recorded on [[eggplant]]:** this recipe layers it raw, and the lasagna roasts it first. [[roasting-vegetables]] now covers the overlapping, covered bake as an exception.
- **Parmesan is optional on the recipe and has a rennet warning.** The card asks for "real" Parmesan, the article says "maybe", and the household is vegetarian. They haven't said whether they avoid rennet, so the warning on [[parmesan]] is general knowledge and no other recipe changed. It's an open question on [[overview]].
- **Problems in the source:** no step uses the salt listed for the vegetables, and the article mentions oil before baking that neither set of steps includes. The recipe suggests when to salt, labelled as the wiki's advice, and leaves out the extra oil. The sauce takes longer than the stated prep time, so the page says to allow about 2 hours.
- Page choices: the recipe uses [[crushed-tomatoes]] (14 oz), which the source offers instead of 1 cup of purée. Japanese eggplant stays on [[eggplant]], which already covers the type. The chicken and fish pairings are left out.
- [[zucchini]], [[russet-potato]] and [[red-wine-vinegar]] now link to the new pages.
- Also updated [[olive-oil]], [[garlic]], [[bell-pepper]], [[onion]], [[kosher-salt]], [[black-pepper]], [[roma-tomato]], [[basil]], [[baking-dish]], [[skillet]], [[chefs-knife]] and [[index]].

## [2026-12-01] edit | schema: vegetarian includes cheese made with animal rennet
- User statement: cheese made with animal rennet is fine. This answers the open question from the ratatouille ingest, so it's been removed from [[overview]].
- Updated `CLAUDE.md` and the schema's `diet` row. The `vegetarian` tag can include these cheeses, so no recipe tags changed.
- Replaced the warning on [[parmesan]] with the user's preference, and removed the rennet check from [[ratatouille]]. Its Parmesan is still optional because the article says "maybe a sprinkling".
- Updated the rennet notes on [[tinis-mac-and-cheese]] and [[southern-macaroni-and-cheese]]. [[index]] needed no change.
- The user was asked only about rennet, so this doesn't cover gelatin or other animal ingredients.

## [2026-12-01] edit | new [[french]] cuisine page; [[ratatouille]] moved from [[mediterranean]]
- The user asked for a French page if it's a more accurate fit for ratatouille. It is: [[easy-layered-ratatouille]] calls it a classic dish from the South of France, and Mediterranean is a broad umbrella. This replaces the choice made when the recipe was ingested.
- Created [[french]], with no `parent`. The page says it's based on one recipe, and its general background is labelled.
- **[[ratatouille]] is listed only under [[french]].** Italian dishes aren't also listed under [[mediterranean]], so this follows the same approach. Cooking it now counts as French in the rotation, not Mediterranean. Both cuisine pages mention the overlap.
- Removed the ratatouille details and links from [[mediterranean]]. [[thyme]] moved to French, since ratatouille was the only recipe behind its Mediterranean link. [[zucchini]] and [[basil]] stay in that page's lists, because they were already among its common ingredients.
- Added French to [[olive-oil]], [[eggplant]], [[zucchini]], [[bell-pepper]], [[onion]], [[garlic]], [[roma-tomato]] and [[basil]]. Balsamic vinegar isn't included, because the source says it isn't traditional.
- Updated [[easy-layered-ratatouille]], [[index]] and [[overview]].

## [2026-12-01] edit | [[ratatouille]] listed under both [[french]] and [[mediterranean]]
- The user asked whether both made sense. They do, so this replaces the French-only choice in the previous entry. The dish is from the South of France, which belongs to both. [[mediterranean]] says recipes often belong to several cuisines, and [[shakshuka]] is already listed under two.
- Restored the ratatouille details and links on [[mediterranean]], along with its [[thyme]] entry.
- Cooking ratatouille now counts for both cuisines in the rotation.
- Updated [[french]], [[thyme]], [[easy-layered-ratatouille]], [[index]] and [[overview]].

## [2026-12-01] edit | schema: note amounts scale with the recipe
- The user noticed that notes on the grocery list didn't match its quantities. With the chili doubled, the list said 2 cans of chipotles but still "3 peppers, plus 3 tbsp" from one batch. It also said 2 cans of tomatoes with "14 oz", which looked like the total. `grocery_list.py` scaled the main quantities but copied the notes unchanged.
- **Convention:** in ingredient notes, put numbers that change with the batch in braces (`{3} tbsp`), and add `each` to package sizes (`14 oz each`). The script scales only the numbers in braces, so cut sizes and times don't change. Lint reports malformed braces as errors, and warns about measured amounts with neither braces nor `each`.
- Updated the schema, `CLAUDE.md`, the kitchen-wiki and grocery-list skills, the scripts and their tests.
- Fixed 43 ingredient lines in 21 recipes, including counts lint can't detect. Their as-written amounts and body text didn't change: [[asparagus-soup]], [[bean-filling]], [[black-bean-tacos]], [[borscht]], [[eggplant-lasagna]], [[harissa-roasted-cauliflower]], [[instant-pot-mexican-rice]], [[killu-bonda]], [[pasta-salad]], [[ratatouille]], [[shakshuka]], [[shawarma-spiced-grilled-chicken]], [[southern-macaroni-and-cheese]], [[tex-mex-salad]], [[thai-coconut-butternut-squash-soup]], [[thai-curry]], [[thai-tofu-salad]], [[tinis-mac-and-cheese]], [[tofu-shawarma]], [[vegetarian-chili]], [[yellow-moong-khichdi]].

## [2026-12-02] edit | cooked: vegetarian chili and ratatouille
- The user made [[vegetarian-chili]] (doubled to 8 servings, with soy chorizo) and [[ratatouille]] (as written). Both turned out good. Logged both in `meals.md` as 2026-12-01, approximate (week of Nov 30), and added dated entries under `### Scaling` on each page. No rating given, so `rating` stays unset.

## [2026-12-06] query | what to make with leftover zucchini, yellow squash, eggplant, potato, onion
- The user has leftovers from [[ratatouille]]: about 1-1.5 each of zucchini and yellow squash, half a Japanese eggplant, half a russet, 1.5 onions and garlic. Suggested [[veggie-pasta]], [[bean-filling]] and [[thai-curry]] from the wiki (all use zucchini), plus a few ideas from general knowledge that have no wiki page yet. Not filed as an analysis.
- User feedback: the large zucchini and squash bought for the ratatouille made too many slices for their 12-inch Le Creuset braiser. Added a dated `### Scaling` note to [[ratatouille]] and created [[braiser]] (`owned: true`).

## [2026-12-06] query | thai curry: is the curry paste enough, and can silken tofu replace coconut?
- The user has a 4 oz tub of red curry paste, less about 1 tbsp (~7 tbsp left), and [[extra-firm-tofu]]. [[thai-curry]] uses about 2 tbsp (inferred), so there's enough for about three batches. See [[thai-red-curry-paste]] on how much heat varies between brands.
- Suggested [[silken-tofu]] in place of the [[coconut-cream]], but keeping a can of [[coconut-milk]] for the flavor. Added it as an untested substitute on [[coconut-cream]].

## [2026-12-06] query | enough onion and garlic for a dal alongside the thai curry?
- The wiki has no standalone dal recipe. The closest are [[yellow-moong-khichdi]] (dal plus rice, with a full tadka) and [[tomato-soup]] (moong dal as a thickener). Answered from the khichdi's tadka plus general knowledge: [[thai-curry]] (1 onion, 4 cloves) and a dal (1/2 onion, 5-6 cloves) fit within 1.5 large onions and 1.5-2 heads of garlic. Suggested putting the leftover [[yellow-squash]] in the dal, lauki-dal style. That suggestion is from general knowledge.

## [2026-12-06] ingest | Whole Masoor Dal (Ministry of Curry)
- Captured https://ministryofcurry.com/whole-masoor-dal/ to `raw/2026-12-06-whole-masoor-dal.md`. The user asked for it to be saved specifically as masoor dal, since there are many kinds of dal. The recipe is `whole-masoor-dal`, because whole and split masoor are bought separately and cook differently. The source page is qualified with the site name so it doesn't collide with the recipe slug.
- Created: [[whole-masoor-dal]], [[whole-masoor]], [[jaggery]], [[whole-masoor-dal-ministry-of-curry]].
- Updated: [[indian]] (recipe, common ingredients, body), [[indian-grocery]] (stocked: whole masoor, jaggery), [[pressure-cooking]] (whole masoor timing, source), [[blooming-spices]], [[instant-pot]], [[dutch-oven]], and the `used_in` lists of [[ghee]], [[cumin-seeds]], [[onion]], [[roma-tomato]], [[ginger]], [[garlic]], [[ground-coriander]], [[kashmiri-chili-powder]], [[ground-turmeric]], [[kosher-salt]] and [[cilantro]].

## [2026-12-10] edit | schema: skills are independent of the working directory
- SKILL.md files and `references/capture.md` now give script paths relative to the skill folder (`scripts/lint.py`) and vault paths as `<vault>/...`, so the skills work from any working directory and from symlinked skill folders (e.g. `~/.hermes/skills/`). `scripts/kitchen_vault.py` now prints the resolved vault path.
- The household rules (vegetarian, `rotation: false` for meat and fish, `seed` pages) are now also in the `## Household` section of the kitchen-wiki SKILL.md, so they apply in harnesses that don't load CLAUDE.md or AGENTS.md. Updated CLAUDE.md, the schema (vault resolution), and README (installing in other harnesses).
- `.agents/skills` is now a symlink to `skills/` and no longer a copy that could drift.

## [2026-12-10] edit | schema: Claude Code autosyncs mise/ edits
- New Claude Code hooks (`integrations/claude/mise_autosync.py`, configured in `.claude/settings.json`) commit the `mise/` files Claude wrote at the end of each turn, as `chore(mise): autosync vault (claude)`, and fast-forward push them to origin/main. Only on local `main`. This is the local counterpart of the Hermes plugin, so both agents see the same vault.
- The Hermes plugin's `Vault` now has a configurable commit subject, allowed subjects and identity, and returns skip reasons. Hermes behavior is unchanged. Updated CLAUDE.md, README and `integrations/hermes/README.md`.
