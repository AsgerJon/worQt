"""
TestSlipLedger covers the 'SlipLedger', without Qt, on a made-up window:
a stroke scores inside a known box of aim, pace and point struck, so how
often a hand scores with it is known, not measured. The ledger tells a
stroke's own slips as the plain share of them; the slips of the strokes
beside it as well as its own; a stroke with no scoring slip as worth
nothing on all the slips it has, not on none (the prototype once struck
strokes worth .03 for want of it); one no slip was played near as not
known at all; and the kisses as it tells the scores. The middle a stroke
is drawn to is the box's own, the angle counted the short way round, and
off the side it kisses on, the further the more that is feared; one with
nothing scoring stays where it is, to the last digit. A hand that never
slips is told of too, and slips not as many round each stroke are
refused.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
import random
from statistics import NormalDist

from worQt.gaming.billiards import Neighbourhood, Skill, SlipLedger

from . import BilliardsTest

HAND = Skill.named('club')
#  The stroke in the middle of the made-up window, and the window's half
#  widths in the hand's own slips: aim, pace, top, side.
MIDDLE = (0.7, 3000.0, 0.2, -0.1)
HALVES = (0.8, 1.5, 1.2, 2.0)


def slipped(stroke: tuple, slip: tuple) -> tuple:
  """'stroke' with 'slip' on it, in the hand's own deviations."""
  angle, speed, top, side = stroke
  return (angle + math.radians(HAND.aim) * slip[0],
          speed * (1.0 + HAND.pace * slip[1]), top + HAND.tip * slip[2],
          side + HAND.tip * slip[3])


def scores(stroke: tuple) -> bool:
  """Whether 'stroke' lies in the window."""
  return all(abs(value) <= half for value, half in zip((
    math.remainder(stroke[0] - MIDDLE[0], 2.0 * math.pi)
    / math.radians(HAND.aim),
    (stroke[1] / MIDDLE[1] - 1.0) / HAND.pace,
    (stroke[2] - MIDDLE[2]) / HAND.tip,
    (stroke[3] - MIDDLE[3]) / HAND.tip), HALVES))


def kisses(stroke: tuple) -> bool:
  """Whether 'stroke' kisses: aimed more than a slip and a half to the
  left of the window's middle."""
  return math.remainder(stroke[0] - MIDDLE[0], 2.0 * math.pi) > (
    1.5 * math.radians(HAND.aim))


def shareOf(off: tuple) -> float:
  """How often a stroke 'off' the window's middle, in slips, scores."""
  bell, out = NormalDist(), 1.0
  for value, half in zip(off, HALVES):
    out *= bell.cdf(half - value) - bell.cdf(-half - value)
  return out


def told(centres: list, count: int, seed: int) -> SlipLedger:
  """A ledger told of 'count' random slips round each of 'centres'."""
  rng, ledger = random.Random(seed), SlipLedger(HAND)
  slips = [slipped(stroke, tuple(rng.gauss(0.0, 1.0) for _ in range(4)))
           for stroke in centres for _ in range(count)]
  ledger.add(centres, slips, [scores(slip) for slip in slips],
             [kisses(slip) for slip in slips])
  return ledger


