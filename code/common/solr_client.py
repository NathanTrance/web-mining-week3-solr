"""Tiny helper shared by every exercise script.

Uses plain HTTP (the `requests` library) so the same code works on Windows,
macOS and Linux without fighting shell quoting rules for curl.
"""
import json
import os
import sys

import requests

SOLR = os.environ.get("SOLR_URL", "http://localhost:8983")

# Windows consoles default to cp1252; force UTF-8 so non-English text prints.
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except AttributeError:
        pass


def banner(title):
    print("\n" + "=" * 70)
    print(title)
    print("=" * 70)


def get(path, params=None, show=True):
    """GET {SOLR}{path} and return the parsed JSON."""
    r = requests.get(SOLR + path, params=params, timeout=60)
    if show:
        print(f"GET {r.url}")
    _check(r)
    return r.json()


def post_json(path, payload, params=None, show=True):
    """POST a JSON body (dict/list) and return the parsed JSON response."""
    r = requests.post(SOLR + path, params=params, json=payload, timeout=120)
    if show:
        print(f"POST {r.url}\n  body: {json.dumps(payload)[:200]}")
    _check(r)
    return r.json()


def put_file(path, file_path):
    with open(file_path, "rb") as f:
        r = requests.put(SOLR + path, data=f, timeout=300)
    print(f"PUT {r.url} <- {file_path}")
    _check(r)
    return r.json() if r.text.strip() else {}


def _check(r):
    if r.status_code >= 400:
        print(f"  !! HTTP {r.status_code}: {r.text[:500]}")
        r.raise_for_status()


def show_docs(resp, fields=("id", "name"), limit=10):
    """Print numFound and the first few documents."""
    res = resp["response"]
    print(f"  numFound = {res['numFound']}")
    for d in res["docs"][:limit]:
        parts = []
        for f in fields:
            if f in d:
                v = d[f]
                if isinstance(v, list) and len(v) == 1:
                    v = v[0]
                parts.append(f"{f}={v}")
        print("   -", ", ".join(parts))


def show_facet_field(resp, field, limit=10):
    vals = resp["facet_counts"]["facet_fields"][field]
    pairs = list(zip(vals[::2], vals[1::2]))
    print(f"  facet {field}:")
    for term, count in pairs[:limit]:
        print(f"    {term:<30} {count}")
    return pairs


def collection_exists(name):
    data = get("/solr/admin/collections", {"action": "LIST"}, show=False)
    return name in data.get("collections", [])


if __name__ == "__main__":
    try:
        info = get("/solr/admin/info/system", show=False)
        print("Solr", info["lucene"]["solr-spec-version"], "is up at", SOLR,
              "| mode:", info.get("mode"))
    except Exception as e:  # noqa: BLE001
        print("Solr is NOT reachable at", SOLR, "->", e)
        sys.exit(1)
