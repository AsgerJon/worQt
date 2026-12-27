"""
TestTournament covers the race among the strokes that score as meant,
without Qt and without the engine: on a made-up imagination, where a
stroke scores inside windows laid out beforehand, so which is the most
forgiving is known. The wide window beats a narrow one that was lucky
at first; the stroke chosen is drawn towards its window's middle; the
same is chosen every time; it scores as meant itself, also where the
middle of a window has a hole in it. A kiss is feared: of two strokes as
forgiving the one that does not kiss is chosen, one that scores by a
kiss counts as a miss, and a stroke by a kiss is drawn away from it; but
a stroke with a chance is not passed over for a hopeless one. The best
send out strokes beside them, and a better one there wins. The strokes
it may play are never passed, and each launch is told as it is played,
no larger than the plan has it; no pace over the plan's hardest is
meant; the clock ends it at a round's end, never inside one.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
import time
from types import SimpleNamespace

from worQt.gaming.billiards import Candidate, Cue, RacePlan, Skill
from worQt.gaming.billiards import Touch, Tournament

from . import BilliardsTest

HAND = Skill.named('club')
PLAN = RacePlan.named('classic')
#  What a stroke that kisses touches.
KISS = (Touch('ball', 'white', 'red'), Touch('cushion', 'white', 'left'),
        Touch('ball', 'red', 'white'))


class MadeUp:
  """An imagination in which a stroke scores inside a window of aim:
  'windows' are (from, to), degrees, pace and point struck no matter;
  and kisses inside those of 'kissing', none unless set. It counts its
  strokes, and keeps each launch."""

  def __init__(self, *windows: tuple) -> None:
    self.windows, self.kissing, self.cue = windows, (), Cue()
    self.count, self.launches = 0, []

  def caroms(self, balls: tuple, cue: str, strokes: tuple,
             opening: bool) -> list:
    """As 'Imagination.caroms', the calls alone made up."""
    self.count += len(strokes)
    self.launches.append(strokes)
    return [(SimpleNamespace(point=self.scores(stroke), foul=False),
             KISS if self.kisses(stroke) else (), balls)
            for stroke in strokes]

  def scores(self, stroke: tuple) -> bool:
    """Whether 'stroke' lies in a window."""
    angle = math.degrees(stroke[0])
    return any(low <= angle <= high for low, high in self.windows)

  def kisses(self, stroke: tuple) -> bool:
    """Whether 'stroke' lies in a window of 'kissing'."""
    angle = math.degrees(stroke[0])
    return any(low <= angle <= high for low, high in self.kissing)


def seedsAt(*angles: float) -> list:
  """A seed at each of 'angles', degrees, none of them neighbours."""
  out = []
  for index, angle in enumerate(angles):
    out.append(Candidate(math.radians(angle), 4000.0, 0.42, 0.0, 'red',
                         0.5, '', 'made up'))
    out[-1].asMeant = 1.0
    out[-1].cell = (('red', '', 4000.0 + index, 0.42, 0.0), 5 * index)
  return out


def raced(imagination: MadeUp, seeds: list, most: int,
          plan: RacePlan = PLAN) -> tuple:
  """The strokes ranked, and what each launch told."""
  race = Tournament(imagination, plan, HAND)
  launches = list(race.raced(seeds, (), 'white', False, most, math.inf))
  return race.ranked, launches


class TestTournament(BilliardsTest):
  """Tests for the race."""

  __time_out__ = 60.0

  def test_the_wide_window_wins(self) -> None:
    """Of many strokes in narrow windows and one in a wide one, listed
    last and at its edge, the wide one is chosen, drawn towards its
    middle, and rated near what it is worth; the rest stand behind."""
    narrow = [(10.0 * k - 0.1, 10.0 * k + 0.1) for k in range(12)]
    imagination = MadeUp(*narrow, (150.0, 152.0))
    seeds = seedsAt(*[10.0 * k for k in range(12)], 150.2)
    ranked, launches = raced(imagination, seeds, 2000)
    best = ranked[0]
    self.assertLess(abs(math.degrees(best.angle) - 151.0), 0.5)
    self.assertGreater(best.rating, 0.9)
    self.assertGreater(best.count, 60.0)
    self.assertTrue(best.asMeant)
    self.assertGreaterEqual(len(ranked), len(seeds))
    self.assertEqual(sum(launches), imagination.count)

  def test_luck_does_not_win(self) -> None:
    """A stroke that scored with every one of its first few slips does
    not win for it: with a window hardly wider than a hair among two
    fair ones, the better of those is chosen, whatever the order."""
    windows = ((0.0, 0.25), (40.0, 40.9), (80.0, 81.8))
    for order in ((0.1, 40.4, 80.9), (80.9, 0.1, 40.4), (40.4, 80.9, 0.1)):
      ranked, _ = raced(MadeUp(*windows), seedsAt(*order), 2000)
      self.assertLess(abs(math.degrees(ranked[0].angle) - 80.9), 0.5)

  def test_the_same_twice(self) -> None:
    """The same strokes raced twice end alike to the last digit."""
    angles = [7.0 * k + 0.13 for k in range(20)]
    windows = [(7.0 * k, 7.0 * k + 0.1 * (k % 9 + 2)) for k in range(20)]
    one, first = raced(MadeUp(*windows), seedsAt(*angles), 2000)
    two, second = raced(MadeUp(*windows), seedsAt(*angles), 2000)
    self.assertEqual([seed.stroke() for seed in one],
                     [seed.stroke() for seed in two])
    self.assertEqual([seed.rating for seed in one],
                     [seed.rating for seed in two])
    self.assertEqual(first, second)

  def test_scores_as_meant(self) -> None:
    """A stroke drawn into a hole in the middle of its window is not
    struck: the one chosen scores as meant, and where none of those
    drawn does it is one as it was listed."""
    imagination = MadeUp((-0.6, -0.2), (0.2, 0.6))
    seeds = seedsAt(-0.25, 0.25)
    ranked, _ = raced(imagination, seeds, 2000)
    self.assertTrue(imagination.scores(ranked[0].stroke()))
    self.assertTrue(ranked[0].asMeant)
    alone = MadeUp((-0.6, -0.2), (0.2, 0.6))
    ranked, _ = raced(alone, seedsAt(0.2), 2000)
    self.assertTrue(alone.scores(ranked[0].stroke()))

  def test_a_kiss_is_feared(self) -> None:
    """Of two windows as wide the one whose misses kiss loses, though the
    race met it first, and even one somewhat wider does. A stroke that
    kisses with most of its slips still wins over a window a hair
    wide."""
    for wide in (0.5, 0.55):
      imagination = MadeUp((-wide, wide), (39.5, 40.5))
      imagination.kissing = ((-9.0, -wide), (wide, 9.0))
      ranked, _ = raced(imagination, seedsAt(0.0, 40.0), 2000)
      self.assertLess(abs(math.degrees(ranked[0].angle) - 40.0), 0.4)
      self.assertEqual(ranked[0].kisses, 0)
      self.assertGreater(max(one.kisses for one in ranked), 0)
    imagination = MadeUp((-0.2, 0.2), (39.995, 40.005))
    imagination.kissing = ((-9.0, -0.2), (0.2, 9.0))
    ranked, _ = raced(imagination, seedsAt(0.0, 40.0), 2000)
    self.assertLess(abs(math.degrees(ranked[0].angle)), 0.2)

  def test_luck_by_a_kiss(self) -> None:
    """A slip that scores by a kiss counts as a miss: the wide window all
    of whose caroms come so loses to a narrower clean one, and the
    stroke struck is a clean carom as meant; where none is to be had it
    is one that scores all the same."""
    imagination = MadeUp((-1.0, 1.0), (39.6, 40.4))
    imagination.kissing = ((-1.0, 1.0),)
    ranked, _ = raced(imagination, seedsAt(0.0, 40.0), 2000)
    self.assertLess(abs(math.degrees(ranked[0].angle) - 40.0), 0.4)
    self.assertEqual(next(one for one in ranked if one.angle < 0.1).total,
                     0.0)
    alone = MadeUp((-1.0, 1.0))
    alone.kissing = ((-1.0, 1.0),)
    ranked, _ = raced(alone, seedsAt(0.0), 2000)
    self.assertTrue(alone.scores(ranked[0].stroke()))

  def test_drawn_off_a_kiss(self) -> None:
    """A stroke in a window with a kiss at one side of it is drawn to the
    other side of the window's middle."""
    imagination = MadeUp((-0.6, 0.6))
    imagination.kissing = ((0.6, 9.0),)
    ranked, _ = raced(imagination, seedsAt(0.1), 2000)
    self.assertLess(math.degrees(ranked[0].angle), -0.03)
    self.assertTrue(imagination.scores(ranked[0].stroke()))
    self.assertFalse(imagination.kisses(ranked[0].stroke()))

  def test_strokes_sent_out(self) -> None:
    """A stroke beside a listed one, half an English on, that forgives
    far more is found, sent out by it, and wins; it is told as thought of
    as that one was. Without the strokes for it nothing is sent out."""
    imagination = MadeUp()
    imagination.scores = lambda stroke: abs(math.degrees(stroke[0])) < (
      2.0 if stroke[3] > 0.12 else 0.2)
    ranked, launches = raced(imagination, seedsAt(0.0), 2000)
    self.assertGreater(ranked[0].side, 0.12)
    self.assertGreater(ranked[0].rating, 0.8)
    self.assertEqual((ranked[0].ball, ranked[0].idea), ('red', 'made up'))
    self.assertEqual(sum(launches), imagination.count)
    few = MadeUp()
    few.scores = imagination.scores
    ranked, _ = raced(few, seedsAt(0.0), PLAN.strokes()
                      - 64 * PLAN.sizeOf(0) - 1)
    self.assertTrue(all(abs(one.side) < 0.12 for one in ranked))

  def test_never_past_its_strokes(self) -> None:
    """However few strokes it is given it never plays more, and still
    chooses one that scores; its launches are told as they are played,
    none larger than the plan's."""
    angles = [7.0 * k + 0.13 for k in range(30)]
    windows = [(7.0 * k, 7.0 * k + 0.1 * (k % 9 + 2)) for k in range(30)]
    for name in ('classic', 'stepped'):
      plan = RacePlan.named(name)
      for most in (0, 1, 3, 5, 9, 17, 40, 99, 250, 600, plan.strokes()):
        imagination = MadeUp(*windows)
        ranked, launches = raced(imagination, seedsAt(*angles), most, plan)
        self.assertLessEqual(imagination.count, most)
        self.assertEqual(launches, [len(some)
                                    for some in imagination.launches])
        self.assertLessEqual(max(launches, default=0), plan.launch)
        self.assertTrue(imagination.scores(ranked[0].stroke()))
      self.assertGreater(imagination.count, plan.strokes() // 2)

  def test_no_harder_than_the_plan(self) -> None:
    """A stroke whose slips score only the harder they are is drawn up
    to the plan's hardest pace and not past it."""
    imagination = MadeUp((-9.0, 9.0))
    imagination.scores = lambda stroke: stroke[1] >= 5100.0
    seeds = seedsAt(0.0)
    seeds[0].speed = 5150.0
    ranked, _ = raced(imagination, seeds, 2000)
    self.assertEqual(PLAN.hardest, 5200.0)
    self.assertEqual(ranked[0].speed, 5200.0)

  def test_the_clock(self) -> None:
    """The clock is looked at between rounds only: its time up before
    the race, nothing is played and the list's own best is chosen; up in
    the first round, that round is played to its end."""
    seeds = seedsAt(0.0, 40.0)
    seeds[1].side = 0.4
    late = MadeUp((-1.0, 1.0), (39.0, 41.0))
    race = Tournament(late, PLAN, HAND)
    self.assertEqual(list(race.raced(seeds, (), 'white', False, 2000,
                                     time.process_time() - 1.0)), [])
    self.assertEqual(race.ranked[0].stroke(), seeds[0].stroke())
    self.assertEqual((race.ranked[0].tried, late.count), (0, 0))
    slow = MadeUp((-1.0, 1.0), (39.0, 41.0))
    plain, until = slow.caroms, time.process_time() + 0.05

    def held(*arguments) -> list:
      while time.process_time() <= until:
        pass
      return plain(*arguments)

    slow.caroms = held
    race = Tournament(slow, PLAN, HAND)
    self.assertEqual(sum(race.raced(seedsAt(0.0, 40.0), (), 'white', False,
                                    2000, until)), 2 * PLAN.sizeOf(0))
