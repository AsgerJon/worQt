"""
CaromOpponent decides a three-cushion stroke: structured candidates
through the real engine, the scoring ones rated by how forgiving they
are.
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
from ._neighbourhood import BLOCKS, Neighbourhood

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from collections.abc import Iterator

  from ._imagination import Imagination
  from ._skill import Skill

#  THE BUDGET (the builder's values; the user's to tune). The strokes
#  played in the head a decision are the hand's own ('Skill.caroms');
#  the seconds it may think are a hard stop: it then plays the best it
#  has.
DEADLINE = 25.0

#  Fewer scoring candidates than this among the direct ones, and the
#  cushion first ones are tried too.
FEW = 4

#  How many candidates go into each round of rating, and how much an
#  unnatural stroke loses against a natural one of the same rating.
ROUNDS = (36, 12, 6)

#  One more round, for the best three, only if strokes are left over.
LAST = 3

#  The most cushion first candidates tried.
BANKS = 250
NATURAL = 0.06


class CaromOpponent:
  """
  CaromOpponent decides the stroke to play in a three-cushion position.
  'decided(balls, cue, opening, skill)': it lists the candidates of its
  'grid', plays each in its 'engine' as meant (the real engine: its
  'Imagination'), keeps those the referee calls a point, the seeds
  (fewer than 'FEW' of them, it tries the cushion first ones too;
  strokes left over, the thicknesses between), and
  rates them in rounds on the neighbours of its 'neighbourhood', the
  slips of a hand of 'skill': four neighbours each for the thirty-six
  with most scoring neighbours in the grid, the best twelve eight
  more, the best six sixteen more, and, strokes left over, the best
  three thirty-two more; the candidate with the largest share of
  scoring neighbours is chosen, a natural stroke (soft,
  rolling, little English) winning a near tie. With no seed it plays
  the most natural candidate that met the first ball and three
  cushions without a foul, an honest attempt; failing that any stroke
  that is no foul; with no stroke played at all (no budget, no time)
  the half ball hit on the first ball, rolling, at a medium pace,
  unplayed. It never plays more strokes in its head than the hand's
  own budget ('Skill.caroms') and stops listing after 'deadline'
  seconds. 'deciding' is the same a step at a time: it yields how many
  strokes it has played of how many it may, after each, and last the
  'Decision', so whoever runs it may show how far it is and drop it.
  """

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  CONSTRUCTORS   # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def __init__(self, imagination: Imagination) -> None:
    """The '__init__' method keeps the 'imagination' strokes are played
    in."""
    self.engine = imagination
    self.grid = CaromIdeas(imagination.table, imagination.reach)
    self.neighbourhood = Neighbourhood()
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
    time: it yields (strokes played, strokes it may play) after each
    stroke played in the head, and last the 'Decision'."""
    cpu = time.process_time()
    self.budget = skill.caroms
    decision = None
    for step in self._deciding(balls, cue, opening, skill):
      if isinstance(step, Decision):
        decision = step
      else:
        yield step
    decision.cpu = time.process_time() - cpu
    yield decision

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PRIVATE METHODS  # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _deciding(self, balls: tuple, cue: str, opening: bool,
                skill: Skill) -> Iterator:
    """Yields the steps of a decision and last the 'Decision', its cost
    in processor seconds not yet filled in."""
    engine = self.engine
    began, before = time.perf_counter(), engine.count
    firsts = ('red',) if opening else tuple(
      ball.name for ball in balls if ball.name != cue)
    listed = self.grid.directs(balls, cue, firsts)
    reserve = min(sum(count * size for count, size in zip(ROUNDS, BLOCKS)),
                  3 * self.budget // 10)
    stop = before + self.budget - reserve
    seeds, tries = [], []
    yield from self._played(listed, balls, cue, opening, seeds, tries,
                            stop, began, before)
    if len(seeds) < FEW and not opening:
      banks = self.grid.banks(balls, cue, firsts)[:BANKS]
      listed = listed + banks
      yield from self._played(banks, balls, cue, opening, seeds, tries,
                              stop, began, before)
    if engine.count < stop:
      finer = self.grid.finer(balls, cue, firsts)
      listed = listed + finer
      yield from self._played(finer, balls, cue, opening, seeds, tries,
                              stop, began, before)
    if not tries and listed:
      chosen = min(listed[:48], key=_halfBallFirst)
      yield Decision(chosen, False, engine.count - before,
                     time.perf_counter() - began, 0, len(listed),
                     'unplayed', [])
      return
    if not tries:
      chosen = self._away(balls, cue, opening)
      yield Decision(chosen, False, engine.count - before,
                     time.perf_counter() - began, 0, 0, 'fallback', [])
      return
    if not seeds:
      chosen = self._fallback(tries, balls, cue, opening)
      yield Decision(chosen, False, engine.count - before,
                     time.perf_counter() - began, 0, len(listed),
                     'fallback', [])
      return
    ranked = []
    for step in self._rated(seeds, balls, cue, opening, skill,
                            before + self.budget, began, before):
      if isinstance(step, list):
        ranked = step
      else:
        yield step
    yield Decision(ranked[0], True, engine.count - before,
                   time.perf_counter() - began, len(seeds), len(listed),
                   'rated' if ranked[0].tried else 'unrated', ranked[1:4])

  def _played(self, listed: list, balls: tuple, cue: str, opening: bool,
              seeds: list, tries: list, stop: int, began: float,
              before: int) -> Iterator:
    """Plays each candidate of 'listed' as meant until the count of
    strokes reaches 'stop' or the deadline passes; the scoring ones go
    into 'seeds', what each made into 'tries'. Yields the strokes
    played so far, of those it may play, after each."""
    engine = self.engine
    for candidate in listed:
      if engine.count >= stop:
        break
      if time.perf_counter() - began > self.deadline:
        break
      call, touches, after = engine.carom(balls, cue, *candidate.stroke(),
                                          opening)
      candidate.asMeant = 1.0 if call.point else 0.0
      if call.point:
        seeds.append(candidate)
      tries.append((candidate, call.foul, _progressOf(touches, cue)))
      yield engine.count - before, self.budget

  def _rated(self, seeds: list, balls: tuple, cue: str, opening: bool,
             skill: Skill, stop: int, began: float,
             before: int) -> Iterator:
    """Rates 'seeds' on their neighbours; yields the strokes played so
    far, of those it may play, after each, and last the seeds still in
    it, the best first, a list."""
    engine = self.engine
    offsets = self.neighbourhood.offsetsOf(skill)
    _supported(seeds)
    alive = sorted(seeds, key=_supportedFirst)
    for index, keep in enumerate(ROUNDS + (LAST,)):
      if index == len(ROUNDS) and (
          engine.count + LAST * BLOCKS[index] > stop):
        break
      alive = alive[:keep]
      begin, end = self.neighbourhood.block(index)
      for candidate in alive:
        for k in range(begin, end):
          if engine.count >= stop:
            break
          if time.perf_counter() - began > 2.0 * self.deadline:
            break
          call = engine.carom(balls, cue, *candidate.moved(*offsets[k]),
                              opening)[0]
          candidate.tried += 1
          candidate.total += 1.0 if call.point else 0.0
          candidate.fouls += 1 if call.foul else 0
          yield engine.count - before, self.budget
        if candidate.tried:
          candidate.rating = candidate.total / candidate.tried
      alive.sort(key=_bestFirst)
    yield alive

  def _fallback(self, tries: list, balls: tuple, cue: str,
                opening: bool) -> Candidate:
    """Returns the stroke to play when nothing scored: the most natural
    candidate that met a ball and then three cushions without a foul;
    failing that the most natural that met a ball without a foul;
    failing that the one that is no foul; and with every candidate a
    foul (the cue ball frozen in), a soft stroke away from what it is
    frozen to."""
    for least in (3, 0):
      fair = [candidate for candidate, foul, progress in tries
              if not foul and progress[0] and progress[1] >= least]
      if fair:
        return min(fair, key=_naturalFirst)
    clean = [candidate for candidate, foul, progress in tries if not foul]
    if clean:
      return min(clean, key=_naturalFirst)
    return self._away(balls, cue, opening)

  def _away(self, balls: tuple, cue: str, opening: bool) -> Candidate:
    """Returns a soft stroke that is no foul, found by turning round
    the cue ball in twelfths of a turn; the first way if all are
    fouls (the referee will say so: nothing better exists)."""
    last = None
    for k in range(12):
      angle = math.pi * k / 6.0
      last = Candidate(angle, 1500.0, 0.42, 0.0, '', 0.0, '',
                       'a soft stroke away, nothing else is legal')
      call = self.engine.carom(balls, cue, *last.stroke(), opening)[0]
      if not call.foul:
        return last
    return last


def _progressOf(touches: tuple, cue: str) -> tuple:
  """Returns whether the cue ball met a ball, and how many cushions it
  met after the first ball."""
  met, cushions = False, 0
  for touch in touches:
    if touch.kind == 'ball' and cue in (touch.first, touch.second):
      if met:
        continue
      met = True
    elif touch.kind == 'cushion' and touch.first == cue and met:
      cushions += 1
  return met, cushions


def _supported(seeds: list) -> None:
  """Sets each seed's 'prior': how many of its neighbours in the grid
  score too, the next thicker and thinner hits with the same pace and
  point struck (a cell's number is its thickness in 24ths) counting
  two each, the same hit at another pace or point struck a half
  each."""
  cells = {seed.cell for seed in seeds if seed.cell is not None}
  hits = {}
  for seed in seeds:
    if seed.cell is not None:
      hit = (seed.ball, seed.cell[1])
      hits[hit] = hits.get(hit, 0) + 1
  for seed in seeds:
    if seed.cell is None:
      continue
    key, index = seed.cell
    beside = sum(1 for step in (-2, -1, 1, 2)
                 if (key, index + step) in cells)
    seed.prior = 2.0 * beside + 0.5 * (hits[(seed.ball, index)] - 1)


def _supportedFirst(candidate: Candidate) -> float:
  """The key that sorts the seed first whose grid neighbours score
  too, a natural stroke winning a tie."""
  return -(candidate.prior - candidate.unnatural())


def _halfBallFirst(candidate: Candidate) -> float:
  """The key that sorts the hit nearest a half ball first."""
  return abs(abs(candidate.thick) - 0.5)


def _naturalFirst(candidate: Candidate) -> float:
  """The key that sorts the most natural stroke first."""
  return candidate.unnatural()


def _bestFirst(candidate: Candidate) -> float:
  """The key that sorts the best rated stroke first, a natural one
  winning a near tie."""
  return -(candidate.rating - NATURAL * candidate.unnatural())
