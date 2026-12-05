"""Walks a sales funnel in a local browser, from the first address to the checkout.

Usage: python walk_funnel.py <address> [--out DIR] [--ad-id ID] [--max-steps 25] [--headed]

It saves a screenshot and the text of every step in DIR and prints one JSON report:
{ "saveItem": <what UltraSpy's save_spy accepts, kind "funnel">, "steps": [...], "checkout": {...} }
This program stands alone: it needs only Python 3.9+ and the `playwright` package.
"""
import argparse
import hashlib
import json
import os
import re
import sys
import time
from urllib.parse import urlparse

CHECKOUT_PLATFORMS = {
    "hotmart.com": "Hotmart", "kiwify.com.br": "Kiwify", "cakto.com.br": "Cakto",
    "eduzz.com": "Eduzz", "monetizze.com.br": "Monetizze", "ticto.com.br": "Ticto",
    "ticto.app": "Ticto", "perfectpay.com.br": "PerfectPay", "pepper.com.br": "Pepper",
    "stripe.com": "Stripe", "mycartpanda.com": "CartPanda", "yampi.io": "Yampi",
    "greenn.com.br": "Greenn", "digistore24.com": "Digistore24", "clickbank.net": "ClickBank",
    "buygoods.com": "BuyGoods", "paddle.com": "Paddle", "lastlink.com": "Lastlink",
    "appmax.com.br": "Appmax", "payt.com.br": "Payt", "braip.com": "Braip",
}
PAYMENT_WORDS = re.compile(r"\b(cart[aã]o|pix|cpf|boleto|card number|credit card|payment|pagamento|cvv|finalizar compra|checkout)\b", re.I)
PRICE_PATTERN = re.compile(r"(R\$|US\$|USD|\$|€|£)\s?(\d{1,3}(?:[.,]\d{3})*(?:[.,]\d{1,2})?)")
CURRENCY_CODES = {"R$": "BRL", "US$": "USD", "USD": "USD", "$": "USD", "€": "EUR", "£": "GBP"}
CALL_TO_ACTION = re.compile(r"(continu|pr[oó]xim|next|start|come[cç]|quero|comprar|buy|garant|acessar|acesso|ver |descobr|resultado|sim\b|yes|iniciar|avan[cç]|enviar|get |claim|checkout|finalizar|pagar|order)", re.I)
AVOID = re.compile(r"(voltar|back|fechar|close|pol[ií]tica|privacy|termos|terms|cookie|login|entrar|sign in|whatsapp|instagram|facebook|n[aã]o,? obrigado|no thanks|recusar|decline)", re.I)

MAXIMUM_WAIT_FOR_BUTTON_SECONDS = 300
PLAYER_SELECTOR = "vturb-smartplayer, [id^=vid-], [class*=smartplayer i], panda-video, video, [class*=player i], [id*=player i], [class*=play i]"
# Every address the page holds, hidden or not: timed buttons are usually in the page already, hidden by CSS.
LIST_ADDRESSES = """() => {
  const found = [];
  for (const element of document.querySelectorAll('a[href], form[action], [data-href], [data-url]')) {
    found.push(element.getAttribute('href') || element.getAttribute('action') || element.getAttribute('data-href') || element.getAttribute('data-url') || '');
  }
  for (const script of document.querySelectorAll('script:not([src])')) {
    for (const match of (script.textContent || '').matchAll(/https?:\\/\\/[^"'\\s<>\\\\]+/g)) found.push(match[0]);
  }
  return found;
}"""
START_VIDEOS = """() => {
  for (const video of document.querySelectorAll('video')) {
    video.muted = true;
    const playing = video.play();
    if (playing && playing.catch) playing.catch(() => {});
  }
}"""
LIST_CANDIDATES = """() => {
  const selector = 'button, a[href], [role=button], label, input[type=submit], [onclick], li, [class*=option i], [class*=answer i], [class*=choice i], [class*=btn i], [class*=button i]';
  const found = [];
  let index = 0;
  document.querySelectorAll('[data-openspy-i]').forEach(e => e.removeAttribute('data-openspy-i'));
  for (const element of document.querySelectorAll(selector)) {
    const box = element.getBoundingClientRect();
    const style = getComputedStyle(element);
    const isVisible = box.width >= 30 && box.height >= 16 && style.visibility !== 'hidden' && style.display !== 'none' && style.pointerEvents !== 'none';
    const text = (element.innerText || element.value || '').trim().replace(/\\s+/g, ' ');
    const hasCandidateInside = element.querySelector(selector) !== null && element.tagName !== 'BUTTON' && element.tagName !== 'A' && element.tagName !== 'LABEL';
    if (!isVisible || text.length === 0 || text.length > 120 || hasCandidateInside) continue;
    element.setAttribute('data-openspy-i', String(index));
    const parent = element.parentElement;
    const parentKey = parent ? (parent.tagName + '.' + parent.className) : '';
    found.push({ index, text, tag: element.tagName, parentKey, top: box.top });
    index += 1;
  }
  return found;
}"""
FILL_FIELDS = """() => {
  const sample = (input) => {
    const hint = ((input.name || '') + ' ' + (input.placeholder || '') + ' ' + (input.id || '') + ' ' + (input.getAttribute('aria-label') || '') + ' ' + ((input.closest('label') || input.parentElement || {}).innerText || '').slice(0, 60)).toLowerCase();
    if (input.type === 'email' || /e-?mail/.test(hint)) return 'maria.silva.teste@example.com';
    if (input.type === 'tel' || /(tel|fone|whats|celular|phone)/.test(hint)) return '11987654321';
    if (/(idade|age)/.test(hint)) return '35';
    if (input.type === 'number') return '35';
    if (/(peso|weight)/.test(hint)) return '78';
    if (/(altura|height)/.test(hint)) return '165';
    if (/(nome|name)/.test(hint)) return 'Maria Silva';
    return 'Maria';
  };
  let filled = 0;
  for (const input of document.querySelectorAll('input:not([type=hidden]):not([type=checkbox]):not([type=radio]):not([type=submit]):not([type=button]), textarea')) {
    const box = input.getBoundingClientRect();
    if (box.width < 20 || box.height < 10 || input.value || input.disabled || input.readOnly) continue;
    if (input.type === 'range') continue;
    {
      const setter = Object.getOwnPropertyDescriptor(Object.getPrototypeOf(input), 'value').set;
      setter.call(input, sample(input));
    }
    input.dispatchEvent(new Event('input', { bubbles: true }));
    input.dispatchEvent(new Event('change', { bubbles: true }));
    filled += 1;
  }
  return filled;
}"""
BODY_TEXT = "() => (document.body ? document.body.innerText : '')"


