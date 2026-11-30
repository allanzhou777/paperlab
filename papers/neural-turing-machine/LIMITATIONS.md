# Neural Turing Machine pack limitations

- The lab implements one read-head addressing pass, not a controller or recurrent program.
- It excludes memory writing, erase/add vectors, multiple heads, and training.
- Cosine similarity requires nonzero keys and memory rows; zero vectors are unsupported by this pack.
- The tolerance is provisional outside locally tested macOS CPython builds.
