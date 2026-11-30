# Bahdanau attention pack limitations

- The lab evaluates one decoder state against two tiny annotation sets. It does not train or translate.
- The matrices are fixed instructional values, not learned paper parameters.
- A uniform-alignment mutation tests whether learned compatibility matters on these inputs; it is not an exhaustive defect model.
- The absolute tolerance is provisional outside locally tested macOS CPython builds.
