"""
TestLies covers balls laid at the edge of touching, through 'Motion'
and 'Recorder': a ball laid flush to any cushion or in any corner, where
the window's drag lays it, rests, however rounding leaves it, and does
not hold a shot of another ball open; balls laid flush to each other
rest; a cue ball lying flush to a cushion and struck along it, its
spin curving it in, rides the cushion, logged, never sinking into it
unseen; struck exactly along it, what rounding leaves of its speed
across is no moving in: it rolls to rest on the cloth as the ball
without that residue does, at a long cushion, a short one and out of a
corner, and no contact is logged that the residue's sign alone would
decide, of a cushion or of a ball it lies frozen to; a ball creeping
into a cushion more slowly than counts as moving in is logged as it
comes to press; white following on through red into a third ball close
behind ends in good time, no ball thrown about; and a handful of shots
laid and struck from a seed alone, at the cushions, off frozen balls
and down a line of three, some as hard as the game allows, each end in
good time, every ball on the cloth, no glide leaving a ball sunk into
a cushion or a ball, the same at 250 and at 1000 samples a second.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
import random

import numpy

from worQt.gaming.billiards import STILL, Ball, Cue, Motion, Recorder
from worQt.gaming.billiards import Recording, Touch

from . import BilliardsTest

MOTION = Motion()
TABLE = MOTION.table
RADIUS = TABLE.radius
REACH = MOTION.reach()
WIDTH, LENGTH = TABLE.width, TABLE.length
#  Where the window's drag lays a ball pushed against a cushion, or into
#  a corner: its middle 'REACH' from the nose, as the floats have it.
FLUSH = {'left': (REACH, 1000.0), 'right': (WIDTH - REACH, 1000.0),
         'foot': (700.0, REACH), 'head': (700.0, LENGTH - REACH),
         'left foot': (REACH, REACH),
         'right foot': (WIDTH - REACH, REACH),
         'left head': (REACH, LENGTH - REACH),
         'right head': (WIDTH - REACH, LENGTH - REACH)}
#  The seeds of the shots 'test_seeded_shots' plays ('laidFrom'): those
#  from 'HARD' on are struck at 8 to 10 m/s, as hard as the game allows.
HARD = 100
SEEDS = (*range(24), *range(HARD, HARD + 8))
#  The way the window's camera faces as the sandbox opens, down the
#  table toward the foot, as its float32 heading has it.
FACING = (8.742278650419487e-08, -1.0)


def statesOf(recording: Recording) -> numpy.ndarray:
  """All the samples of 'recording' in one array: samples by balls by
  'STATE'."""
  return numpy.concatenate(recording.parts)


def fastestOf(recording: Recording) -> float:
  """The most any ball moves at any sample of 'recording', in mm/s."""
  states = statesOf(recording)
  return float(numpy.hypot(states[:, :, 6], states[:, :, 7]).max())


def givenBy(ball: Ball) -> float:
  """How far the cushion 'ball' presses hardest gives, along the line
  from its nose to the ball's middle, in mm; below nought, how far the
  ball is short of touching it."""
  away = min(ball.x, WIDTH - ball.x, ball.y, LENGTH - ball.y)
  drop = RADIUS - TABLE.nose
  return RADIUS - math.sqrt(away * away + drop * drop)


def insideBy(recording: Recording) -> float:
  """The least any ball's middle is inside the noses' lines at any
  sample of 'recording', in mm; below nought, one was past a nose."""
  states = statesOf(recording)
  x, y = states[:, :, 0], states[:, :, 1]
  return float(min(x.min(), WIDTH - x.max(), y.min(), LENGTH - y.max()))


def beside(rng: random.Random, x: float, y: float,
           gap: float) -> tuple[float, float]:
  """A place for a ball 'gap' clear of one at 'x', 'y', any way round
  it that keeps it on the cloth."""
  while True:
    angle = rng.uniform(0.0, 2.0 * math.pi)
    bx = x + (2.0 * RADIUS + gap) * math.cos(angle)
    by = y + (2.0 * RADIUS + gap) * math.sin(angle)
    if REACH <= bx <= WIDTH - REACH and REACH <= by <= LENGTH - REACH:
      if math.hypot(bx - x, by - y) >= 2.0 * RADIUS:
        return bx, by


def without(ball: Ball, vx: float, vy: float) -> Ball:
  """'ball' with its speed across and along set to 'vx' and 'vy', all
  else as it is: its rounding residue taken out, or put in by hand."""
  return Ball(ball.name, ball.x, ball.y, ball.turn, vx, vy, *ball[6:])


def laidFrom(seed: int) -> tuple[Ball, ...]:
  """The balls of the shot 'seed' gives, laid and the cue ball struck,
  by turns: at a cushion, the cue ball flush to one and struck along it
  or nearly; frozen, the cue ball flush to another and struck any way;
  in a line, the cue ball following on through one ball into the next;
  and anywhere. From 400 mm/s to 6 m/s; the seeds from 'HARD' on from 8
  to 10 m/s, the most the game allows."""
  rng = random.Random(seed)
  kind = ('cushion', 'frozen', 'line', 'anywhere')[seed % 4]
  speed = math.exp(rng.uniform(math.log(400.0), math.log(6000.0)))
  if seed >= HARD:
    speed = rng.uniform(8000.0, 10000.0)
  out = 0.6 * math.sqrt(rng.random())
  clock = rng.uniform(0.0, 2.0 * math.pi)
  top, side = out * math.cos(clock), out * math.sin(clock)
  free = [(rng.uniform(200.0, WIDTH - 200.0),
           rng.uniform(1600.0, LENGTH - 200.0)),
          (rng.uniform(200.0, WIDTH - 200.0), rng.uniform(200.0, 700.0))]
  aim = rng.uniform(0.0, 2.0 * math.pi)
  if kind == 'cushion':
    x, y = rng.choice(tuple(FLUSH.values()))
    if 500.0 < y < 2000.0:
      y = rng.uniform(900.0, 1500.0)
      aim = rng.choice((0.5, 1.5)) * math.pi
    elif 500.0 < x < 900.0:
      x = rng.uniform(500.0, 900.0)
      aim = rng.choice((0.0, 1.0)) * math.pi
    aim += math.radians(rng.choice((0.0, 0.0, 0.1, -0.1, 2.0, -2.0)))
    places = [(x, y), *free]
  elif kind == 'frozen':
    x, y = rng.uniform(300.0, 1100.0), rng.uniform(900.0, 1500.0)
    other = beside(rng, x, y, rng.choice((0.0, 0.0, 1e-7, 5e-7, 0.05)))
    places = [(x, y), other, free[1]]
  elif kind == 'line':
    x, y = rng.uniform(300.0, 1100.0), rng.uniform(1700.0, 2400.0)
    first = y - rng.uniform(150.0, 500.0)
    second = first - 2.0 * RADIUS - rng.choice((0.0, 0.5, 1.0, 3.0))
    places = [(x, y), (x + rng.uniform(-1.0, 1.0), first), (x, second)]
    aim = 1.5 * math.pi
    top, side = rng.uniform(0.15, 0.6), 0.0
  else:
    places = [(rng.uniform(100.0, WIDTH - 100.0),
               rng.uniform(900.0, 1500.0)), *free]
  cue = Cue().sent(Ball('white', *places[0]), math.cos(aim),
                   math.sin(aim), speed, top, side, RADIUS)
  return (cue, Ball('yellow', *places[1]), Ball('red', *places[2]))


class TestLies(BilliardsTest):
  """Tests for balls laid at the edge of touching."""

  #  Some 20 s of compute: the seeded shots at both rates, the hard
  #  ones too, on a machine that may be busy four times over.
  __time_out__ = 180.0

  def test_flush_to_cushions(self) -> None:
    """A ball laid flush to any cushion or in any corner, where the
    window's drag lays it, touches nothing, rests and stays exactly as
    it is, whichever way rounding leaves it; a shot of it alone is over
    at once."""
    recorder = Recorder(MOTION, 250.0)
    for place in FLUSH.values():
      ball = Ball('red', *place)
      self.assertLess(abs(givenBy(ball)), 1e-9)
      self.assertFalse(MOTION.touching(ball))
      self.assertEqual(MOTION.touchesOf((ball,)), frozenset())
      self.assertTrue(recorder.resting((ball,)))
      self.assertEqual(MOTION.advanced((ball,), 5.0), (ball,))
      recording = recorder.recorded((ball,))
      self.assertLess(recording.known(), 0.1)
      self.assertEqual(recording.touches, ())

  def test_flush_bystander(self) -> None:
    """A ball lying flush to a cushion does not hold a shot open: white
    rolled into yellow, the shot is over as they rest, red left as it
    lay, and it comes out as with red lying free, to the last digit."""
    recorder = Recorder(MOTION, 250.0)
    white = Ball('white', 500.0, 1400.0, (1.0, 0.0, 0.0, 0.0), 250.0, 0.0,
                 0.0, 250.0 / RADIUS, 0.0)
    yellow = Ball('yellow', 600.0, 1400.5)
    free = recorder.recorded((white, yellow, Ball('red', 700.0, 2500.0)))
    self.assertEqual(free.touchesOf(), (Touch('ball', 'white', 'yellow'),))
    self.assertLess(free.known(), 10.0)
    for name in ('right', 'right foot', 'right head', 'left', 'head'):
      lying = Ball('red', *FLUSH[name])
      both = recorder.recorded((white, yellow, lying))
      self.assertEqual(both.known(), free.known())
      self.assertEqual(both.touches, free.touches)
      self.assertEqual(both.last(), (*free.last()[:2], lying))

  def test_flush_to_each_other(self) -> None:
    """Balls laid flush to each other, any way round, two or three in
    a line, in a corner too, press nothing by rounding, whichever way
    it falls and however the distance is summed: they rest, a shot of
    them is over at once, and to the kernel too they touch nothing: it
    steps another ball through its hit, they lying with it, and leaves
    them as they lay, no contact logged."""
    rng = random.Random(5)
    recorder = Recorder(MOTION, 250.0)
    lies, pressed, summed = [], [], []
    for _ in range(300):
      x, y = rng.uniform(200.0, 1200.0), rng.uniform(200.0, 2600.0)
      angle = rng.uniform(0.0, 2.0 * math.pi)
      dx, dy = (2.0 * RADIUS * math.cos(angle),
                2.0 * RADIUS * math.sin(angle))
      pair = (Ball('yellow', x, y), Ball('red', x + dx, y + dy))
      lies.append(pair)
      if MOTION.pressedOf(*pair) > 0.0:
        pressed.append(pair)
      dx, dy = pair[1].x - pair[0].x, pair[1].y - pair[0].y
      if 2.0 * RADIUS - math.sqrt(dx * dx + dy * dy) > 0.0:
        summed.append(pair)
    self.assertGreater(len(pressed), 5)
    self.assertGreater(len(summed), 5)
    for angle in (0.0, 0.5, 1.0, 2.0, 2.5):
      dx, dy = (2.0 * RADIUS * math.cos(angle),
                2.0 * RADIUS * math.sin(angle))
      lies.append((Ball('white', 600.0, 1000.0),
                   Ball('yellow', 600.0 + dx, 1000.0 + dy),
                   Ball('red', 600.0 + 2.0 * dx, 1000.0 + 2.0 * dy)))
    lies.append((Ball('white', *FLUSH['right head']),
                 Ball('red', WIDTH - REACH, LENGTH - REACH - 2.0 * RADIUS),
                 Ball('yellow', WIDTH - REACH - 2.0 * RADIUS,
                      LENGTH - REACH)))
    for balls in lies:
      self.assertFalse(MOTION.inContact(balls))
      self.assertTrue(recorder.resting(balls))
    for balls in pressed[:3] + summed[:3] + lies[-6:]:
      recording = recorder.recorded(balls)
      self.assertLess(recording.known(), 0.1)
      self.assertEqual(recording.last(), balls)
    struck = Ball('white', REACH, 2700.0, (1.0, 0.0, 0.0, 0.0), -500.0,
                  0.0, 0.0, -500.0 / RADIUS, 0.0)
    for pair in pressed[:3] + summed[:6]:
      hits, log = MOTION.hitsOf((struck, *pair)), []
      self.assertEqual(hits.asleep, {})
      self.assertGreater(hits._compiledRun([0, 1, 2], 0.0, 1.0, True, log),
                         100)
      self.assertTrue(hits.over)
      self.assertEqual(log, [])
      self.assertGreater(hits.balls()[0].vx, 0.0)
      self.assertEqual(hits.balls()[1:], pair)

  def test_along_the_cushion(self) -> None:
    """A cue ball lying flush to a cushion, struck along it with draw
    and side that curve it in, presses the cushion from the start: the
    cushion is the first thing it touches, at once, and it rides it,
    never sinking into it to be thrown out."""
    left = Touch('cushion', 'white', 'left')
    for speed, top, side, y in ((3000.0, -0.3, 0.3, 400.0),
                                (1500.0, -0.4, 0.4, 700.0)):
      white = Cue().sent(Ball('white', REACH, y), 0.0, 1.0, speed, top,
                         side, RADIUS)
      balls = (white, Ball('yellow', 1000.0, 2500.0),
               Ball('red', 1000.0, 300.0))
      self.assertFalse(MOTION.touching(white))
      recording = Recorder(MOTION, 1000.0).recorded(balls)
      when, touch = recording.touches[0]
      self.assertEqual(touch, left)
      self.assertLess(when, 0.01)
      first = recording.placesOf(0, 1000)[:, 0, :]
      self.assertGreater(float(first[:, 0].min()), REACH - 0.1)
      speeds = statesOf(recording)[:1000, 0, 6]
      self.assertLess(float(numpy.abs(numpy.diff(speeds)).max()), 50.0)
      self.assertLess(recording.known(), 30.0)
      self.assertGreater(insideBy(recording), REACH - 12.0)

  def test_struck_along_the_cushion(self) -> None:
    """A cue ball lying flush to a cushion and struck exactly along it,
    with side only or with none, is on the cloth: what rounding leaves
    of its speed across, into the cushion or out of it, is no moving
    in, where it once held the ball in contact, never pressing, rolling
    with no rolling resistance until the shot was cut at its limit. It
    comes to rest as the ball without the residue does, the same
    contacts logged, none; so does one given a residue by hand, of
    rounding's size; one truly creeping in, just under the hair that
    counts as closing, rests as soon, the cushion logged once as it
    comes to press; at either long cushion and at a short one, the
    same at 250 and 1000 samples a second."""
    others = (Ball('yellow', 700.0, 2600.0), Ball('red', 700.0, 200.0))
    slow = Recorder(MOTION, 250.0)
    left = Touch('cushion', 'white', 'left')
    for side in (0.3, -0.3):
      sent = Cue().sent(Ball('white', REACH, 1400.0), 0.0, -1.0, 500.0,
                        0.0, side, RADIUS)
      self.assertLess(abs(sent.vx), 1e-12)
      clean = slow.recorded((without(sent, 0.0, sent.vy), *others))
      self.assertLess(clean.known(), 10.0)
      self.assertEqual(clean.touches, ())
      for into in (sent.vx, -1e-15, 1e-15, -1e-12, -5e-7):
        ball = without(sent, into, sent.vy)
        self.assertFalse(MOTION.touching(ball), into)
        recording = slow.recorded((ball, *others))
        self.assertLess(recording.known(), 10.0, into)
        self.assertFalse(MOTION.inContact(recording.last()), into)
        off = abs(recording.last()[0].y - clean.last()[0].y)
        crept = into == -5e-7
        self.assertLess(off, 10.0 if crept else 1e-6, into)
        self.assertEqual(recording.touchesOf(), (left,) if crept else (),
                         into)
    middle = (Ball('yellow', 700.0, 2000.0), Ball('red', 900.0, 2400.0))
    along = Cue().sent(Ball('white', REACH, 700.0), math.cos(0.5 * math.pi),
                       1.0, 3000.0, 0.0, 0.0, RADIUS)
    right = Cue().sent(Ball('white', WIDTH - REACH, 700.0), 0.0, 1.0,
                       1000.0, 0.0, 0.0, RADIUS)
    foot = Cue().sent(Ball('white', 300.0, REACH), 1.0, 0.0, 2000.0, 0.0,
                      0.0, RADIUS)
    shots = ((along, *middle), (without(along, -3.6e-18, along.vy), *middle),
             (right, *middle), (without(right, 1e-15, right.vy), *middle),
             (without(foot, foot.vx, -1e-15), *middle))
    for balls in shots:
      self.assertFalse(MOTION.inContact(balls))
      recording = slow.recorded(balls)
      self.assertLess(recording.known(), 15.0)
      self.assertFalse(MOTION.inContact(recording.last()))
      self.assertTrue(slow.resting(recording.last()))
      fast = Recorder(MOTION, 1000.0).recorded(balls)
      self.assertEqual(recording.last(), fast.last())
      self.assertEqual(recording.touchesOf(), fast.touchesOf())

  def test_mirror_shots(self) -> None:
    """No contact is logged that rounding alone decides. A cue ball
    flush to the left cushion sent exactly along it at 2 m/s, side
    only: with the side one way rounding leaves it a speed of 1e-14
    mm/s into the cushion, the other way out of it; neither logs the
    cushion as the shot begins, a cushion never pressed, and each logs
    what the same ball without that residue does. And a cue ball frozen
    to another, struck exactly square to the line between them: the
    residue's sign, into the ball or off it, decides nothing; no ball
    is logged as met, whichever way the side and the aim."""
    others = (Ball('yellow', 700.0, 2600.0), Ball('red', 700.0, 200.0))
    recorder = Recorder(MOTION, 250.0)
    left = Touch('cushion', 'white', 'left')
    for along in (-1.0, 1.0):
      for side in (0.3, -0.3):
        sent = Cue().sent(Ball('white', REACH, 1400.0), 0.0, along, 2000.0,
                          0.0, side, RADIUS)
        clean = recorder.recorded((without(sent, 0.0, sent.vy), *others))
        for into in (sent.vx, -7.1e-15, 7.1e-15):
          balls = (without(sent, into, sent.vy), *others)
          self.assertEqual(MOTION.touchesOf(balls), frozenset())
          recording = recorder.recorded(balls)
          self.assertTrue(all(when > 0.5 for when, _ in recording.touches))
          self.assertEqual(recording.touchesOf(), clean.touchesOf())
          self.assertLess(recording.known(), 20.0)
        pressed = [when for when, touch in clean.touches if touch == left]
        self.assertTrue(all(when > 0.5 for when in pressed))
    yellow = Ball('yellow', 600.0 + 2.0 * RADIUS, 1400.0)
    red = Ball('red', 300.0, 300.0)
    logged = []
    for along in (-1.0, 1.0):
      for side in (0.3, -0.3):
        sent = Cue().sent(Ball('white', 600.0, 1400.0), 0.0, along, 500.0,
                          0.0, side, RADIUS)
        for across in (sent.vx, -1.8e-15, 1.8e-15):
          white = without(sent, across, sent.vy)
          self.assertFalse(MOTION.meeting(white, yellow))
          recording = recorder.recorded((white, yellow, red))
          self.assertEqual(recording.last()[1], yellow)
          logged.append(recording.touchesOf())
    self.assertEqual(set(logged), {()})

  def test_flush_corner_strokes(self) -> None:
    """The cue ball dragged flush into a corner, where the window's
    drag lays it, and stroked down the table as the camera faces when
    the sandbox opens, a hair off square, softly and firmly: it comes
    to rest in good time, within a few mm of the same stroke with the
    ball laid a thousandth of a mm clear of both cushions, where it
    once crept along the cushion until the shot was cut."""
    recorder = Recorder(MOTION, 250.0)
    others = (Ball('yellow', 500.0, 1700.0), Ball('red', 900.0, 2300.0))
    for name in ('left foot', 'right foot', 'left head', 'right head'):
      x, y = FLUSH[name]
      inX = 1e-3 if x < 0.5 * WIDTH else -1e-3
      inY = 1e-3 if y < 0.5 * LENGTH else -1e-3
      for speed in (495.63, 2398.89):
        ends = []
        for place in ((x, y), (x + inX, y + inY)):
          white = Cue().sent(Ball('white', *place), *FACING, speed, 0.0,
                             0.0, RADIUS)
          recording = recorder.recorded((white, *others))
          self.assertLess(recording.known(), 30.0, (name, speed))
          self.assertTrue(recorder.resting(recording.last()))
          ends.append(recording.last()[0])
        self.assertLess(math.hypot(ends[0].x - ends[1].x,
                                   ends[0].y - ends[1].y), 5.0,
                        (name, speed))

  def test_creeping_in_is_logged(self) -> None:
    """A ball rolling along the cushion it lies flush to, closing on it
    more slowly than counts as moving in, is the cloth's; as its roll
    ends it has crept in to press, and that contact is logged there,
    once, whatever ended the glide, where a glide ending on a phase's
    end once logged nothing and the steps through the hit took the
    contact as counted. So is yellow's on the right cushion, in a
    corner with white frozen to it and struck off: nudged a hair, the
    felt's push back as its roll ends sends it a micrometre into the
    cushion, in the first ten thousandth of a second."""
    left = Touch('cushion', 'white', 'left')
    others = (Ball('yellow', 700.0, 2600.0), Ball('red', 700.0, 200.0))
    for into in (1e-7, 1e-8):
      ball = Ball('white', REACH, 1400.0, STILL, -into, -300.0,
                  300.0 / RADIUS, -into / RADIUS, 0.0)
      self.assertFalse(MOTION.touching(ball))
      lasts = MOTION.cloth.phaseTime(ball, 'rolling', RADIUS)
      glide = MOTION.glided((ball, *others), 60.0)
      self.assertEqual(glide.span, lasts)
      self.assertEqual(glide.touches, (left,))
      self.assertTrue(MOTION.touching(glide.after[0]))
      self.assertLess(REACH - glide.after[0].x, 0.5e-6)
      recording = Recorder(MOTION, 250.0).recorded((ball, *others))
      self.assertLess(recording.known(), 10.0)
      self.assertEqual(recording.touchesOf(), (left,))
      self.assertAlmostEqual(recording.touches[0][0], lasts, 9)
      self.assertEqual(MOTION.played((ball, *others), recording.known()),
                       (recording.last(), recording.touchesOf()))
    white = Ball('white', WIDTH - REACH, LENGTH - REACH, STILL,
                 -259.07836137922607, -0.04521770472649411,
                 -0.010114192619446443, -1.5051862060994197,
                 1.2435768222979176)
    balls = (white, Ball('yellow', WIDTH - REACH,
                         LENGTH - REACH - 2.0 * RADIUS),
             Ball('red', 1050.0, 1400.0))
    right = Touch('cushion', 'yellow', 'right')
    ends = []
    for rate in (250.0, 1000.0):
      recording = Recorder(MOTION, rate).recorded(balls)
      early = [touch for when, touch in recording.touches if when < 0.01]
      self.assertIn(right, early)
      self.assertEqual(early[0], Touch('ball', 'white', 'yellow'))
      ends.append((recording.last(), recording.touchesOf()))
    self.assertEqual(ends[0], ends[1])

  def test_line_follow(self) -> None:
    """White with follow full on red, the third ball a mm behind red:
    white pushes on into red again and again, ever more softly, and is
    not lost between two pushes; the shot ends in good time, no ball
    faster than white was sent, all on the cloth, the same at 250 and
    1000 samples a second and as played at once."""
    red, yellow = Ball('red', 700.0, 1000.0), Ball('yellow', 700.0, 937.5)
    white = Cue().sent(Ball('white', 700.0, 1311.5), 0.0, -1.0, 2500.0,
                       0.6, 0.0, RADIUS)
    balls = (white, yellow, red)
    slow = Recorder(MOTION, 250.0).recorded(balls)
    fast = Recorder(MOTION, 1000.0).recorded(balls)
    for recording in (slow, fast):
      self.assertLess(recording.known(), 20.0)
      self.assertLess(fastestOf(recording), 2800.0)
      self.assertGreater(insideBy(recording), REACH - 12.0)
    self.assertEqual(slow.last(), fast.last())
    self.assertEqual(slow.touchesOf(), fast.touchesOf())
    after, touches = MOTION.played(balls, fast.known())
    self.assertEqual(after, fast.last())
    self.assertEqual(touches, fast.touchesOf())
    for i in range(3):
      for j in range(i + 1, 3):
        self.assertLess(MOTION.pressedOf(after[i], after[j]), 1e-9)

  def test_seeded_shots(self) -> None:
    """Shots laid and struck from a seed alone, at the cushions, off
    frozen balls, down a line of three and anywhere: each ends in good
    time, every ball on the cloth and none faster than the cue ball was
    sent, its contacts in order, no glide leaving a ball sunk into a
    cushion or a ball, and the same at 250 and 1000 samples a second."""
    plain, deepest = Motion.glided, [0.0]

    def watched(motion: Motion, balls: tuple, most: float) -> object:
      """'Motion.glided', keeping how deep it leaves any ball in a
      cushion or in another ball."""
      glide = plain(motion, balls, most)
      after = glide.after
      for k, ball in enumerate(after):
        deepest[0] = max(deepest[0], givenBy(ball))
        for other in after[k + 1:]:
          deepest[0] = max(deepest[0], motion.pressedOf(ball, other))
      return glide

    Motion.glided = watched
    self.addCleanup(setattr, Motion, 'glided', plain)
    for seed in SEEDS:
      balls = laidFrom(seed)
      sent = math.hypot(balls[0].vx, balls[0].vy)
      slow = Recorder(MOTION, 250.0).recorded(balls)
      self.assertLess(slow.known(), 30.0, seed)
      self.assertGreater(insideBy(slow), 0.0, seed)
      self.assertLess(fastestOf(slow), 1.2 * sent + 1.0, seed)
      times = [when for when, _ in slow.touches]
      self.assertEqual(times, sorted(times), seed)
      self.assertFalse(MOTION.inContact(slow.last()), seed)
      if seed % 3 == 0:
        fast = Recorder(MOTION, 1000.0).recorded(balls)
        self.assertEqual(slow.last(), fast.last(), seed)
        self.assertEqual(slow.touchesOf(), fast.touchesOf(), seed)
    self.assertLess(deepest[0], 1e-5)
