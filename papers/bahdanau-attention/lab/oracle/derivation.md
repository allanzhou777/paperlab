# Additive-attention oracle

For decoder state `s` and annotation `h_j`, Appendix A.1.2 defines

```text
e_j = v_a^T tanh(W_a s + U_a h_j)
alpha_j = exp(e_j) / sum_k exp(e_k)
c = sum_j alpha_j h_j
```

The public fixture gives `W_a s = [0.5, -0.5]`.

- For `h_0=[1,0]`, the tanh input is `[1,-0.5]`, so `e_0 = tanh(1) - tanh(-0.5) = 1.2237113132157746`.
- For `h_1=[0,2]`, the tanh input is `[0.5,0.5]`, so `e_1 = 0`.
- Two-way softmax gives `alpha=[0.7727160120664398, 0.22728398793356033]`.
- The weighted annotation is `c=[alpha_0, 2*alpha_1] = [0.7727160120664398, 0.45456797586712067]`.

The challenge literals were calculated from the same displayed equations with three annotations and independently transcribed into `expected.json`. Production tests compare literals and never import the experiment to obtain targets.
