"""
TestOpponent covers the computer opponent, without Qt: a 'Skill' is a
hand of a level, weaker hands slipping further and looking less far,
its slips drawn from a seed; the 'Neighbourhood' is the same list of
slips every time, each block spread evenly over its bell curves; the
strokes a player would think of in three-cushion never aim through a
ball in the way, and at a break only at red; a 'Deliberation' thinks a
stroke out on the real engine, a step at a time, never past its hand's
budget, and answers with a stroke the cue can strike, the same again
from the same seed and another from another; on a set position it
finds a stroke that scores as meant; hands of different levels mean
the same stroke and differ only in how it comes out; a break meets red
first; a cue ball frozen in still gets a legal stroke or the least
bad; a lag comes back near the head cushion; keglebillard's opponent
finds points, never sends red into the pins as meant, and puts red in
hand down where the rules let it; and a deliberation thought out by a
'ShotWorker', in a process of its own, gives the same answer, streamed
with its progress, and leaves no process behind when it is dropped.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
import random
import time

from worQt.gaming.billiards import Ball, CaromTable, Cue, Motion
from worQt.gaming.billiards import CaromIdeas, Deliberation, Imagination
from worQt.gaming.billiards import KegleGame, KegleOpponent, KegleTable
from worQt.gaming.billiards import LEVELS, LagFinder, Neighbourhood
from worQt.gaming.billiards import ShotWorker, Skill, Streak

from . import BilliardsTest

TABLE = CaromTable()
MOTION = Motion()
CUE = Cue()
KEGLE = KegleTable(TABLE)
RADIUS = TABLE.radius
#  A hand that looks only a little way, so the tests are quick.
QUICK = Skill('quick', 0.15, 0.03, 0.03, 150, 30)
#  A three-cushion position the quick hand finds a scorer in.
LIE = (Ball('white', 1104.0, 1373.0), Ball('yellow', 371.0, 2044.0),
       Ball('red', 966.0, 480.0))


def asked(kind: str, cue: str, skill: Skill, seed: int) -> Deliberation:
  """A deliberation of 'kind' for the ball 'cue', a fresh series."""
  kegle = KEGLE if kind == 'kegler' else None
  return Deliberation(kind, MOTION, CUE, kegle, cue, False, Streak(),
                      False, skill, seed)


def angleOf(answer: dict) -> float:
  """The way an answer's stroke is struck, in radians."""
  return math.atan2(answer['aim'][1], answer['aim'][0])


