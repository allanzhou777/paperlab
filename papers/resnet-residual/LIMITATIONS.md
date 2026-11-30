# ResNet pack limitations

- The lab checks one two-layer fully connected analogue of Equation 1, not a convolutional ImageNet network.
- It checks forward arithmetic only, not optimization, gradients, generalization, or degradation with depth.
- It supports identity shortcuts with equal dimensions, not the projection shortcut in Equation 2.
- The tolerance is provisional outside locally tested macOS CPython builds.
