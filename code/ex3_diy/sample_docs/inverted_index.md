# What is an inverted index?

A forward index maps document -> words. An **inverted index** maps word -> documents.

| term     | postings list |
|----------|---------------|
| solr     | doc1, doc3    |
| lucene   | doc1          |
| facet    | doc2, doc3    |

Looking up a query term is therefore a single dictionary lookup, which is why
Solr can search millions of documents in milliseconds.
