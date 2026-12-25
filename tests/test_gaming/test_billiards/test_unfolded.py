"""
TestUnfolded covers 'Unfolded', the table unfolded: a copy is the cloth
less a ball's reach at each side, the table itself copy (0, 0); a ball
shows mirrored across in odd copies across and along in odd copies
along; the map shows the copies asked for. The cue ball's way runs
from it straight along the aim to the first cushion's line, as the ball
runs, then turns there as the engine's cushions turn a ball: coming off
flatter, a mirror at most, the English pushing it along the cushion to
its right with right English, the other way in a mirrored copy; it is
straight between the lines and stops leaving the map. Its
crossings are the cushions' lines it crosses, in order, a straight line
across the table meeting the long cushions where it should. The arc
meets a ball's image two radii from its middle, exactly, how far off
the middle known; the cue ball stunned near the tip, rolling far off,
drawing struck low; at a half-ball hit, rolling, the cue ball leaves
near 34 degrees off its way and the ball met at 30, stunned along the
tangent line; a fan holds three ways a ball, as many points each, the
aim off one standard deviation either side and as aimed; it spreads
the wider the further the ball is met; at a graze the cue ball's far
way misses, going on past, and the ball met's is its thinnest cut. A
ball struck sets off as the cue has it, stunned in the middle, rolling
at the roll height, drawing below; on the cloth a sliding ball's speed
and spin draw together to rolling, a rolling one slows steadily, and
it stops; at a cushion met square on its speed comes back as 'bounce'
of it and its spin is turned round, so draw comes off as follow and,
the cushion keeping the spin, speeds the ball up; the arc ends where
the ball stops, as 'stateAfter' has it along the arc. A line the path
sets off on is none it crosses: a cue ball lying on a cushion's line and
aimed away has no cushion there. After a cushion the fan's cue ball
ways turn as the arc does, the English pushing the other way in a
mirrored copy: as the copy each way sets off in has it, the ways one
standard deviation off setting off across a cushion's line from the hit
as aimed now and then. A shot as the engine played it is unfolded from
its samples as arrays, the same as a sample and a ball at a time
('runByLoop'), a shot of one ball alone as any other; in keglebillard a
ball's way ends at the pocket that takes it, on the map, numbering no
cushion there.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import functools
import math

from worQt.gaming.billiards import Ball, CaromTable, Cloth, Cue, Motion
from worQt.gaming.billiards import KegleMotion, KegleRecorder, KegleTable
from worQt.gaming.billiards import Recorder, Recording, Run, Unfolded
from worQt.gaming.billiards._carom_table import isParked

from . import BilliardsTest

TABLE = CaromTable()
UNFOLDED = Unfolded()
REACH = 2.0 * TABLE.radius
#  The aim exact: the hit as aimed.
EXACT = Unfolded(TABLE, 2, 1, 10.0, 0.0)


def _unitOf(x: float, y: float) -> tuple[float, float]:
  """'x', 'y' made of length one."""
  length = math.hypot(x, y)
  return x / length, y / length


def leftOf(start: tuple, aim: tuple, place: tuple) -> float:
  """How far 'place' lies left of the line from 'start' along 'aim', of
  length one, seen from above; below nought, right of it."""
  dx, dy = place[0] - start[0], place[1] - start[1]
  return aim[0] * dy - aim[1] * dx


def headingAfter(path: tuple, x: float, y: float) -> float:
  """Which way 'path' runs once it is past the place 'x', 'y' on it, in
  degrees: from two to four of its points on."""
  apart = [math.hypot(px - x, py - y) for px, py in path]
  near = apart.index(min(apart))
  one, other = path[near + 2], path[near + 4]
  return math.degrees(math.atan2(other[1] - one[1], other[0] - one[0]))


def mirroredIn(frame: tuple, cushion: str, reach: float) -> tuple:
  """The unfolding 'frame', (fx, ox, fy, oy), of a ball after it meets
  'cushion', the rest of its way mirrored across the cushion's line."""
  fx, ox, fy, oy = frame
  if cushion in ('left', 'right'):
    line = reach if cushion == 'left' else TABLE.width - reach
    return -fx, 2.0 * fx * line + ox, fy, oy
  line = reach if cushion == 'foot' else TABLE.length - reach
  return fx, ox, -fy, 2.0 * fy * line + oy


@functools.lru_cache(1)
def pottedShots() -> tuple:
  """Keglebillard shots a pocket ends, each as its recording and the
  ball taken: the white rolled straight into the left middle pocket,
  slowly, its last sample before the pocket past the cushion's line,
  and faster, its last short of it; and the white potting the red in
  the foot's left corner."""
  recorder = KegleRecorder(KegleMotion(), 250.0)
  yellow = Ball('yellow', 710.0, 2130.0)
  out = []
  for speed in (600.0, 1500.0):
    white = Cue().sent(Ball('white', 400.0, 1420.0), -1.0, 0.0, speed,
                       0.0, 0.0, TABLE.radius)
    lying = (white, yellow, Ball('red', 1000.0, 2400.0))
    out.append((recorder.recorded(lying), 'white'))
  white = Cue().sent(Ball('white', 500.0, 500.0), *_unitOf(-1.0, -1.0),
                     2500.0, 0.0, 0.0, TABLE.radius)
  lying = (white, yellow, Ball('red', 250.0, 250.0))
  out.append((recorder.recorded(lying), 'red'))
  return tuple(out)


