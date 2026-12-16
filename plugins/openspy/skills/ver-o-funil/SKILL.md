---
name: ver-o-funil
description: Walks an offer's sales funnel (quiz, offer page, checkout) in a browser on the user's own computer, for free, and shows every step with the price and the checkout platform. Use when the user says "veja o funil deste anúncio: <link>", "see this funnel", or gives an ad link or page address and wants to know where it leads and what it costs.
metadata:
  version: "1.0.1"
---

# See the funnel on this computer

Always answer the person in their own language, in plain words. The walk runs **on the person's machine** with their own internet connection (which looks like a real buyer, so it passes most cloakers), and it is free. The person never opens a terminal: **you** install what is missing and run the program. A small program does the clicking; you do not read page after page.

## When to use

1. The request may come from the extension's button as a prompt like `veja o funil deste anúncio: <link>` (the link may carry an ad id, e.g. `ad_id=123456789012` or an Ads Library address). Use the first address in the message as the starting point.
2. If you cannot run programs on the person's machine (Claude on the web), say in one line that this chat cannot walk the funnel, and offer what the UltraSpy tools already know about the offer (`get_offer`, `get_page_section`).
3. Never buy anything, never type real personal or card data. The program stops at the checkout.

## Steps

1. Check Python 3.9+: `python3 --version`; install it with the system's package manager if missing.
2. Install once, in its own environment (do not use `pip install --user`):
   - With `uv`: `uv venv ~/.openspy-funnel && uv pip install --python ~/.openspy-funnel/bin/python playwright && ~/.openspy-funnel/bin/python -m playwright install chromium`
   - Without `uv`: `python3 -m venv ~/.openspy-funnel && ~/.openspy-funnel/bin/python -m pip install playwright && ~/.openspy-funnel/bin/python -m playwright install chromium`
   - On Windows the program is `~\.openspy-funnel\Scripts\python.exe`. The browser download (about 150 MB) happens once: tell the person.
3. Run it from this skill's folder:

   ```
   ~/.openspy-funnel/bin/python scripts/walk_funnel.py "<address>" --out ~/openspy-funnel/<short-name> [--ad-id "<ad id>"] [--max-steps 40] [--headed]
   ```

   It answers every quiz question with the first answer, fills name, e-mail and number fields with made-up values, waits out loading screens and video pages (up to 5 minutes for a button), presses the main button, ignores cookies, "back", privacy and similar links, and stops at the checkout (a known checkout platform, or a page with a price and payment fields) or when nothing moves. If it stops early (`stopReason` is not `checkout reached`) or the page looks blocked, run it again with `--headed` (a visible window), or open the stuck page yourself and tell the person what is blocking.
4. It prints JSON and also writes `funnel.json` and `step-NN.png` (a screenshot per step) in `--out`:
   `{ saveItem, steps: [{ number, url, title, text, screenshotPath, price, isCheckout }], checkout: { url, platform, price }, stopReason }`.

## Show it in the chat

Like the approved board (OpenSpy-v1-chat-claude-funil). First one line before the list: "Abri o funil no seu navegador. Vou passo a passo até o checkout e trago o print de cada página." (in the person's language). Then one card, titled **Ver o funil**, with the offer's name and the note "Na sua máquina · grátis". Under it, the steps in order, one row each:

- the step's **name** in plain words, decided by you from its `text` (promise, proof, mechanism, offer, guarantee, price, checkout), e.g. "Quiz da idade metabólica", "Página da oferta"; the last row is "Checkout da Hotmart · R$ 5" (platform and price);
- the page's thumbnail (open the saved `screenshotPath` image) and under the name the short address without `https://` (e.g. `pay.hotmart.com/E99694970D`);
- a quiz of many questions is **one** row ("Quiz, 15 perguntas"), not fifteen.

End with the line "Fica no seu histórico, com os prints". No long text; never paste the page texts.

## Save it

Send `saveItem` from the output to the `save_spy` tool (kind `funnel`; screenshots stay on the person's computer, only the addresses and the price are sent). Then say in one line (the notice, in the person's language): "Goes to your history and, once checked, to the common base." Saving is part of the OpenSpy subscription: if `save_spy` answers with `code: "paid_item"` (or is not available), say in one line that the funnel was only shown here and that saving it needs the subscription, without pushing it.
