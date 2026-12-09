"""Capture Solr Admin UI screenshots with Playwright driving Microsoft Edge.

Usage:  python tutorial/capture.py <shot-name> [<shot-name> ...]
        python tutorial/capture.py --list
Each shot opens a URL, optionally performs a few UI actions, and saves
tutorial/screenshots/<shot-name>.png
"""
import os
import sys

from playwright.sync_api import sync_playwright

BASE = "http://localhost:8983/solr/"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "screenshots")
VIEW = {"width": 1440, "height": 860}


def query_ui(coll, q=None, extra=None):
    """Return an action that fills the Admin UI Query form and executes it."""
    def act(page):
        page.goto(f"{BASE}#/{coll}/query")
        page.wait_for_selector("#q, textarea[name='q']", timeout=15000)
        if q is not None:
            page.fill("#q, textarea[name='q']", q)
        for sel, val in (extra or {}).items():
            page.fill(sel, val)
        page.click("button:has-text('Execute Query')")
        page.wait_for_timeout(2000)
    return act


def facet_ui(coll, q, field):
    def act(page):
        page.goto(f"{BASE}#/{coll}/query")
        page.wait_for_selector("#q", timeout=15000)
        page.fill("#q", q)
        page.fill("#rows", "0")
        page.check("#facet")
        page.wait_for_timeout(400)
        page.fill("input[name='facet.field']", field)
        page.fill("#facet_mincount", "100")
        page.click("button:has-text('Execute Query')")
        page.wait_for_timeout(2000)
    return act


def url(path, wait=2500):
    def act(page):
        page.goto(BASE + path)
        page.wait_for_timeout(wait)
    return act


def raw(full_url, wait=1500):
    def act(page):
        page.goto(full_url)
        page.wait_for_timeout(wait)
    return act


SHOTS = {
    # Installation / Ex 0
    "00_dashboard": url("#/"),
    "00_collections": url("#/~collections"),
    "ex0_collection_overview": url("#/techproducts/collection-overview"),
    "ex0_schema_name_field": url("#/techproducts/schema?field=name"),
    "ex0_query_lightning": query_ui("techproducts", "name:lightning"),
    # Ex 1
    "ex1_cloud_graph": url("#/~cloud?view=graph", 3500),
    "ex1_query_all": query_ui("techproducts", "*:*"),
    "ex1_query_foundation": query_ui("techproducts", "foundation", {"#fl": "id,name"}),
    "ex1_query_phrase": query_ui("techproducts", '"CAS latency"'),
    "ex1_query_boolean": query_ui("techproducts", "+electronics -music"),
    # Ex 2
    "ex2_schema_add_field": url("#/films/schema"),
    "ex2_query_comedy": query_ui("films", "comedy"),
    "ex2_facet_genre": facet_ui("films", "*:*", "genre_str"),
    "ex2_range_facet_json": raw("http://localhost:8983/solr/films/select?q=*:*&rows=0&facet=true"
                                "&facet.range=initial_release_date&facet.range.start=NOW/YEAR-25YEAR"
                                "&facet.range.end=NOW&facet.range.gap=%2B1YEAR"),
    "ex2_pivot_facet_json": raw("http://localhost:8983/solr/films/select?q=*:*&rows=0&facet=on"
                                "&facet.pivot=genre_str,directed_by_str&facet.pivot.mincount=4&facet.limit=3"),
    # Ex 3
    "ex3_localdocs_documents": url("#/localDocs/documents"),
    "ex3_localdocs_query": query_ui("localDocs", "SolrCloud OR \"inverted index\"", {"#fl": "id,content_type_str,score"}),
    "ex3_core_overview": url("#/localDocs/collection-overview"),
    # Ex 4
    "ex4_algo_a": raw("http://localhost:8983/solr/films/query?q=harry%20potter&useParams=algo_a&fl=id,name,score"),
    "ex4_algo_b": raw("http://localhost:8983/solr/films/query?q=harry%20potter&useParams=algo_b&fl=id,name,score"),
    "ex4_params_api": raw("http://localhost:8983/solr/films/config/params"),
    # Ex 5
    "ex5_knn": raw("http://localhost:8983/solr/films/query?fl=name,genre,score&q={!knn%20f=film_vector%20topK=10}"
                   "[-0.1784,0.0096,-0.1455,0.4167,-0.1148,-0.0053,-0.0651,-0.0415,0.0859,-0.1789]"),
    "ex5_schema_vector": url("#/films/schema?field=film_vector"),
    # Ex 6
    "ex6_cloud_graph_3nodes": url("#/~cloud?view=graph", 3500),
    "ex6_cloud_nodes": url("#/~cloud?view=nodes", 3500),
    # Ex 7
    "ex7_sentiment": raw("http://localhost:8983/solr/sentiment/select?q=*:*&fl=id,name,name_sentiment"),
}

# Slide-friendly versions: small viewport + 2x pixels -> large, crisp text once
# the image is shrunk onto a slide.  python tutorial/capture.py --deck <names>
FULL_PAGE = {"deck_ex2_facet"}
DECK_VIEW = {"width": 1000, "height": 640}
DECK_SHOTS = {
    "deck_ex0_query": query_ui("techproducts", "name:lightning", {"#fl": "id,name,author,price"}),
    "deck_ex1_phrase": query_ui("techproducts", '"CAS latency"', {"#fl": "id,name,price"}),
    "deck_ex2_facet": facet_ui("films", "*:*", "genre_str"),
    "deck_ex3_query": query_ui("localDocs", 'SolrCloud OR "inverted index"', {"#fl": "id,score"}),
}


def main(names, deck=False):
    os.makedirs(OUT, exist_ok=True)
    table = DECK_SHOTS if deck else SHOTS
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=True)
        page = browser.new_page(viewport=DECK_VIEW if deck else VIEW,
                                device_scale_factor=2 if deck else 1)
        for n in names:
            try:
                table[n](page)
                path = os.path.join(OUT, n + ".png")
                page.screenshot(path=path, full_page=n in FULL_PAGE)
                print("saved", path)
            except Exception as e:  # noqa: BLE001
                print("FAILED", n, "->", str(e).splitlines()[0])
        browser.close()


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args or args == ["--list"]:
        print("\n".join(list(SHOTS) + list(DECK_SHOTS)))
    elif args[0] == "--deck":
        main(args[1:] or list(DECK_SHOTS), deck=True)
    else:
        main(args)
