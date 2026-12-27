"""
CaromOpponent decides a three-cushion stroke: the strokes a player would
think of through the real engine, those that score raced for how
forgiving they are.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
import time
from typing import TYPE_CHECKING

from ._candidate import Candidate
from ._carom_ideas import CaromIdeas
from ._decision import Decision
from ._itinerary import Itinerary
from ._race_plan import RacePlan
from ._tournament import Tournament

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from collections.abc import Iterator

  from ._imagination import Imagination
  from ._skill import Skill

#  THE BUDGET (the builder's values; the user's to tune). The strokes
#  played in the head a decision are the hand's own ('Skill.caroms'), and
#  bound it: the same balls give the same stroke on any machine. The
#  processor seconds are a backstop only, some three times what the
#  dearer of the two plans takes here, 6.4 to 8 on the new simulation
#  (2026-12-27): past them no more rounds are begun, and the best so far
#  is played.
DEADLINE = 25.0

#  With too few strokes for the whole list and the whole race, the share
#  of them the list takes.
LISTED = 0.6

#  How many ways round a cue ball nothing legal was found for are tried,
#  and how hard, in mm/s, such a stroke away is.
WAYS = 12
_AWAY_PACE = 1500.0


class CaromOpponent:
  """
  CaromOpponent decides the stroke to play in a three-cushion position.
  'decided(balls, cue, opening, skill)': it lists the candidates of its
  'grid' ('CaromIdeas'), as many whatever the hand, plays each in its
  'engine' as meant (the real engine: its 'Imagination'), keeps those
  the referee calls a point and that did not come by a kiss ('Itinerary'),
  the seeds, and has a 'Tournament' find the most forgiving of them for a
  hand of 'skill', one that seldom kisses. A stroke that scores by a kiss
  is a seed only where none scores without. What is listed, whether the
  strokes off a cushion first are tried where direct ones score, and how
  the race is run is the 'plan' of the engine it thinks on ('RacePlan').
  The stroke chosen scores as meant.

  With no seed it plays the most natural candidate that met the first
  ball and three cushions without a foul, an honest attempt, one that
  did not kiss before one that did; failing that any stroke that is no
  foul, and failing that a soft one away. It never plays more strokes in
  its head than the hand's own budget ('Skill.caroms'): with too few for
  all of it the list is cut to its share, 'LISTED', and goes on past it
  only until something scores. Past 'deadline' processor seconds the race
  ends at the next round's end.

  'deciding' is the same a step at a time: it yields how many strokes it
  has played of how many it may, one after another, those of a launch
  together, and last the 'Decision', so whoever runs it may show how
  far it is and drop it.
  """

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  CONSTRUCTORS   # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def __init__(self, imagination: Imagination) -> None:
    """The '__init__' method keeps the 'imagination' strokes are played
    in, and takes the plan of its engine."""
    self.engine = imagination
    self.plan = RacePlan.named(imagination.engineName())
    self.grid = CaromIdeas(imagination.table, imagination.reach, self.plan)
    self.budget = 0
    self.deadline = DEADLINE

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PUBLIC METHODS   # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def decided(self, balls: tuple, cue: str, opening: bool,
              skill: Skill) -> Decision:
    """The 'decided' method returns the 'Decision' for 'balls', the
    ball 'cue' to be struck, by a hand of 'skill'; 'opening' for a
    break, where red is met first."""
    last = None
    for last in self.deciding(balls, cue, opening, skill):
      pass
    return last

  def deciding(self, balls: tuple, cue: str, opening: bool,
               skill: Skill) -> Iterator:
    """The 'deciding' method decides as 'decided' does, a step at a
    time: it yields (strokes played, strokes it may play) for each
    stroke played in the head, and last the 'Decision'."""
    wall, cpu = time.perf_counter(), time.process_time()
    before, lie = self.engine.count, (balls, cue, opening)
    directs, others = self.grid.listed(*lie)
    self.budget = min(skill.caroms, max(len(directs) + len(others), WAYS)
                      + self.plan.strokes())
    share = max(int(LISTED * self.budget),
                self.budget - self.plan.strokes(), 1)
    most, seeds, tries = max(self.budget - WAYS, 1), [], []
    yield from self._told(before, self._played(directs, lie, seeds, tries,
                                               share, most))
    if len(seeds) < self.plan.few:
      yield from self._told(before, self._played(others, lie, seeds, tries,
                                                 share, most))
    if not seeds:
      seeds = [one for one, _, _ in tries if one.asMeant]
    if seeds:
      race = Tournament(self.engine, self.plan, skill)
      yield from self._told(before, race.raced(
        seeds, *lie, self._left(before), cpu + self.deadline))
      chosen, behind = race.ranked[0], race.ranked[1:4]
      stage = 'rated' if chosen.tried else 'unrated'
    else:
      chosen, behind, stage = _fairest(tries), [], 'fallback'
      if chosen is None:
        chosen = yield from self._away(before, lie)
    decision = Decision(chosen, True if seeds else False,
                        self.engine.count - before,
                        time.perf_counter() - wall, len(seeds),
                        len(directs) + len(others), stage, behind)
    decision.cpu = time.process_time() - cpu
    yield decision

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PRIVATE METHODS  # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _left(self, before: int) -> int:
    """Returns how many strokes it may still play, the count having
    stood at 'before'."""
    return self.budget - (self.engine.count - before)

  def _away(self, before: int, lie: tuple) -> Iterator:
    """Plays soft strokes 'WAYS' ways round the cue ball, yielding the
    steps, and returns the first that is no foul; the first way if all
    are (the referee will say so: nothing better exists)."""
    ways = [Candidate(2.0 * math.pi * k / WAYS, _AWAY_PACE, 0.42, 0.0, '',
                      0.0, '', 'a soft stroke away, nothing else is legal')
            for k in range(WAYS)]
    left, tries = self._left(before), []
    yield from self._told(before, self._played(ways, lie, [], tries, left,
                                               left))
    return next((way for way, foul, _ in tries if not foul), ways[0])

  def _told(self, before: int, playing: Iterator[int]) -> Iterator[tuple]:
    """Yields the strokes played so far, the count having stood at
    'before', of those it may play, for each stroke 'playing' tells it
    has played."""
    for played in playing:
      done = self.engine.count - before
      for stroke in range(done - played, done):
        yield stroke + 1, self.budget

  def _played(self, listed: list, lie: tuple, seeds: list, tries: list,
              share: int, most: int) -> Iterator[int]:
    """Plays the candidates of 'listed' as meant, a launch at a time,
    till 'share' are played, those in 'tries' already counted, and past
    those till one scores cleanly, 'most' at the most. Those that do go
    into 'seeds', and each, whether it was a foul and its 'Itinerary'
    into 'tries'; yields how many strokes each launch played."""
    balls, cue, opening = lie
    begin = 0
    while begin < len(listed):
      done = len(tries)
      left = (share if seeds or done < share else most) - done
      if left <= 0:
        return
      some = listed[begin:begin + min(self.plan.launch, left)]
      made = self.engine.caroms(balls, cue, tuple(
        one.stroke() for one in some), opening)
      for one, (call, touches, _) in zip(some, made):
        way = Itinerary(touches, cue)
        one.asMeant = 1.0 if call.point else 0.0
        if call.point and not way.kissed:
          seeds.append(one)
        tries.append((one, call.foul, way))
      begin += len(some)
      yield len(some)


def _fairest(tries: list) -> Candidate | None:
  """Returns the stroke to play when nothing scored: the most natural
  candidate of 'tries' that met a ball and then three cushions without a
  foul, one that did not kiss before one that did; failing that the most
  natural that met a ball without a foul, again one without a kiss
  first; failing that the most natural that is no foul; 'None' with
  every one a foul (the cue ball frozen in)."""
  legal = [(one, way) for one, foul, way in tries if not foul]
  for least, kissed in ((3, False), (3, True), (0, False), (0, True)):
    fair = [one for one, way in legal if way.first
            and way.cushions >= least and way.kissed == kissed]
    if fair:
      return min(fair, key=Candidate.unnatural)
  return min((one for one, _ in legal), key=Candidate.unnatural,
             default=None)
