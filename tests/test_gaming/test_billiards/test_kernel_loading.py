"""
TestKernelLoading covers 'kernelsLoaded', by which every process of the
billiards comes to its Warp kernels: of two processes that ask for the
same kernels at once on a machine that never had them, one compiles them
and the other waits and reads what it made, never both; asked again in
the same process nothing is done; and nothing but the billiards' own
calls to it start Warp, so none of them compiles past it.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import contextlib
import io
import multiprocessing
import os
import re
import tempfile
from pathlib import Path
from typing import TYPE_CHECKING

import worQt.gaming.billiards as billiards

from . import BilliardsTest

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from multiprocessing.connection import Connection
  from multiprocessing.synchronize import Barrier

#  How long the two processes are given, in seconds: each imports the
#  billiards, and one compiles the smallest of their kernels, a second's
#  work on a quiet machine.
PATIENCE = 120.0


def loading(told: Connection, start: Barrier) -> None:
  """What either process does: once both are there, loads the kernels
  that strike the cue, twice, and tells what Warp said of each time."""
  import warp as wp

  from worQt.gaming.billiards import _stance_kernels as kernels
  wp.config.log_level = wp.LOG_INFO
  said = []
  start.wait(PATIENCE)
  for _ in range(2):
    words = io.StringIO()
    with contextlib.redirect_stdout(words):
      billiards.kernelsLoaded(kernels)
    said.append(words.getvalue())
  told.send(said)


class TestKernelLoading(BilliardsTest):
  """Tests for 'kernelsLoaded'."""

  __time_out__ = 240.0

  def test_compiled_once(self) -> None:
    """Two processes ask at once, with nothing on disk: one says
    '(compiled)', the other '(cached)', and neither says anything the
    second time."""
    context = multiprocessing.get_context('spawn')
    before = os.environ.get('WARP_CACHE_PATH')
    with tempfile.TemporaryDirectory() as folder:
      os.environ['WARP_CACHE_PATH'] = folder
      try:
        start, pairs = context.Barrier(2), []
        for _ in range(2):
          mine, theirs = context.Pipe()
          pairs.append((mine, context.Process(None, loading, None,
                                              (theirs, start))))
        for _, process in pairs:
          process.start()
        said = []
        for mine, process in pairs:
          self.assertTrue(mine.poll(PATIENCE), 'a process said nothing')
          said.append(mine.recv())
          process.join(PATIENCE)
          self.assertEqual(process.exitcode, 0)
      finally:
        for _, process in pairs:
          if process.is_alive():
            process.kill()
        if before is None:
          del os.environ['WARP_CACHE_PATH']
        else:
          os.environ['WARP_CACHE_PATH'] = before
    ends = [re.findall(r'_stance_kernels .*\((\w+)\)', first)
            for first, _ in said]
    self.assertEqual(sorted(ends), [['cached'], ['compiled']], said)
    self.assertEqual([second for _, second in said], ['', ''])

  def test_nothing_past_it(self) -> None:
    """No module of the billiards starts Warp but the one 'kernelsLoaded'
    is in: whatever launches a kernel has asked it first."""
    folder = Path(billiards.__file__).parent
    starting = [path.name for path in sorted(folder.rglob('*.py'))
                if 'wp.init(' in path.read_text('utf-8')]
    self.assertEqual(starting, ['_kernel_loading.py'])
