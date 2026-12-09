"""Exercise 5 - Using Vectors: dense vector (kNN) search and hybrid ranking.

Tutorial: https://solr.apache.org/guide/solr/latest/getting-started/tutorial-vectors.html
films.json already contains a 10-dimensional `film_vector` per film. We declare a
DenseVectorField (HNSW index, cosine similarity) and then run kNN queries.
"""
from films_setup import recreate_films
from solr_client import banner, get, show_docs

recreate_films({
    "add-field-type": {"name": "knn_vector_10", "class": "solr.DenseVectorField",
                       "vectorDimension": 10, "similarityFunction": "cosine",
                       "knnAlgorithm": "hnsw"},
    "add-field": [
        {"name": "film_vector", "type": "knn_vector_10", "indexed": True, "stored": True},
        {"name": "name", "type": "text_general", "multiValued": False, "stored": True},
        {"name": "initial_release_date", "type": "pdate", "stored": True},
    ],
})

Q = "/solr/films/query"
# "User taste" vector = average of Finding Nemo, Bee Movie, Harry Potter 2
V = "[-0.1784,0.0096,-0.1455,0.4167,-0.1148,-0.0053,-0.0651,-0.0415,0.0859,-0.1789]"
WATCHED = '-id:("/en/finding_nemo" "/en/bee_movie" "/en/harry_potter_and_the_chamber_of_secrets_2002")'
FL = "name,score"


def run(title, params, fields=("name", "score"), limit=10):
    banner(title)
    show_docs(get(Q, {"fl": FL, **params}), fields, limit=limit)


banner("Where does the query vector come from?")
r = get(Q, {"q": 'name:("Finding Nemo" OR "Bee Movie" OR "Harry Potter and the Chamber of Secrets")',
            "fl": "name,film_vector"})
for d in r["response"]["docs"]:
    print(f"   {d['name']:<45} {[round(x, 3) for x in d['film_vector']][:4]}...")
print("   average of the three ->", V)

run("1. kNN: 10 films closest to the user's taste vector",
    {"q": "{!knn f=film_vector topK=10}" + V})
run("2. Same, but hide films the user already watched (fq)",
    {"q": "{!knn f=film_vector topK=10}" + V, "fq": WATCHED})
run("3. Seed query: pre-filter HNSW entry points to genre:Family",
    {"q": "{!knn f=film_vector topK=10 seedQuery=$seedQuery}" + V, "seedQuery": "genre:Family"})
run("4. Re-rank: keyword search 'animation', top 5 re-scored by vector similarity",
    {"q": "genre:animation", "rqq": "{!knn f=film_vector topK=10000}" + V,
     "rq": "{!rerank reRankQuery=$rqq reRankDocs=5 reRankWeight=2}"}, limit=5)
run("5. kNN as a FILTER: 'cinderella' films inside the 50 nearest neighbours",
    {"q": "name:cinderella", "fq": "{!knn f=film_vector topK=50}" + V})
run("6. Hybrid: 'batman' scored 70% keyword (BM25) + 30% vector similarity",
    {"q": "name:batman", "q_lexical": "{!edismax v=$q}",
     "q_vector": "{!knn f=film_vector topK=10000}" + V,
     "score_combined": "sum(mul(scale($q_lexical,0,1),0.7),mul(scale($q_vector,0,1),0.3))",
     "sort": "$score_combined desc", "fl": "name,score,$q_lexical,$q_vector,$score_combined"},
    fields=("name", "$q_lexical", "$q_vector", "$score_combined"))
