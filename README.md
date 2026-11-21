# PaperLab

PaperLab is a planned local learning-and-evidence tool for studying foundational AI papers deeply: active-recall questions, derivations, code traces, prediction before execution, bounded mechanism demonstrations, independent checks, limitations, and spaced revisits.

**Status:** Gate 0 (claim and oracle) is complete; the executable engine has not started.

The authoritative design, schemas, repository layout, milestones, trust boundary, and exact next task are in [PLAN.md](PLAN.md).
The implementation sequence and current gate status are in [BUILD_STEPS.md](BUILD_STEPS.md).

The first complete paper pack will be *Attention Is All You Need*, limited to independently checking scaled dot-product attention and causal masking. It will not claim to reproduce the paper's translation results or prove learner mastery.

Gate 0 freezes the catalog snapshot, first-paper claim, asymmetric public and challenge oracles, experiment contract, and black-box acceptance test. Gate 1 is next: implement the smallest CLI and experiment that make that frozen acceptance test pass.
