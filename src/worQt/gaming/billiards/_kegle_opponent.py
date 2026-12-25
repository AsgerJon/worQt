"""
KegleOpponent decides a keglebillard stroke, and where to put red
down when it is in hand: structured candidates through the real engine,
the best rated by their expected points over their neighbours.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
import time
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

#  THE BUDGET (the builder's values; the user's to tune): the strokes
#  played in the head a decision are the hand's own ('Skill.kegles');
#  the seconds it may think are a hard stop.
DEADLINE = 25.0

#  How many candidates go into each round of rating, and how many more
#  neighbours each is then played at; the last round only if the budget
#  is not used up.
ROUNDS = (6, 3, 2)
SIZES = (4, 8, 16)

#  How many places for red in hand are tried, and the air red is put
#  down with to the lines and the balls.
PLACES = 5
PLACE_AIR = 20.0
NATURAL = 0.3


class KegleOpponent:
  """
  KegleOpponent decides the stroke to play in a keglebillard position.
  'decided(balls, streak, inHand, skill)': it lists the candidates of
  its 'grid', plays each in its 'engine' as meant with the series as it
  stands (so the rules that look back, 5.11 and 5.12, and the foul from
  in hand, 9.4, are the referee's own), smooths the points over each
  candidate's neighbours in the grid, and rates the best six on the
  neighbours of its 'neighbourhood', the slips of a hand of 'skill':
  four each, then the best three eight more, then, the budget
  allowing, the best two sixteen more; the largest mean points wins.
  With nothing scoring it plays the softest candidate that is no
  foul. 'decidedInHand' first chooses where to put red: the places
  from which a white can be sent, straightest, into the pins off a
  cushion without breaking 9.4, and the layout's own place.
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
    engine = self.engine
    self.budget = skill.kegles
    began, before = time.perf_counter(), engine.count
    cpu = time.process_time()
    reserve = min(ROUNDS[0] * SIZES[0] + ROUNDS[1] * SIZES[1],
                  3 * self.budget // 10)
    listed = self.grid.candidates(balls, inHand)
    for candidate in listed:
      candidate.place = None
    tries = []
    yield from self._played(listed, balls, streak, inHand,
                            before + self.budget - reserve, began,
                            before, tries)
    decision = None
    for step in self._chosen(tries, {None: balls}, streak, inHand, skill,
                             before, began, len(listed),
                             listed[0] if listed else None):
      if isinstance(step, Decision):
        decision = step
      else:
        yield step
    decision.cpu = time.process_time() - cpu
    yield decision

  def decidingInHand(self, balls: tuple, streak: Streak,
                     skill: Skill) -> Iterator:
    """The 'decidingInHand' method decides as 'decidedInHand' does, a
    step at a time, as 'deciding' does."""
    engine = self.engine
    self.budget = skill.kegles
    began, before = time.perf_counter(), engine.count
    cpu = time.process_time()
    reserve = min(ROUNDS[0] * SIZES[0] + ROUNDS[1] * SIZES[1],
                  3 * self.budget // 10)
    places = self.placesOf(balls)
    lies, tries, listed, spare = {}, [], 0, None
    for index, place in enumerate(places):
      laid = _redAt(balls, place)
      lies[place] = laid
      some = self.grid.candidates(laid, True)
      for candidate in some:
        candidate.place = place
        candidate.cell = ((place,) + candidate.cell[0], candidate.cell[1])
      listed += len(some)
      if spare is None and some:
        spare = some[0]
      share = (self.budget - reserve) * (index + 1) // len(places)
      yield from self._played(some, laid, streak, True, before + share,
                              began, before, tries)
    decision = None
    for step in self._chosen(tries, lies, streak, True, skill, before,
                             began, listed, spare):
      if isinstance(step, Decision):
        decision = step
      else:
        yield step
    decision.place = decision.chosen.place
    if decision.place is None:
      decision.place = places[0]
    decision.cpu = time.process_time() - cpu
    yield decision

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

  def _played(self, listed: list, balls: tuple, streak: Streak,
              inHand: bool, stop: int, began: float, before: int,
              tries: list) -> Iterator:
    """Plays each candidate of 'listed' as meant until the count of
    strokes reaches 'stop' or the deadline passes, those played going
    into 'tries'; yields the strokes played so far, of those it may
    play, after each."""
    engine = self.engine
    for candidate in listed:
      if engine.count >= stop:
        break
      if time.perf_counter() - began > self.deadline:
        break
      call = engine.kegler(balls, *candidate.stroke(), streak, inHand)[0]
      candidate.asMeant = float(call.points)
      candidate.fouls = 1 if call.foul else 0
      tries.append(candidate)
      yield engine.count - before, self.budget

  def _chosen(self, tries: list, lies: dict, streak: Streak, inHand: bool,
              skill: Skill, before: int, began: float, listed: int,
              spare: Candidate) -> Iterator:
    """Chooses among the candidates played, 'tries': rated in rounds,
    or the fallback; with none played at all (no budget, no time) the
    first one listed, 'spare', unplayed. Yields the strokes played so
    far, of those it may play, after each, and last the 'Decision'."""
    engine = self.engine
    scoring = [candidate for candidate in tries if candidate.asMeant > 0.0]
    if not tries:
      chosen = spare
      if chosen is None:
        chosen = Candidate(0.0, 1300.0, 0.42, 0.0, '', 0.0, '',
                           'no candidate: a soft stroke across the table')
      yield Decision(chosen, False, engine.count - before,
                     time.perf_counter() - began, 0, listed, 'unplayed',
                     [])
      return
    if not scoring:
      clean = [candidate for candidate in tries if not candidate.fouls]
      chosen = min(clean or tries, key=_softFirst)
      yield Decision(chosen, False, engine.count - before,
                     time.perf_counter() - began, 0, listed, 'fallback',
                     [])
      return
    cells = {candidate.cell: candidate for candidate in tries}
    for candidate in tries:
      key, index = candidate.cell
      beside = [cells[(key, index + step)].asMeant
                if (key, index + step) in cells else 0.0
                for step in (-1, 1)]
      candidate.prior = 0.5 * candidate.asMeant + 0.25 * sum(beside)
    alive = sorted(scoring, key=_priorFirst)
    offsets = self.neighbourhood.offsetsOf(skill)
    stop = before + self.budget
    for index, keep in enumerate(ROUNDS):
      if engine.count + keep * SIZES[index] > stop:
        break
      alive = alive[:keep]
      begin, end = self.neighbourhood.block(index)
      for candidate in alive:
        balls = lies[candidate.place]
        for k in range(begin, end):
          if engine.count >= stop:
            break
          if time.perf_counter() - began > 2.0 * self.deadline:
            break
          call = engine.kegler(balls, *candidate.moved(*offsets[k]),
                               streak, inHand)[0]
          candidate.tried += 1
          candidate.total += float(call.points)
          candidate.fouls += 1 if call.foul else 0
          yield engine.count - before, self.budget
        candidate.rating = ((candidate.total + candidate.asMeant)
                            / (candidate.tried + 1))
      alive.sort(key=_ratedFirst)
    yield Decision(alive[0], True, engine.count - before,
                   time.perf_counter() - began, len(scoring), listed,
                   'rated' if alive[0].tried else 'unrated', alive[1:4])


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
