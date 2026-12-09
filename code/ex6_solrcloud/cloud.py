"""Exercise 6 - SolrCloud with the Collections API.

Shows how a collection is split into shards, how replicas are spread over nodes,
and how to scale out by adding a replica on a freshly started node.
"""
import time

from solr_client import banner, collection_exists, get, post_json

COLL = "cloudDemo"


def live_nodes():
    return get("/solr/admin/collections", {"action": "CLUSTERSTATUS"}, show=False)[
        "cluster"]["live_nodes"]


def layout(coll):
    st = get("/solr/admin/collections", {"action": "CLUSTERSTATUS", "collection": coll},
             show=False)["cluster"]["collections"][coll]
    for shard, info in sorted(st["shards"].items()):
        reps = []
        for r in info["replicas"].values():
            leader = "*" if r.get("leader") == "true" else " "
            reps.append(f"{leader}{r['node_name'].split('_')[0]}({r['state']})")
        print(f"    {shard:<8} range={info['range']:<20} replicas: {', '.join(reps)}")
    print("    (* = shard leader)")


banner("Live nodes registered in ZooKeeper")
for n in live_nodes():
    print("   -", n)

banner(f"Create '{COLL}': 3 shards x 2 replicas spread over the cluster")
if collection_exists(COLL):
    get("/solr/admin/collections", {"action": "DELETE", "name": COLL})
get("/solr/admin/collections", {"action": "CREATE", "name": COLL, "numShards": 3,
                                "replicationFactor": 2})
layout(COLL)

banner("Turn OFF schemaless field guessing for this collection (production best practice)")
post_json(f"/solr/{COLL}/config", {"set-user-property": {"update.autoCreateFields": "false"}})

banner("Index 30 docs - the router hashes each id to one shard")
docs = [{"id": f"doc-{i}", "title_s": f"Document {i}"} for i in range(30)]
post_json(f"/solr/{COLL}/update", docs, params={"commit": "true"}, show=False)
for shard in ("shard1", "shard2", "shard3"):
    n = get(f"/solr/{COLL}/select", {"q": "*:*", "rows": 0, "shards": shard},
            show=False)["response"]["numFound"]
    print(f"    {shard}: {n} docs")
print("    total:", get(f"/solr/{COLL}/select", {"q": "*:*", "rows": 0},
                         show=False)["response"]["numFound"])

banner("Scale out: ADDREPLICA - give shard1 a copy on a node that does not have one yet")
st = get("/solr/admin/collections", {"action": "CLUSTERSTATUS", "collection": COLL},
         show=False)["cluster"]["collections"][COLL]
has_shard1 = {r["node_name"] for r in st["shards"]["shard1"]["replicas"].values()}
target = next((n for n in live_nodes() if n not in has_shard1), None)
if target:
    get("/solr/admin/collections", {"action": "ADDREPLICA", "collection": COLL,
                                    "shard": "shard1", "node": target})
    time.sleep(2)
    layout(COLL)
    print(f"    -> shard1 now lives on all three nodes; any one node can die and shard1 survives")

banner("Fault tolerance: the query still works while asking a single node")
for port in (8983, 7574, 8987):
    try:
        import requests
        r = requests.get(f"http://localhost:{port}/solr/{COLL}/select",
                         params={"q": "*:*", "rows": 0}, timeout=10).json()
        print(f"    via :{port} -> numFound={r['response']['numFound']}")
    except Exception as e:  # noqa: BLE001
        print(f"    via :{port} -> not reachable ({type(e).__name__})")
