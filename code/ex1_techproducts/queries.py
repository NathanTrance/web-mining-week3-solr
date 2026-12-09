"""Exercise 1 - the searches from the techproducts tutorial, with explanations."""
from solr_client import banner, get, show_docs

C = "/solr/techproducts/select"

QUERIES = [
    ("Everything (match-all)", {"q": "*:*"}, "returns every doc; rows defaults to 10"),
    ("Single term", {"q": "foundation"}, "searches the default field (_text_ catch-all)"),
    ("Restrict returned fields", {"q": "foundation", "fl": "id"}, "fl = field list"),
    ("Field search", {"q": "cat:electronics"}, "only looks inside the cat field"),
    ("Same word, any field", {"q": "electronics"}, "more hits than cat:electronics"),
    ("Phrase search", {"q": '"CAS latency"'}, "words must appear together, in order"),
    ("Both terms required", {"q": "+electronics +music"}, "+ means MUST"),
    ("Required + excluded", {"q": "+electronics -music"}, "- means MUST NOT"),
    ("Sort + filter query", {"q": "*:*", "fq": "inStock:true", "sort": "price desc",
                             "fl": "id,name,price"}, "fq filters without affecting score"),
]

for title, params, why in QUERIES:
    banner(f"{title}:  {params}")
    print("  why:", why)
    show_docs(get(C, params), ("id", "name", "price"), limit=5)
