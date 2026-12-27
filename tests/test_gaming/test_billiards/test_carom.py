"""
TestCarom covers balls meeting, through 'Motion' and 'Carom', as the
user, who plays, taught it: struck full without spin, a ball stops and
hands the other nearly all its speed, momentum kept; rolling, it leaves
the other by the 30 degree rule, 27 to 34 degrees from a quarter to a
three-quarter ball hit; only a share of its spin passes on, turned the
other way, as gears, the more the slower the hit; its top spin is the
other's draw; the meeting is found exactly; and three balls struck hard
never press deep into each other, their energy never rising, and come
to rest. Through a hit, a ball rolling far away moves on exactly as the
cloth has it, asleep, and the hits run in pieces come out as run at
once, to the last digit; the compiled kernel steps a run of hits as the
plain Python does, the same sums, to the last digit: a hard ball near
square into a cushion, a corner, a ball squeezed between a ball and a
cushion, a ball leaving slowly and balls meeting at a cut with spin
too, and whole shots played both ways, those too in which a ball lies
still by while another rolls and a third rides a cushion, where the
two once put the still one to sleep differently; it counts as touching
what the plain Python does, within the same hairs, either side of the
hair that counts as moving in; it never drops a contact beginning for
want of room. A ball lying still that cannot sleep, flush to a cushion
or a hair from another ball, stays with the kernel, and one spinning
in place at a cushion sleeps: neither sends the steps of another
ball's hits through plain Python, nor changes them; and while a ball
that moves must be stepped in plain Python, the kernel is not launched
to no end. Two balls a hair apart and parting are seen coming back when
their slides turn them round; and a roll ending a hair after the balls
are cut off ends as when they are played at once. Should a glide ever
leave a moving ball sunk into another, a contact missed, it raises. When
two balls meet is asked of numpy the short way, and not at all where
their size alone tells they never do: over a thousand such questions
of real shots, and balls all but grazing each other, the same float
comes out as asked the long way, or none where that finds none.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
import random

import numpy

from worQt.gaming.billiards import STILL, Ball, Carom, Cloth, Cue, Hits
from worQt.gaming.billiards import Motion, Recorder, Recording
from worQt.gaming.billiards import _motion
from worQt.gaming.billiards._motion import Touch

from . import BilliardsTest, aroundContact, ballAt, firstBreak, rolledOn

MOTION = Motion()
RADIUS = MOTION.table.radius
#  The same, on a felt giving nothing back as a ball stops, so energy can
#  only fall.
DEAD = Motion(MOTION.table, Cloth(*MOTION.cloth[:4], 0.0), MOTION.cushion,
              MOTION.carom)


def struck(speed: float, roll: float, side: float,
           offset: float) -> tuple:
  """White, half a mm short of red, moving straight down the table at
  'speed', its spin rolling it at 'roll' and 'side' about the vertical;
  'offset' across from red's middle; red still."""
  apart = math.sqrt((2.0 * RADIUS) ** 2 - offset * offset) + 0.5
  white = ballAt('white', 710.0 + offset, 900.0 + apart, 0.0, -speed,
                 roll / RADIUS, 0.0, side)
  red = ballAt('red', 710.0, 900.0, 0.0, 0.0, 0.0, 0.0, 0.0)
  return white, red


def runner() -> Ball:
  """White rolling at 3 m/s from near the foot's left corner, 40
  degrees off the foot cushion: five cushions before it rests, far from
  where the tests lay the other balls."""
  angle = math.radians(40.0)
  vx, vy = 3000.0 * math.cos(angle), 3000.0 * math.sin(angle)
  return Ball('white', 300.0, 300.0, STILL, vx, vy, -vy / RADIUS,
              vx / RADIUS, 0.0)


def edgePair() -> tuple[Ball, Ball]:
  """Two balls lying still, pressed together a hair past what counts
  as pressing ('_PRESS') as the root of the squares added has the
  distance between them, a hair short of it as 'math.hypot' has it:
  found from a seed, a place where the two ways of summing would
  disagree on whether they touch."""
  rng, press = random.Random(1), _motion._PRESS
  while True:
    angle = rng.uniform(0.1, 1.4)
    x = 64.0 + (2.0 * RADIUS - 0.999 * press) * math.cos(angle)
    y = 64.0 + (2.0 * RADIUS - 0.999 * press) * math.sin(angle)
    for _ in range(1000):
      dx, dy = x - 64.0, y - 64.0
      rooted = 2.0 * RADIUS - math.sqrt(dx * dx + dy * dy)
      other = 2.0 * RADIUS - math.hypot(dx, dy)
      if rooted > press >= other:
        return Ball('yellow', 64.0, 64.0), Ball('red', x, y)
      if min(rooted, other) > press:
        break
      x = math.nextafter(x, 0.0)


