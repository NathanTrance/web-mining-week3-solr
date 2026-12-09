"""Exercise 7 - Sentiment analysis at index time with OpenNLP's DocumentCategorizer.

Every document sent through the `sentimentClassifier` update processor gets its
`name` text classified by a BERT model (ONNX), and the label is written into
`name_sentiment` (very bad / bad / neutral / good / very good).

Usage: python sentiment.py <folder with model.onnx and vocab.txt>
"""
import os
import sys

from solr_client import banner, collection_exists, get, post_json, put_file, show_facet_field

MODEL_DIR = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
    os.path.dirname(__file__), "..", "..", "downloads", "sentiment")
C = "sentiment"

banner("3. Create the 'sentiment' collection")
if collection_exists(C):
    get("/solr/admin/collections", {"action": "DELETE", "name": C})
get("/solr/admin/collections", {"action": "CREATE", "name": C, "numShards": 1,
                                "replicationFactor": 1})

banner("4. Fields: name (input text) and name_sentiment (model output)")
for f in ("name", "name_sentiment"):
    post_json(f"/solr/{C}/schema", {"add-field": {"name": f, "type": "string", "stored": True}})

banner("5. Upload model + vocab to Solr's cluster FileStore")
put_file("/api/cluster/filestore/files/models/sentiment/vocab.txt",
         os.path.join(MODEL_DIR, "vocab.txt"))
put_file("/api/cluster/filestore/files/models/sentiment/model.onnx",
         os.path.join(MODEL_DIR, "model.onnx"))

banner("6. Register the update processor (Config API)")
post_json(f"/solr/{C}/config", {"add-updateprocessor": {
    "name": "sentimentClassifier",
    "class": "solr.processor.DocumentCategorizerUpdateProcessorFactory",
    "modelFile": "models/sentiment/model.onnx",
    "vocabFile": "models/sentiment/vocab.txt",
    "source": "name",
    "dest": "name_sentiment",
}})

banner("7. Index reviews THROUGH the processor (?processor=sentimentClassifier)")
reviews = [
    {"id": "good", "name": "that was an awesome movie!"},
    {"id": "bad", "name": "that movie was bad and terrible"},
    {"id": "r3", "name": "Solr made our search ten times faster, I love it"},
    {"id": "r4", "name": "the lecture was okay, nothing special"},
    {"id": "r5", "name": "worst customer service ever, never again"},
    {"id": "r6", "name": "pretty good phone but the battery could be better"},
    {"id": "r7", "name": "ce film est magnifique, je l'adore"},  # French: supported language
    # Vietnamese ("this film is great, I really like it"). The model was trained on
    # EN/NL/DE/FR/ES/IT only, so expect a WRONG label here - know your model's limits!
    {"id": "r8", "name": "phim này hay quá, tôi rất thích"},
]
post_json(f"/solr/{C}/update/json", reviews,
          params={"processor": "sentimentClassifier", "commit": "true"})

banner("8. Results: the model's label for each text")
r = get(f"/solr/{C}/select", {"q": "*:*", "fl": "id,name,name_sentiment", "rows": 20})
for d in r["response"]["docs"]:
    print(f"    {d['name_sentiment']:<10} | {d['name']}")

banner("Use it: facet on sentiment, filter to the positive ones")
show_facet_field(get(f"/solr/{C}/select", {"q": "*:*", "rows": 0, "facet": "true",
                                           "facet.field": "name_sentiment"}), "name_sentiment")
r = get(f"/solr/{C}/select", {"q": "*:*", "fq": 'name_sentiment:("very good" OR "good")',
                              "fl": "name"})
print("  positive:", [d["name"] for d in r["response"]["docs"]])
