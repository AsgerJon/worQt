"""
TestCue covers 'Cue', the stick as just another cushion, one that
moves: struck in the middle the ball leaves along the stick, faster than
the stick as the stick is heavier, without spin; off the middle it
leaves slower and squirts off the stick's line to the other side, the
less the lighter the stick's end, the classic stick its weightless
limit; struck at 'rollHeight' it rolls at once, a little above 2/5 of
the radius; below, it draws; right of the middle it spins
anticlockwise seen from above, left the mirror of it; 'sent' leaves
along the line it is sent at the speed asked; the miscue limit is where
the chalk can no longer hold the tip; a cue whose values a stroke
cannot be followed with is refused by name, a cue of good values
striking as before.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math

from worQt.gaming.billiards import Ball, CaromTable, Cloth, Cue

from . import BilliardsTest

RADIUS = CaromTable().radius
CLOTH = Cloth()


class TestCue(BilliardsTest):
  """Tests for 'Cue'."""

  def test_middle_along_the_stick(self) -> None:
    """Struck in the middle, the ball leaves along the stick at the
    speed asked, without spin, from where it lay, however long the aim
    is."""
    ball = Ball('white', 100.0, 200.0)
    struck = Cue().struck(ball, 3.0, 4.0, 1500.0, 0.0, 0.0, RADIUS)
    self.assertAlmostEqual(struck.vx, 900.0, 9)
    self.assertAlmostEqual(struck.vy, 1200.0, 9)
    self.assertEqual((struck.wx, struck.wy, struck.wz), (0.0, 0.0, 0.0))
    self.assertEqual((struck.x, struck.y, struck.name), (100.0, 200.0,
                                                         'white'))

  def test_faster_than_the_stick(self) -> None:
    """Struck in the middle, a ball lighter than the stick leaves
    faster than the stick came, near (1 + liveliness) times the stick's
    share of the two weights."""
    cue = Cue()
    share = cue.centreShare()
    expected = (1.0 + cue.liveliness) * cue.weight / (cue.weight
                                                      + cue.ballWeight)
    self.assertGreater(share, 1.0)
    self.assertLess(abs(share / expected - 1.0), 0.02)

  def test_slower_off_the_middle(self) -> None:
    """The same stroke off the middle sends the ball off slower, the
    more the further off."""
    cue = Cue()
    speeds = []
    for side in (0.0, 0.2, 0.4):
      right, forward = cue.strokeOf(0.0, side)[:2]
      speeds.append(math.hypot(right, forward))
    self.assertGreater(speeds[0], speeds[1])
    self.assertGreater(speeds[1], speeds[2])

  def test_squirt(self) -> None:
    """Right of the middle, the ball leaves a few degrees left of the
    stick's line, more the further off; left of it, as far right."""
    cue = Cue()
    near, far = cue.squirtOf(0.0, 0.25), cue.squirtOf(0.0, 0.5)
    self.assertLess(near, 0.0)
    self.assertLess(far, near)
    self.assertGreater(far, -5.0)
    self.assertLess(far, -1.0)
    self.assertAlmostEqual(cue.squirtOf(0.0, -0.5), -far, 12)
    struck = cue.struck(Ball('white', 0.0, 0.0), 0.0, 1.0, 1000.0, 0.0,
                        0.5, RADIUS)
    self.assertLess(struck.vx, 0.0)

  def test_lighter_end_squirts_less(self) -> None:
    """A lighter end squirts the ball less; nearly weightless, the
    stick is the classic one, pushing only along its length."""
    heavy, light = Cue(510.0, 210.0, 8.0), Cue(510.0, 210.0, 4.0)
    self.assertGreater(light.squirtOf(0.0, 0.4),
                       heavy.squirtOf(0.0, 0.4))
    classic = Cue(510.0, 210.0, 0.5)
    self.assertLess(abs(classic.squirtOf(0.0, 0.3)), 0.2)
    self.assertLess(abs(classic.rollHeight() - 0.4), 0.01)
    right, forward, _, _, spin = classic.strokeOf(0.0, 0.3)
    speed = math.hypot(right, forward)
    self.assertLess(abs(spin / (2.5 * 0.3 * speed) - 1.0), 0.02)

  def test_rolls_at_roll_height(self) -> None:
    """Struck at 'rollHeight', a ball rolls at once; that is a little
    above 2/5 of the radius, the stick's end giving."""
    cue = Cue()
    height = cue.rollHeight()
    self.assertGreater(height, 0.4)
    self.assertLess(height, cue.limit)
    struck = cue.struck(Ball('white', 0.0, 0.0), -1.0, 2.0, 2000.0,
                        height, 0.0, RADIUS)
    for slip in CLOTH.slipOf(struck, RADIUS):
      self.assertLess(abs(slip), 1e-6)
    self.assertEqual(CLOTH.phaseOf(struck, RADIUS), 'rolling')

  def test_draw(self) -> None:
    """Below the middle, a ball spins backwards, its lowest point
    slipping forwards faster than it moves."""
    struck = Cue().struck(Ball('white', 0.0, 0.0), 0.0, -1.0, 1000.0,
                          -0.3, 0.0, RADIUS)
    slip = CLOTH.slipOf(struck, RADIUS)
    self.assertLess(slip[1], struck.vy)
    self.assertAlmostEqual(slip[0], 0.0, 9)

  def test_side(self) -> None:
    """Right of the middle, a ball spins anticlockwise seen from above;
    left of it, the mirror of that."""
    ball = Ball('white', 0.0, 0.0)
    right = Cue().struck(ball, 0.0, 1.0, 1000.0, 0.0, 0.2, RADIUS)
    left = Cue().struck(ball, 0.0, 1.0, 1000.0, 0.0, -0.2, RADIUS)
    self.assertGreater(right.wz, 0.0)
    self.assertAlmostEqual(left.wz, -right.wz, 9)
    self.assertAlmostEqual(left.vx, -right.vx, 9)
    self.assertAlmostEqual(left.vy, right.vy, 9)

  def test_sent(self) -> None:
    """Sent, a ball leaves along the line it is sent at the speed asked,
    the stick laid off it by the squirt, spinning as the same stroke
    spins it."""
    cue, ball = Cue(), Ball('white', 0.0, 0.0)
    sent = cue.sent(ball, 3.0, 4.0, 4000.0, 0.38, -0.26, RADIUS)
    self.assertAlmostEqual(sent.vx, 2400.0, 9)
    self.assertAlmostEqual(sent.vy, 3200.0, 9)
    struck = cue.struck(ball, 3.0, 4.0, 4000.0, 0.38, -0.26, RADIUS)
    scale = 4000.0 / math.hypot(struck.vx, struck.vy)
    self.assertAlmostEqual(sent.wz, struck.wz * scale, 9)
    spun = math.hypot(sent.wx, sent.wy)
    self.assertAlmostEqual(spun, math.hypot(struck.wx, struck.wy) * scale,
                           9)

  def test_miscue_limit(self) -> None:
    """The limit is where the chalk can no longer hold the tip, six
    tenths of the radius by default (the user: more spin; was half, as
    Alciatore reckons); a point past it is drawn in to it, the way it
    lay."""
    cue = Cue()
    self.assertAlmostEqual(cue.limit, 0.6, 12)
    self.assertAlmostEqual(math.atan(cue.grip),
                           math.asin(cue.limit), 12)
    top, side = cue.hitOf(0.6, 0.8)
    self.assertAlmostEqual(math.hypot(top, side), cue.limit, 12)
    self.assertAlmostEqual(top / side, 0.75, 12)
    self.assertEqual(cue.hitOf(0.1, -0.2), (0.1, -0.2))

  def test_level_unchanged(self) -> None:
    """A level stroke is the same whether the rise is left out or given
    as nought, number for number, over the whole face: the stick that
    can be lifted strikes level as the stick that could not."""
    cue, ball = Cue(), Ball('white', 300.0, 400.0)
    for i in range(-6, 7):
      for j in range(-6, 7):
        top, side = 0.1 * i, 0.1 * j
        if math.hypot(top, side) > cue.limit:
          continue
        self.assertEqual(cue.strokeOf(top, side, 0.0),
                         cue.strokeOf(top, side))
        self.assertEqual(
          cue.sent(ball, 3.0, 4.0, 2500.0, top, side, RADIUS, 0.0),
          cue.sent(ball, 3.0, 4.0, 2500.0, top, side, RADIUS))
        self.assertEqual(
          cue.struck(ball, 3.0, 4.0, 2500.0, top, side, RADIUS, 0.0),
          cue.struck(ball, 3.0, 4.0, 2500.0, top, side, RADIUS))
    self.assertEqual(cue.rollHeight(0.0), cue.rollHeight())
    self.assertEqual(cue.squirtOf(0.2, 0.3, 0.0), cue.squirtOf(0.2, 0.3))

  def test_rise_without_a_cliff(self) -> None:
    """Lifting the butt next to nothing changes the stroke next to
    nothing: no number of it moves more than 0.025 for each degree of
    rise, at a thousand millionth of a degree, a thousandth and one."""
    cue = Cue()
    for top, side in ((0.3, 0.3), (0.0, 0.6), (-0.4, 0.2), (0.0, 0.0)):
      level = cue.strokeOf(top, side)
      for rise in (1e-9, 1e-3, 1.0):
        lifted = cue.strokeOf(top, side, rise)
        for was, now in zip(level, lifted):
          self.assertLessEqual(abs(now - was), 0.025 * rise)

  def test_rise_turns_the_stroke(self) -> None:
    """With the butt up the stroke is the level one turned down with
    the stick: a ball struck in the middle leaves along the cloth as the
    cosine of the rise; the side spin leans over into a spin about the
    line the ball leaves along, as the sine, and what is left about the
    upright as the cosine."""
    cue = Cue()
    level = cue.strokeOf(0.0, 0.3)
    for rise in (2.0, 10.0, 45.0, 80.0):
      lean = math.radians(rise)
      middle = cue.strokeOf(0.0, 0.0, rise)
      self.assertAlmostEqual(middle[1],
                             cue.centreShare() * math.cos(lean), 12)
      lifted = cue.strokeOf(0.0, 0.3, rise)
      self.assertAlmostEqual(lifted[3], level[4] * math.sin(lean), 12)
      self.assertAlmostEqual(lifted[4], level[4] * math.cos(lean), 12)
      self.assertEqual(lifted[0], level[0])
      self.assertEqual(lifted[2], level[2])

  def test_stiff_stick_raised(self) -> None:
    """A stick whose end is next to weightless pushes along its own
    line, and what a lifted one gives is known in closed form: the spin
    about the line of travel is 5/2 of the side struck times the sine
    of the rise times the ball's speed along the stick; and the way the
    ball ends up rolling is Coriolis' masse rule, towards where the
    stick's line through the point struck meets the cloth."""
    stiff = Cue(510.0, 210.0, 0.05)
    for rise in (5.0, 20.0, 45.0, 85.0):
      lean = math.radians(rise)
      for top, side in ((0.0, 0.3), (0.2, 0.3), (-0.2, 0.5)):
        right, forward, wr, wf, wz = stiff.strokeOf(top, side, rise)
        along = stiff.strokeOf(top, side)[1]
        closed = 2.5 * side * math.sin(lean) * along
        self.assertAlmostEqual(wf / closed, 1.0, 2)
        rolls = math.atan2(5.0 * right + 2.0 * wf,
                           5.0 * forward - 2.0 * wr)
        rule = math.atan2(side * math.sin(lean), top + math.cos(lean))
        self.assertLess(abs(math.degrees(rolls - rule)), 0.1)

  def test_raised_bends(self) -> None:
    """Sent with the butt up and left side, the ball leaves along the
    aim, slower than the power asked by the stick's lean, spinning
    about its own way, and the cloth bends it to the LEFT while it
    slides, as a masse goes; then it rolls on straight, 2.7 degrees
    left of the aim. Right side is the mirror. Level, it runs straight."""
    cue, cloth = Cue(), Cloth()
    ball = Ball('white', 0.0, 0.0)
    left = cue.sent(ball, 0.0, 1.0, 2000.0, 0.0, -0.3, RADIUS, 10.0)
    self.assertAlmostEqual(left.vx, 0.0, 9)
    self.assertAlmostEqual(left.vy, 1969.645853, 5)
    self.assertLess(left.wy, 0.0)
    early = cloth.advanced(left, 0.2, RADIUS)
    self.assertEqual(cloth.phaseOf(early, RADIUS), 'sliding')
    self.assertLess(early.x, -1.0)
    rolling = cloth.advanced(left, 1.0, RADIUS)
    self.assertEqual(cloth.phaseOf(rolling, RADIUS), 'rolling')
    turned = math.degrees(math.atan2(rolling.vx, rolling.vy))
    self.assertAlmostEqual(turned, -2.727, 2)
    self.assertAlmostEqual(rolling.x, -56.926, 2)
    right = cue.sent(ball, 0.0, 1.0, 2000.0, 0.0, 0.3, RADIUS, 10.0)
    mirrored = cloth.advanced(right, 1.0, RADIUS)
    self.assertAlmostEqual(mirrored.x, -rolling.x, 9)
    self.assertAlmostEqual(mirrored.y, rolling.y, 9)
    level = cue.sent(ball, 0.0, 1.0, 2000.0, 0.0, -0.3, RADIUS)
    straight = cloth.advanced(level, 1.0, RADIUS)
    self.assertAlmostEqual(straight.x, 0.0, 6)

  def test_sent_raised(self) -> None:
    """Sent with the butt up, 'speed' is the arm's power: the ball
    leaves along the aim as fast as the lifted stroke leaves it against
    the level one, the same stick speed for both; and it is the ball
    'struck' gives with the stick laid as 'laid' lays it."""
    cue, ball = Cue(), Ball('white', 0.0, 0.0)
    for rise in (10.0, 45.0, 80.0):
      for top, side in ((0.0, 0.3), (0.38, -0.26), (-0.3, 0.5)):
        sent = cue.sent(ball, 3.0, 4.0, 4000.0, top, side, RADIUS, rise)
        level = cue.strokeOf(top, side)
        lifted = cue.strokeOf(top, side, rise)
        share = math.hypot(lifted[0], lifted[1]) / math.hypot(level[0],
                                                              level[1])
        self.assertAlmostEqual(sent.vx, 2400.0 * share, 8)
        self.assertAlmostEqual(sent.vy, 3200.0 * share, 8)
        layX, layY = cue.laid(3.0, 4.0, top, side, rise)
        self.assertAlmostEqual(math.hypot(layX, layY), 1.0, 12)
        power = 4000.0 * cue.centreShare() / math.hypot(level[0],
                                                        level[1])
        struck = cue.struck(ball, layX, layY, power, top, side, RADIUS,
                            rise)
        for name in ('vx', 'vy', 'wx', 'wy', 'wz'):
          self.assertAlmostEqual(getattr(sent, name),
                                 getattr(struck, name), 8)
    slower = cue.sent(ball, 0.0, 1.0, 2000.0, 0.0, 0.3, RADIUS, 10.0)
    self.assertAlmostEqual(slower.vy / 2000.0, 0.9848, 4)

  def test_roll_height_falls(self) -> None:
    """The height a ball is struck at to roll at once falls as the butt
    rises, the ball leaving slower along the cloth for the same spin:
    0.4418 level, 0.4318 at ten degrees, 0.3042 at forty five; struck
    there with that rise the ball's lowest point does not slip."""
    cue = Cue()
    heights = [cue.rollHeight(rise) for rise in (0.0, 10.0, 45.0)]
    self.assertAlmostEqual(heights[0], 0.4418, 4)
    self.assertAlmostEqual(heights[1], 0.4318, 4)
    self.assertAlmostEqual(heights[2], 0.3042, 4)
    for rise, height in zip((0.0, 10.0, 45.0), heights):
      right, forward, wr, wf, wz = cue.strokeOf(height, 0.0, rise)
      self.assertAlmostEqual((forward + wr) / forward, 0.0, 9)

  def test_bad_rise(self) -> None:
    """A rise below nought, past ninety or not a number is refused, the
    value named; and a ball struck straight down in the middle cannot
    be sent anywhere: there is nothing to aim by."""
    cue, ball = Cue(), Ball('white', 0.0, 0.0)
    for rise in (-1.0, 90.5, math.nan):
      with self.assertRaises(ValueError) as caught:
        cue.strokeOf(0.0, 0.3, rise)
      self.assertIn("'rise'", str(caught.exception))
      with self.assertRaises(ValueError):
        cue.sent(ball, 0.0, 1.0, 1000.0, 0.0, 0.0, RADIUS, rise)
      with self.assertRaises(ValueError):
        cue.rollHeight(rise)
    with self.assertRaises(ValueError):
      cue.sent(ball, 0.0, 1.0, 1000.0, 0.0, 0.0, RADIUS, 90.0)
    with self.assertRaises(ValueError):
      cue.laid(0.0, 1.0, 0.0, 0.0, 90.0)
    self.assertAlmostEqual(cue.strokeOf(0.0, 0.0, 90.0)[1], 0.0, 12)

  def test_bad_values(self) -> None:
    """A cue a stroke cannot be followed with is refused, the value
    named: no weight, no end, a liveliness of nought or past one, a
    grip below nought, no contact time, and steps too coarse to follow
    the contact, fewer than twenty; a cue of good values strikes as
    before the refusals came (the cue of 2026-12, its values written
    out, so the cue may be fitted anew: to twelve places, not to the
    last bit of this machine's logarithm), and a coarser one still fine
    enough strikes as it does within a hundredth."""
    bad = {'weight': Cue(0.0), 'ballWeight': Cue(510.0, 0.0),
           'endMass': Cue(510.0, 210.0, 0.0),
           'liveliness': Cue(510.0, 210.0, 8.0, 0.0),
           'contact': Cue(510.0, 210.0, 8.0, 0.75, 0.0),
           'grip': Cue(510.0, 210.0, 8.0, 0.75, 0.001, -0.1),
           'step': Cue(510.0, 210.0, 8.0, 0.75, 0.001, 0.75, 0.01)}
    for name, cue in bad.items():
      with self.assertRaises(ValueError) as caught:
        cue.strokeOf(0.0, 0.3)
      self.assertIn("'%s'" % name, str(caught.exception))
      with self.assertRaises(ValueError):
        cue.sent(Ball('white', 0.0, 0.0), 0.0, 1.0, 1000.0, 0.0, 0.0,
                 RADIUS)
    for cue in (Cue(510.0, 210.0, 8.0, 1.1),
                Cue(510.0, 210.0, 8.0, 0.75, 0.001, 0.75, 0.0),
                Cue(510.0, 210.0, 8.0, 0.75, 0.001, 0.75, 6e-5)):
      with self.assertRaises(ValueError):
        cue.strokeOf(0.0, 0.0)
    fitted = Cue(510.0, 210.0, 8.0, 0.75, 0.001, 0.75, 1e-6)
    strokes = (((0.0, 0.0), (0.0, 1.248678921224, 0.0, 0.0, 0.0)),
               ((0.38, -0.26), (0.024439487792, 0.890233309553,
                                -0.766452263292, 0.0, -0.524414706463)))
    for (top, side), wanted in strokes:
      for got, value in zip(fitted.strokeOf(top, side), wanted):
        self.assertAlmostEqual(got, value, 12)
    self.assertAlmostEqual(fitted.rollHeight(), 0.441820329283, 12)
    coarse = Cue(510.0, 210.0, 8.0, 0.75, 0.001, 0.75, 4e-5)
    self.assertLess(abs(coarse.centreShare() / fitted.centreShare() - 1.0),
                    0.01)
    self.assertGreater(Cue(510.0, 210.0, 8.0, 1.0).centreShare(),
                       Cue().centreShare())
