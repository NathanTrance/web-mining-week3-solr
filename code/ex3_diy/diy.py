"""Exercise 3 - Index Your Own Data.

  python diy.py handler   # add /update/extract (Tika) to the localDocs collection
  python diy.py demo      # search, update and delete documents
"""
import os
import sys
import time

import requests

from solr_client import SOLR, banner, get, post_json, show_docs

C = "localDocs"
HERE = os.path.dirname(os.path.abspath(__file__))


def handler():
    banner("Add request handler /update/extract -> ExtractingRequestHandler (talks to Tika)")
    spec = {
        "name": "/update/extract",
        "class": "solr.extraction.ExtractingRequestHandler",
        "tikaserver.url": "http://localhost:9998",
        "defaults": {"lowernames": "true", "captureAttr": "true"},
    }
    # The configset outlives `bin/solr delete`, so on a re-run the handler may
    # already exist -> use update-requesthandler instead of add-requesthandler.
    overlay = get(f"/solr/{C}/config/overlay", show=False)["overlay"]
    verb = "update" if "/update/extract" in overlay.get("requestHandler", {}) else "add"
    post_json(f"/solr/{C}/config", {f"{verb}-requesthandler": spec})

    banner("Copy Tika's `content` field into `_text_` (the default search field)")
    # Without this, plain queries like q=SolrCloud find nothing: Tika writes the body
    # text to `content`, but the _default configset searches `_text_` (df=_text_).
    # A copyField needs its source to exist, and schemaless mode would only create
    # `content` on first index, so declare it explicitly first.
    names = {f["name"] for f in get(f"/solr/{C}/schema/fields", show=False)["fields"]}
    if "content" not in names:
        post_json(f"/solr/{C}/schema", {"add-field": {
            "name": "content", "type": "text_general", "multiValued": True, "stored": True}})
    existing = get(f"/solr/{C}/schema/copyfields", {"source.fl": "content"}, show=False)
    if any(cf["dest"] == "_text_" for cf in existing["copyFields"]):
        print("  copy field content -> _text_ already present")
    else:
        post_json(f"/solr/{C}/schema",
                  {"add-copy-field": {"source": "content", "dest": "_text_"}})


def extract_one(path, doc_id):
    """What `bin/solr post` does for a binary file: send it to /update/extract."""
    with open(path, "rb") as f:
        r = requests.post(f"{SOLR}/solr/{C}/update/extract",
                          params={"literal.id": doc_id, "commit": "true"},
                          files={"file": (os.path.basename(path), f)}, timeout=120)
    print(f"POST /update/extract  {os.path.basename(path)} -> HTTP {r.status_code}")
    r.raise_for_status()


def demo():
    S = f"/solr/{C}/select"
    fl = "id,content_type,title,score"

    banner("What got indexed?  (Tika extracted text + metadata into fields)")
    r = get(S, {"q": "*:*", "fl": "id,content_type", "rows": 20})
    for d in r["response"]["docs"]:
        print("   -", os.path.basename(d["id"]), "|", (d.get("content_type") or ["?"])[0])
    print("  numFound =", r["response"]["numFound"])

    banner("Full-text search INSIDE the lecture PDF:  q=SolrCloud"
           "  (0 hits if you didn't copy Web_mining_week3.pdf into sample_docs)")
    show_docs(get(S, {"q": "SolrCloud", "fl": fl}), ("id", "content_type"))

    banner("Search the notes:  q=\"inverted index\"")
    show_docs(get(S, {"q": '"inverted index"', "fl": fl}), ("id",))

    banner("Facet on content type (content_type_str = exact string copy of the text field)")
    r = get(S, {"q": "*:*", "rows": 0, "facet": "true", "facet.field": "content_type_str"})
    vals = r["facet_counts"]["facet_fields"]["content_type_str"]
    for t, n in zip(vals[::2], vals[1::2]):
        print(f"    {t:<45} {n}")

    banner("UPDATE: add a document by hand, then overwrite it (same id = replace)")
    post_json(f"/solr/{C}/update", [{"id": "manual-1", "title": "Version 1", "_text_": "draft"}],
              params={"commit": "true"})
    show_docs(get(S, {"q": "id:manual-1", "fl": "id,title"}), ("id", "title"))
    post_json(f"/solr/{C}/update", [{"id": "manual-1", "title": "Version 2 (replaced)"}],
              params={"commit": "true"})
    show_docs(get(S, {"q": "id:manual-1", "fl": "id,title"}), ("id", "title"))

    banner("Atomic update: change ONE field without resending the doc")
    post_json(f"/solr/{C}/update", [{"id": "manual-1", "title": {"set": "Version 3 (atomic)"}}],
              params={"commit": "true"})
    show_docs(get(S, {"q": "id:manual-1", "fl": "id,title"}), ("id", "title"))

    banner("DELETE by id")
    post_json(f"/solr/{C}/update", {"delete": {"id": "manual-1"}}, params={"commit": "true"})
    print("  numFound for id:manual-1 =", get(S, {"q": "id:manual-1"}, show=False)["response"]["numFound"])

    banner("DELETE by query: every plain-text file  ({!prefix f=content_type_str}text/plain)")
    before = get(S, {"q": "*:*", "rows": 0}, show=False)["response"]["numFound"]
    post_json(f"/solr/{C}/update", {"delete": {"query": "{!prefix f=content_type_str}text/plain"}},
              params={"commit": "true"})
    time.sleep(1)
    after = get(S, {"q": "*:*", "rows": 0}, show=False)["response"]["numFound"]
    print(f"  docs before={before} after={after}")

    banner("Re-index one file directly through /update/extract (what bin/solr post does)")
    extract_one(os.path.join(HERE, "sample_docs", "web_mining_notes.txt"), "notes-reindexed")
    show_docs(get(S, {"q": "PageRank", "fl": "id"}), ("id",))

    print("\n(The tutorial's 'delete everything' is:  {\"delete\": {\"query\": \"*:*\"}}  - not run here,")
    print(" so the collection stays available for screenshots.)")


if __name__ == "__main__":
    {"handler": handler, "demo": demo}[sys.argv[1]]()