def runByLoop(unfolded: Unfolded, recording: Recording) -> Run:
  """The shot of 'recording' unfolded a sample and a ball at a time, as
  'Unfolded.runOf' did before it took the samples as arrays: what the
  arrays are held to, the contacts taken and the frames kept sample by
  sample. How a ball a pocket takes is held is no part of that loop as
  it was: it is the rule 'runOf' has, written out here a second time (a
  ball a pocket takes held, still, from the last place its middle lay
  on its copy, failing one the last before the pocket; in a pocket from
  the start, left where it is kept), so of a potted ball this holds the
  arrays to the loop and not the rule, which 'test_run_of_pocket'
  holds."""
  reach, radius = unfolded.reach(), TABLE.radius
  names = recording.names
  struck = [ball.name for ball in recording.struck()]
  cue = struck[0] if struck else names[0]
  frames = {name: (1.0, 0.0, 1.0, 0.0) for name in names}
  placed = set(struck or names[:1])
  events = list(recording.touches)
  taken, meets = 0, []
  ways = {name: [] for name in names}
  lain = {name: [] for name in names}
  for k in range(recording.count()):
    time = k / recording.rate
    while taken < len(events) and events[taken][0] <= time:
      when, touch = events[taken]
      taken += 1
      if touch.kind == 'cushion':
        frames[touch.first] = mirroredIn(frames[touch.first],
                                         touch.second, reach)
        continue
      if touch.kind != 'ball':
        continue
      one, other = touch.first, touch.second
      if one in placed and other not in placed:
        frames[other] = frames[one]
        placed.add(other)
      elif other in placed and one not in placed:
        frames[one] = frames[other]
        placed.add(one)
      if cue in (one, other):
        met = other if one == cue else one
        if met not in [name for _, name in meets]:
          meets.append((when, met))
    for ball in recording.ballsAt(time):
      fx, ox, fy, oy = frames[ball.name]
      speed = math.hypot(ball.vx, ball.vy)
      spin = 0.0
      if speed > 0.0:
        spin = radius * (ball.wy * ball.vx - ball.wx * ball.vy) / speed
      ways[ball.name].append((fx * ball.x + ox, fy * ball.y + oy,
                              speed, spin))
      lain[ball.name].append((ball.x, ball.y))
  low = unfolded.corners(0, 0)
  for name in names:
    gone = next((k for k, place in enumerate(lain[name])
                 if isParked(*place)), None)
    if gone is None:
      continue
    on = [k for k, (x, y) in enumerate(lain[name][:gone])
          if low[0] - 1e-6 <= x <= low[2] + 1e-6
          and low[1] - 1e-6 <= y <= low[3] + 1e-6]
    last = on[-1] if on else gone - 1
    for k in range(last + 1, len(ways[name])):
      x, y = ways[name][last][:2] if last >= 0 else ways[name][k][:2]
      ways[name][k] = (x, y, 0.0, 0.0)
  return Run(recording.rate, cue,
             tuple((name, tuple(ways[name])) for name in names),
             tuple(meets))


