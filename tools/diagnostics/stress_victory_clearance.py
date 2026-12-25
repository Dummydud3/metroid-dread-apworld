"""Compatibility entry point for the database-validated generation matrix.

The former victory-implies-90%-clearance rule has been removed.
"""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tests"))
from generation_matrix import main
if __name__ == "__main__":
    raise SystemExit(main())
