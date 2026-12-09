"""Exercise 4 - Using ParamSets: compare two "relevance algorithms" side by side.

Tutorial: https://solr.apache.org/guide/solr/latest/getting-started/tutorial-paramsets.html
A ParamSet is a named bundle of request parameters stored in Solr (Request
Parameters API, /config/params). Clients just pass useParams=<name>, so you can
A/B-test ranking logic without changing application code.
"""
from films_setup import recreate_films
from solr_client import banner, get, post_json, show_docs

recreate_films({"add-field": [
    {"name": "name", "type": "text_general", "multiValued": False, "stored": True},
    {"name": "initial_release_date", "type": "pdate", "stored": True},
]})

Q = "/solr/films/query"

banner("Warm-up: name:batman")
show_docs(get(Q, {"q": "name:batman", "fl": "id,name"}), ("name",))

banner('Superhero movies:  fq=genre:"Superhero movie"')
show_docs(get(Q, {"q": "*:*", "fq": 'genre:"Superhero movie"', "fl": "name"}), ("name",), limit=5)

banner("Baseline search 'harry potter' (default lucene parser, q.op=OR)")
show_docs(get(Q, {"q": "name:harry potter", "fl": "name,score"}), ("name", "score"), limit=6)
print("  ^ 'Dumb & Dumberer: When Harry Met Lloyd' sneaks in: OR matches just 'harry'.")

banner("Define two ParamSets via the Request Parameters API")
# NB: the tutorial's JSON repeats the "set" key twice; most JSON parsers keep only
# the last one, so we put both paramsets inside ONE "set" object.
post_json("/solr/films/config/params", {"set": {
    "algo_a": {"defType": "dismax", "qf": "name"},
    "algo_b": {"defType": "dismax", "qf": "name", "mm": "100%"},
}})
print(get("/solr/films/config/params", show=False)["response"]["params"].keys())

banner("Algorithm A  (useParams=algo_a): dismax over name")
show_docs(get(Q, {"q": "harry potter", "useParams": "algo_a", "fl": "name,score"}),
          ("name", "score"))

banner("Algorithm B  (useParams=algo_b): dismax + mm=100% (ALL words must match)")
show_docs(get(Q, {"q": "harry potter", "useParams": "algo_b", "fl": "name,score"}),
          ("name", "score"))
print("\nSame client query, different behaviour - only the useParams value changed.")
