"""
TestStrokeLanes covers whole three-cushion strokes played compiled,
'StrokeLanes' behind 'Motion.playedAll' and 'Imagination.caroms', held
to the plain engine, 'Motion.played', the reference, to the last digit:
the balls at rest but for their dots, and every contact in its order,
over strokes soft and hard, with follow and draw and any English, balls
frozen together, to a cushion and in a corner, chains of them, the
break, balls sent off exactly along the table's lines, on the game's
cloth and on others, and cut short; a stroke by itself and one among
many the same, on the stepped table too; the referee's call the same.
What the kernel does not know is played by the plain engine, or refused:
one ball or two, a cloth without friction, a cushion that stiffens;
pockets. A stroke with more contacts than there is room for comes out
all the same, and one in which a contact is missed raises, as in the
plain engine.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
import random

from worQt.gaming.billiards import STILL, Ball, CaromTable, Clearance
from worQt.gaming.billiards import Cloth, Cue, Cushion, Imagination
from worQt.gaming.billiards import KegleMotion, Motion, Referee, Rules
from worQt.gaming.billiards import Shot, SteppedMotion, StrokeLanes
from worQt.gaming.billiards import _stroke_lanes

from . import BilliardsTest, firstBreak

TABLE = CaromTable()
MOTION = Motion()
CUE = Cue()
RADIUS, REACH = TABLE.radius, MOTION.reach()
WIDTH, LENGTH = TABLE.width, TABLE.length
#  Longer than any shot lasts, as the opponent plays them.
WHOLE = 60.0


def onCloth(x: float, y: float) -> bool:
  """Whether a ball may lie with its middle at 'x', 'y'."""
  return REACH <= x <= WIDTH - REACH and REACH <= y <= LENGTH - REACH


def beside(rng: random.Random, name: str, ball: Ball, gap: float) -> Ball:
  """The ball 'name' 'gap' mm off 'ball', any way round it."""
  while True:
    turn = rng.uniform(0.0, 2.0 * math.pi)
    x = ball.x + (2.0 * RADIUS + gap) * math.cos(turn)
    y = ball.y + (2.0 * RADIUS + gap) * math.sin(turn)
    if onCloth(x, y):
      return Ball(name, x, y)


def lieOf(rng: random.Random, kind: str) -> tuple:
  """Three balls lying as 'kind' has it, drawn by 'rng': anywhere,
  'open'; white frozen to a 'cushion' or to red, 'frozen'; yellow in a
  'corner'; or red a hair from yellow, a 'chain'."""
  while True:
    white, yellow, red = (
      Ball(name, rng.uniform(REACH, WIDTH - REACH),
           rng.uniform(REACH, LENGTH - REACH))
      for name in ('white', 'yellow', 'red'))
    if kind == 'cushion':
      white = Ball('white', rng.choice((REACH, WIDTH - REACH)), white.y)
    elif kind == 'corner':
      yellow = Ball('yellow', REACH, LENGTH - REACH)
    elif kind == 'frozen':
      red = beside(rng, 'red', white, 0.0)
    elif kind == 'chain':
      red = beside(rng, 'red', yellow, rng.choice((0.0, 0.05, 5.0)))
    balls = (white, yellow, red)
    if all(math.hypot(one.x - other.x, one.y - other.y)
           > 2.0 * RADIUS - 1e-6 for k, one in enumerate(balls)
           for other in balls[k + 1:]):
      return balls


def strokesDrawn(count: int, seed: int) -> list:
  """'count' tables of three balls, white struck, 0.3 to 7 m/s, any
  point, any way: lies of every kind in turn, and the user's break."""
  rng, out = random.Random(seed), [firstBreak()]
  kinds = ('open', 'cushion', 'open', 'corner', 'frozen', 'chain')
  while len(out) < count:
    balls = lieOf(rng, kinds[len(out) % len(kinds)])
    angle = rng.uniform(-math.pi, math.pi)
    white = CUE.sent(balls[0], math.cos(angle), math.sin(angle),
                     rng.uniform(300.0, 7000.0), rng.uniform(-0.6, 0.6),
                     rng.uniform(-0.6, 0.6), RADIUS)
    out.append((white, *balls[1:]))
  return out


