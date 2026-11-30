# Residual learning

The ResNet paper distinguishes representational depth from optimization difficulty. If added layers could represent identity, a deeper model should not have higher training error merely because it is deeper. The authors reformulate a desired mapping `H(x)` as a residual `F(x)=H(x)-x`, implemented as `F(x)+x` through a shortcut.

The local lab traces one tiny identity-shortcut block and removes the shortcut as a mutation. It does not test ImageNet accuracy or the paper's claim that residual parameterization is easier to optimize.
