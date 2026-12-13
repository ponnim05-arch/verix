"""`make eval-ablation`: the whole test split for C and D and the three ablation variants (random action choice, learned diagnosis only, bandit only).
Run only on frozen code and configuration (P10), once, with the variants declared before the run."""
from eval.runners._cli import main

if __name__ == "__main__":
    main("ablation", default_clean=None, default_faulted=None, default_systems="C,D,C_random,D_diag,D_pol")
