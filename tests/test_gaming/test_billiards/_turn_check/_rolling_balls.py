"""
RollingBalls is the shot after the tip has met the ball: where the balls
are at any moment of it, as the game's own engine plays it.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

from typing import TYPE_CHECKING

from worQt.gaming.billiards._carom_table import Ball, isParked
from worQt.gaming.billiards._cue import Cue
from worQt.gaming.billiards._motion import Motion
from worQt.gaming.billiards._recorder import Recorder, Recording

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from worQt.gaming.billiards._person._situation import Situation

#  s: how far ahead of the moment shown a posture may ask. The game has a
#  shot reckoned at least ten times as fast as it is shown. A CHOICE.
AHEAD = 2.0
_RATE = 120.0  # samples a second, plenty for a posture


class RollingBalls:
  """
  RollingBalls is the shot of a 'Situation' with its decision in it,
  struck at 'strike' on the turn's clock, for 'seconds': 'shown' tells
  where the balls are, in the scene's mm, by name. It may be asked no
  more than 'AHEAD' seconds past 'now', which whoever shows the turn
  moves on: the game knows no more either.

  Keglebillard's pins and pockets are left out: the balls roll as on the
  carom table.
  """

  __slots__ = ('geometry', 'radius', 'recording', 'strike', 'now')

  def __init__(self, lie: Situation, strike: float,
               seconds: float) -> None:
    """The '__init__' method plays the shot."""
    decision, geometry = lie.decision, lie.geometry
    struck = []
    for name, place in lie.balls.items():
      ball = Ball(name, *geometry.tablePlace(place[0], place[2]))
      if name == lie.cueName:
        ball = Cue().sent(ball, decision.aim[0], -decision.aim[2],
                          decision.speed, decision.top, decision.side,
                          lie.radius, decision.rise)
      struck.append(ball)
    recorder = Recorder(Motion(geometry.table), _RATE, 50, seconds)
    recording = Recording(tuple(ball.name for ball in struck), _RATE)
    for stretch in recorder.stretches(tuple(struck)):
      recording = recording.joined(stretch)
    self.geometry, self.radius = geometry, lie.radius
    self.recording = recording
    self.strike = self.now = strike

  def shown(self, seconds: float) -> dict:
    """The 'shown' method returns where the balls are at 'seconds' on the
    turn's clock, by name; before the strike, as they lay. Asked too far
    ahead it raises."""
    if seconds > self.now + AHEAD:
      raise ValueError('at %.3f s nobody knows where the balls are at '
                       '%.3f s' % (self.now, seconds))
    out = {}
    for ball in self.recording.ballsAt(max(seconds - self.strike, 0.0)):
      if not isParked(ball.x, ball.y):
        out[ball.name] = self.geometry.scenePlace(ball.x, ball.y,
                                                  self.radius)
    return out
