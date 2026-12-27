"""
WatchedWalls is the walls of a table with a watch on whether any ball needs
them.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

from typing import TYPE_CHECKING

from ._table_walls import TableWalls

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from torch import Tensor


class WatchedWalls(TableWalls):
  """
  WatchedWalls is the walls of a table ('TableWalls') that note how far
  they ever had to move a ball, at every step a table is played: a ball held
  by a wall lies just where it may, and looking at where it lies tells
  nothing. They move it all the same, so that the table goes as it would
  without the watch. 'furthest' is what they noted, in
  metres: nought where no ball ever needed them.
  """

  __slots__ = ('__watched_furthest__',)

  def __init__(self, ) -> None:
    """The '__init__' method begins with nothing moved."""
    self.__watched_furthest__ = 0.0

  def kept(self, balls: Tensor, off: Tensor | None) -> Tensor:
    """The 'kept' method returns 'balls' with none past a wall
    ('TableWalls.kept'), and notes how far the furthest of them was moved
    for it."""
    held = TableWalls.kept(self, balls, off)
    moved = float((held - balls).detach().abs().max())
    self.__watched_furthest__ = max(self.__watched_furthest__, moved)
    return held

  def furthest(self, ) -> float:
    """The 'furthest' method returns how far a ball was ever moved, across
    the table, along it or up, in metres."""
    return self.__watched_furthest__
