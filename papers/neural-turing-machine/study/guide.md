# Neural Turing Machine addressing

An NTM couples a neural controller to an external memory matrix. Read and write heads use differentiable weightings rather than discrete addresses, allowing gradients to flow through memory access. Addressing combines content lookup with location-based iteration.

The local lab implements one read-head addressing pass: cosine content lookup, interpolation with the previous focus, circular shift, sharpening, and weighted memory read. It does not implement the controller, writes, training, or learned algorithms.
