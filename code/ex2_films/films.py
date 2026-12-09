"""Exercise 2 - Index Films Data: schema design + faceting.

Tutorial: https://solr.apache.org/guide/solr/latest/getting-started/tutorial-films.html
Assumes the 2-node cluster from Exercise 1 is running (run.sh creates the collection
and posts films.json; this script does the schema + facet parts).

Usage:  python films.py schema     # run BEFORE indexing
        python films.py facets     # run AFTER indexing
"""
import sys

from solr_client import banner, get, post_json, show_docs, show_facet_field

C = "films"


def schema():
    banner("Why touch the schema?  The _default configset is 'schemaless':")
    print("  Solr guesses a type from the FIRST value it sees. The first film name is")
    print("  '.45', which looks like a number -> the field would become a float and")
    print("  every other title would fail. So we declare `name` ourselves first.")

    banner("Add field: name (text_general, single-valued)")
    post_json(f"/solr/{C}/schema", {"add-field": {
        "name": "name", "type": "text_general", "multiValued": False, "stored": True}})

    banner("Add copy field: every field (*) -> _text_ (the default search field)")
    post_json(f"/solr/{C}/schema", {"add-copy-field": {"source": "*", "dest": "_text_"}})


def facets():
    S = f"/solr/{C}/select"

    banner("Sanity checks")
    show_docs(get(S, {"q": "*:*", "rows": 3}), ("id", "name", "genre"))
    print("\n  keyword 'comedy':")
    show_docs(get(S, {"q": "comedy", "rows": 3}), ("name", "genre"))

    banner("1. Field facet: how many films per genre?   facet.field=genre_str")
    r = get(S, {"q": "*:*", "rows": 0, "facet": "true", "facet.field": "genre_str"})
    show_facet_field(r, "genre_str")

    banner("2. Same facet, only buckets with >= 200 films   facet.mincount=200")
    r = get(S, {"q": "*:*", "rows": 0, "facet": "on", "facet.field": "genre_str",
                "facet.mincount": 200})
    show_facet_field(r, "genre_str")

    banner("3. Range facet: films per release year over the last 25 years")
    r = get(S, {"q": "*:*", "rows": 0, "facet": "true",
                "facet.range": "initial_release_date",
                "facet.range.start": "NOW/YEAR-25YEAR",
                "facet.range.end": "NOW", "facet.range.gap": "+1YEAR"})
    counts = r["facet_counts"]["facet_ranges"]["initial_release_date"]["counts"]
    for year, n in zip(counts[::2], counts[1::2]):
        print(f"    {year[:4]}  {'#' * (n // 4)} {n}")

    banner("4. Pivot facet: genre -> top directors   facet.pivot=genre_str,directed_by_str")
    r = get(S, {"q": "*:*", "rows": 0, "facet": "on",
                "facet.pivot": "genre_str,directed_by_str", "facet.limit": 3})
    for g in r["facet_counts"]["facet_pivot"]["genre_str,directed_by_str"]:
        subs = ", ".join(f"{d['value']} ({d['count']})" for d in g.get("pivot", []))
        print(f"    {g['value']:<16} {g['count']:>4}  ->  {subs}")

    banner("5. Facets follow the query: genres of films matching 'comedy'")
    r = get(S, {"q": "comedy", "rows": 0, "facet": "true", "facet.field": "genre_str",
                "facet.limit": 5})
    show_facet_field(r, "genre_str")


if __name__ == "__main__":
    {"schema": schema, "facets": facets}[sys.argv[1] if len(sys.argv) > 1 else "facets"]()