class TestUnfolded(BilliardsTest):
  """Tests for 'Unfolded'."""

  #  Keglebillard's kernels may have to be compiled first.
  __time_out__ = 120.0

  def test_tile(self) -> None:
    """A copy is the cloth less a ball's reach at each side; the table
    itself is copy (0, 0)."""
    reach = Motion().reach()
    across, along = UNFOLDED.tile()
    self.assertAlmostEqual(across, TABLE.width - 2.0 * reach, 9)
    self.assertAlmostEqual(along, TABLE.length - 2.0 * reach, 9)
    expected = (reach, reach, TABLE.width - reach, TABLE.length - reach)
    for corner, value in zip(UNFOLDED.corners(0, 0), expected):
      self.assertAlmostEqual(corner, value, 9)

  def test_images(self) -> None:
    """On the table itself a ball is where it lies; across, mirrored in
    the cushion's line; along, mirrored in the short cushion's; one copy
    on both ways, mirrored both ways."""
    reach = UNFOLDED.reach()
    x, y = 400.0, 900.0
    image = UNFOLDED.imageOf(x, y, 0, 0)
    self.assertAlmostEqual(image[0], x, 9)
    self.assertAlmostEqual(image[1], y, 9)
    right = TABLE.width - reach
    image = UNFOLDED.imageOf(x, y, 1, 0)
    self.assertAlmostEqual(image[0], 2.0 * right - x, 9)
    self.assertAlmostEqual(image[1], y, 9)
    image = UNFOLDED.imageOf(x, y, 0, -1)
    self.assertAlmostEqual(image[0], x, 9)
    self.assertAlmostEqual(image[1], 2.0 * reach - y, 9)
    image = UNFOLDED.imageOf(x, y, -1, 1)
    head = TABLE.length - reach
    self.assertAlmostEqual(image[0], 2.0 * reach - x, 9)
    self.assertAlmostEqual(image[1], 2.0 * head - y, 9)
    across, _ = UNFOLDED.tile()
    image = UNFOLDED.imageOf(x, y, 2, 0)
    self.assertAlmostEqual(image[0], x + 2.0 * across, 9)

  def test_copies(self) -> None:
    """The map shows 'across' copies either side across and 'along'
    either side along, the table among them; its bounds hold them."""
    copies = UNFOLDED.copies()
    self.assertEqual(len(copies), (2 * UNFOLDED.across + 1)
                     * (2 * UNFOLDED.along + 1))
    self.assertIn((0, 0), copies)
    low = UNFOLDED.bounds()
    for i, j in copies:
      corners = UNFOLDED.corners(i, j)
      self.assertGreaterEqual(corners[0], low[0] - 1e-9)
      self.assertLessEqual(corners[3], low[3] + 1e-9)

  def test_straight_without_side(self) -> None:
    """Without side, at cushions keeping the whole part across, as
    mirrors, the arc is a straight line along the aim."""
    start, aim = (500.0, 1000.0), (0.6, 0.8)
    mirrors = Unfolded(TABLE, 2, 1, 10.0, 0.25, 0.9, 0.4, 0.0, 0.97,
                       1.0, 0.0, 0.0)
    arc = mirrors.arcOf(*start, *aim, 0.0, 3000.0)
    self.assertGreater(len(arc), 10)
    self.assertEqual(arc[0], start)
    for place in arc:
      self.assertAlmostEqual(leftOf(start, aim, place), 0.0, 6)

  def test_bends_the_way_of_the_english(self) -> None:
    """With English the way runs straight along the aim to the first
    cushion's line, as the ball does, then turns there: right English to
    the right of the way without English, seen from above, left English
    to the left; between the lines it is straight."""
    start, aim = (500.0, 1000.0), (0.6, 0.8)
    plain = UNFOLDED.arcOf(*start, *aim, 0.0, 3000.0)
    right = UNFOLDED.arcOf(*start, *aim, 0.3, 3000.0)
    left = UNFOLDED.arcOf(*start, *aim, -0.3, 3000.0)
    for way in (plain, right, left):
      first = UNFOLDED.crossingsOf(way)[0]
      reach = math.hypot(first.x - start[0], first.y - start[1])
      for place in way:
        if math.hypot(place[0] - start[0], place[1] - start[1]) <= reach:
          self.assertAlmostEqual(leftOf(start, aim, place), 0.0, 6)

    def after(way: tuple) -> tuple[float, float]:
      first = UNFOLDED.crossingsOf(way)[0]
      k = way.index((first.x, first.y))
      return _unitOf(way[k + 1][0] - way[k][0], way[k + 1][1] - way[k][1])

    self.assertLess(leftOf((0.0, 0.0), after(plain), after(right)), 0.0)
    self.assertGreater(leftOf((0.0, 0.0), after(plain), after(left)), 0.0)
    corners = [(c.x, c.y) for c in UNFOLDED.crossingsOf(right)[:2]]
    (x0, y0), (x1, y1) = corners
    between = [p for p in right
               if min(x0, x1) <= p[0] <= max(x0, x1)
               and min(y0, y1) <= p[1] <= max(y0, y1)]
    way = _unitOf(x1 - x0, y1 - y0)
    for place in between:
      self.assertAlmostEqual(leftOf((x0, y0), way, place), 0.0, 6)

  def test_kicked(self) -> None:
    """At a cushion's line the way keeps 'flatten' of its part across,
    a mirror at one; right English pushes it along the cushion to the
    ball's right by 'sidePush' times the side times the part across, the
    other way in a mirrored copy."""
    mirror = Unfolded(TABLE, 2, 1, 10.0, 0.25, 0.88, 0.1, -0.4, 1.0, 1.0,
                      0.0, 0.0, 0.0)
    rolling = (2000.0, 2000.0)
    self.assertEqual(mirror.kicked(0.6, 0.8, True, rolling, 0.0, False),
                     (0.6, 0.8))
    half = Unfolded(TABLE, 2, 1, 10.0, 0.25, 0.88, 0.1, -0.4, 1.0, 0.5,
                    0.0, 0.0, 0.0)
    hx, hy = half.kicked(0.6, 0.8, True, rolling, 0.0, False)
    self.assertAlmostEqual(hx / hy, 0.3 / 0.8, 9)
    pushed = Unfolded(TABLE, 2, 1, 10.0, 0.25, 0.88, 0.1, -0.4, 1.0, 1.0,
                      0.0, 0.0, 1.0)
    hx, hy = pushed.kicked(1.0, 0.0, True, rolling, 0.5, False)
    self.assertLess(hy, 0.0)
    hx, hy = pushed.kicked(1.0, 0.0, True, rolling, 0.5, True)
    self.assertGreater(hy, 0.0)
    hx, hy = pushed.kicked(1.0, 0.0, True, rolling, -0.5, False)
    self.assertGreater(hy, 0.0)
    hx, hy = UNFOLDED.kicked(0.6, 0.8, True, rolling, 0.0, False)
    self.assertLess(abs(hx), 0.6)

  def test_ends(self) -> None:
    """The arc stops as it leaves the map, its last point just past the
    edge."""
    low = UNFOLDED.bounds()
    arc = UNFOLDED.arcOf(500.0, 1000.0, 0.0, 1.0, 0.0, 3000.0)
    self.assertGreater(arc[-1][1], low[3])
    self.assertLessEqual(arc[-2][1], low[3])

  def test_crossings(self) -> None:
    """A straight line across the table crosses the long cushions' lines
    one copy apart, where it crosses them, nothing else."""
    reach = UNFOLDED.reach()
    across, _ = UNFOLDED.tile()
    arc = UNFOLDED.arcOf(500.0, 1000.0, 1.0, 0.0, 0.0, 3000.0)
    crossings = UNFOLDED.crossingsOf(arc)
    self.assertGreaterEqual(len(crossings), 2)
    for k, crossing in enumerate(crossings[:2]):
      self.assertTrue(crossing.long)
      self.assertAlmostEqual(crossing.x, reach + (k + 1) * across, 6)
      self.assertAlmostEqual(crossing.y, 1000.0, 6)

  def test_corner_crossings(self) -> None:
    """A line toward a corner crosses a long and a short cushion's line,
    in the order it meets them."""
    reach = UNFOLDED.reach()
    start = (TABLE.width - reach - 100.0, TABLE.length - reach - 300.0)
    arc = UNFOLDED.arcOf(*start, 1.0, 1.0, 0.0, 3000.0)
    crossings = UNFOLDED.crossingsOf(arc)
    self.assertTrue(crossings[0].long)
    self.assertFalse(crossings[1].long)
    self.assertAlmostEqual(crossings[0].x, TABLE.width - reach, 6)
    self.assertAlmostEqual(crossings[1].y, TABLE.length - reach, 6)

  def test_images_of(self) -> None:
    """Every ball but the cue ball shows in every copy."""
    balls = TABLE.opening()
    images = UNFOLDED.imagesOf(balls, 'white')
    self.assertEqual(len(images), 2 * len(UNFOLDED.copies()))
    self.assertNotIn('white', {name for name, _, _ in images})
    self.assertIn(('red', *TABLE.footSpot()), images)

  def test_hit(self) -> None:
    """A straight arc meets a ball two radii from its middle, exactly,
    knowing how far it went and how far left of its way the ball lies;
    an arc passing wide meets none."""
    arc = UNFOLDED.arcOf(300.0, 700.0, 1.0, 0.0, 0.0, 3000.0)
    hit = UNFOLDED.hitOf(arc, (('red', 900.0, 710.0),))
    self.assertEqual(hit.name, 'red')
    self.assertAlmostEqual(hit.x, 900.0 - math.sqrt(REACH ** 2 - 100.0), 6)
    self.assertAlmostEqual(hit.y, 700.0, 9)
    self.assertAlmostEqual(hit.offset, 10.0, 6)
    self.assertAlmostEqual(hit.travelled, hit.x - 300.0, 6)
    self.assertEqual((hit.dx, hit.dy), (1.0, 0.0))
    self.assertIsNone(UNFOLDED.hitOf(arc, (('red', 900.0, 800.0),)))

  def test_state_of(self) -> None:
    """Struck in the middle, a ball sets off stunned; at the roll height,
    rolling; below the middle, drawing; as fast as it is sent."""
    speed, spin = UNFOLDED.stateOf(0.0, 0.0, 3000.0)
    self.assertAlmostEqual(speed, 3000.0, 6)
    self.assertAlmostEqual(spin, 0.0, 6)
    speed, spin = UNFOLDED.stateOf(Cue().rollHeight(), 0.0, 3000.0)
    self.assertAlmostEqual(spin / speed, 1.0, 6)
    self.assertLess(UNFOLDED.stateOf(-0.4, 0.0, 3000.0)[1], 0.0)
    #  With the butt up the speed asked is the arm's power: the ball
    #  sets off slower, as the stick's lean has it; level as before.
    self.assertEqual(UNFOLDED.stateOf(0.2, 0.3, 3000.0, 0.0),
                     UNFOLDED.stateOf(0.2, 0.3, 3000.0))
    speed, spin = UNFOLDED.stateOf(0.0, 0.0, 3000.0, 60.0)
    self.assertAlmostEqual(speed, 1500.0, 6)
    lifted = Cue().sent(Ball('cue', 0.0, 0.0), 0.0, 1.0, 3000.0, 0.2,
                        0.3, UNFOLDED.table.radius, 20.0)
    speed, spin = UNFOLDED.stateOf(0.2, 0.3, 3000.0, 20.0)
    self.assertAlmostEqual(speed, lifted.vy, 9)
    self.assertAlmostEqual(spin, -lifted.wx * UNFOLDED.table.radius, 9)

  def test_half_ball(self) -> None:
    """At a half-ball hit the ball met leaves 30 degrees off the cue
    ball's way; the cue ball, rolling, near 34 the other way (the 30
    degree rule at its most), stunned along the tangent line, square to
    the ball met's way."""
    arc = EXACT.arcOf(300.0, 700.0, 1.0, 0.0, 0.0, 3000.0)
    hit = EXACT.hitOf(arc, (('red', 900.0, 700.0 + TABLE.radius),))

    def heading(path: tuple) -> float:
      (x0, y0), (x1, y1) = path[0], path[1]
      return math.degrees(math.atan2(y1 - y0, x1 - x0))

    rolling = EXACT.fanOf(hit, (3000.0, 3000.0), 0.0, 3000.0)
    self.assertAlmostEqual(heading(rolling.struck[1]), 30.0, 6)
    self.assertAlmostEqual(heading(rolling.cue[1]), -33.67, 1)
    stunned = EXACT.fanOf(hit, (3000.0, 0.0), 0.0, 3000.0)
    self.assertAlmostEqual(heading(stunned.cue[1]), -60.0, 6)

  def test_fan_spreads(self) -> None:
    """A fan holds three ways a ball, as many points each; the ball
    met's ways spread the wider the further the cue ball came."""

    def spread(start: float) -> float:
      arc = UNFOLDED.arcOf(start, 700.0, 1.0, 0.0, 0.0, 3000.0)
      hit = UNFOLDED.hitOf(arc, (('red', 1300.0, 700.0 + 20.0),))
      fan = UNFOLDED.fanOf(hit, (3000.0, 3000.0), 0.0, 3000.0)
      self.assertEqual((len(fan.cue), len(fan.struck)), (3, 3))
      self.assertEqual(len({len(path) for path in fan.cue + fan.struck}),
                       1)
      ways = [math.atan2(p[1][1] - p[0][1], p[1][0] - p[0][0])
              for p in fan.struck]
      return max(ways) - min(ways)

    self.assertGreater(spread(100.0), spread(900.0))

  def test_graze_misses(self) -> None:
    """At a graze the cue ball's way one standard deviation further off
    misses, going on past the ball the way it came; the ball met's way
    there is its thinnest cut, near square to the cue ball's way."""
    arc = UNFOLDED.arcOf(100.0, 700.0, 1.0, 0.0, 0.0, 3000.0)
    hit = UNFOLDED.hitOf(arc, (('red', 1300.0, 700.0 + REACH - 2.0),))
    fan = UNFOLDED.fanOf(hit, (3000.0, 3000.0), 0.0, 3000.0)
    far = fan.cue[2]
    self.assertAlmostEqual(far[1][1] - far[0][1], 0.0, 9)
    self.assertGreater(far[1][0] - far[0][0], 0.0)
    cut = fan.struck[2]
    angle = math.degrees(math.atan2(cut[1][1] - cut[0][1],
                                    cut[1][0] - cut[0][0]))
    self.assertGreater(angle, 85.0)

  def test_rolled_on(self) -> None:
    """A rolling ball slows steadily, its speed squared falling by twice
    the slowing a mm, and stops; a stunned one slides, its speed falling
    and its spin rising until it rolls at five sevenths of its speed; a
    ball with more spin than speed is sped up by it."""
    slow = Cloth().rollingDecay() * UNFOLDED.slowing
    (speed, spin), gone = UNFOLDED.rolledOn((2000.0, 2000.0), 1000.0)
    self.assertAlmostEqual(speed * speed, 2000.0 ** 2 - 2.0 * slow * 1000.0,
                           3)
    self.assertEqual((speed, gone), (spin, 1000.0))
    state, gone = UNFOLDED.rolledOn((500.0, 500.0), 1.0e6)
    self.assertEqual(state, (0.0, 0.0))
    self.assertAlmostEqual(gone, 500.0 ** 2 / (2.0 * slow), 6)
    (speed, spin), _ = UNFOLDED.rolledOn((2000.0, 0.0), 1500.0)
    self.assertAlmostEqual(speed, spin, 6)
    self.assertLess(speed, 5.0 / 7.0 * 2000.0)
    (speed, spin), _ = UNFOLDED.rolledOn((2000.0, 0.0), 1.0)
    self.assertLess(speed, 2000.0)
    self.assertGreater(spin, 0.0)
    (speed, _), _ = UNFOLDED.rolledOn((1000.0, 2000.0), 5.0)
    self.assertGreater(speed, 1000.0)

  def test_bounced(self) -> None:
    """At a cushion met square on, the speed comes back as 'bounce' of
    it and the spin is turned round: draw comes off as follow, which,
    the cushion keeping the spin, speeds the ball up after; met along
    it, nothing changes. As the engine's cushions do, a share of the
    spin is kept, turned round: draw comes off as follow."""
    keeping = Unfolded(TABLE, 2, 1, 10.0, 0.25, 0.8, 1.0, 0.0, 1.0)
    speed, spin = keeping.bounced((1200.0, -1200.0), 1.0)
    self.assertAlmostEqual(speed, 0.8 * 1200.0, 6)
    self.assertAlmostEqual(spin, 1200.0, 6)
    (after, _), _ = keeping.rolledOn((speed, spin), 20.0)
    self.assertGreater(after, speed)
    self.assertEqual(keeping.bounced((1000.0, 300.0), 0.0), (1000.0, 300.0))
    speed, spin = UNFOLDED.bounced((1200.0, -1200.0), 1.0)
    self.assertGreater(spin, 0.0)

  def test_arc_stops(self) -> None:
    """Set off rolling with no cushion on the way, the arc ends where
    the ball stops: its speed squared over twice the slowing on."""
    slow = Cloth().rollingDecay() * UNFOLDED.slowing
    reach = UNFOLDED.reach()
    speed = math.sqrt(2.0 * slow * 600.0)
    arc = UNFOLDED.arcOf(500.0, reach + 100.0, 0.0, 1.0, 0.0, 3000.0,
                         (speed, speed))
    self.assertAlmostEqual(arc[-1][1], reach + 700.0, 6)
    self.assertAlmostEqual(arc[-1][0], 500.0, 9)
    far = UNFOLDED.arcOf(500.0, reach + 100.0, 0.0, 1.0, 0.0, 3000.0)
    self.assertGreater(len(far), len(arc))

  def test_state_agrees(self) -> None:
    """Where the arc stops, 'stateAfter' along the arc has the ball
    still, through corners and lines alike; a step short of the end,
    still moving."""
    full = Unfolded(TABLE, 3, 3)
    reach = full.reach()
    white = TABLE.opening()[0]
    #  The last aims at the head's right corner, both its lines at once.
    corner = math.degrees(math.atan2(TABLE.length - reach - white.y,
                                     TABLE.width - reach - white.x))
    low = full.bounds()
    corners = 0
    for degrees, speed, top in ((-46.0, 3000.0, 0.2), (-42.0, 3000.0, -0.4),
                                (30.0, 2000.0, 0.44), (-70.0, 3000.0, 0.0),
                                (corner, 3000.0, 0.2)):
      aim = (math.cos(math.radians(degrees)),
             math.sin(math.radians(degrees)))
      state = full.stateOf(top, 0.3, speed)
      arc = full.arcOf(white.x, white.y, *aim, 0.3, speed, state)
      #  An arc cut off at the map's edge is not at rest: each of these
      #  must stop on the map, or the shot holds nothing.
      self.assertTrue(low[0] < arc[-1][0] < low[2]
                      and low[1] < arc[-1][1] < low[3])
      crossings = full.crossingsOf(arc)
      corners += sum(1 for one, other in zip(crossings, crossings[1:])
                     if math.hypot(one.x - other.x, one.y - other.y) < 1e-6)
      #  The last step's rounding leaves up to some 0.002 mm/s.
      self.assertAlmostEqual(full.stateAfter(arc, state)[0], 0.0, 2)
      self.assertGreater(full.stateAfter(arc[:-1], state)[0], 1.0)
    self.assertEqual(corners, 1)

  def test_run_of_one_ball(self) -> None:
    """A shot of one ball alone as the engine played it, unfolded: the
    ball's way sets off where the ball lay and runs on without a break,
    a sample at most its speed over the rate apart, through as many
    cushions' lines as it met cushions; each sample with the ball's
    speed and spin then, drawing as it sets off struck low, still at
    its end; and it met no ball."""
    white = TABLE.opening()[0]
    aim = (math.cos(math.radians(-42.0)), math.sin(math.radians(-42.0)))
    struck = Cue().sent(white, *aim, 4000.0, -0.3, 0.3, TABLE.radius)
    recording = Recorder(Motion(), 250.0).recorded((struck,))
    full = Unfolded(TABLE, 3, 3)
    run = full.runOf(recording)
    self.assertEqual((run.rate, run.cue, run.meets), (250.0, 'white', ()))
    self.assertEqual([name for name, _ in run.ways], ['white'])
    way = run.wayOf('white')
    self.assertEqual(len(way), recording.count())
    self.assertEqual(way[0][:2], (white.x, white.y))
    self.assertAlmostEqual(way[0][2], 4000.0, 6)
    self.assertLess(way[0][3], 0.0)
    for one, other in zip(way, way[1:]):
      apart = math.hypot(other[0] - one[0], other[1] - one[1])
      self.assertLessEqual(apart, max(one[2], other[2]) / 250.0 + 1.0)
    met = sum(1 for _, touch in recording.touches if touch.kind == 'cushion')
    self.assertGreater(met, 3)
    places = tuple((x, y) for x, y, _, _ in way)
    self.assertEqual(len(full.crossingsOf(places)), met)
    self.assertEqual(way[-1][2:], (0.0, 0.0))

  def test_run_of(self) -> None:
    """A shot as the engine played it, every ball's way unfolded: the
    cue ball sets off where it lay; a ball it meets sets off from the
    copy it was met in, a little over two radii from the cue ball then;
    every way has a sample for each of the shot's."""
    balls = TABLE.opening()
    white, yellow, red = balls
    #  Off one cushion into the red, from -46 to -48 degrees alike, on
    #  Mathavan et al.'s cushion (-42 met nothing once it came in).
    aim = (math.cos(math.radians(-47.0)), math.sin(math.radians(-47.0)))
    struck = Cue().sent(white, *aim, 4000.0, 0.2, 0.3, TABLE.radius)
    recording = Recorder(Motion(), 250.0).recorded((struck, yellow, red))
    run = Unfolded(TABLE, 3, 3).runOf(recording)
    self.assertEqual(run.cue, 'white')
    self.assertTrue(run.meets)
    for name, way in run.ways:
      self.assertEqual(len(way), recording.count())
    cue = run.wayOf('white')
    self.assertEqual(cue[0][:2], (white.x, white.y))
    _, met = run.meets[0]
    self.assertTrue(run.moved(met))
    other = run.wayOf(met)
    first = next(k for k, sample in enumerate(other) if sample[2] > 0.0)
    apart = math.hypot(other[first][0] - cue[first][0],
                       other[first][1] - cue[first][1])
    self.assertGreater(apart, 2.0 * TABLE.radius - 1.0)
    self.assertLess(apart, 2.0 * TABLE.radius + 20.0)

  def test_crossings_from_a_line(self) -> None:
    """A line the path sets off on is none it crosses: a cue ball lying
    on a cushion's line, a last bit either side of it too, and aimed
    away has no cushion where it lies, and as the engine plays it the
    cushions numbered are the cushions met."""
    reach = UNFOLDED.reach()
    width, length = TABLE.width, TABLE.length
    lines = ((width - reach, 1400.0, (-1.0, 0.3)),
             (reach, 1400.0, (1.0, 0.3)),
             (700.0, length - reach, (0.3, -1.0)),
             (700.0, reach, (0.3, 1.0)))
    recorder = Recorder(Motion(), 250.0)
    others = (Ball('yellow', 300.0, 300.0), Ball('red', 1100.0, 300.0))
    for x, y, aim in lines:
      aim = _unitOf(*aim)
      long = True if abs(aim[0]) > abs(aim[1]) else False
      on = x if long else y
      for nudged in (on, math.nextafter(on, -math.inf),
                     math.nextafter(on, math.inf)):
        start = (nudged, y) if long else (x, nudged)
        arc = UNFOLDED.arcOf(*start, *aim, 0.0, 2000.0,
                             UNFOLDED.stateOf(0.0, 0.0, 2000.0))
        crossings = UNFOLDED.crossingsOf(arc)
        self.assertTrue(crossings)
        for crossing in crossings:
          self.assertGreater(math.hypot(crossing.x - start[0],
                                        crossing.y - start[1]), 1000.0)
      struck = Cue().sent(Ball('white', x, y), *aim, 2000.0, 0.0, 0.0,
                          TABLE.radius)
      recording = recorder.recorded((struck, *others))
      met = sum(1 for _, touch in recording.touches
                if touch.kind == 'cushion' and touch.first == 'white')
      way = UNFOLDED.runOf(recording).wayOf('white')
      places = tuple((px, py) for px, py, _, _ in way)
      self.assertGreater(met, 1)
      self.assertEqual(len(UNFOLDED.crossingsOf(places)), met)

  def test_fan_after_a_cushion(self) -> None:
    """A fan's cue ball ways turn at the cushions as the arc does,
    whatever copy the ball is met in: grazing a ball none, one or two
    cushions into the arc, the way that misses it, going on past, comes
    off its next cushion as the arc does without the ball, with English
    to either side."""
    full = Unfolded(TABLE, 3, 3)
    start, speed = (700.0, 1400.0), 3000.0
    aim = (math.cos(math.radians(20.0)), math.sin(math.radians(20.0)))
    for side in (0.4, -0.4, 0.0):
      state = full.stateOf(0.2, side, speed)
      arc = full.arcOf(*start, *aim, side, speed, state)
      crossed = full.crossingsOf(arc)
      for before in (0, 1, 2):
        first = 0
        if before:
          first = arc.index((crossed[before - 1].x, crossed[before - 1].y))
        nextLine = crossed[before]
        last = arc.index((nextLine.x, nextLine.y))
        middle = (first + last) // 2
        way = _unitOf(arc[middle + 1][0] - arc[middle - 1][0],
                      arc[middle + 1][1] - arc[middle - 1][1])
        #  A ball a mm inside a graze, to the left of the way.
        graze = REACH - 1.0
        image = ('red', arc[middle][0] - way[1] * graze,
                 arc[middle][1] + way[0] * graze)
        hit = full.hitOf(arc, (image,))
        self.assertEqual(len(full.crossingsOf(arc[:hit.index])), before)
        met = full.stateAfter(arc[:hit.index] + ((hit.x, hit.y),), state)
        miss = full.fanOf(hit, met, side, speed).cue[2]
        onward = _unitOf(miss[1][0] - miss[0][0], miss[1][1] - miss[0][1])
        self.assertAlmostEqual(onward[0] * hit.dx + onward[1] * hit.dy,
                               1.0, 6)
        missLine = full.crossingsOf(miss)[0]
        wanted = headingAfter(arc, nextLine.x, nextLine.y)
        got = headingAfter(miss, missLine.x, missLine.y)
        turn = (got - wanted + 180.0) % 360.0 - 180.0
        self.assertLess(abs(turn), 1.0)

  def test_fan_by_a_line(self) -> None:
    """Each of a fan's cue ball ways has its English push as the copy it
    sets off in has it, not as the copy of the hit as aimed: grazing a
    ball met a mm or two from a cushion's line, the ways one standard
    deviation off set off across the line from the hit, the one going
    on past a miss and the one of a fuller hit alike; at the next
    cushion each is pushed, from where it would go without English, to
    its right by right English setting off in a copy not mirrored, to
    its left in a mirrored one, and the other way by left English."""
    full = Unfolded(TABLE, 3, 3)
    start, speed = (700.0, 1400.0), 1200.0
    aim = (math.cos(math.radians(20.0)), math.sin(math.radians(20.0)))
    graze = REACH - 1.0
    deep = math.sqrt(REACH ** 2 - graze ** 2)
    across = full.corners(1, 0)[0]
    missed, fuller = 0, 0
    for side in (0.4, -0.4):
      state = full.stateOf(0.2, side, speed)
      arc = full.arcOf(*start, *aim, side, speed, state)
      line = full.crossingsOf(arc)[0]
      self.assertTrue(line.long)
      self.assertAlmostEqual(line.x, across, 6)
      k = arc.index((line.x, line.y))
      #  The ball met a mm short of the line, on either hand, and two
      #  past it, on the hand the arc has turned from at the line.
      for past, hand in ((-1.0, 1.0), (-1.0, -1.0),
                         (2.0, math.copysign(1.0, side))):
        one, other = (arc[k - 1], arc[k]) if past < 0.0 else (arc[k],
                                                               arc[k + 1])
        way = _unitOf(other[0] - one[0], other[1] - one[1])
        at = (line.x + past * way[0], line.y + past * way[1])
        image = ('red', at[0] - hand * graze * way[1] + deep * way[0],
                 at[1] + hand * graze * way[0] + deep * way[1])
        hit = full.hitOf(arc, (image,))
        self.assertAlmostEqual(hit.x, at[0], 6)
        self.assertAlmostEqual(hit.y, at[1], 6)
        met = full.stateAfter(arc[:hit.index] + ((hit.x, hit.y),), state)
        sided = full.fanOf(hit, met, side, speed).cue
        plain = full.fanOf(hit, met, 0.0, speed).cue
        #  The way further off the ball misses it, the other is fuller.
        miss = 2 if hand > 0.0 else 0
        for number, (path, straight) in enumerate(zip(sided, plain)):
          self.assertEqual(path[0], straight[0])
          mirrored = True if path[0][0] > across else False
          if mirrored != (hit.x > across):
            missed += 1 if number == miss else 0
            fuller += 1 if number == 2 - miss else 0
          first = full.crossingsOf(straight)[0]
          turn = (headingAfter(path, first.x, first.y)
                  - headingAfter(straight, first.x, first.y))
          turn = (turn + 180.0) % 360.0 - 180.0
          #  Above nought the English pushed the way to its left: by a
          #  degree at the least, the way running nearly along the line.
          left = side if mirrored else -side
          self.assertGreater(turn * math.copysign(1.0, left), 1.0)
    self.assertGreater(missed, 1)
    self.assertGreater(fuller, 1)

  def test_run_of_matches_reference(self) -> None:
    """Unfolding a shot from its samples as arrays gives what unfolding
    it a sample and a ball at a time does: the same balls met at the
    same times, every way the same, for a three-cushion shot through
    several cushions, where the loop is the one 'runOf' was, and for
    keglebillard shots a pocket ends, where it holds the contacts and
    the frames up to the pocket, the hold there written the same way
    twice."""
    full = Unfolded(TABLE, 3, 3)
    balls = TABLE.opening()
    aim = (math.cos(math.radians(-47.0)), math.sin(math.radians(-47.0)))
    struck = Cue().sent(balls[0], *aim, 4000.0, 0.2, 0.3, TABLE.radius)
    recordings = [Recorder(Motion(), 250.0).recorded((struck, *balls[1:]))]
    self.assertGreater(sum(1 for _, touch in recordings[0].touches
                           if touch.kind == 'cushion'), 3)
    recordings.extend(recording for recording, _ in pottedShots())
    for recording in recordings:
      run, wanted = full.runOf(recording), runByLoop(full, recording)
      self.assertEqual((run.rate, run.cue), (wanted.rate, wanted.cue))
      self.assertEqual(run.meets, wanted.meets)
      self.assertEqual([name for name, _ in run.ways],
                       [name for name, _ in wanted.ways])
      for (_, way), (_, other) in zip(run.ways, wanted.ways):
        self.assertEqual(len(way), len(other))
        #  'runByLoop' asks for the balls at k / rate seconds, a last bit
        #  off sample k at times, so blended a millionth of a millionth
        #  towards the next: places within 1e-9 mm, speeds 1e-6 mm/s.
        for sample, held in zip(way, other):
          self.assertAlmostEqual(sample[0], held[0], 9)
          self.assertAlmostEqual(sample[1], held[1], 9)
          self.assertAlmostEqual(sample[2], held[2], 6)
          self.assertAlmostEqual(sample[3], held[3], 6)

  def test_run_of_pocket(self) -> None:
    """In keglebillard a ball's way ends at the pocket that takes it:
    held there, still, a sample for each of the shot's as every way has,
    on the map and on the copy it was on, numbering no cushion it did
    not meet; whether its last sample before the pocket lay past the
    cushion's line or not."""
    full = Unfolded(TABLE, 3, 3)
    reach = full.reach()
    low = full.bounds()
    pastLine = 0
    for recording, potted in pottedShots():
      taken = [touch for _, touch in recording.touches
               if touch.kind == 'pocket']
      self.assertEqual([touch.first for touch in taken], [potted])
      index = recording.names.index(potted)
      last = next(k for k in range(recording.count())
                  if isParked(*recording.stateOf(k)[index][:2])) - 1
      lastX, lastY = recording.stateOf(last)[index][:2]
      if not (reach <= lastX <= TABLE.width - reach
              and reach <= lastY <= TABLE.length - reach):
        pastLine += 1
      run = full.runOf(recording)
      for name, way in run.ways:
        self.assertEqual(len(way), recording.count())
        for x, y, _, _ in way:
          self.assertTrue(low[0] < x < low[2] and low[1] < y < low[3])
      way = run.wayOf(potted)
      self.assertTrue(run.moved(potted))
      self.assertEqual(way[-1][2:], (0.0, 0.0))
      self.assertEqual(way[last + 1], way[-1])
      #  Neither potted ball met a cushion, so its copy is the table's.
      self.assertTrue(reach <= way[-1][0] <= TABLE.width - reach
                      and reach <= way[-1][1] <= TABLE.length - reach)
      self.assertLessEqual(math.hypot(way[-1][0] - lastX,
                                      way[-1][1] - lastY),
                           2.0 * TABLE.radius)
      met = sum(1 for _, touch in recording.touches
                if touch.kind == 'cushion' and touch.first == potted)
      self.assertEqual(met, 0)
      places = tuple((px, py) for px, py, _, _ in way)
      self.assertEqual(full.crossingsOf(places), ())
    self.assertGreater(pastLine, 0)
    self.assertLess(pastLine, len(pottedShots()))
    #  A ball in a pocket from the start has no place on the table: it
    #  is left where it is kept, still, and holds nothing up.
    kept = KegleTable().parkedAt(4)
    white = Cue().sent(Ball('white', 400.0, 1420.0), 0.6, 0.8, 1500.0,
                       0.0, 0.0, TABLE.radius)
    lying = (white, Ball('yellow', 710.0, 2130.0), Ball('red', *kept))
    recording = KegleRecorder(KegleMotion(), 250.0).recorded(lying)
    run = full.runOf(recording)
    self.assertFalse(run.moved('red'))
    self.assertEqual(set(run.wayOf('red')), {(*kept, 0.0, 0.0)})
    self.assertEqual(len(run.wayOf('red')), recording.count())
    self.assertTrue(run.moved('white'))
