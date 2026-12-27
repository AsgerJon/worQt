"""
TestKegleOpponent covers how keglebillard's opponent chooses among the
strokes it has listed, mostly on a made-up imagination that gives a
stroke the points a test says, no engine asked: the next thicker and
thinner hit are neighbours in its list, and what they make counts; a
stroke is rated by its slips alone, not by what it makes struck exactly;
the strokes a hand may play in its head are all spent, those in one
round of the rating on as many slips each; with red in hand the places
take turns in the list; and while nothing scores the list goes on past
its share. Where a player would think of nothing, both whites hidden
behind the pins, it still answers with a stroke that is no foul, and the
same balls give the same stroke.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

from collections.abc import Callable

from worQt.gaming.billiards import Ball, CaromTable, Cue, Imagination
from worQt.gaming.billiards import KegleCall, KegleOpponent, KegleTable
from worQt.gaming.billiards import Motion, Skill, Streak

from . import BilliardsTest

MOTION, CUE = Motion(), Cue()
KEGLE = KegleTable(CaromTable())
CLUB = Skill.named('club')
#  Lies: one with many strokes to think of, and one with none.
LIE = (Ball('white', 1104.0, 1000.0), Ball('yellow', 371.0, 2044.0),
       Ball('red', 966.0, 480.0))
HIDDEN = (Ball('white', 382.0, 1940.0), Ball('yellow', 94.0, 2376.0),
          Ball('red', 1150.0, 840.0))


class MadeUp(Imagination):
  """
  MadeUp is an imagination in which a stroke makes what 'rule' says of it,
  given red and the stroke's angle, speed, top and side; what was asked,
  in order, is kept in 'asked'.
  """

  def __init__(self, rule: Callable) -> None:
    super().__init__(MOTION, CUE, KEGLE)
    self.rule = rule
    self.asked = []

  def kegler(self, balls: tuple, angle: float, speed: float, top: float,
             side: float, streak: Streak, inHand: bool) -> tuple:
    """As 'Imagination.kegler', the points made up, none of them a
    foul."""
    self.count += 1
    red = {ball.name: ball for ball in balls}['red']
    stroke = (angle, speed, top, side)
    self.asked.append(((red.x, red.y), stroke))
    call = KegleCall(self.rule(red, *stroke), False, '', '', False, 0,
                     Streak())
    return call, (), balls


class TestKegleOpponent(BilliardsTest):
  """Tests for the choice in keglebillard."""

  __time_out__ = 240.0

  def test_neighbours(self) -> None:
    """The plain hits of one ball, pace and point struck are numbered in
    the order of their thickness, one after another, thin on the one side
    to thin on the other: each but the last two has a neighbour on
    either side."""
    grid = KegleOpponent(Imagination(MOTION, CUE, KEGLE)).grid
    rows = {}
    for one in grid.thickShots(LIE):
      rows.setdefault(one.cell[0], []).append((one.cell[1], one.thick))
    whole = [sorted(row) for row in rows.values() if len(row) == 16]
    self.assertGreater(len(whole), 3)
    for row in whole:
      self.assertEqual([index for index, _ in row], list(range(16)))
      thicks = [thick for _, thick in row]
      self.assertEqual(thicks, sorted(thicks))

  def test_neighbours_promise(self) -> None:
    """Of plain hits that make as much, one whose next thicker and
    thinner hits score too is rated before one that stands alone."""
    grid = KegleOpponent(Imagination(MOTION, CUE, KEGLE)).grid
    listed = grid.candidates(LIE, False)
    plain = [one for one in listed if one.cell[0][0] == 'thick']
    key = plain[0].cell[0]
    row = {one.cell[1]: one for one in plain if one.cell[0] == key}
    scoring = {row[index].stroke() for index in (2, 6, 7, 8)}
    mind = MadeUp(lambda red, *stroke: 4 if stroke in scoring else 0)
    decision = KegleOpponent(mind).decided(LIE, Streak(), False, CLUB)
    self.assertEqual(decision.seeds, 4)
    ranked = [decision.chosen, *decision.others]
    self.assertAlmostEqual(max(one.prior for one in ranked), 4.0, 9)
    self.assertEqual({one.cell[1]: one.prior for one in ranked}[7], 4.0)
    self.assertEqual({one.cell[1]: one.prior for one in ranked}[2], 2.0)

  def test_rated_by_the_slips(self) -> None:
    """A stroke that makes fourteen struck exactly and one from the hand
    loses to one that makes four either way: no hand strikes exactly."""
    grid = KegleOpponent(Imagination(MOTION, CUE, KEGLE)).grid
    listed = grid.candidates(LIE, False)
    great = listed[0]
    sure = next(one for one in listed if one.speed < 0.7 * great.speed)

    def rule(red: Ball, angle: float, speed: float, top: float,
             side: float) -> int:
      if (angle, speed, top, side) == great.stroke():
        return 14
      if (angle, speed, top, side) == sure.stroke():
        return 4
      if speed in listing:
        return 0
      return 4 if abs(speed / sure.speed - 1.0) < 0.2 else 1

    listing = {one.speed for one in listed}
    decision = KegleOpponent(MadeUp(rule)).decided(LIE, Streak(), False,
                                                   CLUB)
    self.assertEqual(decision.chosen.stroke(), sure.stroke())
    self.assertEqual(decision.chosen.rating, 4.0)
    self.assertEqual(decision.others[0].rating, 1.0)
    self.assertEqual(decision.others[0].asMeant, 14.0)

  def test_all_spent(self) -> None:
    """With enough that scores every stroke of the hand's is played, none
    more, whatever the hand; those that came as far in the rating were
    played on as many slips."""
    for level in ('beginner', 'club', 'master'):
      skill = Skill.named(level)
      mind = MadeUp(lambda red, angle, speed, top, side: 4)
      opponent = KegleOpponent(mind)
      steps = list(opponent.deciding(LIE, Streak(), False, skill))
      left = skill.kegles - mind.count
      self.assertTrue(0 <= left < 3, (level, left))
      self.assertEqual(steps[:-1], [(k + 1, skill.kegles)
                                    for k in range(mind.count)])
      decision = steps[-1]
      self.assertEqual(decision.evaluations, mind.count)
      ranked = [decision.chosen, *decision.others]
      self.assertEqual(ranked[0].tried, ranked[1].tried)
      self.assertGreaterEqual(ranked[1].tried, ranked[2].tried)

  def test_places_take_turns(self) -> None:
    """With red in hand each place that has a stroke is asked for its
    first, then each for its second; the place of the stroke chosen is
    told."""
    mind = MadeUp(lambda red, angle, speed, top, side: 4)
    opponent = KegleOpponent(mind)
    balls = KEGLE.opening()
    lists = [opponent.grid.candidates(
      mind.kegleGame.redPlaced(balls, *place), True)
      for place in opponent.placesOf(balls)]
    several = sum(1 for some in lists if some)
    self.assertGreater(several, 1)
    decision = opponent.decidedInHand(balls, Streak(), CLUB)
    places = [place for place, _ in mind.asked]
    self.assertEqual(len(set(places[:several])), several)
    self.assertEqual(places[several:2 * several], places[:several])
    self.assertIn(decision.place, set(places))
    self.assertEqual(decision.place, decision.chosen.place)

  def test_the_list_goes_on(self) -> None:
    """Where nothing scores the list goes on past the share it has, 98 of
    this hand's 140 strokes, and the first that does is played; where
    nothing ever does, the softest that is no foul, and the count is kept
    to all the same."""
    some = Skill('some', 0.35, 0.06, 0.05, 1, 140)
    grid = KegleOpponent(Imagination(MOTION, CUE, KEGLE)).grid
    listed = grid.candidates(LIE, False)
    self.assertGreater(len(listed), some.kegles)
    late = listed[110].stroke()
    mind = MadeUp(lambda red, *stroke: 4 if stroke == late else 0)
    decision = KegleOpponent(mind).decided(LIE, Streak(), False, some)
    self.assertTrue(decision.found)
    self.assertEqual(decision.chosen.stroke(), late)
    mind = MadeUp(lambda red, *stroke: 0)
    decision = KegleOpponent(mind).decided(LIE, Streak(), False, some)
    self.assertFalse(decision.found)
    self.assertLessEqual(mind.count, some.kegles)
    self.assertEqual(decision.chosen.speed,
                     min(stroke[1] for _, stroke in mind.asked))

  def test_nothing_to_think_of(self) -> None:
    """Both whites hidden from red behind the pins, nothing is listed: it
    turns round red until a stroke is no foul, where it once struck
    blind."""
    mind = Imagination(MOTION, CUE, KEGLE)
    opponent = KegleOpponent(mind)
    self.assertEqual(opponent.grid.candidates(HIDDEN, False), [])
    decision = opponent.decided(HIDDEN, Streak(), False, CLUB)
    self.assertEqual((decision.found, decision.stage), (False, 'fallback'))
    self.assertGreater(decision.evaluations, 0)
    call = mind.kegler(HIDDEN, *decision.chosen.stroke(), Streak(),
                       False)[0]
    self.assertFalse(call.foul)

  def test_the_same_twice(self) -> None:
    """On the real engine the same balls give the same stroke, its
    neighbours the same, red as it lies and in hand; it scores as
    meant."""
    quick = Skill('quick', 0.35, 0.06, 0.05, 1, 60)
    for inHand in (False, True):
      chosen = []
      for _ in range(2):
        mind = Imagination(MOTION, CUE, KEGLE)
        opponent = KegleOpponent(mind)
        decision = opponent.decidedInHand(
          KEGLE.opening(), Streak(), quick) if inHand else (
            opponent.decided(LIE, Streak(), False, quick))
        row = decision.row()
        chosen.append({name: row[name] for name in (
          'chosen', 'others', 'place', 'evaluations', 'seeds')})
      self.assertEqual(chosen[0], chosen[1])
      balls = LIE if not inHand else mind.kegleGame.redPlaced(
        KEGLE.opening(), *decision.place)
      call = mind.kegler(balls, *decision.chosen.stroke(), Streak(),
                         inHand)[0]
      self.assertEqual(call.points, decision.chosen.asMeant)
      self.assertGreater(call.points, 0)