class TestSlipLedger(BilliardsTest):
  """Tests for the ledger of slips."""

  __time_out__ = 60.0

  def test_own_slips(self) -> None:
    """A stroke told of its own slips alone scores with the plain share
    of them, on all of them; and that share is the window's own, within
    three of its errors."""
    ledger = told([MIDDLE], 2000, 5)
    worth, kissed, count = ledger.sharesOf(MIDDLE)
    self.assertLess(abs(kissed - NormalDist().cdf(-1.5)), 0.02)
    truth = shareOf((0.0, 0.0, 0.0, 0.0))
    self.assertAlmostEqual(count, 2000.0, 6)
    self.assertLess(abs(worth - truth),
                    3.0 * math.sqrt(truth * (1.0 - truth) / 2000.0))
    few, slips = SlipLedger(HAND), Neighbourhood().offsetsOf(HAND)[4:12]
    asked = [(MIDDLE[0] + math.radians(aim), MIDDLE[1] * (1.0 + pace),
              MIDDLE[2] + top, MIDDLE[3] + side)
             for aim, pace, top, side in slips]
    made = [scores(stroke) for stroke in asked]
    few.add([MIDDLE], asked, made, [not each for each in made])
    worth, kissed, count = few.sharesOf(MIDDLE)
    self.assertAlmostEqual(kissed, 1.0 - sum(made) / 8.0, 12)
    self.assertAlmostEqual(worth, sum(made) / 8.0, 12)
    self.assertAlmostEqual(count, 8.0, 9)

  def test_neighbours_slips(self) -> None:
    """A stroke no slip was drawn round is told by those of its
    neighbours: the same as its own slips would tell, on fewer slips
    than were played; a stroke among others on more than its own."""
    off = (0.6, 0.3, 0.0, -0.4)
    stroke, truth = slipped(MIDDLE, off), shareOf(off)
    beside = [slipped(MIDDLE, place) for place in (
      (0.0, 0.0, 0.0, 0.0), (1.2, 0.5, 0.3, -0.5), (0.4, 1.0, -0.5, -1.0))]
    worth, kissed, count = told(beside, 1500, 6).sharesOf(stroke)
    self.assertLess(abs(kissed - NormalDist().cdf(0.6 - 1.5)), 0.05)
    self.assertGreater(count, 500.0)
    self.assertLess(count, 4500.0)
    self.assertLess(abs(worth - truth),
                    3.5 * math.sqrt(truth * (1.0 - truth) / count))
    ledger = told([stroke] + beside, 100, 7)
    worth, _, count = ledger.sharesOf(stroke)
    self.assertGreater(count, 120.0)
    self.assertLess(abs(worth - truth),
                    3.5 * math.sqrt(truth * (1.0 - truth) / count))

  def test_told_in_rounds(self) -> None:
    """Slips taken in round after round tell the same as all at once:
    how likely each was to be played counts every stroke slips were
    drawn round, before it and after."""
    centres = [slipped(MIDDLE, (0.3 * k, 0.0, 0.0, 0.0)) for k in range(4)]
    rng = random.Random(8)
    slips = [[slipped(stroke, tuple(rng.gauss(0.0, 1.0) for _ in range(4)))
              for _ in range(12)] for stroke in centres]
    whole, parts = SlipLedger(HAND), SlipLedger(HAND)
    every = [slip for some in slips for slip in some]
    whole.add(centres, every, [scores(slip) for slip in every],
              [kisses(slip) for slip in every])
    for stroke, some in zip(centres, slips):
      parts.add([stroke], some, [scores(slip) for slip in some],
                [kisses(slip) for slip in some])
    for stroke in centres + [slipped(MIDDLE, (1.0, 1.0, 0.0, 0.0))]:
      one, two = whole.sharesOf(stroke), parts.sharesOf(stroke)
      self.assertAlmostEqual(one[0], two[0], 12)
      self.assertAlmostEqual(one[1], two[1], 12)
      self.assertAlmostEqual(one[2], two[2], 9)

  def test_nothing_scores(self) -> None:
    """A stroke none of whose slips scored is worth nothing, and says so
    on every slip it has; one far from all that was played rests on
    none; neither is drawn anywhere."""
    outside = slipped(MIDDLE, (9.0, 0.0, 0.0, 0.0))
    ledger = told([outside], 32, 9)
    worth, kissed, count = ledger.sharesOf(outside)
    self.assertEqual((worth, kissed), (0.0, 1.0))
    self.assertAlmostEqual(count, 32.0, 9)
    self.assertEqual(ledger.middled(outside, 1.0), outside)
    self.assertEqual(ledger.sharesOf(MIDDLE), (0.0, 0.0, 0.0))
    self.assertEqual(ledger.middled(MIDDLE, 1.0), MIDDLE)

  def test_middled(self) -> None:
    """A stroke at the window's edge is drawn towards its middle, two
    slips of the hand at the most; slips played round it where it is
    now, and drawn again, as the race does, it settles near the middle,
    and is told to score about as often as it can; with one slip that
    scored it is drawn less far."""
    stroke, rng = slipped(MIDDLE, (1.4, -1.0, 0.9, 0.0)), random.Random(3)
    ledger = told([stroke], 200, 10)
    moved = ledger.middled(stroke, 0.0)
    self.assertLess(ledger.apartOf(moved, MIDDLE),
                    0.7 * ledger.apartOf(stroke, MIDDLE))
    self.assertLessEqual(ledger.apartOf(moved, stroke), 2.0 + 1e-9)
    for _ in range(4):
      slips = [slipped(moved, tuple(rng.gauss(0.0, 1.0) for _ in range(4)))
               for _ in range(200)]
      ledger.add([moved], slips, [scores(slip) for slip in slips],
                 [False] * len(slips))
      moved = ledger.middled(moved, 0.0)
    self.assertLess(ledger.apartOf(moved, MIDDLE), 0.5)
    self.assertLess(abs(ledger.sharesOf(moved)[0]
                        - shareOf((0.0, 0.0, 0.0, 0.0))), 0.08)
    timid = SlipLedger(HAND)
    timid.add([stroke], [MIDDLE] + [stroke] * 5, [True] + [False] * 5,
              [False] * 6)
    self.assertNotEqual(timid.middled(stroke, 0.0), stroke)
    self.assertLess(timid.apartOf(timid.middled(stroke, 0.0), stroke), 0.8)

  def test_pushed_off_a_kiss(self) -> None:
    """Of two strokes alike but that one kisses on its left, that one is
    drawn to the right of the other, the further the more a kiss is
    feared, never more than a slip of the hand at a time."""
    ledger, last = told([MIDDLE], 400, 11), math.inf
    for fear in (0.0, 0.5, 1.0, 2.0):
      moved = ledger.middled(MIDDLE, fear)
      self.assertLess(moved[0], last)
      self.assertLessEqual(ledger.apartOf(moved, MIDDLE), 2.0 + 1e-9)
      last = moved[0]
    self.assertGreater(MIDDLE[0] - last, 0.3 * math.radians(HAND.aim))

  def test_half_a_turn(self) -> None:
    """An angle is counted the short way round: two strokes either side
    of half a turn are neighbours, and tell of each other."""
    ledger = SlipLedger(HAND)
    above = (math.pi - 1e-4, *MIDDLE[1:])
    below = (-math.pi + 1e-4, *MIDDLE[1:])
    self.assertAlmostEqual(ledger.apartOf(above, below),
                           2e-4 / math.radians(HAND.aim), 6)
    ledger.add([above], [above] * 4, [True] * 4, [False] * 4)
    worth, kissed, count = ledger.sharesOf(below)
    self.assertEqual((worth, kissed), (1.0, 0.0))
    self.assertAlmostEqual(count, 4.0, 9)

  def test_a_hand_that_never_slips(self) -> None:
    """A hand without a slip is told of as any other: each stroke by
    itself, and never drawn from where it is."""
    exact = SlipLedger(Skill('exact', 0.0, 0.0, 0.0, 1, 1))
    other = (0.71, *MIDDLE[1:])
    exact.add([MIDDLE, other], [MIDDLE] * 4 + [other] * 4,
              [True] * 4 + [False] * 4, [False] * 4 + [True] * 4)
    self.assertEqual(exact.sharesOf(MIDDLE), (1.0, 0.0, 4.0))
    self.assertEqual(exact.sharesOf(other), (0.0, 1.0, 4.0))
    self.assertEqual(exact.middled(MIDDLE, 1.0), MIDDLE)

  def test_uneven_slips_refused(self) -> None:
    """Slips not as many round each stroke, or not all told of, are
    refused."""
    ledger = SlipLedger(HAND)
    with self.assertRaises(ValueError):
      ledger.add([MIDDLE, MIDDLE], [MIDDLE] * 3, [True] * 3, [False] * 3)
    with self.assertRaises(ValueError):
      ledger.add([MIDDLE], [MIDDLE] * 3, [True] * 2, [False] * 3)
    with self.assertRaises(ValueError):
      ledger.add([MIDDLE], [MIDDLE] * 3, [True] * 3, [False] * 2)
    with self.assertRaises(ValueError):
      ledger.add([MIDDLE], [], [], [])