def find_price(text):
    """The price the page charges: the amount next to 'total', else the most repeated one."""
    amounts = []
    for match in PRICE_PATTERN.finditer(text):
        raw = match.group(2)
        decimal = re.search(r"[.,](\d{1,2})$", raw)
        digits = re.sub(r"[.,]", "", raw[: decimal.start()] if decimal else raw)
        value = float(digits + ("." + decimal.group(1) if decimal else ""))
        if 0 < value < 100000:
            before = text[max(0, match.start() - 25): match.start()].lower()
            amounts.append((value, CURRENCY_CODES[match.group(1)], "total" in before or "pagar" in before or "à vista" in before))
    if not amounts:
        return None
    flagged = [a for a in amounts if a[2]]
    pool = flagged or amounts
    counts = {}
    for value, currency, _ in pool:
        counts[(value, currency)] = counts.get((value, currency), 0) + 1
    value, currency = max(counts, key=lambda key: counts[key])
    return {"amount": value, "currency": currency}


def platform_of(address):
    host = (urlparse(address).hostname or "").lower()
    for suffix, name in CHECKOUT_PLATFORMS.items():
        if host == suffix or host.endswith("." + suffix):
            return name
    return None


def is_checkout(address, text, input_count):
    platform = platform_of(address)
    price = find_price(text)
    payment_signals = len(set(m.group(0).lower() for m in PAYMENT_WORDS.finditer(text)))
    looks_like_checkout = price is not None and payment_signals >= 2 and input_count >= 2
    return (platform is not None and price is not None) or looks_like_checkout, platform, price


def rank_candidates(candidates, tried):
    """Quiz answers first (many alike siblings), then call-to-action buttons; never the 'avoid' ones."""
    usable = [c for c in candidates if not AVOID.search(c["text"]) and c["text"] not in tried]
    siblings = {}
    for candidate in usable:
        siblings[candidate["parentKey"]] = siblings.get(candidate["parentKey"], 0) + 1
    for candidate in usable:
        candidate["isAnswer"] = siblings[candidate["parentKey"]] >= 3 and candidate["tag"] != "A"
    is_first_try_here = not tried
    def score(candidate):
        call_to_action = 10 if CALL_TO_ACTION.search(candidate["text"]) else 0
        answer = (20 if is_first_try_here else 0) if candidate["isAnswer"] else 0
        return -(call_to_action + answer + (3 if candidate["tag"] in ("BUTTON", "A") else 0)) + candidate["top"] / 100000
    return sorted(usable, key=score)


def without_timers(text):
    """Short lines of digits (clocks, counters) change every second; they must not look like a new page."""
    return "\n".join(re.sub(r"\d+", "#", line) if len(line) <= 8 else line for line in text.split("\n"))


def hidden_checkout_address(page):
    """A checkout address already inside the page (a hidden or not yet shown button), if any."""
    for frame in page.frames:
        try:
            addresses = frame.evaluate(LIST_ADDRESSES)
        except Exception:
            continue
        for address in addresses:
            if address.startswith("http") and platform_of(address):
                return address
    return None


def start_players(page):
    """Timed buttons are revealed from the video's clock, so the video has to be playing."""
    for frame in page.frames:
        try:
            frame.evaluate(START_VIDEOS)
        except Exception:
            pass
    try:
        page.locator(PLAYER_SELECTOR).first.click(timeout=1500)
    except Exception:
        pass


def state_of(page):
    text = page.evaluate(BODY_TEXT)
    return page.url + "|" + hashlib.sha1(without_timers(text).encode()).hexdigest(), text


