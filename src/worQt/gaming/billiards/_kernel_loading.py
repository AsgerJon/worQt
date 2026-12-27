"""
The 'kernelsLoaded' function has a module of the billiards' Warp kernels
ready to run in this process, compiled by one process for all of them.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import os
from contextlib import contextmanager
from typing import TYPE_CHECKING

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from collections.abc import Iterator
  from types import ModuleType

#  The modules this process has loaded, by name.
_LOADED = set()


def kernelsLoaded(module: ModuleType) -> None:
  """The 'kernelsLoaded' function loads the Warp kernels of 'module' on
  the processor, once a process; whatever launches them asks for it
  first. The first time on a machine they are compiled, seconds of a
  core's work, and kept on disk by Warp, from where every later process
  reads them in a hundredth of a second.

  The game plays in several processes, the shots', the maps', the
  computer opponent's, and two may come to the same kernels at once. No
  two compile the same: the one that comes second waits till the first
  is done and reads what it made, which takes no longer than compiling
  them beside it would have. Different modules are waited for apart. A
  process that ends while it compiles lets go of its turn."""
  if module.__name__ in _LOADED:
    return
  import warp as wp
  wp.init()
  with _turnAt(os.path.join(wp.config.kernel_cache_dir,
                            '%s.turn' % module.__name__)):
    wp.load_module(module, 'cpu')
  _LOADED.add(module.__name__)


@contextmanager
def _turnAt(path: str) -> Iterator[None]:
  """Holds the turn told by the file at 'path' while the block runs,
  waited for if another process has it. Where the system has no such
  locks (Windows), the block runs at once: two processes may then
  compile the same, which costs time and nothing else, as Warp puts
  what it made in its place whole."""
  try:
    import fcntl
  except ImportError:
    yield
    return
  with open(path, 'a') as turn:
    fcntl.flock(turn, fcntl.LOCK_EX)
    yield
