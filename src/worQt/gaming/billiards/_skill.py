"""
Skill is how good a hand is: how far its strokes come out from what
was meant, and how long it looks for one.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
import random

#  The hands the computer opponent may have, the weakest first.
LEVELS = ('beginner', 'club', 'master')


class Skill:
  """
  Skill is how good a hand is (the user's ask: an AI opponent; its
  honesty: it plays through the same cue, engine and referee as the
  player, and what it may know is what a player at the table knows; its
  imagination is the engine itself, but its hand is not perfect, and
  that is its only handicap). A stroke as meant comes out as executed,
  'executed', off by a draw from three bell curves, one standard
  deviation each: 'aim' in degrees, 'pace' as a share of the speed, and
  'tip', the point struck, in radii, up and across alike. 'caroms' and
  'kegles' are how many strokes it may play in its head for one
  decision in three-cushion and in keglebillard: a weaker hand looks
  less far.

  'Skill.named(level)' is the hand of a level in 'LEVELS'. THE
  BUILDER'S VALUES, the user's to tune, guessed from a bench of twenty
  positions on which hands of 0.05, 0.15 and 0.45 degrees made the
  stroke they chose 18, 13 and 7 times in 20: 'master' (0.15 degrees,
  3 %, 0.03 R) should score about two times in three, near two points
  an inning, a world class average; 'club' (0.35, 6 %, 0.05) about two
  in five, some 0.7 an inning; 'beginner' (0.8, 12 %, 0.08) one in
  five. Not measured as played in the game.
  """

  __slots__ = ('name', 'aim', 'pace', 'tip', 'caroms', 'kegles')

  def __init__(self, name: str, aim: float, pace: float, tip: float,
               caroms: int, kegles: int) -> None:
    """The '__init__' method keeps the values; a deviation below
    nought, or no stroke to think with, raises."""
    if min(aim, pace, tip) < 0.0:
      raise ValueError("a skill's deviations are nought or more, not "
                       "%r, %r and %r" % (aim, pace, tip))
    if min(caroms, kegles) < 1:
      raise ValueError("a skill thinks with one stroke at least, not "
                       "%r and %r" % (caroms, kegles))
    self.name = name
    self.aim = float(aim)
    self.pace = float(pace)
    self.tip = float(tip)
    self.caroms = int(caroms)
    self.kegles = int(kegles)

  @classmethod
  def named(cls, level: str) -> Skill:
    """The 'named' method returns the hand of 'level', one of 'LEVELS';
    another raises."""
    if level not in _HANDS:
      raise ValueError("a level is one of %r, not %r" % (LEVELS, level))
    return cls(level, *_HANDS[level])

  def executed(self, rng: random.Random, angle: float, speed: float,
               top: float, side: float) -> tuple:
    """The 'executed' method returns the stroke 'angle' (radians),
    'speed', 'top' and 'side' as this hand executes it, its slips drawn
    from 'rng': never slower than a tenth of what was meant."""
    return (angle + math.radians(rng.gauss(0.0, self.aim)),
            speed * max(1.0 + rng.gauss(0.0, self.pace), 0.1),
            top + rng.gauss(0.0, self.tip),
            side + rng.gauss(0.0, self.tip))

  def __reduce__(self, ) -> tuple:
    """Lets a skill be handed to another process."""
    return Skill, (self.name, self.aim, self.pace, self.tip,
                   self.caroms, self.kegles)


#  aim (degrees), pace (share), tip (radii), strokes thought with in
#  three-cushion and in keglebillard.
_HANDS = {
  'beginner': (0.8, 0.12, 0.08, 300, 80),
  'club': (0.35, 0.06, 0.05, 600, 140),
  'master': (0.15, 0.03, 0.03, 1000, 220),
}
