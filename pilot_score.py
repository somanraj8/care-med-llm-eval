#!/usr/bin/env python3
"""Score a pilot CSV. Compatible entry point for the original five-row example.

    python3 pilot_score.py example_pilot.csv
    python3 pilot_score.py example_pilot.csv --detail
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from care_med_llm_eval.scoring import main

if __name__ == "__main__":
    main()
