"""
Runs the research's rounds: 'python -m worQt.billiards_physics [last
round] [steps a round] [first round]', or its open questions: '...
questions [tables] [steps each] [last round]', or the shots to lay out
at a table: '... shots [round] [how many]'.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import sys

from ._runs import mainResearch

if __name__ == '__main__':
  sys.exit(mainResearch())
