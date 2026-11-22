# Transformer attention study guide

This pack studies the paper at two levels: the authors' complete Transformer claim and one mechanism that can be checked locally. Read the pinned arXiv v7 source alongside this guide.

## What changed

Earlier sequence transduction systems normally used recurrent or convolutional encoder-decoder models, often with attention added between them. Recurrence ties sequence position to computation time, limiting within-example parallelism. The Transformer instead uses attention to connect positions and removes sequence-aligned recurrence and convolution from the architecture.

## The mechanism this lab verifies

Equation 1 defines scaled dot-product attention:

```text
Attention(Q, K, V) = softmax(Q K^T / sqrt(d_k)) V
```

A query is compared with every key. The row-wise softmax turns those compatibility scores into weights, and the output is the weighted sum of values. Dividing by `sqrt(d_k)` counters growth in dot-product variance that can push softmax into small-gradient regions.

Decoder self-attention masks future positions before softmax. Without that mask, the representation at position `i` could depend on output tokens that should not yet be known.

## What remains outside the lab

The full model also includes learned projections and multiple heads, residual paths, layer normalization, position-wise feed-forward networks, embeddings, positional encodings, optimization, regularization, decoding, and a large training/evaluation regime. The original headline translation evidence used millions of sentence pairs and eight P100 GPUs. Agreement on two tiny matrices establishes only that this implementation exhibits the declared attention and masking behavior.

## Primary reading checkpoints

- Introduction: sequential computation and the paper's architectural proposal.
- Sections 3.1-3.2: encoder/decoder structure, Equation 1, multi-head attention, and masking.
- Section 3.5: positional encodings.
- Section 4 and Table 1: complexity, parallelism, and path length.
- Sections 5-6: training regime and empirical translation evidence.

Source: <https://arxiv.org/html/1706.03762>
