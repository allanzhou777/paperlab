# Bahdanau additive attention

The earlier encoder-decoder compresses a source sentence into one fixed-length vector. Bahdanau, Cho, and Bengio instead compute a new context vector for every decoder step: score the previous decoder state against each bidirectional encoder annotation, softmax those energies, and take their weighted sum.

The local lab implements only this alignment calculation. It does not contain an RNN, train parameters, translate text, or reproduce BLEU. Its independent challenge asks whether a uniform weighting can masquerade as learned alignment on asymmetric annotations.
