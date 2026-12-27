"""
LiveryHistory is the liveries a game had one after another, and the
marks its balls had, to go back through them and forth again.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

from typing import TYPE_CHECKING

from ._livery import Livery

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from ._ball_design import BallDesign

#  How many changes back a game's colours can be taken, at most.
_MOST = 200


class LiveryHistory:
  """
  LiveryHistory remembers the liveries each game had before the one it
  has, and the designs of the balls' marks chosen while it was played,
  as programs remember for their 'Undo' and 'Redo'. 'changed' tells it
  of a change by the livery, or the design, changed from. 'undone' takes
  the livery a game has and the design the balls have, and returns the
  livery or the design that the last change changed from, whichever it
  was, and 'redone' the one it was taken back from; a new change forgets
  those. Each game has its own; going where there is none, 'canUndo' and
  'canRedo' tell, raises an 'IndexError'. Of each game it remembers the
  last '_MOST' changes.
  """

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  NAMESPACE  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  __slots__ = ('__history_before__', '__history_after__')

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  CONSTRUCTORS   # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def __init__(self, ) -> None:
    """The '__init__' method begins with no change to go back on."""
    self.__history_before__ = {}
    self.__history_after__ = {}

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  GETTERS  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def canUndo(self, game: str) -> bool:
    """The 'canUndo' method tells whether 'game' had a livery before."""
    return True if self.__history_before__.get(game) else False

  def canRedo(self, game: str) -> bool:
    """The 'canRedo' method tells whether 'game' was taken back from a
    livery."""
    return True if self.__history_after__.get(game) else False

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PUBLIC METHODS   # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def changed(self, game: str, before: Livery | BallDesign) -> None:
    """The 'changed' method remembers 'before', which 'game' had until
    now, and forgets what the game was taken back from."""
    self.__history_after__[game] = []
    self.__history_before__[game] = [
      *self.__history_before__.get(game, ()), before][-_MOST:]

  def undone(self, livery: Livery,
             design: BallDesign) -> Livery | BallDesign:
    """The 'undone' method returns what the game of 'livery' had before
    its last change, and remembers of 'livery' and 'design', as they now
    are, the one that changed, to go forth to."""
    return self._gone(self.__history_before__, self.__history_after__,
                      livery, design)

  def redone(self, livery: Livery,
             design: BallDesign) -> Livery | BallDesign:
    """The 'redone' method returns what the game of 'livery' was taken
    back from last, and remembers of 'livery' and 'design', as they now
    are, the one that changed, to go back to."""
    return self._gone(self.__history_after__, self.__history_before__,
                      livery, design)

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PRIVATE METHODS  # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  @staticmethod
  def _gone(source: dict, target: dict, livery: Livery,
            design: BallDesign) -> Livery | BallDesign:
    """Returns the last of the game's in 'source', taken from it, and
    puts what it takes the place of last in 'target'."""
    there = source.get(livery.game(), []).pop()
    now = livery if isinstance(there, Livery) else design
    target.setdefault(livery.game(), []).append(now)
    return there
