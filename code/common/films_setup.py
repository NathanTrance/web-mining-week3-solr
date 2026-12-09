"""Shared helper for Exercises 4 and 5: (re)create the `films` collection with a
given set of schema changes, then index example/films/films.json."""
import json
import os

from solr_client import banner, collection_exists, get, post_json

HERE = os.path.dirname(os.path.abspath(__file__))
SOLR_DIR = os.environ.get("SOLR_DIR", os.path.join(HERE, "..", "..", "solr", "solr-10.1.0"))
FILMS_JSON = os.path.join(SOLR_DIR, "example", "films", "films.json")


def recreate_films(schema_payload, shards=1, replicas=1):
    banner("Re-create the films collection (_default configset)")
    if collection_exists("films"):
        get("/solr/admin/collections", {"action": "DELETE", "name": "films"})
    # Delete the old configset too, so earlier schema edits do not leak in.
    configs = get("/solr/admin/configs", {"action": "LIST"}, show=False)["configSets"]
    for name in ("films", "films.AUTOCREATED"):
        if name in configs:
            get("/solr/admin/configs", {"action": "DELETE", "name": name})
    # No collection.configName -> Solr copies _default into "films.AUTOCREATED".
    get("/solr/admin/collections", {"action": "CREATE", "name": "films",
                                    "numShards": shards, "replicationFactor": replicas})

    banner("Schema changes BEFORE indexing")
    post_json("/solr/films/schema", schema_payload)

    banner("Index example/films/films.json (1100 films)")
    with open(FILMS_JSON, encoding="utf-8") as f:
        films = json.load(f)
    post_json("/solr/films/update", films, params={"commit": "true"}, show=False)
    n = get("/solr/films/select", {"q": "*:*", "rows": 0}, show=False)["response"]["numFound"]
    print(f"  indexed {n} films")
