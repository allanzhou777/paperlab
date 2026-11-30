# Residual-block oracle

The lab instantiates the paper's identity-shortcut form:

```text
F(x) = W2 ReLU(W1 x + b1) + b2
preactivation = F(x) + x
y = ReLU(preactivation)
```

For the public fixture, `ReLU(W1 x + b1) = [1,0]`, so `F(x)=[0.5,1]`. Adding `x=[1,-2]` gives `[1.5,-1]`; the final ReLU gives `[1.5,0]`.

For the challenge fixture, the first affine/ReLU result is `[1,1]`, `F(x)=[0.75,0.5]`, addition gives `[-0.25,2.5]`, and the output is `[0,2.5]`. These literals were frozen before implementing `experiment.py`.
