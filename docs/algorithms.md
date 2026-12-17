# Algorithm guide

Every algorithm has the same two steps: `fit` learns from the chunks, and `embed` turns text into
vectors. The code is in [src/cato_rag/embedders](../src/cato_rag/embedders), one short file each.

## BERT

A neural network that reads the whole chunk, so a word's meaning depends on the words around it.
Cato RAG uses [all-MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2), a
small model of the BERT family trained to give similar vectors to sentences with similar meanings.
The vector of a chunk is the average of its token vectors.

- **Good:** it finds passages with the same meaning in different words.
- **Limits:** trained on English, so other languages work less well. It reads 256 tokens per chunk.

## Word2Vec

Gives each word one vector, learned from the words that appear near it. The vector of a chunk is the
average of its word vectors.

- **Good:** simple, and interesting to explore.
- **Limits:** it learns only from your document, and a short document teaches it very little. The
  order of the words is lost.
- **Pretrained vectors:** you can use a file of vectors trained on billions of words, in word2vec
  format (`.bin` or `.txt`). This is usually much better. The file sets the vector length.

## SVD

First, TF-IDF counts the words of each chunk, giving more weight to rare words. Then Singular Value
Decomposition compresses these long lists of counts into a few dimensions. This is also called Latent
Semantic Analysis.

- **Good:** fast, needs no download, works in any language with spaces between words.
- **Limits:** a question must share words with the document.

## PCA

Principal Component Analysis does the same as SVD, but first subtracts the average chunk. The vectors
then describe how each chunk **differs from the average**.

- **Good:** it highlights what makes each chunk different.
- **Limits:** the same as SVD, and it needs at least two chunks.

## Vectors from different models do not mix

Word2Vec, SVD and PCA learn from one document, so their vectors can only be compared with vectors of
the same model. That is why each document or batch gets its own table, and why you need the saved
model to search. In a batch, the model learns from all the files together. BERT is the same for every document.

SVD and PCA use the 5,000 most frequent words of the document or batch.
