"""
Candidate is a stroke as meant, and how the opponent thought of it.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math


class Candidate:
  """
  Candidate is a stroke as meant: the way the cue ball leaves, 'angle'
  in radians on the table; 'speed' in mm/s as a ball struck in the
  middle leaves; the point struck, 'top' and 'side', shares of the
  radius. And how it was thought of: the ball it meets first, 'ball';
  how thick, 'thick', nought full, one a miss, above nought with the
  cue ball passing on the object ball's left; the cushion it goes off
  first, 'via', empty for a direct hit; and an 'idea' in words.

  'rating' is filled in by the opponent: how often it scores with the
  slips of the hand on it, as far as it knows (three-cushion), or their
  mean points (keglebillard), and 'count' how many slips that rests on,
  its own and those of the strokes beside it; 'asMeant' is what it makes
  struck exactly, 'None' while it has not been struck so; 'tried' how
  many slips of its own were played, 'total' what they made in all,
  'fouls' how many were fouls and 'kisses' how many kissed
  ('Itinerary'); 'cell' is its place in the list it came from, by which
  its neighbours there are found, 'prior' what those promise, and
  'place' where red in hand is put down for it.
  """

  __slots__ = ('angle', 'speed', 'top', 'side', 'ball', 'thick', 'via',
               'idea', 'rating', 'asMeant', 'tried', 'total', 'fouls',
               'kisses', 'cell', 'prior', 'place', 'count')

  def __init__(self, angle: float, speed: float, top: float, side: float,
               ball: str, thick: float, via: str, idea: str) -> None:
    self.angle = angle
    self.speed = speed
    self.top = top
    self.side = side
    self.ball = ball
    self.thick = thick
    self.via = via
    self.idea = idea
    self.rating = 0.0
    self.asMeant = 0.0
    self.tried = 0
    self.total = 0.0
    self.fouls = 0
    self.kisses = 0
    self.cell = None
    self.prior = 0.0
    self.place = None
    self.count = 0.0

  def stroke(self, ) -> tuple:
    """The 'stroke' method returns angle, speed, top and side."""
    return self.angle, self.speed, self.top, self.side

  def moved(self, aim: float, pace: float, top: float,
            side: float) -> tuple:
    """The 'moved' method returns the stroke with its aim off by 'aim'
    degrees, its speed by the share 'pace' and its point struck by 'top'
    and 'side' radii: a neighbour, never slower than a tenth of what was
    meant, as 'Skill.executed' has it."""
    return (self.angle + math.radians(aim),
            self.speed * max(1.0 + pace, 0.1),
            self.top + top, self.side + side)

  def redrawn(self, angle: float, speed: float, top: float,
              side: float) -> Candidate:
    """The 'redrawn' method returns the candidate with another stroke
    beside its own in its place: thought of alike, rated as it was till
    it is rated anew, and not yet struck as meant."""
    out = Candidate(angle, speed, top, side, self.ball, self.thick,
                    self.via, self.idea)
    for name in ('rating', 'tried', 'total', 'fouls', 'kisses', 'cell',
                 'prior', 'place', 'count'):
      setattr(out, name, getattr(self, name))
    out.asMeant = None
    return out

  def unnatural(self, ) -> float:
    """The 'unnatural' method returns how far the stroke is from the
    neutral one, a soft rolling ball without English: nought for it,
    about one for a hard stroke at the edge of the tip's hold."""
    hard = max(self.speed - 1500.0, 0.0) / 3500.0
    english = abs(self.side) / 0.6
    low = max(0.4 - self.top, 0.0) / 1.0
    return 0.5 * hard + 0.35 * english + 0.15 * low

  def row(self, ) -> dict:
    """The 'row' method returns the candidate as plain values."""
    return {'angle': round(math.degrees(self.angle) % 360.0, 3),
            'speed': round(self.speed, 1), 'top': round(self.top, 3),
            'side': round(self.side, 3), 'ball': self.ball,
            'thick': round(self.thick, 4), 'via': self.via,
            'idea': self.idea, 'rating': round(self.rating, 3),
            'asMeant': self.asMeant, 'tried': self.tried,
            'fouls': self.fouls, 'kisses': self.kisses}