def rootAtLength(coefficients: list, span: float) -> float | None:
  """The first time in nought to 'span' the polynomial of 'coefficients'
  falls to nought, asked of numpy the long way, 'numpy.roots' and
  'numpy.polyval' whole, and always: the reference
  '_motion._firstQuarticRoot' is held to."""
  values = [float(c) for c in coefficients]
  scale = max(abs(c) for c in values)
  while values and abs(values[0]) <= 1e-15 * scale:
    values.pop(0)
  if len(values) < 2:
    return None
  slopes = numpy.polyder(values)
  found = []
  for root in numpy.roots(values):
    if abs(root.imag) > 1e-6 * (1.0 + abs(root.real)):
      continue
    time = float(root.real)
    for _ in range(3):
      slope = float(numpy.polyval(slopes, time))
      if slope == 0.0:
        break
      time -= float(numpy.polyval(values, time)) / slope
    if 0.0 < time <= span and float(numpy.polyval(slopes, time)) <= 0.0:
      found.append(time)
  return min(found) if found else None


def quarticsAsked(count: int) -> list:
  """The quartics asked for a root, 'count' of them at the least, as
  shots are played one after another from a seed: 0.5 to 7 m/s, balls
  anywhere on the table, spun any way, a third of them with two balls
  frozen together; each its coefficients and its span."""
  asked, root = [], _motion._firstQuarticRoot
  rng = random.Random(7)

  def kept(coefficients: list, span: float) -> float | None:
    """'_firstQuarticRoot', what it is asked kept."""
    asked.append((list(coefficients), span))
    return root(coefficients, span)

  _motion._firstQuarticRoot = kept
  try:
    while len(asked) < count:
      speed, way = rng.uniform(500.0, 7000.0), rng.uniform(-3.1, 3.1)
      x, y = rng.uniform(100.0, 1300.0), rng.uniform(300.0, 2500.0)
      apart = 2.0 * RADIUS if rng.random() < 0.3 else 150.0
      MOTION.played((
        Ball('white', 710.0, 120.0, STILL, speed * math.cos(way),
             speed * math.sin(way),
             *(rng.uniform(-150.0, 150.0) for _ in range(3))),
        Ball('yellow', x, y),
        Ball('red', x + apart * math.cos(way), y + apart * math.sin(way))),
                    6.0)
  finally:
    _motion._firstQuarticRoot = root
  return asked


def tallied(balls: tuple[Ball, ...]) -> tuple[Recording, dict]:
  """The shot of 'balls' recorded at 250 samples a second, and how its
  steps through hits were taken: the 'launches' of the compiled kernel,
  those of them 'idle', taking no step, the steps the kernel took,
  'compiled', and the steps taken in plain Python, 'plain'."""
  launch, among = Hits._compiledRun, Motion._touchesAmong
  tally = dict.fromkeys(('launches', 'idle', 'compiled', 'plain'), 0)

  def launched(hits: Hits, *args: object) -> int:
    """'Hits._compiledRun', counted."""
    steps = launch(hits, *args)
    tally['launches'] += 1
    tally['compiled'] += steps
    tally['idle'] += 0 if steps else 1
    return steps

  def stepped(motion: Motion, *args: object) -> tuple:
    """'Motion._touchesAmong', called once a plain step, counted."""
    tally['plain'] += 1
    return among(motion, *args)

  Hits._compiledRun, Motion._touchesAmong = launched, stepped
  try:
    recording = Recorder(MOTION, 250.0).recorded(balls)
  finally:
    Hits._compiledRun, Motion._touchesAmong = launch, among
  return recording, tally


