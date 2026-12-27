"""
StrokeRhythm is when the stick is where along its line: the feathering,
the draw, the stroke and the follow through.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math

from ._vectors import eased

#  s, CHOICES fitted into the two to three seconds the whole may take; on
#  film a feather is 0.8 to 1.3, the tip rests at the ball 0.6 to 0.8, the
#  last draw 0.6 to 0.8, a pause 0.2, the stroke 0.2 to 0.36.
FEATHERS = 2
FEATHER, REST, DRAW, PAUSE, SENT = 0.46, 0.08, 0.40, 0.09, 0.18
ADDRESSED = FEATHERS * FEATHER + REST + DRAW + PAUSE + SENT
NEAR = 12.0  # mm from the ball the tip waits
#  How the speed gathers: the way is as the time to this power, so the
#  stick is at its fastest at the ball.
GATHERED = 2.6


class StrokeRhythm:
  """
  StrokeRhythm tells how far back the stick is drawn, in mm, below nought
  gone on past the ball: 'drawnAt', by the seconds after the strike, below
  nought before it. 'backswing' is the game's own for the stroke, 'follow'
  how far it goes on. It rests 'NEAR' the ball, feathers twice, rests
  again, is drawn back, held, and sent; at the ball it goes on at the
  speed it has and stops softly.
  """

  __slots__ = ('backswing', 'follow', 'feathered', 'stopping')

  def __init__(self, backswing: float, follow: float) -> None:
    """The '__init__' method takes how far back and how far on."""
    self.backswing, self.follow = backswing, follow
    self.feathered = min(max(0.8 * backswing, NEAR + 22.0), 85.0)
    speed = GATHERED * backswing / SENT
    self.stopping = min(max(3.0 * follow / speed, 0.06), 0.15)

  def drawnAt(self, seconds: float) -> float:
    """The 'drawnAt' method returns how far back the stick is."""
    if seconds >= 0.0:
      share = min(seconds / self.stopping, 1.0)
      return -self.follow * (1.0 - (1.0 - share) ** 3)
    back = -seconds
    if back < SENT:
      return self.backswing * (1.0 - (1.0 - back / SENT) ** GATHERED)
    back -= SENT
    if back < PAUSE:
      return self.backswing
    back -= PAUSE
    if back < DRAW:
      return NEAR + (self.backswing - NEAR) * eased(1.0 - back / DRAW)
    back -= DRAW + REST
    if back <= 0.0 or back >= FEATHERS * FEATHER:
      return NEAR
    turns = 2.0 * math.pi * back / FEATHER
    return NEAR + 0.5 * (self.feathered - NEAR) * (1.0 - math.cos(turns))

  @staticmethod
  def phaseAt(seconds: float) -> str:
    """The 'phaseAt' method returns the word for what the stick does."""
    if seconds >= 0.0:
      return 'following'
    if seconds > -SENT:
      return 'striking'
    return 'drawing' if seconds > -(SENT + PAUSE + DRAW) else 'feathering'
