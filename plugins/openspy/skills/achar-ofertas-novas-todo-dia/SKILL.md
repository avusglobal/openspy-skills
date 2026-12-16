---
name: achar-ofertas-novas-todo-dia
description: Sets up one search monitor that reads the ad library every day for a niche, and tells what is new since the last read. Use when the person asks to find new offers or ads of a niche every day, to keep watching a search, "achar ofertas novas todo dia", "monitorar essa pesquisa", or asks what is new today in their niche.
metadata:
  version: "1.0.0"
---

# Find new offers every day

Answer in the person's language, in plain words, short. Never name the data sources behind the tools. A search monitor reads the search once a day on its own; you do not run it, and it sends no alerts, so never promise to warn them. They ask you again, or open its page on the site (the phone works too).

## 1. Look for a monitor that already exists

Call `list_monitors`. If one of type `search` already covers this niche, do not make another one: go to step 4. If the person only asks what is new and has no search monitor, go to step 2.

## 2. Turn the niche into terms and countries

You need the **niche** (or product words) and the **countries**. Take them from the request and ask one short question only for what is missing.

- **5 to 10 terms**, in the language of the ads of those countries: the product, the problem it solves, the promise, the words buyers use. Keep them specific, so big brands and unrelated ads stay out. Each term is at most 100 characters.
- **Countries** as two-letter codes (`BR`, `US`, `MX`), only the ones they sell or look in, at most 10.
- Each term is searched in each country, so keep terms times countries around 12 or less (for example 6 terms and 2 countries). Above that, each pair is read less often.
- Optional first look: one or two `search_ad_libraries` calls to check that the words bring the right ads, then drop the words that bring noise. It spends credits on a paid account.

## 3. Create one monitor, not many

Show the name, the terms and the countries, say that it uses one of the plan's monitors, and **wait for a yes**. Then call `create_monitor` once with `name`, `terms` and `countries` (no `link`). All terms and countries go in the same monitor. Each call makes a new one, so never call it again to "fix" or repeat it. No tool here changes a monitor, so for changes send them to its `pageUrl`.

Give the `pageUrl` and say that the first read is running: on the first day everything found shows as new.

## 4. Read it: what is new today

1. In `list_monitors`, check `newOffersToday` and `lastCheckedAt` of the search monitor. An empty `lastCheckedAt` means the first read is not done yet: say to ask again later.
2. Call `get_search_monitor` with its `monitorId`. Show **`newToday` first**, then **`growing`** (known before, with new ads today). For each: advertiser, site, days running, new ads today and the library `url`. While `hasMore` is true, offer the next page.
3. Older finds only when asked (`includeOlder`); the ads themselves only when asked (`view: "ads"`).
4. If `status` is `paused` or `autoPaused`, say it stopped reading and can be turned back on in the site. Monitors pause on their own after 30 days.
5. Nothing new is a normal day: say it in one line. Show only what the tools returned.

## 5. Offer to follow one offer fully

For an offer that looks good, offer a full monitor of it (ads, pages and changes over time). It uses one more of the plan's monitors, so ask first, then call `create_monitor` with `link` set to that offer's `url`. If it answers `alreadyMonitored`, nothing was spent. `save_spy` only keeps it, free.

## When the account cannot monitor

- **`paid_item`** (`daily_monitor`): say in one line that the daily monitor is part of the paid plan, and do one search now with `search_ad_libraries` (free on this account). Do not push the plan or try another way around.
- **`monitor_limit`**: all the plan's monitors are in use. Say they can delete one on the site, then try again.
