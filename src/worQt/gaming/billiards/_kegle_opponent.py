"""
KegleOpponent decides a keglebillard stroke, and where to put red
down when it is in hand: structured candidates through the real engine,
the best rated by the mean points of the hand's slips.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
import time
from itertools import zip_longest
from typing import TYPE_CHECKING

from ._candidate import Candidate
from ._carom_table import Ball, isParked
from ._decision import Decision
from ._kegle_ideas import KegleIdeas
from ._neighbourhood import Neighbourhood

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from collections.abc import Iterator

  from ._imagination import Imagination
  from ._kegle_referee import Streak
  from ._skill import Skill

#  THE BUDGET (the builder's values; the user's to tune). The strokes
#  played in the head a decision are the hand's own ('Skill.kegles'), and
#  bound it: the same balls give the same stroke on any machine. The
#  processor seconds are a backstop only, some twice what the dearest
#  decision took here: past them nothing more is begun.
DEADLINE = 25.0

#  The share of the strokes kept for rating what the list finds.
RATED = 0.3
#  The rounds of the rating: how many strokes stay in, and the block of
#  'Neighbourhood' whose slips each is then played on. A round the budget
#  does not pay for whole is played as far as it goes, on as many slips
#  for every stroke in it.
ROUNDS = ((6, 0), (3, 1), (2, 2))

#  How much an unnatural stroke loses against a natural one.
NATURAL = 0.3

#  How many places for red in hand are tried, and the air red is put
#  down with to the lines and the balls.
PLACES = 5
PLACE_AIR = 20.0

#  How many ways round red are tried where nothing legal was found, and
#  how hard, in mm/s, such a stroke away is.
WAYS = 12
_AWAY_PACE = 1500.0


class KegleOpponent:
  """
  KegleOpponent decides the stroke to play in a keglebillard position.
  'decided(balls, streak, inHand, skill)': it lists the candidates of
  its 'grid', plays each in its 'engine' as meant with the series as it
  stands (so the rules that look back, 5.11 and 5.12, and the foul from
  in hand, 9.4, are the referee's own). A stroke's promise is its own
  points and those of its neighbours in the grid; the most promising are
  rated on the slips of a hand of 'skill' ('Neighbourhood'), the same for
  all of them, in 'ROUNDS', fewer strokes on more slips each time, and
  the largest mean points wins. What it makes struck exactly is no part
  of that mean: no hand strikes so. The points alone decide: 11 more for
  a slip that scores, as the series then goes on, chose no better on 30
  positions (tried 2026-12-27).

  With nothing scoring, the list going on past its share for as long as
  nothing does, it plays the softest candidate that is no foul, and
  without one a soft stroke away. 'decidedInHand' first chooses where
  to put red: the places from which a white can be sent, straightest,
  into the pins off a cushion without breaking 9.4, and the layout's own
  place, each place's candidates taking turns in one list. It never
  plays more strokes in its head than the hand's own ('Skill.kegles').

  'deciding' and 'decidingInHand' are the same a step at a time: they
  yield how many strokes are played of how many may be, after each,
  and last the 'Decision'.
  """

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  CONSTRUCTORS   # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def __init__(self, imagination: Imagination) -> None:
    """The '__init__' method keeps the 'imagination' strokes are played
    in, which must have a keglebillard table."""
    if imagination.kegle is None:
      raise ValueError('a keglebillard opponent thinks on a '
                       'keglebillard table: the imagination has none')
    self.engine = imagination
    self.grid = KegleIdeas(imagination.kegle, imagination.reach)
    self.neighbourhood = Neighbourhood()
    self.budget = 0
    self.deadline = DEADLINE

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PUBLIC METHODS   # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def decided(self, balls: tuple, streak: Streak, inHand: bool,
              skill: Skill) -> Decision:
    """The 'decided' method returns the 'Decision' for 'balls' as they
    lie, red to be struck, the series standing as 'streak'."""
    last = None
    for last in self.deciding(balls, streak, inHand, skill):
      pass
    return last

  def decidedInHand(self, balls: tuple, streak: Streak,
                    skill: Skill) -> Decision:
    """The 'decidedInHand' method returns the 'Decision' with red in
    hand: 'place' is where it puts red down, the stroke from there."""
    last = None
    for last in self.decidingInHand(balls, streak, skill):
      pass
    return last

  def deciding(self, balls: tuple, streak: Streak, inHand: bool,
               skill: Skill) -> Iterator:
    """The 'deciding' method decides as 'decided' does, a step at a
    time: it yields (strokes played, strokes it may play) after each
    stroke played in the head, and last the 'Decision'."""
    yield from self._told(self._thoughtOut({None: tuple(balls)}, streak,
                                           inHand, skill))

  def decidingInHand(self, balls: tuple, streak: Streak,
                     skill: Skill) -> Iterator:
    """The 'decidingInHand' method decides as 'decidedInHand' does, a
    step at a time, as 'deciding' does."""
    lies = {place: _redAt(balls, place) for place in self.placesOf(balls)}
    yield from self._told(self._thoughtOut(lies, streak, True, skill))

  def placesOf(self, balls: tuple) -> list:
    """The 'placesOf' method returns where red in hand might be put
    down, the best first: for each end, each white red may strike from
    there (9.4: on the far half) and each cushion, the place in that
    end's quarter from which the white is sent off that cushion into
    the pins with the fullest hit, red's way clear; then the layout's
    own place if it is free."""
    kegle, table = self.engine.kegle, self.engine.table
    radius = table.radius
    named = {ball.name: ball for ball in balls}
    middle = 0.5 * table.length
    found = []
    for end in (1, -1):
      spots = self._quarter(end)
      for name in ('white', 'yellow'):
        white = named[name]
        other = named['yellow' if name == 'white' else 'white']
        if isParked(white.x, white.y):
          continue
        if (white.y - middle) * end > 0.0:
          continue
        for cushion in ('foot', 'head', 'left', 'right', ''):
          best = None
          for x, y in spots:
            lying = [ball for ball in (white, other)
                     if not isParked(ball.x, ball.y)]
            if any(math.hypot(ball.x - x, ball.y - y)
                   < 2.0 * radius + PLACE_AIR for ball in lying):
              continue
            red = Ball('red', x, y)
            aim = self.grid.pinAim(red, white, other, cushion, 0.0)
            if aim is None:
              continue
            full = 1.0 - abs(aim[1])
            if best is None or full > best[0]:
              best = (full, (x, y))
          if best is not None:
            found.append(best)
    found.sort(key=_fullFirst)
    places = []
    for full, place in found:
      if all(math.hypot(place[0] - x, place[1] - y) > 80.0
             for x, y in places):
        places.append(place)
      if len(places) >= PLACES - 1:
        break
    red = kegle.opening()[2]
    laid = self.engine.kegleGame.redPlaced(balls, red.x, red.y)
    home = (red.x, red.y)
    if laid is not None and home not in places:
      places.append(home)
    if not places:
      for x, y in self._quarter(1) + self._quarter(-1):
        if self.engine.kegleGame.redPlaced(balls, x, y) is not None:
          places.append((x, y))
          break
    if not places:
      raise ValueError('no free place for red in hand in either '
                       'quarter, the balls lying as %r' % (balls,))
    return places

  def _quarter(self, end: int) -> list:
    """Returns places spread over the quarter of the table red may be
    put down in at 'end' (1 the head, -1 the foot)."""
    table = self.engine.table
    radius = table.radius
    xs = [radius + PLACE_AIR + k * (table.width - 2.0 * radius
                                    - 2.0 * PLACE_AIR) / 8.0
          for k in range(9)]
    if end > 0:
      low, high = 0.75 * table.length, table.length - radius
    else:
      low, high = radius, 0.25 * table.length
    ys = [low + PLACE_AIR + k * (high - low - 2.0 * PLACE_AIR) / 3.0
          for k in range(4)]
    return [(x, y) for y in ys for x in xs]

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PRIVATE METHODS  # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _told(self, thinking: Iterator) -> Iterator:
    """Yields (strokes played, strokes it may play) for each stroke
    'thinking' has played, and last its 'Decision'."""
    before = self.engine.count
    for decision in thinking:
      if decision is None:
        yield self.engine.count - before, self.budget
      else:
        yield decision

  def _thoughtOut(self, lies: dict, streak: Streak, inHand: bool,
                  skill: Skill) -> Iterator:
    """Decides among the strokes from each of 'lies', the balls by the
    place red is put down at, 'None' where it is played as it lies;
    yields 'None' after each stroke played, and last the 'Decision'."""
    wall, cpu = time.perf_counter(), time.process_time()
    how, until = (lies, streak, inHand), cpu + self.deadline
    self.budget = skill.kegles
    before = self.engine.count
    stop = before + self.budget
    listed, tries = self._listed(lies, inHand), []
    yield from self._played(listed, how, tries, until)
    seeds = _promisedFirst(tries)
    clean = [one for one in tries if not one.fouls]
    if seeds:
      yield from self._rated(seeds, how, skill, stop, until)
      chosen, stage = seeds[0], 'rated' if seeds[0].tried else 'unrated'
    elif clean:
      chosen, stage = min(clean, key=_softFirst), 'fallback'
    else:
      chosen, stage = (yield from self._away(how, stop)), 'fallback'
    decision = Decision(chosen, True if seeds else False,
                        self.engine.count - before,
                        time.perf_counter() - wall, len(seeds),
                        len(listed), stage, seeds[1:4])
    decision.place = chosen.place
    decision.cpu = time.process_time() - cpu
    yield decision

  def _listed(self, lies: dict, inHand: bool) -> list:
    """Returns the candidates of every one of 'lies', each knowing its
    'place', the lies taking turns: the first of each, the second of
    each, and so on."""
    lists = []
    for place, balls in lies.items():
      some = self.grid.candidates(balls, inHand)
      for one in some:
        one.place = place
        one.cell = ((place, *one.cell[0]), one.cell[1])
      lists.append(some)
    return [one for turn in zip_longest(*lists) for one in turn
            if one is not None]

  def _pointsOf(self, one: Candidate, stroke: tuple, how: tuple) -> tuple:
    """Plays 'stroke' from where 'one' has red lie, and returns its points
    and how many fouls it is, one or none."""
    lies, streak, inHand = how
    call = self.engine.kegler(lies[one.place], *stroke, streak, inHand)[0]
    return float(call.points), 1 if call.foul else 0

  def _played(self, listed: list, how: tuple, tries: list,
              until: float) -> Iterator[None]:
    """Plays the candidates of 'listed' as meant, those played going into
    'tries': as many as the rating leaves of the budget, and past them,
    while none scores, all but the few a way out may take; none begun
    past 'until' on 'time.process_time'."""
    share = self.budget - int(RATED * self.budget)
    most, scored = max(self.budget - WAYS, 1), False
    for one in listed:
      if len(tries) >= (share if scored or len(tries) < share else most):
        return
      if time.process_time() > until:
        return
      one.asMeant, one.fouls = self._pointsOf(one, one.stroke(), how)
      scored = True if scored or one.asMeant else False
      tries.append(one)
      yield

  def _rated(self, seeds: list, how: tuple, skill: Skill, stop: int,
             until: float) -> Iterator[None]:
    """Rates 'seeds', the most promising first, on the slips of a hand of
    'skill', round by round, the count of strokes never passing 'stop',
    and leaves them the best first; no round is begun past 'until'."""
    offsets, alive = self.neighbourhood.offsetsOf(skill), seeds
    for keep, block in ROUNDS:
      alive = alive[:keep]
      begin, end = self.neighbourhood.block(block)
      many = min(end - begin, (stop - self.engine.count) // len(alive))
      if not many or time.process_time() > until:
        return
      for one in alive:
        for slip in offsets[begin:begin + many]:
          points, foul = self._pointsOf(one, one.moved(*slip), how)
          one.tried += 1
          one.total += points
          one.fouls += foul
          yield
        one.rating = one.total / one.tried
      alive.sort(key=_ratedFirst)
      seeds[:len(alive)] = alive

  def _away(self, how: tuple, stop: int) -> Iterator[None]:
    """Plays soft strokes 'WAYS' ways round red, from the first of the
    lies, and returns the first that is no foul; the first way if all
    are, or none may be played (nothing better is known)."""
    place, ways = next(iter(how[0])), []
    for k in range(WAYS):
      ways.append(Candidate(2.0 * math.pi * k / WAYS, _AWAY_PACE, 0.42, 0.0,
                            '', 0.0, '',
                            'a soft stroke away, nothing else is legal'))
      ways[k].place = place
    for way in ways:
      if self.engine.count >= stop:
        break
      way.asMeant, way.fouls = self._pointsOf(way, way.stroke(), how)
      yield
      if not way.fouls:
        return way
    return ways[0]


def _promisedFirst(tries: list) -> list:
  """Returns those of 'tries' that score as meant, the most promising
  first, a soft one winning a tie, the 'prior' of each told: half of its
  own points and a quarter of those of either neighbour in the grid."""
  cells = {one.cell: one.asMeant for one in tries}
  seeds = [one for one in tries if one.asMeant > 0.0]
  for one in seeds:
    key, index = one.cell
    beside = sum(cells.get((key, index + step), 0.0) for step in (-1, 1))
    one.prior = 0.5 * one.asMeant + 0.25 * beside
  return sorted(seeds, key=_priorFirst)


def _redAt(balls: tuple, place: tuple) -> tuple:
  """Returns 'balls' with red put down at 'place'."""
  return tuple(Ball('red', place[0], place[1], ball.turn)
               if ball.name == 'red' else ball for ball in balls)


def _fullFirst(found: tuple) -> float:
  """The key that sorts the fullest hit first."""
  return -found[0]


def _softFirst(candidate: Candidate) -> float:
  """The key that sorts the softest stroke first."""
  return candidate.speed


def _priorFirst(candidate: Candidate) -> float:
  """The key that sorts the candidate first whose own points and its
  grid neighbours' are highest, a soft stroke winning a tie."""
  return -(candidate.prior - NATURAL * candidate.unnatural())


def _ratedFirst(candidate: Candidate) -> float:
  """The key that sorts the best rated candidate first, a soft stroke
  winning a near tie."""
  return -(candidate.rating - NATURAL * candidate.unnatural())
