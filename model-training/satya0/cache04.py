"""Cache only the output of the frozen model. Run before local head fitting."""
from pathlib import Path
import sys
import extract04,regression04,replay04

if __name__=="__main__":
    root=Path(sys.argv[1])
    replay04.prepare(root)
    regression04.prepare(root)
    extract04.build(root)
