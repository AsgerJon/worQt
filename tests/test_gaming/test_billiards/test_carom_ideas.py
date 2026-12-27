"""
TestCaromIdeas covers the strokes thought of in three-cushion and the
plan they are thought of by, without Qt. Off one cushion and off two:
the cushion named is the first on the way, no ball before it, and,
played on the engine, the first thing met but for a few in a hundred;
at a position of the bench where nothing else is as good, two cushions
first lists strokes that score. A
candidate's cell is its place in the list: the next number the next
thicker or thinner hit of the same kind, no two alike. At an opening red
alone is thought of, met first. Each engine has a plan of its own, known
by the name its imagination gives it: paces, heights, which strokes off
a cushion, the race, and the strokes one that does well sends out between
those of the list; and no level's strokes are too few for the longest
list and the whole race.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
import random

from worQt.gaming.billiards import LEVELS, Ball, CaromIdeas, CaromOpponent
from worQt.gaming.billiards import CaromTable, Cue, Imagination, Motion
from worQt.gaming.billiards import RacePlan, Skill, SteppedMotion

from . import BilliardsTest

TABLE, MOTION, CUE = CaromTable(), Motion(), Cue()
LIE = (Ball('white', 1104.0, 1373.0), Ball('yellow', 371.0, 2044.0),
       Ball('red', 966.0, 480.0))
#  The bench's position 11, yellow to play.
ELEVEN = (Ball('white', 1362.4, 1276.8), Ball('yellow', 164.4, 2037.4),
          Ball('red', 1036.2, 1291.4))


def lies(count: int, seed: int) -> list:
  """'count' positions drawn evenly over the cloth, no ball touching."""
  rng, low, out = random.Random(seed), MOTION.reach() + 5.0, []
  while len(out) < count:
    balls = TABLE.laid({name: (rng.uniform(low, TABLE.width - low),
                               rng.uniform(low, TABLE.length - low))
                        for name in ('white', 'yellow', 'red')})
    if all(MOTION.pressedOf(balls[one], balls[other]) < -5.0
           for one, other in ((0, 1), (0, 2), (1, 2))):
      out.append(balls)
  return out


class TestCaromIdeas(BilliardsTest):
  """Tests for the list and its plan."""

  __time_out__ = 240.0

  def test_cushions_first(self) -> None:
    """Every stroke off one cushion or two first is sent straight at a
    place on the line of the cushion it names, no other line nearer and
    no ball in the way there; both balls and all four cushions are
    thought of, rolling, with each English."""
    ideas, reach = CaromIdeas(TABLE, MOTION.reach()), MOTION.reach()
    for listed in (ideas.banks, ideas.doubles):
      seen = set()
      for balls in lies(12, 21):
        me = balls[0]
        for idea in listed(balls, 'white', ('yellow', 'red')):
          ax, ay = math.cos(idea.angle), math.sin(idea.angle)
          run = {'left': (reach - me.x) / ax,
                 'right': (TABLE.width - reach - me.x) / ax,
                 'foot': (reach - me.y) / ay,
                 'head': (TABLE.length - reach - me.y) / ay}[idea.via]
          self.assertGreater(run, 0.0)
          x, y = me.x + run * ax, me.y + run * ay
          self.assertLess(abs(x - 0.5 * TABLE.width),
                          0.5 * TABLE.width - reach + 1.01)
          self.assertLess(abs(y - 0.5 * TABLE.length),
                          0.5 * TABLE.length - reach + 1.01)
          for ball in balls[1:]:
            along = (ball.x - me.x) * ax + (ball.y - me.y) * ay
            if 0.0 < along < run:
              off = abs((ball.x - me.x) * ay - (ball.y - me.y) * ax)
              self.assertGreaterEqual(off, 2.0 * TABLE.radius)
          seen.add((idea.ball, idea.via, idea.side))
          self.assertEqual(idea.top, 0.42)
          self.assertEqual(idea.speed, 3400.0 if ' then ' in idea.idea
                           else 4000.0)
      self.assertEqual(seen, {
        (ball, via, side) for ball in ('yellow', 'red')
        for via in ('left', 'right', 'foot', 'head')
        for side in (0.0, 0.4, -0.4)})

  def test_cushions_first_played(self) -> None:
    """Played on the engine such a stroke meets the cushion it names
    before anything else, but for the few in a hundred whose English,
    the butt lifted over the cushion behind, bends them into a ball or
    another cushion close by."""
    imagination = Imagination(MOTION, CUE)
    ideas = CaromIdeas(TABLE, MOTION.reach())
    for listed in (ideas.banks, ideas.doubles):
      asked, wrong = 0, 0
      for balls in lies(4, 21):
        some = listed(balls, 'white', ('yellow', 'red'))
        made = imagination.caroms(balls, 'white', tuple(
          idea.stroke() for idea in some), False)
        for idea, (_, touches, _) in zip(some, made):
          first = next(touch for touch in touches
                       if 'white' in (touch.first, touch.second))
          asked += 1
          wrong += 0 if first[:] == ('cushion', 'white', idea.via) else 1
      self.assertGreater(asked, 400)
      self.assertLess(wrong, 0.03 * asked)

  def test_two_cushions_first_score(self) -> None:
    """At the bench's position 11 strokes off two cushions first score,
    called so by the referee."""
    imagination = Imagination(MOTION, CUE)
    listed = CaromIdeas(TABLE, MOTION.reach()).doubles(
      ELEVEN, 'yellow', ('white', 'red'))
    made = imagination.caroms(ELEVEN, 'yellow', tuple(
      idea.stroke() for idea in listed), False)
    good = [idea for idea, (call, _, _) in zip(listed, made) if call.point]
    self.assertGreater(len(good), 2)
    self.assertTrue(all(' then ' in idea.idea for idea in good))

  def test_nothing_in_the_way(self) -> None:
    """A ball between the cue ball and a cushion is in the way of a
    stroke straight off it, the ball aimed at as well as the other; and
    a ball lying at a cushion is not sent off that one first of two."""
    ideas = CaromIdeas(TABLE, MOTION.reach())
    white = Ball('white', 700.0, 1500.0)
    yellow, red = Ball('yellow', 700.0, 2200.0), Ball('red', 700.0, 400.0)
    self.assertIsNone(ideas.bankOf(white, red, 'head', 0.0, [yellow]))
    self.assertIsNone(ideas.bankOf(white, yellow, 'head', 0.0, [red]))
    self.assertIsNotNone(ideas.bankOf(white, red, 'left', 0.0, [yellow]))
    self.assertIsNotNone(ideas.doubleOf(white, red, ('left', 'right'), 0.0,
                                        [yellow, red]))
    beside = [Ball('yellow', 500.0, 1433.0), red]
    self.assertIsNone(ideas.doubleOf(white, red, ('left', 'right'), 0.0,
                                     beside))
    frozen = Ball('white', MOTION.reach(), 1500.0)
    for idea in ideas.doubles((frozen, yellow, red), 'white',
                              ('yellow', 'red')):
      self.assertNotEqual(idea.via, 'left')

  def test_cells(self) -> None:
    """No two strokes of a list have the same cell; of one kind, the
    next number is the next thicker or thinner hit: for a ball in the
    open the numbers run on without a gap on either side of it, but for
    the full hits, which are not listed."""
    plan = RacePlan.named('classic')
    ideas = CaromIdeas(TABLE, MOTION.reach(), plan)
    directs, others = ideas.listed(LIE, 'white', False)
    listed = directs + others
    self.assertEqual(len({idea.cell for idea in listed}), len(listed))
    kinds = {}
    for idea in listed:
      kinds.setdefault(idea.cell[0], []).append((idea.cell[1], idea.thick))
    for row in kinds.values():
      self.assertEqual([thick for _, thick in sorted(row)],
                       sorted(thick for _, thick in row))
    whole = sorted(kinds['yellow', '', 3000.0, 0.42, 0.0])
    self.assertEqual([cell for cell, _ in whole],
                     [cell for cell in range(-12, 12)
                      if not -4 < cell < 3])

  def test_opening(self) -> None:
    """At an opening, red to be met first, only direct hits on red are
    listed, at the plan's hardest pace too, which a break needs."""
    ideas = CaromIdeas(TABLE, MOTION.reach())
    directs, others = ideas.listed(TABLE.opening(), 'white', True)
    self.assertGreater(len(directs), 100)
    self.assertEqual({idea.speed for idea in directs},
                     {3000.0, 4600.0, 5200.0})
    self.assertEqual({(idea.ball, idea.via) for idea in directs},
                     {('red', '')})
    self.assertEqual(others, [])

  def test_plans(self) -> None:
    """Each engine has its plan, by the name its imagination gives: the
    stepped table harder paces, fewer strokes to a launch and a shorter
    race; none other is known. The list is thought of by it, full hits
    left out."""
    stepped = Imagination(SteppedMotion(MOTION), CUE)
    self.assertEqual(stepped.engineName(), 'stepped')
    self.assertEqual(Imagination(MOTION, CUE).engineName(), 'classic')
    quick, slow = RacePlan.named('classic'), RacePlan.named('stepped')
    self.assertEqual((quick.hardest, slow.hardest), (5200.0, 6000.0))
    self.assertLess(slow.strokes(), quick.strokes() // 2)
    self.assertLess(slow.launch, quick.launch)
    directs, others = CaromOpponent(stepped).grid.listed(LIE, 'white',
                                                         False)
    self.assertEqual({idea.speed for idea in directs}, {3400.0, 5200.0})
    self.assertEqual({idea.top for idea in directs}, {0.42, 0.15})
    self.assertGreater(min(abs(idea.thick) for idea in directs), 0.25)
    self.assertEqual({idea.speed for idea in others}, {5200.0})
    self.assertFalse(any(' then ' in idea.idea for idea in others))
    with self.assertRaises(ValueError):
      RacePlan.named('guessed')
    with self.assertRaises(ValueError):
      RacePlan('none', (), 5200.0, (0.42,), 0.0, (), (), 0,
               ((1, 0, False),), 1, 0)

  def test_besides(self) -> None:
    """The strokes a stroke sends out lie between those of the list: half
    its English either way, half the way to the other pace and to the
    other height, whichever it stands at; and the race counts them, each
    as meant and two a sender on the first round's slips."""
    plan = RacePlan.named('classic')
    for speed, middle in ((3000.0, 3800.0), (4600.0, 3800.0),
                          (5200.0, 4400.0), (4000.0, 3200.0)):
      soft, hard, pace, height = plan.besides((1.0, speed, 0.42, 0.4))
      self.assertEqual((soft[3], hard[3]), (0.4 + 0.2, 0.4 - 0.2))
      self.assertEqual({soft[:3], hard[:3]}, {(1.0, speed, 0.42)})
      self.assertEqual(pace, (1.0, middle, 0.42, 0.4))
      self.assertEqual((height[:2], height[3]), ((1.0, speed), 0.4))
      self.assertAlmostEqual(height[2], 0.285, 12)
    self.assertAlmostEqual(plan.besides((1.0, 3000.0, 0.15, 0.0))[3][2],
                           0.285, 12)
    self.assertEqual(plan.sendings(), plan.senders * (4 + 2 * 4))
    self.assertEqual(plan.strokes(), plan.sendings() + plan.rounds[-1][0]
                     + sum(keep * plan.sizeOf(index) for index, (
                       keep, _, _) in enumerate(plan.rounds)))

  def test_strokes_enough(self) -> None:
    """Every level's strokes are enough for the whole list and the whole
    race on either engine, wherever the balls lie."""
    for name in ('classic', 'stepped'):
      plan = RacePlan.named(name)
      ideas = CaromIdeas(TABLE, MOTION.reach(), plan)
      longest = max(sum(len(some) for some in ideas.listed(
        balls, 'white', False)) for balls in lies(200, 22))
      for level in LEVELS:
        self.assertLessEqual(longest + plan.strokes(),
                             Skill.named(level).caroms)
