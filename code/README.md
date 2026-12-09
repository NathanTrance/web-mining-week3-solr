# Week 03 – Introduction to Solr: runnable code

Every exercise from the lecture PDF (Exercises 0–7) as a **bash script + Python**,
run for real with **Solr 10.1.0 and OpenJDK 21**. The terminal output from those runs
is in `../tutorial/logs/`.

**One set of scripts for every OS.** Every script is a bash `.sh` file:
- **Linux / macOS:** run them in your normal terminal.
- **Windows:** run them in **Git Bash** (it comes with Git for Windows). `env.sh` detects
  Windows and calls Solr's `bin/solr.cmd` launcher, converts paths for Windows programs, and
  fixes PATH so Solr's own scripts work.

| Folder | What it does | How to run (from the project root) |
|---|---|---|
| `00_setup/` | `install_solr.sh` (download + SHA-512 check + extract), `env.sh` (finds Java 21+, sets paths; sourced by every script), `check_env.sh`, `stop_all.sh` | `bash code/00_setup/install_solr.sh` |
| `ex0_five_minutes/` | Create a collection, define a schema, index, commit, search | `bash code/ex0_five_minutes/run.sh` |
| `ex1_techproducts/` | 2-node SolrCloud, `techproducts` (2 shards × 2 replicas), query syntax | `bash code/ex1_techproducts/run.sh` |
| `ex2_films/` | Schema fix before indexing, copy fields, field / range / pivot **facets** | `bash code/ex2_films/run.sh` |
| `ex3_diy/` | Tika server + extraction module, index **your own files** (copy the lecture PDF into `sample_docs/` yourself), update and delete | `bash code/ex3_diy/run.sh` |
| `ex4_paramsets/` | Two named relevance "algorithms" switched with `useParams` | `bash code/ex4_paramsets/run.sh` |
| `ex5_vectors/` | `DenseVectorField` + HNSW, kNN, filtered kNN, re-rank, hybrid scoring | `bash code/ex5_vectors/run.sh` |
| `ex6_solrcloud/` | status / healthcheck, add a 3rd node, Collections API, ADDREPLICA | `bash code/ex6_solrcloud/run.sh` |
| `ex7_opennlp/` | BERT (ONNX) sentiment classification inside an update processor | `bash code/ex7_opennlp/run.sh` |
| `common/` | `solr_client.py` (tiny HTTP helper used everywhere), `films_setup.py` | – |

Run the exercises **in order** (0 → 7). Exercises 1–6 share the 2-node cluster
started in Exercise 1; Exercise 7 restarts Solr as one node with the modules it needs.
When you're done: `bash code/00_setup/stop_all.sh` (stops all Solr nodes and the Tika server).

**Requirements:** Java 21+ (an older `java` on PATH is fine, since `env.sh` searches the usual
install folders), Python 3 with `requests` (`pip install requests`), `curl`, `tar`.

To run a single `.py` file on its own, load the environment first:

```bash
source code/00_setup/env.sh
"$PY" code/ex4_paramsets/paramsets.py
```

## Why Python instead of the tutorial's `curl` lines?
The tutorial's `curl ... -d '{json}'` lines are fine in bash, but long JSON bodies quickly
become unreadable, and they break in Windows `cmd`/PowerShell. The Python scripts send
exactly the same HTTP requests, print readable results, and behave the same on every OS.
The original curl commands are in `../tutorial/TUTORIAL.md` for reference.

## Differences from the tutorial (found while running it)
| Tutorial says | What actually happened on Solr 10.1 | What we do |
|---|---|---|
| Solr 10.0.0 | 10.0.0 is only on the slow archive mirror; 10.1.0 is current | use 10.1.0 (same major version) |
| `POST /api/collections/<c>/schema` | **405 Method Not Allowed** | use V1 `/solr/<c>/schema` |
| Docker for Tika | Docker not installed | run `tika-server-standard-3.4.0.jar` with Java |
| `bin/solr post ... example/exampledocs/*` | Windows `cmd` does not expand `*` | pass the folder (works everywhere) |
| Ex 1: "foundation" → 4 hits | 2 hits | the PDF/HTML sample docs need the extraction module (Ex 3) |
| Ex 3: search your docs straight away | 0 hits | Tika writes to `content`; add `content` + copyField → `_text_` |
| Ex 4: two `"set"` keys in one JSON | the 2nd key overwrites the 1st in most parsers | one `"set"` with both paramsets |
| Ex 7: `-m 4g` | 8 GB laptop | `-m 2g` is enough |
| `solr.cmd stop` from Git Bash | fails (GNU `find` shadows Windows `find`) | `env.sh` puts `System32` first on PATH |
