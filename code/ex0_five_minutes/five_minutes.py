"""Exercise 0 - Five Minutes to Searching!

Mirrors https://solr.apache.org/guide/solr/latest/getting-started/tutorial-five-minutes.html
using HTTP calls from Python (no curl quoting headaches on Windows).

Prerequisite: Solr is running (run.sh starts it for you).
"""
import os
import time

from solr_client import banner, collection_exists, get, post_json, show_docs

COLL = "techproducts"
HERE = os.path.dirname(os.path.abspath(__file__))
SOLR_DIR = os.environ.get("SOLR_DIR", os.path.join(HERE, "..", "..", "solr", "solr-10.1.0"))

# ---------------------------------------------------------------- 1. collection
banner("Step 1 - Create a collection (V2 API: POST /api/collections)")
if collection_exists(COLL):
    print(f"  collection '{COLL}' already exists - deleting it so the run is repeatable")
    get("/solr/admin/collections", {"action": "DELETE", "name": COLL})
resp = post_json("/api/collections", {"name": COLL, "numShards": 1, "replicationFactor": 1})
print("  ->", resp.get("responseHeader"))

# ---------------------------------------------------------------- 2. schema
banner("Step 2 - Define a schema (Schema API: add-field)")
# NOTE: the tutorial uses POST /api/collections/<c>/schema, but Solr 10.1 answers
# 405 Method Not Allowed there. The V1 path /solr/<c>/schema works.
fields = [
    {"name": "name", "type": "text_general", "multiValued": False},
    {"name": "cat", "type": "string", "multiValued": True},
    {"name": "manu", "type": "string"},
    {"name": "features", "type": "text_general", "multiValued": True},
    {"name": "weight", "type": "pfloat"},
    {"name": "price", "type": "pfloat"},
    {"name": "popularity", "type": "pint"},
    {"name": "inStock", "type": "boolean", "stored": True},
    {"name": "store", "type": "location"},
]
post_json(f"/solr/{COLL}/schema", {"add-field": fields})
print(f"  added {len(fields)} fields")

# ---------------------------------------------------------------- 3. index
banner("Step 3 - Index documents (one doc, then a batch of two)")
doc1 = {
    "id": "978-0641723445", "cat": ["book", "hardcover"], "name": "The Lightning Thief",
    "author": "Rick Riordan", "series_t": "Percy Jackson and the Olympians", "sequence_i": 1,
    "genre_s": "fantasy", "inStock": True, "price": 12.50, "pages_i": 384,
}
doc2 = {
    "id": "978-1423103349", "cat": ["book", "paperback"], "name": "The Sea of Monsters",
    "author": "Rick Riordan", "series_t": "Percy Jackson and the Olympians", "sequence_i": 2,
    "genre_s": "fantasy", "inStock": True, "price": 6.49, "pages_i": 304,
}
post_json(f"/api/collections/{COLL}/update", doc1)
post_json(f"/api/collections/{COLL}/update", [doc1, doc2])

banner("Step 3b - Search right after indexing (before our explicit commit)")
# The tutorial warns docs are invisible until a commit. In our Solr 10.1 run they
# were already visible here (the V2 update call made them searchable). Either
# way, commit=true or autoCommit (step 5) is what guarantees durability+visibility.
show_docs(get(f"/solr/{COLL}/select", {"q": "*:*"}))

banner("Step 4 - Index a whole file (books.json) and COMMIT")
import json  # noqa: E402

with open(os.path.join(SOLR_DIR, "example", "exampledocs", "books.json"), encoding="utf-8") as f:
    books = json.load(f)
post_json(f"/api/collections/{COLL}/update", books, params={"commit": "true"})
print(f"  posted {len(books)} books from example/exampledocs/books.json")

banner("Step 5 - Turn on auto-commit every 15 s (Config API)")
post_json(f"/api/collections/{COLL}/config",
          {"set-property": {"updateHandler.autoCommit.maxTime": 15000}})

# ---------------------------------------------------------------- 4. search
time.sleep(1)
banner("Step 6 - Basic searches")
print("All documents  q=*:*")
show_docs(get(f"/solr/{COLL}/select", {"q": "*:*"}), ("id", "name", "price"))
print("\nField query  q=name:lightning")
show_docs(get(f"/solr/{COLL}/select", {"q": "name:lightning"}), ("id", "name", "author"))
print("\nAuthor + sort by price  q=author:Riordan&sort=price asc")
show_docs(get(f"/solr/{COLL}/select", {"q": "author:Riordan", "sort": "price asc"}),
          ("name", "price"))

print("\nDone. Open http://localhost:8983/solr/#/techproducts/query to try more queries.")
