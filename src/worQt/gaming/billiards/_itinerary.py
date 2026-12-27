"""
Itinerary is what the cue ball met on its way, read from the touches of a
three-cushion shot.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations


class Itinerary:
  """
  Itinerary is the way of the ball 'cue' through the 'touches' of a
  three-cushion shot, as a player follows it: 'first', the ball it met
  first, empty for none; 'cushions', how many cushions it met after that
  one; and 'kissed', whether it met that ball AGAIN before it met the
  other, a cushion having been touched by either of the two in between.

  A second touch with no cushion between them is no kiss but the same
  hit: a ball struck full and followed through is met twice at once. What
  comes once the other ball is met is no kiss either: the shot has then
  made what it makes. A kiss does not undo a point, by the rules; but a
  carom that comes by one is luck, and most kisses cost it.
  """

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  NAMESPACE  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  __slots__ = ('first', 'cushions', 'kissed')

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  CONSTRUCTORS   # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def __init__(self, touches: tuple, cue: str) -> None:
    """The '__init__' method reads 'touches' in their order for the ball
    'cue'."""
    self.first, self.cushions, self.kissed = '', 0, False
    apart, carom = False, False
    for kind, one, two in touches:
      if kind == 'cushion':
        if self.first and one == cue:
          self.cushions += 1
        apart = apart or one in (cue, self.first)
      elif kind == 'ball' and cue in (one, two):
        other = two if one == cue else one
        if not self.first:
          self.first, apart = other, False
        elif other != self.first:
          carom = True
        elif apart and not carom:
          self.kissed = True
