"""`make eval-full`: the whole test split, Systems A, B and C. Run only on frozen code and configuration (P10)."""
from eval.runners._cli import main

if __name__ == "__main__":
    main("full", default_clean=None, default_faulted=None)