class TestOpponent(BilliardsTest):
  """Tests for the computer opponent."""

  __time_out__ = 420.0

  def test_skills(self) -> None:
    """The levels run from the weakest hand to the best: each slips
    less than the one before and looks further; a hand's slips come
    from the seed, the same again from the same; a level not known, a
    deviation below nought and a hand with no stroke to think with
    are refused."""
    hands = [Skill.named(level) for level in LEVELS]
    self.assertEqual(LEVELS, ('beginner', 'club', 'master'))
    for weak, strong in zip(hands[:-1], hands[1:]):
      self.assertGreater(weak.aim, strong.aim)
      self.assertGreater(weak.pace, strong.pace)
      self.assertGreater(weak.tip, strong.tip)
      self.assertLess(weak.caroms, strong.caroms)
      self.assertLess(weak.kegles, strong.kegles)
    club = Skill.named('club')
    one = club.executed(random.Random(4), 1.0, 2000.0, 0.2, -0.1)
    two = club.executed(random.Random(4), 1.0, 2000.0, 0.2, -0.1)
    other = club.executed(random.Random(5), 1.0, 2000.0, 0.2, -0.1)
    self.assertEqual(one, two)
    self.assertNotEqual(one, other)
    self.assertLess(abs(one[0] - 1.0), math.radians(5.0 * club.aim))
    exact = Skill('exact', 0.0, 0.0, 0.0, 1, 1)
    self.assertEqual(exact.executed(random.Random(1), 1.0, 2000.0, 0.2,
                                    -0.1), (1.0, 2000.0, 0.2, -0.1))
    with self.assertRaises(ValueError):
      Skill.named('wizard')
    with self.assertRaises(ValueError):
      Skill('bad', -0.1, 0.0, 0.0, 1, 1)
    with self.assertRaises(ValueError):
      Skill('bad', 0.1, 0.0, 0.0, 0, 1)

  def test_neighbourhood(self) -> None:
    """The slips a stroke is rated on are the same list every time, in
    blocks of 4, 8, 16 and 32; within a block each of the four slips
    takes each equal share of its bell curve once, so its mean is
    nought; a hand's slips are that list times its deviations."""
    one, two = Neighbourhood(), Neighbourhood()
    self.assertEqual(one.slips, two.slips)
    self.assertEqual([end - begin for begin, end in one.blocks],
                     [4, 8, 16, 32])
    for begin, end in one.blocks:
      for column in range(4):
        values = sorted(slip[column] for slip in one.slips[begin:end])
        self.assertAlmostEqual(sum(values), 0.0, 9)
        self.assertEqual(len(set(values)), end - begin)
    offsets = one.offsetsOf(QUICK)
    self.assertEqual(len(offsets), 60)
    self.assertAlmostEqual(offsets[7][0], one.slips[7][0] * QUICK.aim, 12)
    self.assertAlmostEqual(offsets[7][3], one.slips[7][3] * QUICK.tip, 12)

  def test_ideas(self) -> None:
    """The strokes thought of in three-cushion aim at a ball: none of
    them through the third ball standing in the way; at a break only at
    red; each at a pace and a point struck a player would choose."""
    ideas = CaromIdeas(TABLE, MOTION.reach())
    listed = ideas.directs(LIE, 'white', ('yellow', 'red'))
    self.assertGreater(len(listed), 300)
    self.assertEqual({idea.ball for idea in listed}, {'yellow', 'red'})
    for idea in listed:
      self.assertLessEqual(idea.speed, 4000.0)
      self.assertLessEqual(abs(idea.side), CUE.limit)
      self.assertLess(abs(idea.thick), 1.0)
    opening = TABLE.opening()
    broken = ideas.directs(opening, 'white', ('red',))
    self.assertEqual({idea.ball for idea in broken}, {'red'})
    inLine = (Ball('white', 700.0, 300.0), Ball('yellow', 700.0, 800.0),
              Ball('red', 700.0, 1500.0))
    behind = [idea for idea in ideas.directs(inLine, 'white', ('red',))
              if abs(idea.thick) < 0.3]
    self.assertEqual(behind, [])

  def test_thinks_a_stroke_out(self) -> None:
    """A deliberation thinks a three-cushion stroke out a step at a
    time, telling how far it is after each stroke played in its head,
    never past its hand's budget, and answers last: a stroke the cue
    can strike, executed from one that scores as meant; the same again
    from the same seed, come out otherwise from another."""
    job = asked('carom', 'white', QUICK, 11)
    steps = list(job.stretches(LIE))
    self.assertEqual(steps[-1][0], 'answer')
    thinking = steps[:-1]
    self.assertGreater(len(thinking), 50)
    for index, step in enumerate(thinking):
      self.assertEqual(step, ('thinking', index + 1, QUICK.caroms))
    answer = steps[-1][1]
    self.assertLessEqual(answer['played'], QUICK.caroms)
    self.assertEqual(answer['played'], len(thinking))
    self.assertEqual((answer['kind'], answer['cue']), ('carom', 'white'))
    self.assertTrue(answer['found'])
    self.assertIsNone(answer['place'])
    self.assertAlmostEqual(math.hypot(*answer['aim']), 1.0, 12)
    self.assertGreater(answer['speed'], 500.0)
    self.assertLess(answer['speed'], 6000.0)
    imagination = Imagination(MOTION, CUE)
    call = imagination.carom(LIE, 'white', *answer['meant'], False)[0]
    self.assertTrue(call.point)
    self.assertFalse(call.foul)
    self.assertEqual(asked('carom', 'white', QUICK, 11).answered(LIE),
                     answer)
    other = asked('carom', 'white', QUICK, 12).answered(LIE)
    self.assertEqual(other['meant'], answer['meant'])
    self.assertNotEqual(other['aim'], answer['aim'])
    self.assertLess(abs(angleOf(other) - answer['meant'][0]),
                    math.radians(5.0 * QUICK.aim))

  def test_levels_differ_by_the_hand(self) -> None:
    """Two hands that look as far mean the same stroke where they find
    the same seeds; what differs is how it comes out: a perfect hand
    strikes exactly what it meant, a shaky one beside it."""
    exact = Skill('exact', 0.0, 0.0, 0.0, 150, 30)
    shaky = Skill('shaky', 1.5, 0.2, 0.1, 150, 30)
    sure = asked('carom', 'white', exact, 3).answered(LIE)
    self.assertAlmostEqual(angleOf(sure), math.atan2(
      math.sin(sure['meant'][0]), math.cos(sure['meant'][0])), 12)
    self.assertEqual((sure['speed'], sure['top'], sure['side']),
                     sure['meant'][1:])
    loose = asked('carom', 'white', shaky, 3).answered(LIE)
    self.assertNotEqual((loose['speed'], loose['top'], loose['side']),
                        loose['meant'][1:])

  def test_break_and_frozen(self) -> None:
    """At a break the stroke meets red first, as the rules ask. A cue
    ball frozen to a ball and a cushion still gets an answer, a stroke
    the cue can strike, though nothing scores."""
    opening = TABLE.opening()
    job = Deliberation('carom', MOTION, CUE, None, 'white', True, None,
                       False, QUICK, 2)
    answer = job.answered(opening)
    imagination = Imagination(MOTION, CUE)
    touches = imagination.carom(opening, 'white', *answer['meant'],
                                True)[1]
    first = next(touch for touch in touches if touch.kind == 'ball')
    self.assertEqual({first.first, first.second}, {'white', 'red'})
    reach = MOTION.reach()
    stuck = (Ball('white', reach, 900.0),
             Ball('yellow', 1000.0, 2000.0),
             Ball('red', reach + 2.0 * RADIUS, 900.0))
    tiny = Skill('tiny', 0.15, 0.03, 0.03, 40, 10)
    answer = asked('carom', 'white', tiny, 1).answered(stuck)
    self.assertAlmostEqual(math.hypot(*answer['aim']), 1.0, 12)
    self.assertGreater(answer['speed'], 0.0)

  def test_lag(self) -> None:
    """A lag is struck down the table to touch the foot cushion once
    and come back near the head cushion: as the finder means it, a
    ball's width or two from the cushion; the answer is that stroke as
    the hand executes it, straight down the table but for its slip."""
    balls = TABLE.lagPosition()
    yellow = {ball.name: ball for ball in balls}['yellow']
    club = Skill.named('club')
    finder = LagFinder(Imagination(MOTION, CUE))
    speed, gap, mean = finder.found(yellow, club)
    self.assertGreater(speed, 800.0)
    self.assertLess(speed, 2000.0)
    self.assertLess(gap, 300.0)
    self.assertEqual(finder.gapOf(yellow, 300.0), TABLE.length)
    answer = asked('lag', 'yellow', club, 9).answered(balls)
    self.assertEqual((answer['kind'], answer['cue']), ('lag', 'yellow'))
    self.assertLess(answer['aim'][1], -0.99)
    self.assertAlmostEqual(answer['meant'][1], speed, 9)

  def test_keglebillard(self) -> None:
    """Keglebillard's opponent, red the cue ball: from the layout it
    finds a stroke that scores as meant and is no foul; with red in
    hand it first puts red down where the rules let it, in a quarter
    by a short cushion, clear of the whites, and plays from there."""
    balls = KEGLE.opening()
    answer = asked('kegler', 'red', QUICK, 6).answered(balls)
    self.assertEqual((answer['kind'], answer['cue']), ('kegler', 'red'))
    self.assertLessEqual(answer['played'], QUICK.kegles)
    imagination = Imagination(MOTION, CUE, KEGLE)
    call = imagination.kegler(balls, *answer['meant'], Streak(), False)[0]
    self.assertEqual(answer['found'], call.points > 0)
    if answer['found']:
      self.assertFalse(call.foul)
    hand = Deliberation('kegler', MOTION, CUE, KEGLE, 'red', False,
                        Streak(), True, QUICK, 6)
    placed = hand.answered(balls)
    self.assertIsNotNone(placed['place'])
    game = KegleGame(KEGLE)
    self.assertIsNotNone(game.redPlaced(balls, *placed['place']))
    with self.assertRaises(ValueError):
      Deliberation('kegler', MOTION, CUE, None, 'red', False, None,
                   False, QUICK, 1)
    with self.assertRaises(ValueError):
      Deliberation('chess', MOTION, CUE, None, 'red', False, None, False,
                   QUICK, 1)
    with self.assertRaises(ValueError):
      KegleOpponent(Imagination(MOTION, CUE))

  def test_thought_out_by_a_worker(self) -> None:
    """A deliberation handed to a 'ShotWorker' is thought out in a
    process of its own, as a shot is played there: its progress and its
    answer streamed back, never waited for, the answer the very one it
    gives thought out here. Another asked meanwhile drops the one under
    way, and closing the worker leaves no process behind."""
    worker = ShotWorker()
    try:
      job = asked('carom', 'white', QUICK, 11)
      worker.start(job, LIE)
      steps, deadline = [], time.monotonic() + 240.0
      while time.monotonic() < deadline:
        steps.extend(worker.waited(1.0))
        if steps and steps[-1][0] == 'answer':
          break
      self.assertTrue(steps)
      self.assertEqual(steps[-1][0], 'answer')
      self.assertEqual(steps[0], ('thinking', 1, QUICK.caroms))
      self.assertEqual(steps[-1][1], job.answered(LIE))
      slow = asked('carom', 'white', Skill.named('master'), 1)
      worker.start(slow, LIE)
      self.assertTrue(worker.waited(60.0))
      worker.start(asked('lag', 'yellow', QUICK, 2), TABLE.lagPosition())
      last, deadline = None, time.monotonic() + 120.0
      while time.monotonic() < deadline:
        for step in worker.waited(1.0):
          last = step
        if last is not None and last[0] == 'answer':
          break
      self.assertEqual(last[1]['kind'], 'lag')
      process = worker.__shot_process__
    finally:
      worker.close()
    self.assertFalse(worker.running)
    self.assertFalse(process.is_alive())
