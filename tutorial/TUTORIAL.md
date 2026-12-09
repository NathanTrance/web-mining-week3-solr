# Web Mining – Week 03: Introduction to Apache Solr
### Hands-on tutorial (Exercises 0 – 7)

> Every command and output in this handout comes from a real run on **Windows 10,
> Solr 10.1.0 and Microsoft OpenJDK 21**. Full terminal logs are in [`logs/`](logs/), and
> all code is in [`../code/`](../code/README.md). Screenshots were captured from the Solr Admin UI.

---

## Contents
0. [Concepts in 2 minutes](#concepts-in-2-minutes)
1. [Installation](#installation)
2. [Exercise 0 – Five minutes to searching](#exercise-0--five-minutes-to-searching)
3. [Exercise 1 – Techproducts on a 2-node cluster](#exercise-1--techproducts-on-a-2-node-cluster)
4. [Exercise 2 – Films: schema and facets](#exercise-2--films-schema-and-facets)
5. [Exercise 3 – Index your own data](#exercise-3--index-your-own-data)
6. [Exercise 4 – ParamSets](#exercise-4--paramsets)
7. [Exercise 5 – Vector search](#exercise-5--vector-search)
8. [Exercise 6 – Getting deeper with SolrCloud](#exercise-6--getting-deeper-with-solrcloud)
9. [Exercise 7 – Sentiment analysis with OpenNLP](#exercise-7--sentiment-analysis-with-opennlp)
10. [Troubleshooting](#troubleshooting)
11. [Cheat sheet](#cheat-sheet)

---

## Concepts in 2 minutes

| Term | Meaning |
|---|---|
| **Lucene** | Java library that builds an *inverted index* (term → list of documents) and scores matches (BM25). |
| **Solr** | A search *server* around Lucene: HTTP/JSON APIs, schema, faceting, clustering, Admin UI. |
| **Document** | A set of fields (`id`, `name`, `price`, …), similar to a JSON object. |
| **Schema** | Field names and types. `text_general` is analysed (tokenised and lower-cased); `string` is exact. |
| **Collection** | A logical index. In SolrCloud it is split into **shards**, and each shard has **replicas**. |
| **Core** | One physical replica of one shard on one node. |
| **ZooKeeper** | Stores the cluster state and configsets. Solr starts an embedded one on port 9983. |
| **Commit** | Makes indexed documents durable and visible to searches. |
| **Facet** | Counts of documents per value or range, like the filters in an online shop. |

```
 client ──HTTP──▶  node :8983 ─┐         collection "techproducts"
                   node :7574 ─┼── ZK ──  shard1: replica(L) @8983, replica @7574
                   node :8987 ─┘  9983    shard2: replica(L) @8983, replica @7574
```

---

## Installation

**Requirements:** Java **21+** (Solr 10 does not start on Java 17), Python 3 with `requests`,
a **bash** shell, and about 1 GB of disk.

> All scripts are bash (`.sh`). On **Linux/macOS** use your normal terminal. On **Windows** use
> **Git Bash** (it comes with Git for Windows). The scripts detect Windows and call Solr's
> `bin/solr.cmd` launcher for you.

```bash
# 1. Java 21 (it can sit alongside an older JDK)
#    Windows: winget install Microsoft.OpenJDK.21
#    Ubuntu:  sudo apt install openjdk-21-jdk      macOS: brew install openjdk@21

# 2. Download, verify (SHA-512) and extract Solr into ./solr/
bash code/00_setup/install_solr.sh

# 3. Check everything (finds Java 21 even if an older java is first on PATH)
bash code/00_setup/check_env.sh
```

Manual equivalent: download `solr-10.1.0.tgz` from <https://solr.apache.org/downloads.html> and run
`tar zxf solr-10.1.0.tgz`.

**Start and check** (from inside the Solr folder; on Windows the launcher is `bin/solr.cmd`):

```bash
bin/solr start
bin/solr status
```

Open <http://localhost:8983/solr/>:

![Solr dashboard](screenshots/00_dashboard.png)

> ℹ️ The lecture PDF says *solr-10.0.0*. 10.0.0 is now only on the (very slow) archive
> mirror, so we use **10.1.0**, the current release in the same major version. Every
> exercise behaves the same.

---

## Exercise 0 – Five minutes to searching

`bash code/ex0_five_minutes/run.sh` → [`five_minutes.py`](../code/ex0_five_minutes/five_minutes.py)

| Step | HTTP call | Purpose |
|---|---|---|
| Create collection | `POST /api/collections` `{"name":"techproducts","numShards":1,"replicationFactor":1}` | new empty index |
| Define schema | `POST /solr/techproducts/schema` `{"add-field":[…9 fields…]}` | name=text, cat=string, price=pfloat, … |
| Index | `POST /api/collections/techproducts/update` with a doc or an array of docs | add documents |
| Commit | `…/update?commit=true` | make them durable and visible |
| Auto-commit | `POST …/config` `{"set-property":{"updateHandler.autoCommit.maxTime":15000}}` | commit every 15 s |
| Search | `GET /solr/techproducts/select?q=name:lightning` | query |

Original tutorial form (bash):
```bash
curl --request POST --url http://localhost:8983/api/collections \
  --header 'Content-Type: application/json' \
  --data '{"name":"techproducts","numShards":1,"replicationFactor":1}'
curl 'http://localhost:8983/solr/techproducts/select?q=name%3Alightning'
```

**Output (abridged):**
```
All documents  q=*:*                         numFound = 4
Field query  q=name:lightning                numFound = 1
   - id=978-0641723445, name=The Lightning Thief, author=Rick Riordan
Author + sort by price  q=author:Riordan&sort=price asc
   - name=The Sea of Monsters, price=6.49
   - name=The Lightning Thief, price=12.5
```

![Query screen](screenshots/ex0_query_lightning.png)

> ⚠️ **Tutorial vs reality:** `POST /api/collections/techproducts/schema` (V2) returns
> **405 Method Not Allowed** on Solr 10.1. The V1 endpoint `/solr/techproducts/schema` works.

**What you learned:** a collection is created by API, the schema is just JSON, and indexing a document means sending JSON to Solr.

---

## Exercise 1 – Techproducts on a 2-node cluster

`bash code/ex1_techproducts/run.sh` → [`queries.py`](../code/ex1_techproducts/queries.py)

```bash
bin/solr stop --all
bin/solr start -e cloud
#  answers: 2 nodes | 8983 | 7574 | techproducts | 2 shards | 2 replicas | sample_techproducts_configs
# (scripted form: start -e cloud --no-prompt  +  create -c techproducts --conf-dir sample_techproducts_configs --shards 2 -rf 2)
bin/solr post -c techproducts example/exampledocs
```
Output: `Created collection 'techproducts' with 2 shard(s), 2 replica(s)` and `18 files indexed.`

![Cloud graph: 2 shards x 2 replicas](screenshots/ex1_cloud_graph.png)

**Query syntax, with real hit counts:**

| Query | Meaning | numFound |
|---|---|---|
| `q=*:*` | everything | 45 |
| `q=foundation` | term in the default field | 2* |
| `q=foundation&fl=id` | only return `id` | 2 |
| `q=cat:electronics` | term in a specific field | **12** |
| `q=electronics` | term anywhere | **14** |
| `q="CAS latency"` | phrase | **2** |
| `q=+electronics +music` | both required | **1** |
| `q=+electronics -music` | required plus excluded | **13** |
| `q=*:*&fq=inStock:true&sort=price desc` | filter + sort | 24 |

\* The tutorial says 4. The other 2 matches are inside the PDF/HTML sample files, which need
the extraction module (Exercise 3). The other counts match the tutorial exactly.

![Boolean query](screenshots/ex1_query_boolean.png)

> 💡 Passing the folder (`example/exampledocs`) works everywhere. The tutorial's
> `example/exampledocs/*` relies on the shell expanding `*`, which Windows `cmd` does not do.
> Encode `+` as `%2B` in URLs, otherwise it means a space.

---

## Exercise 2 – Films: schema and facets

`bash code/ex2_films/run.sh` → [`films.py`](../code/ex2_films/films.py)

**Why fix the schema first?** The `_default` configset is *schemaless*: it guesses each field's
type from the first value it sees. The first film is called **".45"**, so `name` would become
a *float* and every other title would fail to index. So we declare the field before indexing:

```json
POST /solr/films/schema  {"add-field": {"name":"name","type":"text_general","multiValued":false,"stored":true}}
POST /solr/films/schema  {"add-copy-field": {"source":"*","dest":"_text_"}}
```
```bash
bin/solr create -c films --shards 2 -rf 2
bin/solr post -c films example/films/films.json
```
`1100` films indexed; `q=comedy` returns `417`.

**Field facet:** `facet=true&facet.field=genre_str`
```
Drama 552 · Comedy 389 · Romance Film 270 · Thriller 259 · Action Film 196 · Crime Fiction 170 ...
```
With `facet.mincount=200`, only the 4 genres with at least 200 films remain.

![Genre facet in the Admin UI](screenshots/ex2_facet_genre.png)

**Range facet:** `facet.range=initial_release_date&facet.range.start=NOW/YEAR-25YEAR&facet.range.end=NOW&facet.range.gap=%2B1YEAR`
```
2003 ############################### 125
2004 ######################################### 166
2005 ######################################### 167
2006 ########################################### 173
2007 ########### 45
```
**Pivot facet:** `facet.pivot=genre_str,directed_by_str`
```
Drama   552 -> Ridley Scott (5), Steven Soderbergh (5), Michael Winterbottom (4)
Comedy  389 -> Adam Shankman (3), Barry Levinson (3), C. B. Harding (3)
```
**Facets follow the query:** with `q=comedy`, the counts are calculated only over the 417 matching films.

**What you learned:** schemaless mode is convenient but risky. Facets give the "filter sidebar" of every online shop with one parameter.

---

## Exercise 3 – Index your own data

`bash code/ex3_diy/run.sh` → [`diy.py`](../code/ex3_diy/diy.py). Sample files are in [`code/ex3_diy/sample_docs`](../code/ex3_diy/sample_docs): notes (.txt), .md, .html, and a .pdf.

> 📄 **Add the lecture PDF yourself.** The course's `Web_mining_week3.pdf` is the lecturer's
> material, so it isn't in this repo. Copy your own copy into `code/ex3_diy/sample_docs/` before
> running Exercise 3, or drop in any PDFs, Word files or notes you like. That's the point of
> "index your own data". Without it, the `q=SolrCloud` search below returns 0 hits.

1. **Start Apache Tika** (it extracts text and metadata from PDF, Office and HTML files).
   The tutorial uses Docker. Without Docker, the same server runs as a jar:
   ```bash
   java -jar downloads/tika-server-standard-3.4.0.jar --port 9998
   # docker run --rm -p 9998:9998 --name tika -d apache/tika:3.2.3.0-full
   ```
2. **Restart Solr with the extraction module** (on *both* nodes):
   ```bash
   bin/solr start -p 8983 --solr-home example/cloud/node1/solr -Dsolr.modules=extraction
   bin/solr start -p 7574 --solr-home example/cloud/node2/solr -z localhost:9983 -Dsolr.modules=extraction
   ```
3. **Create the collection:** `bin/solr create -c localDocs --shards 2 -rf 2`
4. **Register the handler:**
   ```json
   POST /solr/localDocs/config
   {"add-requesthandler": {"name":"/update/extract",
     "class":"solr.extraction.ExtractingRequestHandler",
     "tikaserver.url":"http://localhost:9998",
     "defaults":{"lowernames":"true","captureAttr":"true"}}}
   ```
5. **Index a folder:** `bin/solr post -c localDocs --filetypes pdf,html,txt,md code/ex3_diy/sample_docs` → `5 files indexed.`

![Documents in localDocs](screenshots/ex3_localdocs_query.png)

> ⚠️ **Gotcha we hit:** after indexing, `q=SolrCloud` found **0** documents. Tika writes the
> body text into a field called `content`, but the `_default` configset only searches `_text_`.
> Fix: add `content` to the schema and a copy field `content → _text_` **before** indexing.
> Then `q=SolrCloud` finds the lecture PDF and `q="inverted index"` finds the notes.

**Update and delete (all verified):**
| Action | Request body to `/solr/localDocs/update?commit=true` |
|---|---|
| add / replace (same id = overwrite) | `[{"id":"manual-1","title":"Version 2"}]` |
| atomic update of one field | `[{"id":"manual-1","title":{"set":"Version 3"}}]` |
| delete by id | `{"delete":{"id":"manual-1"}}` |
| delete by query | `{"delete":{"query":"{!prefix f=content_type_str}text/plain"}}` |
| delete everything | `{"delete":{"query":"*:*"}}` |

CLI form: `bin/solr post -c localDocs --mode args "{delete: {id:'SP2514N'}}"`

---

## Exercise 4 – ParamSets

`bash code/ex4_paramsets/run.sh` → [`paramsets.py`](../code/ex4_paramsets/paramsets.py)

A **ParamSet** is a named bundle of query parameters stored inside Solr. The application sends
`useParams=algo_b`, and the search team can change ranking without redeploying the application.

```json
POST /solr/films/config/params
{"set": {
   "algo_a": {"defType":"dismax","qf":"name"},
   "algo_b": {"defType":"dismax","qf":"name","mm":"100%"} }}
```
| Query `harry potter` | Results |
|---|---|
| default (OR) | 5, *Dumb & Dumberer: When **Harry** Met Lloyd* ranks **1st** |
| `useParams=algo_a` | 5, the Harry Potter films first, Dumb & Dumberer last |
| `useParams=algo_b` (`mm=100%`) | **4**, only the Harry Potter films |

![algo_b result](screenshots/ex4_algo_b.png)

> ⚠️ The tutorial's JSON has the key `"set"` twice. Most JSON parsers keep only the last
> one, so we put both ParamSets in **one** `"set"`.

---

## Exercise 5 – Vector search

`bash code/ex5_vectors/run.sh` → [`vectors.py`](../code/ex5_vectors/vectors.py)

Every film in `films.json` has a 10-dimensional embedding called `film_vector`. We declare a
vector field type:
```json
{"add-field-type": {"name":"knn_vector_10","class":"solr.DenseVectorField",
   "vectorDimension":10,"similarityFunction":"cosine","knnAlgorithm":"hnsw"},
 "add-field": {"name":"film_vector","type":"knn_vector_10","indexed":true,"stored":true}}
```
The user's "taste" vector is the average of *Finding Nemo*, *Bee Movie* and *Harry Potter 2*:
`[-0.1784, 0.0096, -0.1455, 0.4167, -0.1148, -0.0053, -0.0651, -0.0415, 0.0859, -0.1789]`

| # | Query | Result |
|---|---|---|
| 1 | `q={!knn f=film_vector topK=10}[…]` | Finding Nemo .983, **Bambi II** .982, Cats & Dogs, Bee Movie, Fantastic Mr. Fox, Curious George… |
| 2 | + `fq=-id:(watched films)` | recommendations without what the user already watched |
| 3 | `seedQuery=genre:Family` | HNSW search starts from Family films |
| 4 | `q=genre:animation&rq={!rerank reRankQuery=$rqq reRankDocs=5 reRankWeight=2}` | keyword results, top 5 re-scored by similarity |
| 5 | `q=name:cinderella&fq={!knn … topK=50}` | **1** hit: *Cinderella III: A Twist in Time* |
| 6 | hybrid: `0.7·scale(BM25) + 0.3·scale(vector)` | Batman Begins .94 › Dead End .68 › … |

![kNN JSON response](screenshots/ex5_knn.png)

**What you learned:** keyword search matches *words*, while vector search matches *meaning*.
Solr can combine both in one request (filter, re-rank or hybrid score).

---

## Exercise 6 – Getting deeper with SolrCloud

`bash code/ex6_solrcloud/run.sh` → [`cloud.py`](../code/ex6_solrcloud/cloud.py)

```bash
bin/solr status   # both nodes, ZooKeeper localhost:9983, liveNodes 2
bin/solr healthcheck -c techproducts:: per-replica numDocs + "healthy"
mkdir -p example/cloud/node3/solr
bin/solr start --solr-home example/cloud/node3/solr -p 8987 -z localhost:9983
```
Collections API:
```
CREATE  cloudDemo  numShards=3 replicationFactor=2
  shard1 range=80000000-d554ffff  *8983, 8987
  shard2 range=d5550000-2aa9ffff   8987, *8983
  shard3 range=2aaa0000-7fffffff   8987, *7574        (* = leader)
30 docs hashed by id -> shard1: 12, shard2: 10, shard3: 8
ADDREPLICA shard1 on 7574 -> shard1 now lives on all 3 nodes
query via :8983 / :7574 / :8987 -> numFound=30 on every node
```
![3-node cluster](screenshots/ex6_cloud_graph_3nodes.png)

Restart commands (after `stop --all`):
```bash
bin/solr restart -p 8983 --solr-home example/cloud/node1/solr
bin/solr restart -p 7574 -z localhost:9983 --solr-home example/cloud/node2/solr
```
Production tip: turn off field guessing with
`{"set-user-property": {"update.autoCreateFields":"false"}}`.

---

## Exercise 7 – Sentiment analysis with OpenNLP

`bash code/ex7_opennlp/run.sh` → [`sentiment.py`](../code/ex7_opennlp/sentiment.py)

```bash
export SOLR_SECURITY_MANAGER_ENABLED=false
bin/solr start -m 2g -Dsolr.modules=analysis-extras -Dsolr.packages.enabled=true
```
1. Download the BERT sentiment model (ONNX, 170 MB) and `vocab.txt` from Hugging Face (`onnx-community/bert-base-multilingual-uncased-sentiment-ONNX`).
2. Create collection `sentiment` with the string fields `name` and `name_sentiment`.
3. Upload both files to the FileStore: `PUT /api/cluster/filestore/files/models/sentiment/model.onnx`.
4. Register the processor:
   ```json
   {"add-updateprocessor": {"name":"sentimentClassifier",
     "class":"solr.processor.DocumentCategorizerUpdateProcessorFactory",
     "modelFile":"models/sentiment/model.onnx","vocabFile":"models/sentiment/vocab.txt",
     "source":"name","dest":"name_sentiment"}}
   ```
5. Index with `POST /solr/sentiment/update/json?processor=sentimentClassifier&commit=true`

**Results (labelled by the model at index time):**
```
very good  | that was an awesome movie!
very bad   | that movie was bad and terrible
very good  | Solr made our search ten times faster, I love it
neutral    | the lecture was okay, nothing special
very bad   | worst customer service ever, never again
good       | pretty good phone but the battery could be better
very good  | ce film est magnifique, je l'adore              (French ✔)
very bad   | phim này hay quá, tôi rất thích                 (Vietnamese ✘)
```
The last line means "this film is great, I really like it", but the model labels it *very bad*.
The model was only trained on EN/NL/DE/FR/ES/IT. **Know your model's limits.**

You can then use the labels for search: `facet.field=name_sentiment`, `fq=name_sentiment:"very good"`, or boost positive
reviews with `bq=name_sentiment:"very good"^5`.

![Sentiment results](screenshots/ex7_sentiment.png)

---

## Troubleshooting

| Symptom | Cause / fix |
|---|---|
| `Java 21 or later is required` | Install JDK 21. `code/00_setup/env.sh` finds it and sets `JAVA_HOME`. |
| `[env] Java 21+ not found` | No JDK 21 in the usual folders. Install one, or `export JAVA_HOME=/path/to/jdk-21`. |
| `Port 8983 is already being used` | Solr is already running. Run `bash code/00_setup/stop_all.sh`. |
| `solr stop` prints `find: ':8983': No such file` (Windows) | You ran `solr.cmd` from Git Bash by hand. Use the scripts: `env.sh` puts `System32` first on PATH. |
| `Error getting command lines for Windows` from `bin/solr status` | Solr 10.1 quirk on Windows when **no** node is running. It means "Solr is stopped", nothing more. |
| `bash: …/run.sh: Permission denied` | Run it as `bash code/…/run.sh`, or `chmod +x code/*/*.sh` once. |
| `$'\r': command not found` | The .sh file got Windows line endings (CRLF). Run `sed -i 's/\r$//' code/*/*.sh`. |
| `curl -d '{...}'` fails in Windows cmd | cmd has no single quotes. Use the Python scripts (that is why we have them). |
| `404 … /update/extract` | The extraction module is not loaded. Add `-Dsolr.modules=extraction` (Ex 3). |
| Ex 3 searches return nothing | Add the copy field `content → _text_` before indexing. |
| `'/update/extract' already exists` | The configset survived a delete. Use `update-requesthandler`. |
| Ex 7 `ClassNotFoundException` | Start with `-Dsolr.modules=analysis-extras -Dsolr.packages.enabled=true`. |
| Windows Firewall pop-up | Allow Java on private networks (Solr only listens on localhost). |

---

## Cheat sheet

```
q=field:value        fq=filter (cached, no scoring)    fl=fields to return
sort=price desc      rows=10&start=20 (paging)          "exact phrase"
+must -mustNot       field:[10 TO 100]                  wt=json (default)
facet=true&facet.field=f    facet.range=…    facet.pivot=a,b    facet.mincount=n
{!knn f=vec topK=10}[…]     useParams=name    rq={!rerank …}
Admin UI: http://localhost:8983/solr/   Cloud graph: /solr/#/~cloud?view=graph
Stop everything: bash code/00_setup/stop_all.sh
```
