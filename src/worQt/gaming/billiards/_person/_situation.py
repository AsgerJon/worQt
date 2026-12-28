"""
Situation is everything a posture is told of the computer's turn as it
begins.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations


class Situation:
  """
  Situation is the computer's turn as it begins, every place in the
  scene's mm ('table_geometry'):

  - 'seed', 'number', 'sort': which one it is and what sort of lie;
  - 'kind', 'carom' or 'kegler', and 'geometry', the 'TableGeometry';
  - 'cueName', the ball it will strike, and 'balls', each ball's middle by
    name; 'radius', 30.75;
  - 'pins', the feet of the pins standing, each 120 tall and 20 wide at
    its widest;
  - 'stand', where he stands as the turn begins, (x, z, yaw): the middle
    between his feet and the way he faces; 'None' where he goes on from
    what he did before ('Carryover');
  - 'watcher', the player's eye through all of the turn, moved away from
    the table before it, out of the way of the stick too, 'None' until it
    is known where; and 'watched', the point it looks at;
  - 'decision', the 'ShotDecision', 'None' until it is told: the computer
    thinks for some seconds, and nobody knows its stroke before.
  """

  __slots__ = ('seed', 'number', 'sort', 'kind', 'geometry', 'cueName',
               'balls', 'radius', 'pins', 'stand', 'watcher', 'watched',
               'decision')

  def __init__(self, seed: int, number: int, sort: str, kind: str,
               geometry: object, cueName: str, balls: dict, radius: float,
               pins: tuple, stand: tuple | None, watcher: tuple | None,
               watched: tuple, decision: object) -> None:
    """The '__init__' method keeps what it is given."""
    self.seed, self.number, self.sort = seed, number, sort
    self.kind, self.geometry = kind, geometry
    self.cueName, self.balls = cueName, dict(balls)
    self.radius = radius
    self.pins = tuple(pins)
    self.stand = stand
    self.watcher, self.watched = watcher, watched
    self.decision = decision

  def undecided(self, ) -> Situation:
    """The 'undecided' method returns the situation with no decision in
    it, as a posture is first handed it."""
    return Situation(self.seed, self.number, self.sort, self.kind,
                     self.geometry, self.cueName, self.balls, self.radius,
                     self.pins, self.stand, self.watcher, self.watched,
                     None)
