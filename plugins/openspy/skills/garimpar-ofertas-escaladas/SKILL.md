---
name: garimpar-ofertas-escaladas
description: Finds the scaled direct-response offers of a niche and country in the open ad libraries (Meta and Google), ranked by active ads and days running, without big brands, shown as the ad grid or a table. Use when the person asks for scaled, validated, paused or winning offers or ads of a niche, "garimpar ofertas", or "ofertas escaladas de <nicho> no <país>".
metadata:
  version: "1.1.1"
---

# Find scaled offers

Answer in the person's language, in plain words, short. Searching with these tools is free; saving (`save_spy`, `save_offer`, `save_ad`) needs the OpenSpy subscription. Never name the data sources behind them.

## 1. Ask only what is missing

You need **niche** (or product words), **country** and **language**. Take them from the request ("emagrecimento no Brasil" is weight loss, BR, pt). Ask in one short question only for what is missing.

## 2. Search the open libraries (everyone)

Call `search_ad_libraries` with `query` (the niche in the language of the country's ads), `countries: ["BR"]`, `language`, `status: "all"` and `limit: 24`. One call is one search; for more reach, run 3 to 5 more with synonyms or other words of the niche and merge the offers by `key`.

## 3. Rank

1. Drop big brands: pages of companies everyone knows (marketplaces, banks, retailers, famous product brands). Keep small advertisers and every infoproduct, supplement or app seller.
2. Active offers (`isActive`) first, by `activeAds` highest first; break ties with `daysRunning`. Paused offers come after, by `daysRunning`.
3. Keep the 10 best.

## 4. If the account is paid, add our base

Also call `search_offers` with `stage: "scaled"`, `country`, `language`, `limit: 24` and `niche` (or `text` when `niche` returns nothing), then merge with step 3 by domain; the base adds score, checkout and weekly change. If it answers with `code: "paid_item"` (or `full_base`), ignore it silently and keep the library results. Never push the plan.

## 5. Show

- If your app draws widgets (the OpenSpy ad grid), show the grid, with the tabs: **No ar** (`isActive`), **Validados** (`isActive` and `daysRunning` of 30 or more) and **Pausados** ("Rodou N dias · Pausou há M dias", from `daysRunning` and `lastSeenAt`).
- Otherwise a table: name, advertiser, platforms, active ads, days running, and for paused ones how long they ran and how long ago they stopped. One line below with how many offers were left out (big brands).
- Show only what the tools returned. Never invent numbers.

## 6. Offer the next step (pick the ones that fit)

- **Validated only** or **paused only**: filter the same results by the tabs above.
- **Look at the ads** of one offer: its `ads` with creative, text, dates and `libraryUrl`.
- **Save**: `save_spy` for what the person wants to keep; `list_collections` and `create_collection` organize collections; `save_offer` and `save_ad` work for offers of our base (`inBase`). Saving is part of the subscription: if a save answers with `code: "paid_item"`, say so once, in one line, and go on without saving. Never push the plan.
- **Minhas ofertas**: everything the person captured is kept there; `search_my_offers` finds it again and `get_my_offer` opens one.
- **Analyse the funnel**: if you can run programs on the person's computer and the skill "ver-o-funil" is installed, use it. Otherwise call `get_page_section`: if the answer is a paid item (`code: "paid_item"`), say in one line that this part is in the paid plan, and offer the other steps.
- **Another niche or country**: search again.

Say once, in one short line, the first time something is really saved: what the person spies is saved in "Minhas ofertas" and, once checked, in the common base.