def undotted(balls: tuple) -> list:
  """What 'balls' are but for how they are turned."""
  return [(*ball[:3], *ball[4:]) for ball in balls]


class TestStrokeLanes(BilliardsTest):
  """Tests for strokes played compiled."""

  #  The kernel may have to be compiled first.
  __time_out__ = 240.0

  def _heldTo(self, motion: Motion, tables: list, seconds: float) -> None:
    """Holds the shots of 'tables' on 'motion', played compiled in one
    go for 'seconds', to the plain engine, none of them handed over to
    it."""
    shots = StrokeLanes(motion).played(tables, seconds)
    self.assertEqual(len(shots), len(tables))
    for balls, shot in zip(tables, shots):
      after, touches = motion.played(balls, seconds)
      self.assertIsNotNone(shot, balls)
      self.assertEqual(shot[1], touches, balls)
      self.assertEqual(undotted(shot[0]), undotted(after), balls)
      self.assertEqual([ball.turn for ball in shot[0]],
                       [ball.turn for ball in balls])

  def test_strokes(self) -> None:
    """Sixty strokes, soft and hard, draw and follow, every kind of lie
    and the break, end as the plain engine has them, their contacts the
    same: more than a launch holds, so in several."""
    tables = strokesDrawn(60, 21)
    self._heldTo(MOTION, tables, WHOLE)
    count = max(len(MOTION.playedAll([balls], WHOLE)[0][1])
                for balls in tables)
    self.assertGreater(count, 8)

  def test_exact_lines(self) -> None:
    """Balls sent off exactly along the table's lines, speeds of nought
    and of minus nought among theirs, spinning in place, rolling back
    or all three on their way at once, come out the same: where the
    sign of nought and a half turn of phase tell."""
    rolling = Ball('white', 700.0, 300.0, STILL, 0.0, 2000.0,
                   -2000.0 / RADIUS, 0.0, 0.0)
    tables = [
      (rolling, Ball('yellow', 700.0, 1500.0), Ball('red', 300.0, 2000.0)),
      (rolling, Ball('yellow', 700.0, 300.0 + 2.0 * RADIUS),
       Ball('red', REACH, REACH)),
      (Ball('white', REACH, 700.0, STILL, 0.0, 1500.0, 0.0, 0.0, 60.0),
       Ball('yellow', WIDTH - REACH, 700.0, STILL, 0.0, 0.0, 0.0, 0.0,
            -80.0),
       Ball('red', 700.0, REACH, STILL, -900.0, -0.0, 0.0, 70.0, 0.0)),
      (Ball('white', 300.0, 700.0, STILL, -300.0, 0.0, -0.0,
            -300.0 / RADIUS, 0.0, True),
       Ball('yellow', 900.0, 2000.0, STILL, 5.0, 5.0, 0.0, 0.0, 0.05),
       Ball('red', 900.0, 900.0, STILL, 0.0, -4000.0, 0.0, 0.0, 0.0)),
      (Ball('white', 300.0, 700.0), Ball('yellow', 900.0, 2000.0),
       Ball('red', 900.0, 900.0))]
    self._heldTo(MOTION, tables, WHOLE)

  def test_cut_short(self) -> None:
    """Played for a little while only, cut in a glide or within a hit,
    the balls are as the plain engine has them then."""
    tables = strokesDrawn(12, 22)
    for seconds in (0.0, 1e-5, 0.0123, 0.4, 2.0):
      self._heldTo(MOTION, tables, seconds)

  def test_other_tables(self) -> None:
    """On a cloth giving nothing back, one slower and stickier, off
    cushions without the user's squaring and gripping more, with noses
    level with the balls' middles, the two agree as well: every number
    of a motion is the kernel's too."""
    motions = (
      Motion(TABLE, Cloth(0.2134, 0.01, 2.027, 9810.0, 0.0)),
      Motion(TABLE, Cloth(0.3, 0.02, 4.0, 9810.0, 3.0, 0.5, 0.2)),
      Motion(TABLE, Cloth(), Cushion(0.98, 6.0, 2000.0, 0.3, 1.0, 1e-5,
                                     0.0)),
      Motion(CaromTable(LENGTH, WIDTH, RADIUS, RADIUS)))
    for motion in motions:
      reach = motion.reach()
      tables = [balls for balls in strokesDrawn(24, 23)
                if all(reach < ball.x < WIDTH - reach
                       and reach < ball.y < LENGTH - reach
                       for ball in balls)][:8]
      self.assertEqual(len(tables), 8)
      self._heldTo(motion, tables, WHOLE)

  def test_alone_or_among_many(self) -> None:
    """A stroke is the same played by itself and among thirty others,
    whichever lane it falls in, and played again after them."""
    tables = strokesDrawn(30, 24)
    many = MOTION.playedAll(tables, WHOLE)
    self.assertEqual([MOTION.playedAll([balls], WHOLE)[0]
                      for balls in tables], many)
    self.assertEqual(MOTION.playedAll(tables[::-1], WHOLE), many[::-1])
    self.assertEqual(MOTION.playedAll([], WHOLE), [])

  def test_played_plain(self) -> None:
    """What the kernel does not know the plain engine plays, among the
    others and in their order: a table of one ball or of two; and every
    table of a motion whose cloth has no friction or whose cushions
    stiffen. The balls keep their turns there too."""
    three, other = strokesDrawn(3, 25)[1:]
    tables = [three[:1], other, three[:2]]
    for balls, (after, touches) in zip(tables, MOTION.playedAll(tables,
                                                                WHOLE)):
      wanted = MOTION.played(balls, WHOLE)
      self.assertEqual((undotted(after), touches),
                       (undotted(wanted[0]), wanted[1]))
      self.assertEqual([ball.turn for ball in after],
                       [ball.turn for ball in balls])
    ice = Motion(TABLE, Cloth(0.0, 0.0))
    stiff = Motion(TABLE, Cloth(), Cushion(0.98, 6.0, 2000.0, 0.14, 1.5))
    for motion in (ice, stiff):
      self.assertFalse(StrokeLanes.knows(motion))
      with self.assertRaises(ValueError):
        StrokeLanes(motion)
      after, touches = motion.playedAll([other], 1.0)[0]
      wanted = motion.played(other, 1.0)
      self.assertEqual((undotted(after), touches),
                       (undotted(wanted[0]), wanted[1]))

  def test_pockets_refused(self) -> None:
    """A table with pockets is refused, as 'played' refuses it: a ball
    would roll out through a slot unseen."""
    holed = KegleMotion().engine()
    self.assertFalse(StrokeLanes.knows(holed))
    with self.assertRaises(ValueError):
      StrokeLanes(holed)
    with self.assertRaises(ValueError) as caught:
      holed.playedAll([firstBreak()], WHOLE)
    self.assertIn('playedAll', str(caught.exception))

  def test_handed_over(self) -> None:
    """A stroke with more contacts than its lane has room for is handed
    back unplayed, none of its contacts dropped in silence, and the
    plain engine plays it: the same. One whose glide leaves a ball sunk
    into another, a contact missed, is handed back too, and raises
    there: shown on an engine made blind to balls meeting."""
    self.addCleanup(setattr, _stroke_lanes, '_ROOM', _stroke_lanes._ROOM)
    tables = strokesDrawn(12, 26)
    wanted = MOTION.playedAll(tables, WHOLE)
    _stroke_lanes._ROOM = 20
    cramped = StrokeLanes(MOTION).played(tables, WHOLE)
    self.assertIn(None, cramped)
    for shot, (after, touches) in zip(cramped, wanted):
      if len(touches) <= 5:
        self.assertIsNotNone(shot)
      if len(touches) > 20:
        self.assertIsNone(shot)
      self.assertTrue(shot is None or shot == (after, touches))
    self.addCleanup(setattr, _stroke_lanes, '_firstQuarticRoot',
                    _stroke_lanes._firstQuarticRoot)
    _stroke_lanes._firstQuarticRoot = lambda quartic, span: None
    meeting = (Ball('white', 710.0, 962.0, STILL, 0.0, -1000.0,
                    1000.0 / RADIUS, 0.0, 0.0),
               Ball('yellow', 300.0, 2000.0), Ball('red', 710.0, 900.0))
    self.assertEqual(StrokeLanes(MOTION).played([meeting], 0.02), [None])
    self.addCleanup(setattr, Motion, 'meetTime', Motion.meetTime)
    Motion.meetTime = lambda motion, first, second, span: None
    with self.assertRaises(RuntimeError) as caught:
      MOTION.playedAll([meeting], 0.02)
    self.assertIn('a contact was missed', str(caught.exception))

  def test_imagined(self) -> None:
    """The opponent's imagination plays a list of strokes in one go as
    it plays them one by one, and as the plain engine and the referee
    have them: the call, the contacts, the balls; and counts each."""
    balls = TABLE.laid({'white': (1104.0, 1373.0), 'yellow': (371.0, 2044.0),
                        'red': (966.0, 480.0)})
    rng, imagination = random.Random(27), Imagination(MOTION, CUE)
    strokes = [(rng.uniform(-math.pi, math.pi),
                rng.uniform(1500.0, 4500.0), rng.uniform(-0.2, 0.5),
                rng.uniform(-0.5, 0.5)) for _ in range(40)]
    many = imagination.caroms(balls, 'yellow', strokes, False)
    self.assertEqual(imagination.count, 40)
    self.assertEqual([imagination.carom(balls, 'yellow', *stroke, False)
                      for stroke in strokes], many)
    self.assertEqual(imagination.count, 80)
    self.assertEqual(imagination.caroms(balls, 'yellow', (), False), [])
    referee = Referee(Rules(), MOTION)
    for stroke, (call, touches, after) in zip(strokes, many):
      struck = imagination.struckOf(balls, 'yellow', *stroke)
      wanted, logged = MOTION.played(struck, WHOLE)
      self.assertEqual((undotted(after), touches),
                       (undotted(wanted), logged))
      self.assertEqual(call, referee.call(Shot(
        'yellow', 'yellow', balls, logged, wanted, False,
        math.cos(stroke[0]), math.sin(stroke[0]), False, False)))
    with self.assertRaises(ValueError):
      imagination.caroms(balls, 'green', strokes, False)

  def test_imagined_on_the_stepped_table(self) -> None:
    """On the game's other engine, through the same door, many strokes
    in one go are the very ones played one by one, each what that
    engine makes of the balls the plain cue sends off."""
    motion, balls = SteppedMotion(), TABLE.opening()
    imagination, clearance = Imagination(motion, CUE), Clearance(TABLE)
    strokes = [(-1.4 - 0.1 * k, 2500.0 + 300.0 * k, 0.3 - 0.1 * k, 0.1 * k)
               for k in range(5)]
    many = imagination.caroms(balls, 'white', strokes, True)
    self.assertEqual([imagination.carom(balls, 'white', *stroke, True)
                      for stroke in strokes], many)
    for (angle, speed, top, side), shot in zip(strokes, many):
      aim = (math.cos(angle), math.sin(angle))
      rise = clearance.leastRise(balls[0], *aim, *CUE.hitOf(top, side))
      struck = CUE.sent(balls[0], *aim, speed, top, side, RADIUS, rise)
      after, touches = motion.played((struck, *balls[1:]), WHOLE)
      self.assertEqual(shot[1:], (touches, after))
