"""
RacePlan is how the computer opponent spends its strokes in
three-cushion: what it lists, and the race it runs among the scorers.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math

from ._neighbourhood import BLOCKS

#  THE PLANS (the builder's values, the user's to tune; settled on
#  positions other than those they were judged on). The paces belong to
#  the engine, and so does the price: a stroke in the head costs some
#  1.1 ms on the engine as before; on the stepped table 4.5 as these were
#  settled and 8.5 since it was made anew (2026-12-27), and there the
#  list is therefore shorter and the race a third.
#  Of the paces tried those here pay best since a kiss is feared
#  ('Tournament'), a soft one and one half as hard again: struck softer
#  the balls run less far round the table and meet less often. The
#  hardest pace, as hard as the user allows, is for the break, which
#  needs it, and for what the race draws there. The full hits, which hardly
#  ever score, are left out. Strokes off a cushion first find the balls
#  that lie hidden.
#  Each: the paces of a direct hit, mm/s as a ball struck in the middle
#  leaves; the hardest a stroke is ever meant; the points struck, rolling
#  and a little above the middle; the fullest hit; the paces off one
#  cushion first, and off two; how few direct hits must score for those to
#  be tried; the rounds of the race, the strokes staying in, the block of
#  slips each is played on, and whether those are turned about; the
#  strokes in one launch; and how many of the best after the first round
#  send out strokes beside them.
_PLANS = {
  'classic': ((3000.0, 4600.0), 5200.0, (0.42, 0.15), 0.25,
              (4000.0,), (3400.0,), math.inf,
              ((64, 0, False), (24, 1, False), (8, 2, False),
               (4, 3, False), (2, 3, True)), 24, 12),
  'stepped': ((3400.0, 5200.0), 6000.0, (0.42, 0.15), 0.25,
              (5200.0,), (), 10,
              ((24, 0, False), (8, 1, False), (3, 2, False),
               (2, 2, True)), 8, 12),
}

#  Half the English the list has ('CaromIdeas'), a share of the radius:
#  how far to either side a stroke sends others out.
HALF_ENGLISH = 0.2


class RacePlan:
  """
  RacePlan is how a three-cushion decision spends its strokes on the
  engine 'engine', 'classic' or 'stepped' ('Imagination.engineName'):
  the list first, then a race among those of it that score cleanly.

  Of the list: 'paces' and 'tops', at which direct hits are thought of,
  'fullest', the least thickness of one, nought full and one a miss;
  'bankPaces' the paces of those off one cushion first and 'doublePaces'
  of those off two, none for no such strokes; they are tried where fewer
  direct hits than 'few' score, on the engine as before always. No
  stroke is ever meant harder than 'hardest'; at a break, where red
  alone may be met first and the list is half as long, direct hits are
  thought of at that pace too.

  Of the race: 'rounds', each (how many strokes stay in, the block of
  'Neighbourhood' each is played on, whether its slips are turned about,
  every one times minus one, which spreads them as evenly: a block
  played already then tells something new). 'launch' is how many strokes
  are played in one go: between two launches the opponent tells how far
  it is and may be dropped, so where a stroke is dear they are few.
  'senders' is how many of the best after the first round send out the
  strokes beside them, 'besides', which the list steps over.

  'RacePlan.named(engine)' is the plan for an engine.
  """

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  NAMESPACE  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  __slots__ = ('engine', 'paces', 'hardest', 'tops', 'fullest',
               'bankPaces', 'doublePaces', 'few', 'rounds', 'launch',
               'senders')

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  CONSTRUCTORS   # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def __init__(self, engine: str, paces: tuple, hardest: float,
               tops: tuple, fullest: float, bankPaces: tuple,
               doublePaces: tuple, few: float, rounds: tuple, launch: int,
               senders: int) -> None:
    """The '__init__' method keeps the values; a plan that lists no
    direct hit, runs no round, launches no stroke or has fewer than none
    send others out raises."""
    if not (paces and tops and rounds) or launch < 1 or senders < 0:
      raise ValueError('a plan lists direct hits, runs a round and '
                       'launches a stroke at least, and none or more '
                       'send others out, not %r'
                       % ((paces, tops, rounds, launch, senders),))
    self.engine = engine
    self.paces = tuple(paces)
    self.hardest = hardest
    self.tops = tuple(tops)
    self.fullest = fullest
    self.bankPaces = tuple(bankPaces)
    self.doublePaces = tuple(doublePaces)
    self.few = few
    self.rounds = tuple(rounds)
    self.launch = int(launch)
    self.senders = int(senders)

  @classmethod
  def named(cls, engine: str) -> RacePlan:
    """The 'named' method returns the plan for 'engine', 'classic' or
    'stepped'; another raises."""
    if engine not in _PLANS:
      raise ValueError('there is a plan for %r, not for %r'
                       % (tuple(_PLANS), engine))
    return cls(engine, *_PLANS[engine])

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PUBLIC METHODS   # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def sizeOf(self, index: int) -> int:
    """The 'sizeOf' method returns how many slips each stroke is played
    on in round 'index'."""
    return BLOCKS[self.rounds[index][1]]

  def besides(self, stroke: tuple) -> tuple:
    """The 'besides' method returns the four strokes beside 'stroke',
    (angle, speed, top, side), that the list steps over: with half the
    list's English more, and less; half the way to the other pace; and
    half the way to the other height."""
    angle, speed, top, side = stroke
    return ((angle, speed, top, side + HALF_ENGLISH),
            (angle, speed, top, side - HALF_ENGLISH),
            (angle, _halfWay(speed, self.paces), top, side),
            (angle, speed, _halfWay(top, self.tops), side))

  def sendings(self, ) -> int:
    """The 'sendings' method returns how many strokes it takes at the
    most to have the 'senders' send theirs out: each struck as meant, and
    two for each sender played on the first round's slips."""
    return self.senders * (4 + 2 * self.sizeOf(0))

  def strokes(self, ) -> int:
    """The 'strokes' method returns how many strokes the whole race takes
    at the most: every round full, the strokes sent out, and those left
    at the end each struck once as meant."""
    return sum(keep * self.sizeOf(index)
               for index, (keep, _, _) in enumerate(self.rounds)
               ) + self.sendings() + self.rounds[-1][0]


def _halfWay(value: float, steps: tuple) -> float:
  """Returns 'value' moved half as far as 'steps' reach, towards the
  middle of them: half the way from one of two to the other."""
  low, high = min(steps), max(steps)
  half = 0.5 * (high - low)
  return value + half if value < 0.5 * (low + high) else value - half
