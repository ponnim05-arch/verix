"""`make eval-full`: the whole test split, Systems A, B, C and D. Run only on frozen code and configuration (P10)."""
from eval.runners._cli import main

if __name__ == "__main__":
    main("full", default_clean=None, default_faulted=None, default_systems="A,B,C,D")
