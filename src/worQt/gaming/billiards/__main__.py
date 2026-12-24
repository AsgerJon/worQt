"""
Running 'python -m worQt.gaming.billiards' opens the billiard room,
walked first person to either table (the user), speaking the language
last chosen.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import sys

from ._runs import billiardsShow


def main() -> int:
  """The 'main' function opens the billiard room, walking, as
  'billiardsShow' opens it, and returns its exit code."""
  return billiardsShow()


if __name__ == '__main__':
  sys.exit(main())