def wait_for_change(page, before, deadline_seconds=4.0):
    end = time.time() + deadline_seconds
    while time.time() < end:
        page.wait_for_timeout(250)
        try:
            if state_of(page)[0] != before:
                page.wait_for_timeout(400)
                return True
        except Exception:
            page.wait_for_timeout(300)
    return False


def walk(address, out_directory, ad_id=None, max_steps=40, headed=False):
    from playwright.sync_api import sync_playwright

    os.makedirs(out_directory, exist_ok=True)
    steps = []
    stop_reason = "step limit"
    checkout = None
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=not headed)
        context = browser.new_context(
            viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True,
            locale="pt-BR", user_agent="Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Mobile Safari/537.36",
        )
        context.add_init_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        page = context.new_page()
        context.on("page", lambda opened: None)
        page.goto(address, wait_until="domcontentloaded", timeout=45000)
        page.wait_for_timeout(1500)
        seen_states = set()
        tried_in_state = {}
        idle_since = None
        filled_states = set()
        for _ in range(max_steps * 3):
            if len(steps) >= max_steps:
                break
            if len(context.pages) > 1:
                page = context.pages[-1]
                page.wait_for_load_state("domcontentloaded")
            state, text = state_of(page)
            if state not in seen_states:
                seen_states.add(state)
                input_count = page.evaluate("() => document.querySelectorAll('input:not([type=hidden]), select').length")
                number = len(steps) + 1
                screenshot_path = os.path.abspath(os.path.join(out_directory, f"step-{number:02d}.png"))
                try:
                    page.screenshot(path=screenshot_path, full_page=False, timeout=8000, animations="disabled")
                except Exception:
                    screenshot_path = None  # heavy pages can hang the screenshot; the step is still recorded
                reached, platform, price = is_checkout(page.url, text, input_count)
                steps.append({
                    "number": number, "url": page.url, "title": (page.title() or "")[:200],
                    "text": re.sub(r"\n{3,}", "\n\n", text).strip()[:1800],
                    "screenshotPath": screenshot_path, "price": price, "isCheckout": reached,
                })
                print(f"step {number}: {page.url[:80]}", file=sys.stderr, flush=True)
                if reached:
                    checkout = {"url": page.url, "platform": platform, "price": price}
                    stop_reason = "checkout reached"
                    break
            tried = tried_in_state.setdefault(state, set())
            ranked = rank_candidates(page.evaluate(LIST_CANDIDATES), tried)
            if not ranked and state not in filled_states:
                # Quizzes ask for a name, age, e-mail...: the button is often disabled or hidden
                # until the fields hold something, so fill the empty ones with made-up answers.
                filled_states.add(state)
                if page.evaluate(FILL_FIELDS):
                    page.wait_for_timeout(500)
                    tried.clear()
                    continue
            if not ranked:
                # Video pages show their button only after a while (up to 5 minutes).
                if idle_since is None:
                    idle_since = time.time()
                    steps[-1]["isVideoWithTimedButton"] = True
                    direct_address = hidden_checkout_address(page)
                    if direct_address:
                        page.goto(direct_address, wait_until="domcontentloaded", timeout=45000)
                        page.wait_for_timeout(2000)
                        continue
                start_players(page)
                if time.time() - idle_since > MAXIMUM_WAIT_FOR_BUTTON_SECONDS:
                    stop_reason = "nothing left to click"
                    break
                if not wait_for_change(page, state, 5.0):
                    tried.clear()  # a slow page may have ignored the click: press the buttons again
                continue
            idle_since = None
            choice = ranked[0]
            tried.add(choice["text"])
            try:
                page.locator(f'[data-openspy-i="{choice["index"]}"]').first.click(timeout=4000)
            except Exception:
                continue
            wait_for_change(page, state)
        else:
            stop_reason = "no progress"
        browser.close()
    save_item = {
        "kind": "funnel", "source": "skill", "entryUrl": address,
        "steps": [{"url": s["url"], **({"title": s["title"]} if s["title"] else {})} for s in steps],
    }
    if ad_id:
        save_item["adId"] = ad_id
    if checkout and checkout["price"]:
        save_item["price"] = checkout["price"]
    return {"saveItem": save_item, "steps": steps, "checkout": checkout, "stopReason": stop_reason, "outDirectory": os.path.abspath(out_directory)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("address")
    parser.add_argument("--out", default="openspy-funnel")
    parser.add_argument("--ad-id")
    parser.add_argument("--max-steps", type=int, default=40, help="At most 40 (what save_spy accepts)")
    parser.add_argument("--headed", action="store_true")
    arguments = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    ad_id = arguments.ad_id if arguments.ad_id and re.fullmatch(r"\d{5,25}", arguments.ad_id) else None
    report = walk(arguments.address, arguments.out, ad_id, min(arguments.max_steps, 40), arguments.headed)
    with open(os.path.join(arguments.out, "funnel.json"), "w", encoding="utf-8") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2)
    json.dump(report, sys.stdout, ensure_ascii=False)


if __name__ == "__main__":
    main()
