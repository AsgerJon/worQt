"""
Adversary is the opponent as a person at the table: the turn he plays
and the clock it goes by.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
from typing import Callable

from ._shot_decision import ShotDecision
from ._situation import Situation
from ._table_geometry import TableGeometry
from ._table_turn import TableTurn

#  s, CHOICES. His hand is on the cloth 'LAID' before he strikes: no ball
#  may roll there any longer. After a stroke he has got up and may begin
#  another turn 'UPRIGHT' later.
LAID = 1.85
UPRIGHT = 1.9
FIRST = 1100.0  # mm from the rails, where he first comes from


class Adversary:
  """
  Adversary plays turns ('TableTurn') one after the other on the table of
  'kind', going on in each from where the last left him. The clock,
  'clock', in seconds, is the turn's own and goes as 'advance' has it: as
  fast as the game is shown, and standing still where he would lay his
  hand down before the balls lie still. 'meets' is when on it the tip
  meets the ball; infinite until he has 'decided', and once he 'struck'.
  All places are the scene's, in mm.
  """

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  NAMESPACE  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  __slots__ = ('kind', 'geometry', 'turn', 'clock', 'meets', 'struckAt',
               'told', '_joints', '_at')

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  CONSTRUCTORS   # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def __init__(self, kind: str) -> None:
    """The '__init__' method takes which table he plays at."""
    self.kind, self.geometry = kind, TableGeometry(kind)
    self.turn = None
    self.clock, self.meets = 0.0, math.inf
    self.struckAt, self.told = math.inf, False
    self._joints, self._at = None, None

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PUBLIC METHODS   # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def ready(self, ) -> bool:
    """The 'ready' method tells whether he may begin a turn: he has none,
    or has struck in it and got up."""
    return self.turn is None or self.clock > self.struckAt + UPRIGHT

  def begins(self, cueName: str, balls: dict, pins: tuple, eye: tuple,
             watcher: tuple) -> None:
    """The 'begins' method has him begin a turn with the ball 'cueName',
    'balls' each ball's middle by name, 'pins' the feet of those
    standing; he goes on from where he is, or comes up to the table
    ('comesFrom'), the player's eye at 'eye' and on its way to
    'watcher'."""
    before, stand = None, self.comesFrom(cueName, balls, eye)
    if self.turn is not None:
      before = dict(self.joints())
    radius = self.geometry.table.radius
    middle = tuple(balls[cueName])
    situation = Situation(0, 0, '', self.kind, self.geometry, cueName,
                          balls, radius, pins, stand, watcher, middle, None)
    self.turn = TableTurn(situation.undecided(before))
    self.clock, self.meets = 0.0, math.inf
    self.struckAt, self.told = math.inf, False
    self._joints = self._at = None

  def decided(self, ball: tuple, aim: tuple, speed: float, top: float,
              side: float, rise: float) -> None:
    """The 'decided' method tells him his stroke: the ball's middle, the
    way along the cloth, the speed in mm/s, the point struck and the
    rise in degrees."""
    decision = ShotDecision(ball, self.geometry.table.radius, aim, speed,
                            top, side, rise)
    #  Red in hand is put down somewhere else than it lay.
    self.turn.situation.balls[self.turn.situation.cueName] = tuple(ball)
    self.meets = float(self.turn.decided(self.clock, decision))
    self.told = True
    self._joints = self._at = None

  def watchedFrom(self, eye: tuple) -> None:
    """The 'watchedFrom' method tells him where the player's eye is taken
    to now, to step back out of its way."""
    self.turn.situation.watcher = tuple(eye)

  def struck(self, shown: Callable[[float], dict]) -> None:
    """The 'struck' method tells him the tip has met the ball, and that
    'shown' has every ball's place by name so many seconds from now."""
    met = self.meets
    self.struckAt, self.meets = met, math.inf
    self.turn.struck(met, lambda moment: shown(moment - self.clock))
    self._joints = self._at = None

  def advance(self, seconds: float, resting: bool) -> None:
    """The 'advance' method moves his clock on by 'seconds'; while the
    balls are not 'resting' no further than to where he lays his hand
    down, and no further than that by which the strike is due."""
    if self.turn is None:
      return
    until = self.clock + seconds
    if self.meets < math.inf:
      if not resting:
        until = min(until, self.meets - LAID)
      until = min(until, self.meets + seconds)
    self.clock = max(until, self.clock)

  def held(self, ) -> None:
    """The 'held' method has him wait with the tip at the ball: the game
    did not let him strike."""
    self.clock = min(self.clock, self.meets)

  def over(self, ) -> float | None:
    """The 'over' method returns how many seconds ago the tip met the
    ball, the stroke not struck yet; 'None' before."""
    if self.clock < self.meets:
      return None
    return self.clock - self.meets

  def phase(self, ) -> str:
    """The 'phase' method returns the word for what he does."""
    return 'away' if self.turn is None else self.turn.phaseAt(self.clock)

  def joints(self, ) -> dict | None:
    """The 'joints' method returns where every joint of him is now, by
    name; 'None' if he has not come to the table."""
    if self.turn is None:
      return None
    if self._at != self.clock:
      self._joints, self._at = self.turn.jointsAt(self.clock), self.clock
    return self._joints

  def places(self, ) -> tuple:
    """The 'places' method returns where he is and, once he has his
    stroke, where he will be until it is struck, each (x, z)."""
    if self.turn is None:
      return ()
    moments = [self.clock]
    if self.told and self.meets < math.inf:
      moments += [self.clock + 0.12 * k * (self.meets - self.clock)
                  for k in range(1, 9)]
    found = [self.turn.jointsAt(moment) for moment in moments]
    return tuple((joints[name][0], joints[name][2]) for joints in found
                 for name in ('pelvis', 'head'))

  def comesFrom(self, cueName: str, balls: dict, eye: tuple) -> tuple:
    """The 'comesFrom' method returns where he comes to the table from
    the first time, (x, z, yaw): 'FIRST' outside the rails by the cue
    ball, facing it, out of the way of the player's eye."""
    geometry, ball = self.geometry, balls[cueName]
    halfX, halfZ = geometry.outerX + FIRST, geometry.outerZ + FIRST
    found = [(math.copysign(halfX, sign), ball[2]) for sign in (1.0, -1.0)]
    found += [(ball[0], math.copysign(halfZ, sign))
              for sign in (1.0, -1.0)]

    def dear(place: tuple) -> float:
      """Returns how ill it would do."""
      away = math.dist(place, (eye[0], eye[2]))
      return (math.dist(place, (ball[0], ball[2]))
              + 6.0 * max(2200.0 - away, 0.0))

    x, z = min(found, key=dear)
    return x, z, math.degrees(math.atan2(x - ball[0], z - ball[2]))
