"""Run: python3 -m unittest scripts/test_walk_funnel.py (needs `playwright` and its Chromium; no internet)."""
import functools
import http.server
import os
import sys
import tempfile
import threading
import unittest

sys.path.insert(0, os.path.dirname(__file__))
from walk_funnel import find_price, hidden_checkout_address, walk  # noqa: E402

# A saved quiz funnel: quiz (2 questions) -> offer page -> checkout with R$ 5,00.
PAGES = {'video': '<!doctype html><html><meta charset="utf-8"><head><title>VSL</title></head><body><h1>Assista ao vídeo</h1><div class="player" id="player" style="padding:30px;background:#ccc">Toque para assistir</div><div id="slot"></div><script>document.getElementById("player").onclick=function(){setTimeout(function(){document.getElementById("slot").innerHTML="<a href=\\"checkout.html\\" style=\\"display:block;padding:20px\\">QUERO COMPRAR</a>"},2500)}</script></body></html>', 'form': '<!doctype html><html><meta charset="utf-8"><head><title>Dados</title></head><body><h1>Qual o seu nome?</h1><input name="nome" placeholder="Seu nome"><input type="email" placeholder="Seu e-mail"><button type="button" id="go" disabled>Continuar</button><script>var f=document.querySelectorAll("input");function c(){document.getElementById("go").disabled=!(f[0].value&&f[1].value)}f.forEach(function(i){i.addEventListener("input",c)});document.getElementById("go").onclick=function(){document.body.innerHTML="<p>Analisando suas respostas...</p>";setTimeout(function(){location.href="offer.html"},3000)}</script></body></html>', 'index': '<!doctype html><html><meta charset="utf-8"><head><title>Quiz</title><style>.option{padding:16px;margin:8px;border:1px solid #333}</style></head><body>\n<div id="app"><p>Passo 1 de 2: qual é o seu objetivo?</p>\n<div class="options"><div class="option" onclick="next()">Emagrecer</div><div class="option" onclick="next()">Ganhar massa</div><div class="option" onclick="next()">Ter energia</div></div></div>\n<script>\nfunction next(){document.getElementById(\'app\').innerHTML=\'<p>Passo 2 de 2: quanto tempo você tem por dia?</p><div class="options"><div class="option" onclick="location.href=\\\'offer.html\\\'">10 minutos</div><div class="option" onclick="location.href=\\\'offer.html\\\'">30 minutos</div><div class="option" onclick="location.href=\\\'offer.html\\\'">1 hora</div></div>\'}\n</script></body></html>\n', 'offer': '<!doctype html><html><meta charset="utf-8"><head><title>Seu plano está pronto</title></head><body>\n<h1>Seu plano personalizado está pronto</h1><p>Mais de 10.000 alunas já usaram. Garantia de 7 dias.</p>\n<p>De R$ 97,00 por apenas R$ 5,00</p><a href="checkout.html" style="display:block;padding:20px;background:green">QUERO MEU PLANO</a>\n<a href="privacy.html" style="display:block;padding:20px">Política de privacidade</a></body></html>\n', 'checkout': '<!doctype html><html><meta charset="utf-8"><head><title>Finalizar compra</title></head><body>\n<h1>Finalizar compra</h1><p>Plano Personalizado</p><p>Total a pagar: R$ 5,00</p>\n<input placeholder="Nome"><input placeholder="CPF"><input placeholder="E-mail"><p>Pagamento por Pix ou cartão</p>\n<button>Pagar</button></body></html>\n'}


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *arguments):
        pass


class WalkFunnelTest(unittest.TestCase):
    def test_walks_a_quiz_funnel_to_the_checkout_and_reads_the_price(self):
        fixture = tempfile.mkdtemp()
        for name, html in PAGES.items():
            with open(os.path.join(fixture, name + ".html"), "w", encoding="utf-8") as handle:
                handle.write(html)
        handler = functools.partial(QuietHandler, directory=fixture)
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            address = f"http://127.0.0.1:{server.server_address[1]}/index.html"
            report = walk(address, tempfile.mkdtemp(), ad_id="123456789012")
        finally:
            server.shutdown()
        self.assertEqual(report["stopReason"], "checkout reached")
        self.assertEqual([s["url"].rsplit("/", 1)[-1] for s in report["steps"]], ["index.html", "index.html", "offer.html", "checkout.html"])
        self.assertEqual(report["checkout"]["price"], {"amount": 5.0, "currency": "BRL"})
        self.assertTrue(all(s["screenshotPath"] and os.path.exists(s["screenshotPath"]) for s in report["steps"]))
        self.assertEqual(report["saveItem"]["price"], {"amount": 5.0, "currency": "BRL"})
        self.assertEqual(report["saveItem"]["kind"], "funnel")

    def test_fills_the_form_and_waits_out_the_loading_screen(self):
        fixture = tempfile.mkdtemp()
        for name, html in PAGES.items():
            with open(os.path.join(fixture, name + ".html"), "w", encoding="utf-8") as handle:
                handle.write(html)
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(QuietHandler, directory=fixture))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            report = walk(f"http://127.0.0.1:{server.server_address[1]}/form.html", tempfile.mkdtemp())
        finally:
            server.shutdown()
        self.assertEqual(report["stopReason"], "checkout reached")
        self.assertEqual(report["steps"][-1]["url"].rsplit("/", 1)[-1], "checkout.html")

    def walk_page(self, name, replace=None):
        fixture = tempfile.mkdtemp()
        for page_name, html in PAGES.items():
            with open(os.path.join(fixture, page_name + ".html"), "w", encoding="utf-8") as handle:
                handle.write(html)
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(QuietHandler, directory=fixture))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            return walk(f"http://127.0.0.1:{server.server_address[1]}/{name}.html", tempfile.mkdtemp())
        finally:
            server.shutdown()

    def test_starts_the_player_so_the_timed_button_appears(self):
        report = self.walk_page("video")
        self.assertEqual(report["stopReason"], "checkout reached")
        self.assertTrue(report["steps"][0]["isVideoWithTimedButton"])

    def test_finds_a_checkout_link_hidden_by_css_on_a_video_page(self):
        from playwright.sync_api import sync_playwright

        html = '<video></video><a style="display:none" href="https://pay.hotmart.com/E99694970D">Comprar</a><a href="https://example.com/">x</a>'
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            page = browser.new_page()
            page.set_content(html)
            address = hidden_checkout_address(page)
            browser.close()
        self.assertEqual(address, "https://pay.hotmart.com/E99694970D")

    def test_price_prefers_the_total_over_the_crossed_out_price(self):
        self.assertEqual(find_price("De R$ 97,00 por R$ 5,00\nTotal: R$ 5,00"), {"amount": 5.0, "currency": "BRL"})


if __name__ == "__main__":
    unittest.main()
