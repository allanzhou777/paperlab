# NTM addressing oracle

Equations 5-9 define a five-stage addressing pipeline:

1. content softmax over `beta * cosine(key, memory_row)`;
2. interpolation with the previous weighting using gate `g`;
3. circular convolution with shift distribution `s`;
4. power sharpening by `gamma` and renormalization;
5. the read vector as the final weighted memory sum.

For the public memory, cosine similarities are `[1,0,-1]`; softmax gives `[0.6652409557748218, 0.24472847105479764, 0.09003057317038046]`. Interpolating halfway with `[0,1,0]` gives `[0.3326204778874109, 0.6223642355273988, 0.04501528658519023]`. The identity shift leaves this unchanged. Squaring and renormalizing gives `[0.2212727646200992, 0.7746744833272071, 0.004052752052693615]`, whose memory-weighted read is `[0.21722001256740558, 0.7746744833272071]`.

The challenge repeats the same hand-auditable stages with four memory rows, a nontrivial circular shift, and `gamma=3`. The literal values were frozen before implementing the experiment.
