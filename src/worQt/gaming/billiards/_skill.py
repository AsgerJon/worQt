"""
Skill is how good a hand is: how far its strokes come out from what
was meant.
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
  decision in three-cushion and in keglebillard: as many for every hand,
  so its slips are what sets a hand apart. In three-cushion they are
  enough for the whole list and the whole race on either engine
  ('RacePlan'); in keglebillard, where a stroke costs some twenty times
  as much, the master's own: with 160 he chose worse, and with as many
  as he a beginner chose better than with 80.

  'Skill.named(level)' is the hand of a level in 'LEVELS'. THE
  BUILDER'S VALUES, the user's to tune: 'beginner' (0.8 degrees, 12 %,
  0.08 R), 'club' (0.35, 6 %, 0.05) and 'master' (0.15, 3 %, 0.03).
  Meant to score one time in five, two in five and two in three; by
  what they choose since 2026-12-27, a kiss feared ('Tournament'), they
  score 27, 53 and 78 times in 100 at three-cushion (two sets of drawn
  positions, 49 in all, 160 slips each) and 29, 58 and 85 on the stepped
  table as made anew that day (24 of them); at keglebillard, where they
  are after points, 44, 62 and 77 (30 positions), for 2.4, 3.8 and 5.1
  points a stroke. Not measured as played in the game.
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
#  three-cushion, more than the longest list and the whole race take on
#  either engine, and in keglebillard.
_HANDS = {
  'beginner': (0.8, 0.12, 0.08, 1800, 220),
  'club': (0.35, 0.06, 0.05, 1800, 220),
  'master': (0.15, 0.03, 0.03, 1800, 220),
}
