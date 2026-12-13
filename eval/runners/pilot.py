"""`make eval-pilot`: 30 clean and 30 faulted documents from the dev split, Systems A, B and C. For debugging the harness, not for reporting."""
from eval.runners._cli import main

if __name__ == "__main__":
    main("pilot", default_clean=30, default_faulted=30)
