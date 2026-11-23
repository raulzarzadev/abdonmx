"""Check the public SEO pages and the booking entry point with no dependencies."""
import os
import urllib.request
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from urllib.parse import urljoin

DOMAIN = "https://abdon.mx"
BASE = os.environ.get("MONITOR_BASE", DOMAIN)
SWIM = "/natacion-lomas-verdes/"
PAGES = ["/", SWIM, SWIM + "primera-clase/", SWIM + "primer-triatlon/"]


def read(path):
    with urllib.request.urlopen(urljoin(BASE, path), timeout=20) as response:
        return response.read().decode()


def check(ok, detail):
    if not ok:
        raise RuntimeError(detail)


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags = []

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))

    def values(self, tag, key, **match):
        return [a.get(key) for t, a in self.tags if t == tag and
                all(a.get(k) == v for k, v in match.items())]


sitemap = ET.fromstring(read("/sitemap.xml"))
urls = {node.text for node in sitemap.findall("{*}url/{*}loc")}
check(all(DOMAIN + p in urls for p in PAGES), "Sitemap incompleto")
check(DOMAIN + "/sitemap.xml" in read("/robots.txt"), "Falta sitemap en robots")
summary = read("/llms.txt")
for path in PAGES:
    page = Page()
    page.feed(read(path))
    links = page.values("a", "href")
    check(page.values("link", "href", rel="canonical") == [DOMAIN + path], path + " canonical")
    check(len(page.values("h1", "id")) == 1, path + " encabezado")
    check(any(href and href.startswith("https://wa.me/") for href in links), path + " WhatsApp")
    check(DOMAIN + path in summary, path + " llms.txt")
    if path == "/":
        check(SWIM in links, "Falta enlace al servicio")
        check(page.values("div", "data-cliente", id="agenda"), "Falta agenda")
        check(page.values("script", "src", src="https://nadamas.app/widget.js"), "Falta widget")
    elif path == SWIM:
        check(set(PAGES[2:]).issubset(links), "Faltan enlaces a las guías")
    if path != "/":
        check("/#agenda" in links, path + " enlace a agenda")
    print("OK", path)