class TestCarom(BilliardsTest):
  """Tests for balls meeting."""

  __time_out__ = 120.0

  def test_full_stun(self) -> None:
    """Struck full without spin, white keeps (1 - e) / 2 of its speed and
    red takes (1 + e) / 2, momentum kept."""
    before, after = aroundContact(MOTION, struck(1000.0, 0.0, 0.0, 0.0),
                                  0.05)
    came = before[0].vy
    lively = Carom().liveliness
    self.assertAlmostEqual(after[0].vy / came, 0.5 * (1.0 - lively), 2)
    self.assertAlmostEqual(after[1].vy / came, 0.5 * (1.0 + lively), 2)
    kept = (after[0].vy + after[1].vy) / came
    self.assertAlmostEqual(kept, 1.0, 2)
    self.assertAlmostEqual(after[1].vx, 0.0, 6)

  def test_thirty_degrees(self) -> None:
    """Rolling, white leaves red by the 30 degree rule: the angle peaks
    at 33.7 for a half ball hit, 27.3 and 27.6 for a quarter and three
    quarters."""
    for share, wanted in ((1.5, 27.3), (1.0, 33.7), (0.5, 27.6)):
      balls = struck(1000.0, 1000.0, 0.0, share * RADIUS)
      _, after = aroundContact(MOTION, balls, 0.05)
      rolled = rolledOn(MOTION, after)
      white = rolled[0]
      angle = math.degrees(math.atan2(abs(white.vx), abs(white.vy)))
      self.assertLess(abs(angle - wanted), 1.5)

  def test_gears(self) -> None:
    """Side spin on white hands red side spin the other way, a small
    share, the more the slower the hit; white's top spin is red's
    draw."""
    shares = []
    for speed in (500.0, 2000.0):
      side = 2.0 * speed / RADIUS
      before, after = aroundContact(MOTION, struck(speed, 0.0, side, 0.0),
                                    0.05)
      self.assertLess(after[1].wz * before[0].wz, 0.0)
      shares.append(abs(after[1].wz / before[0].wz))
    self.assertLess(shares[0], 0.1)
    self.assertGreater(shares[0], shares[1])
    _, after = aroundContact(MOTION, struck(1000.0, 1000.0, 0.0, 0.0),
                             0.05)
    self.assertLess(after[1].vy, 0.0)
    self.assertLess(after[1].wx, 0.0)

  def test_meet_time(self) -> None:
    """The moment two balls meet is found exactly: moved on so long,
    they just touch."""
    white = ballAt('white', 730.0, 1100.0, 0.0, -800.0, 800.0 / RADIUS,
                   0.0, 0.0)
    red = ballAt('red', 710.0, 900.0, 0.0, 0.0, 0.0, 0.0, 0.0)
    time = MOTION.meetTime(white, red, 10.0)
    phase = MOTION.cloth.phaseOf(white, RADIUS)
    moved = MOTION.cloth.moved(white, phase, time, RADIUS)
    self.assertAlmostEqual(MOTION.pressedOf(moved, red), 0.0, 6)

  def test_roots_asked_short(self) -> None:
    """When two balls meet, asked the short way and only where their
    size does not tell it already, is the very float the long way finds,
    or none where that finds none: over a thousand quartics as shots ask
    them, most of them without a root; balls passing each other by a
    hair, or not quite, down to a tenth of a millionth of a mm; a ball
    sent off along one it lies frozen to, 1 to 12 m/s, for spans long
    and short, where the two roots lie off the real line by less than
    makes them count as none; and one whose last value is nought."""
    asked = quarticsAsked(1000)
    found = 0
    for coefficients, span in asked:
      wanted = rootAtLength(coefficients, span)
      self.assertEqual(_motion._firstQuarticRoot(coefficients, span),
                       wanted)
      found += 0 if wanted is None else 1
    self.assertGreater(found, 10)
    self.assertLess(found, len(asked) // 2)
    told = sum(1 for one in asked if _motion._rootless(*one))
    self.assertGreater(told, len(asked) // 2)
    reach, near = 2.0 * RADIUS, []
    for speed in (100.0, 1500.0, 6000.0, 12000.0):
      for off in (-1e-3, -1e-7, 0.0, 1e-9, 1e-7, 2e-6, 1e-4, 0.01):
        for slow in (0.0, 70.0, 2093.0):
          for ahead in (0.0, 0.5, 300.0):
            aside = reach + off
            gap = ahead * ahead + aside * aside - reach * reach
            near.append([0.25 * slow * slow, -slow * speed,
                         speed * speed - ahead * slow, -2.0 * speed * ahead,
                         _motion._watched(gap, reach)])
    near.append([1.0, -3.0, 2.0, -1.0, 0.0])
    near.append([0.0, 0.0, 0.0, 0.0, 5.0])
    for coefficients in near:
      for span in (1e-5, 1e-3, 0.1, 2.0, 60.0, math.inf):
        self.assertEqual(_motion._firstQuarticRoot(coefficients, span),
                         rootAtLength(coefficients, span),
                         (coefficients, span))

  def test_rally(self) -> None:
    """Three balls, white struck hard into the others: they never press
    deep into each other, their energy never rises, on a felt giving
    nothing back, and they come to rest on the table."""
    white = ballAt('white', 892.5, 2130.0, -300.0, -2500.0,
                   2500.0 / RADIUS, -300.0 / RADIUS, 30.0)
    yellow = ballAt('yellow', 710.0, 2130.0, 0.0, 0.0, 0.0, 0.0, 0.0)
    red = ballAt('red', 710.0, 710.0, 0.0, 0.0, 0.0, 0.0, 0.0)
    balls = (white, yellow, red)
    last = DEAD.energyOf(balls)
    for _ in range(1500):
      balls = DEAD.advanced(balls, 0.01)
      energy = DEAD.energyOf(balls)
      self.assertLessEqual(energy, last + 1e-9)
      last = energy
      for i in range(3):
        for j in range(i + 1, 3):
          self.assertLess(MOTION.pressedOf(balls[i], balls[j]), 0.5)
    for ball in balls:
      self.assertEqual(MOTION.cloth.phaseOf(ball, RADIUS), 'still')
      self.assertGreater(ball.x, 0.0)
      self.assertLess(ball.x, MOTION.table.width)

  def test_hits(self) -> None:
    """Through a ball's hit on a cushion, a ball rolling far away moves
    on exactly as the cloth has it; the hits run in pieces, as a
    recorder samples them, come out as run at once, to the last
    digit."""
    reach = MOTION.reach()
    hitting = Ball('white', reach, 700.0, STILL, -800.0, 0.0, 0.0,
                   -800.0 / RADIUS, 0.0)
    far = Ball('red', 710.0, 2000.0, STILL, 0.0, 500.0, -500.0 / RADIUS,
               0.0, 0.0)
    balls = (hitting, far)
    self.assertTrue(MOTION.inContact(balls))
    after, used, _ = MOTION.collided(balls, 1.0, True)
    self.assertGreater(used, 0.001)
    self.assertGreater(after[0].vx, 0.0)
    self.assertEqual(after[1], MOTION.cloth.advanced(far, used, RADIUS))
    hits = MOTION.hitsOf(balls)
    pieces = 0
    last = balls
    while not hits.over:
      last = hits.run(0.0005, True)[0]
      pieces += 1
    self.assertGreater(pieces, 3)
    self.assertEqual(last, after)

  def test_compiled_agrees(self) -> None:
    """The compiled kernel ('Hits', compiled) steps a ball's hit on a
    cushion and on another ball as the plain Python does, the same
    sums, so to the last digit, places, speeds, spins and turns, the
    time and the contacts logged: so too a hard ball near square into
    a cushion, squared, a ball into a corner, a ball squeezed between a
    ball and a cushion, a ball rolling back, settling, nudged off a
    cushion more slowly than the felt's push, still settling after,
    and balls meeting at a cut, with spin, any way across the table,
    where the distance between them is no round number. They agree on
    who touches, too, at the very edge of pressing, where the distance
    summed another way would say otherwise."""
    reach = MOTION.reach()
    hitting = Ball('white', reach, 700.0, STILL, -800.0, 300.0, 0.0,
                   -800.0 / RADIUS, 20.0)
    other = Ball('red', 500.0, 1000.0, STILL, 900.0, 0.0, 0.0,
                 900.0 / RADIUS, 0.0)
    target = Ball('yellow', 500.0 + 2.0 * RADIUS + 1e-7, 1000.0)
    near = math.radians(6.0)
    hard = Ball('white', reach, 700.0, STILL, -6000.0 * math.cos(near),
                6000.0 * math.sin(near), -6000.0 * math.sin(near) / RADIUS,
                -6000.0 * math.cos(near) / RADIUS, 0.0)
    corner = Ball('white', reach, reach + 0.3, STILL, -700.0, -900.0,
                  900.0 / RADIUS, -700.0 / RADIUS, 15.0)
    pusher = Ball('white', reach + 0.1 + 2.0 * RADIUS * math.cos(0.05),
                  700.0 + 2.0 * RADIUS * math.sin(0.05), STILL, -1500.0,
                  100.0, 0.0, -1500.0 / RADIUS, 30.0)
    squeezed = Ball('red', reach + 0.1, 700.0)
    nudged = Ball('white', reach, 700.0, STILL, -10.0, 0.0, 0.0,
                  -10.0 / RADIUS, 0.0, True)
    states = [(hitting,), (other, target), (hard,), (corner,),
              (pusher, squeezed), (nudged,)]
    for cut, way, speed in ((0.5, 0.7, 1500.0), (-0.3, 2.9, 600.0),
                            (0.8, 4.4, 3000.0), (0.1, 5.6, 2200.0)):
      ux, uy = math.cos(way), math.sin(way)
      back = 2.0 * RADIUS * math.sqrt(1.0 - cut * cut)
      across = 2.0 * RADIUS * cut
      states.append((Ball('white', 700.0 - ux * back - uy * across,
                          1400.0 - uy * back + ux * across, STILL,
                          ux * speed, uy * speed, 25.0, -35.0, 40.0),
                     Ball('red', 700.0, 1400.0)))
    for balls in states:
      self.assertTrue(MOTION.inContact(balls))
      fast = Hits(MOTION, balls, True).run(1.0, True)
      slow = Hits(MOTION, balls, False).run(1.0, True)
      self.assertGreater(fast[1], 1e-4)
      self.assertEqual(fast, slow)
    squeeze = Hits(MOTION, (pusher, squeezed), True).run(1.0, True)[2]
    self.assertIn(Touch('cushion', 'red', 'left'), squeeze)
    edge = edgePair()
    self.assertNotEqual(
      math.hypot(edge[1].x - edge[0].x, edge[1].y - edge[0].y),
      2.0 * RADIUS - MOTION.pressedOf(*edge))
    self.assertTrue(MOTION.inContact(edge))
    fast = Hits(MOTION, edge, True).run(1.0, True)
    self.assertGreater(fast[1], 0.0)
    self.assertNotEqual(fast[0][0].vx, 0.0)
    self.assertEqual(fast, Hits(MOTION, edge, False).run(1.0, True))
    after = Hits(MOTION, (nudged,), True).run(1.0, True)[0][0]
    self.assertTrue(after.settling)
    self.assertGreater(after.vx, 0.0)
    after = Hits(MOTION, (hard,), True).run(1.0, True)[0][0]
    self.assertFalse(after.settling)
    self.assertGreater(after.vx, 3000.0)

  def test_shots_both_ways(self) -> None:
    """Whole shots, played with the steps through hits compiled and
    in plain Python, end the same to the last digit, their contacts the
    same: the user's first break, a cut with side into a ball before a
    cushion, and a cue ball riding the cushion it lies flush to. So
    too with a ball lying still by while another moves: the kernel
    carries a wholly still ball awake, and the plain step leaves it as
    it lies too, where it once put it to sleep, bounding the rolling
    ball's sleep otherwise and cutting its way over the cloth into
    other pieces: the riding ball with one rolling and one still 50 mm
    from it; and a shot as hard as they come, the cue ball on a cushion
    as a still ball's sleep ends."""
    cue = Cue()
    riding = cue.sent(Ball('white', MOTION.reach(), 400.0), 0.0, 1.0,
                      3000.0, -0.3, 0.3, RADIUS)
    hard = cue.sent(Ball('white', 1270.7655606988599, 1217.2236388508059),
                    0.1250996495387666, -0.9921441819036575,
                    9006.569437524175, 0.27582139893805224,
                    0.28005389293448796, RADIUS)
    shots = ((firstBreak(), 2.5),
             ((*struck(2500.0, 1800.0, 45.0, 0.7 * RADIUS),
               Ball('yellow', 760.0, 100.0)), 2.5),
             ((riding, Ball('yellow', 1000.0, 2400.0),
               Ball('red', 1000.0, 300.0)), 2.5),
             ((riding, Ball('red', 800.0, 1800.0 - 2.0 * RADIUS - 50.0),
               Ball('yellow', 800.0, 1800.0, STILL, 200.0, 100.0,
                    -100.0 / RADIUS, 200.0 / RADIUS, 0.0)), 1.2),
             ((hard, Ball('yellow', 1337.9934776535738, 436.8942568433986),
               Ball('red', 1156.0746146628294, 332.2908939836495)), 2.5))
    compiled = Motion.hitsOf
    self.addCleanup(setattr, Motion, 'hitsOf', compiled)
    for balls, seconds in shots:
      Motion.hitsOf = compiled
      fast = MOTION.played(balls, seconds)
      Motion.hitsOf = lambda motion, among: Hits(motion, among, False)
      slow = MOTION.played(balls, seconds)
      self.assertGreater(len(fast[1]), 0)
      self.assertEqual(fast, slow)

  def test_still_bystanders_stay_compiled(self) -> None:
    """A ball lying still that cannot sleep, flush to a cushion where
    the window's drag lays it, or a hair from another still ball, does
    not send another ball's steps through plain Python: the kernel
    takes them all, no launch of it to no end, and the shot comes out
    as with that ball lying far off, to the last digit: a ball round
    five cushions, and the user's first break, through its meetings,
    which also comes out as played at once. So too one spinning in
    place flush to a cushion, which sleeps: the kernel takes every
    step; the other balls end a hair off only, the glide that ball's
    spin ends in being cut there."""
    yellow = Ball('yellow', 1000.0, 2400.0)
    beside = yellow.x + 2.0 * RADIUS
    free, tally = tallied((runner(), yellow, Ball('red', 1200.0, 2400.0)))
    steps = tally['compiled']
    self.assertGreater(steps, 3000)
    self.assertEqual((tally['plain'], tally['idle']), (0, 0))
    self.assertLess(tally['launches'], 40)
    for red in (Ball('red', MOTION.reach(), 2000.0),
                Ball('red', MOTION.table.width - MOTION.reach(), 2000.0),
                Ball('red', beside + 0.5, 2400.0),
                Ball('red', beside + 0.05, 2400.0),
                Ball('red', beside, 2400.0)):
      lying, tally = tallied((runner(), yellow, red))
      self.assertEqual((tally['plain'], tally['idle']), (0, 0))
      self.assertEqual(tally['compiled'], steps)
      self.assertLess(tally['launches'], 40)
      self.assertEqual(lying.touches, free.touches)
      self.assertEqual(lying.last(), (*free.last()[:2], red))
    spun = Ball('red', MOTION.reach(), 2000.0, STILL, 0.0, 0.0, 0.0, 0.0,
                40.0)
    lying, tally = tallied((runner(), yellow, spun))
    self.assertEqual((tally['plain'], tally['idle']), (0, 0))
    self.assertEqual(tally['compiled'], steps)
    self.assertLess(tally['launches'], 40)
    self.assertEqual(lying.touchesOf(), free.touchesOf())
    for ball, wanted in zip(lying.last()[:2], free.last()[:2]):
      self.assertAlmostEqual(ball.x, wanted.x, 9)
      self.assertAlmostEqual(ball.y, wanted.y, 9)
    rested = lying.last()[2]
    self.assertEqual((rested.x, rested.y, rested.wz), (spun.x, spun.y, 0.0))
    white, _, red = firstBreak()
    flush = Ball('yellow', MOTION.reach(), 1000.0)
    clear, tally = tallied((white, Ball('yellow', flush.x + 1.0, 1000.0),
                            red))
    steps = tally['compiled']
    self.assertGreater(len(clear.touches), 5)
    lying, tally = tallied((white, flush, red))
    self.assertEqual((tally['plain'], tally['idle']), (0, 0))
    self.assertEqual(tally['compiled'], steps)
    self.assertEqual(lying.touches, clear.touches)
    self.assertEqual(lying.last(),
                     (clear.last()[0], flush, clear.last()[2]))
    self.assertEqual(MOTION.played((white, flush, red), lying.known()),
                     (lying.last(), lying.touchesOf()))

  def test_no_launch_to_no_end(self) -> None:
    """While a ball that moves, touching nothing, cannot sleep, a hair
    from another, each step of a third ball's hit is taken in plain
    Python, the cloth moving that one exactly: the kernel, which would
    hand back at once, is not launched for them, and takes over as the
    ball comes to rest; and the shot is the one played at once."""
    riding = Cue().sent(Ball('white', MOTION.reach(), 400.0), 0.0, 1.0,
                        3000.0, -0.3, 0.3, RADIUS)
    creeping = Ball('yellow', 1000.0, 2400.0, STILL, 0.0, 3.0,
                    -3.0 / RADIUS, 0.0, 0.0, True)
    red = Ball('red', 1000.0 + 2.0 * RADIUS + 0.05, 2400.0)
    balls = (riding, creeping, red)
    recording, tally = tallied(balls)
    self.assertEqual(recording.touches[0][1],
                     Touch('cushion', 'white', 'left'))
    self.assertGreater(tally['plain'], 0)
    self.assertGreater(tally['compiled'], 5 * tally['plain'])
    self.assertLess(tally['idle'], 10)
    self.assertLess(tally['launches'], 400)
    self.assertEqual(MOTION.played(balls, recording.known()),
                     (recording.last(), recording.touchesOf()))

  def test_windows_agree(self) -> None:
    """The kernels count a ball as touching, as pressing, and as
    moving in, within the same hairs as the plain Python does; and
    those hairs are of a size with each other: pressing far inside
    the touch, and closing no faster than the cloth calls still, so
    slowly that a ball takes a second to cross the touch."""
    from worQt.gaming.billiards import _hits_kernels, _kegle_kernels
    from worQt.gaming.billiards._cloth import STILL_SPEED
    for kernels in (_hits_kernels, _kegle_kernels):
      self.assertEqual(float(kernels.TOUCH), _motion._TOUCH)
      self.assertEqual(float(kernels.PRESS), _motion._PRESS)
      self.assertEqual(float(kernels.CLOSING), _motion._CLOSING)
    self.assertLess(_motion._PRESS, 0.25 * _motion._TOUCH)
    self.assertEqual(_motion._CLOSING, STILL_SPEED)
    self.assertGreater(_motion._CLOSING, 1e-9)
    self.assertLessEqual(_motion._TOUCH / _motion._CLOSING, 1.0)

  def test_closing_hair(self) -> None:
    """Within the touch a ball touches only what it closes on faster
    than the hair that counts as moving in: lying flush to a cushion,
    or to another ball, and closing at half that hair it touches
    nothing, at twice it does; and both kernels say as the plain Python
    does, either side of the hair: the one stepping three-cushion's
    hits is clear at once, no step taken, or steps; keglebillard's
    likewise, on its table with the pockets."""
    from worQt.gaming.billiards import KegleMotion
    hair, reach = _motion._CLOSING, MOTION.reach()
    kegler = KegleMotion()
    still = Ball('red', 600.0 + 2.0 * RADIUS, 700.0)
    for share, touches in ((0.5, False), (2.0, True)):
      lies = ((Ball('white', reach, 700.0, STILL, -share * hair, 0.0),),
              (Ball('white', 700.0, reach, STILL, 0.0, -share * hair),),
              (Ball('white', 600.0, 700.0, STILL, share * hair, 0.0),
               still))
      for balls in lies:
        self.assertEqual(MOTION.inContact(balls), touches)
        self.assertEqual(True if MOTION.touchesOf(balls) else False,
                         touches)
        hits, log = Hits(MOTION, balls, True), []
        hits.asleep.clear()
        steps = hits._compiledRun(list(range(len(balls))), 0.0, 1e-4,
                                  True, log)
        self.assertEqual(steps > 0, touches)
        self.assertTrue(touches or hits.over)
        plain = Hits(MOTION, balls, False)
        plain.asleep.clear()
        self.assertEqual(plain.run(1e-4, True)[1] > 0.0, touches)
        self.assertTrue(touches or plain.over)
        field = kegler.fieldOf(())
        self.assertEqual(kegler.busy(balls, field), touches)
        used = kegler.hitsOf(balls, field).run(1e-12, True)[1]
        self.assertEqual(used > 0.0, touches)

  def test_parting_within_touch(self) -> None:
    """Two balls a hair apart, nearer than counts as apart, and
    parting, meet nothing; but their slides turning them round, they are
    seen coming back: the glide ends as they press together, logged,
    and they never sink into each other."""
    pair = Touch('ball', 'white', 'red')
    for gap in (0.0, 5e-7, 2e-6):
      white = Ball('white', 600.0, 1400.0, STILL, -50.0, 0.0, 0.0,
                   3000.0 / RADIUS, 0.0)
      red = Ball('red', 600.0 + 2.0 * RADIUS + gap, 1400.0, STILL, 50.0,
                 0.0, 0.0, -3000.0 / RADIUS, 0.0)
      self.assertFalse(MOTION.meeting(white, red))
      self.assertIsNotNone(MOTION.meetTime(white, red, 0.5))
      glide = MOTION.glided((white, red), 0.5)
      self.assertEqual(glide.touches, (pair,))
      self.assertTrue(MOTION.meeting(*glide.after))
      self.assertLess(abs(MOTION.pressedOf(*glide.after)), 1e-6)
      balls, log = (white, red), []
      for _ in range(200):
        balls, began = MOTION.played(balls, 0.005)
        log.extend(began)
        self.assertLess(MOTION.pressedOf(*balls), 0.5)
      self.assertEqual(log[0], pair)
    apart = (Ball('white', 600.0, 1400.0, STILL, -50.0, 0.0, 0.0,
                  -50.0 / RADIUS, 0.0),
             Ball('red', 600.0 + 2.0 * RADIUS + 5e-7, 1400.0, STILL, 50.0,
                  0.0, 0.0, 50.0 / RADIUS, 0.0))
    self.assertEqual(MOTION.glided(apart, 10.0).touches, ())

  def test_events_never_dropped(self) -> None:
    """The kernel hands back before its room for the contacts
    beginning could run out, to go on with room anew, so none is ever
    dropped: three balls pressed into a corner and each other, their
    six contacts all beginning in the first step, with room for one
    step's contacts only, come out as with room to spare."""
    deep = MOTION.reach() - 0.05
    balls = (Ball('white', deep, deep),
             Ball('red', deep, deep + 2.0 * RADIUS - 0.05),
             Ball('yellow', deep + 2.0 * RADIUS - 0.05, deep))
    self.addCleanup(setattr, _motion, '_EVENTS', _motion._EVENTS)
    ends = []
    for room in (_motion._EVENTS, 1):
      _motion._EVENTS = room
      hits, begun = Hits(MOTION, balls, True), []
      self.assertEqual(hits.asleep, {})
      hits.going = frozenset()
      steps = hits._compiledRun([0, 1, 2], 0.0, 1.0, True, begun)
      self.assertEqual(len(begun), 6)
      self.assertEqual(len(set(begun)), 6)
      after, _, later = hits.run(1.0, True)
      ends.append((steps, begun, after, hits.used, later))
    self.assertGreater(ends[0][0], 1)
    self.assertEqual(ends[1][0], 1)
    self.assertEqual(ends[0][1:], ends[1][1:])

  def test_roll_end_cut(self) -> None:
    """Played in two pieces cut a hair before a ball's roll ends, the
    balls end as played at once: the felt pushes that ball back all the
    same; so too when another ball reaching a cushion ends the glide a
    hair before that roll ends."""
    rolling = Ball('white', 710.0, 2130.0, STILL, 0.0, -300.0,
                   300.0 / RADIUS, 0.0, 0.0)
    balls = (rolling, Ball('yellow', 300.0, 300.0),
             Ball('red', 1100.0, 300.0))
    end = MOTION.cloth.phaseTime(rolling, 'rolling', RADIUS)
    once = MOTION.played(balls, end + 5.0)[0]
    self.assertTrue(once[0].settling)
    for early in (0.0, 1e-12, 1e-8):
      cut = MOTION.played(balls, end - early)[0]
      rest = MOTION.played(cut, 5.0 + early)[0]
      self.assertTrue(rest[0].settling)
      self.assertAlmostEqual(rest[0].y, once[0].y, 6)
    other = Ball('yellow', MOTION.reach() + 100.0, 300.0, STILL, -400.0,
                 0.0, 0.0, -400.0 / RADIUS, 0.0)
    slow = MOTION.cloth.rollingDecay()
    speed = slow * (MOTION.hitTime(other, 'rolling', 1.0) + 5e-9)
    ending = Ball('white', 710.0, 2130.0, STILL, 0.0, -speed,
                  speed / RADIUS, 0.0, 0.0)
    glide = MOTION.glided((ending, other), 5.0)
    self.assertEqual(glide.touches, (Touch('cushion', 'yellow', 'left'),))
    self.assertTrue(glide.after[0].settling)
    rest = MOTION.played((ending, other), 8.0)[0]
    self.assertAlmostEqual(rest[0].y, 2130.0 - speed * speed / (2.0 * slow)
                           + MOTION.cloth.rollBack, 6)

  def test_missed_contact_raises(self) -> None:
    """A glide ends as two balls meet; one that leaves a moving ball
    sunk into another has missed the contact, and raises, naming them,
    rather than play on: shown on a motion made blind to balls
    meeting."""
    self.addCleanup(setattr, Motion, 'meetTime', Motion.meetTime)
    Motion.meetTime = lambda motion, first, second, span: None
    balls = struck(1000.0, 1000.0, 0.0, 0.0)
    with self.assertRaises(RuntimeError) as caught:
      MOTION.glided(balls, 0.02)
    self.assertIn('white', str(caught.exception))
    self.assertIn('red', str(caught.exception))
    self.assertEqual(MOTION.glided(balls, 0.0002).touches, ())
