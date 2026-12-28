"""
TestManikin covers 'Manikin', the man the opponent looks like, hung on his
joints: his own joints where the posture has them; every corner a place,
near a bone, the ways out of him of length one and out of him, the same
triangles whatever he does and none drawn out long; the stick in his
fist; his shoes on the floor as he stands; no jump from frame to frame;
and in the mirror a left-handed stroke, dressed as a right-handed one is.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math

import numpy

from worQt.gaming.billiards._person import Adversary, BodyPlan
from worQt.gaming.billiards._person import Manikin
from worQt.gaming.billiards._person._likeness import Likeness

from . import BilliardsTest

BALLS = {'white': (-210.0, 30.75, -480.0), 'yellow': (0.0, 30.75, 20.0),
         'red': (-400.0, 30.75, 720.0)}
EYE = (0.0, 850.0, 2900.0)
FARTHEST = 205.0  # mm from the nearest bone the clothes hang
FRAME = 1.0 / 60.0


def turnOf(aim: tuple) -> Adversary:
  """An opponent told the stroke along 'aim' at white after a second of
  thinking."""
  adversary = Adversary('carom')
  adversary.begins('white', BALLS, (), EYE, EYE)
  adversary.advance(1.0, True)
  length = math.hypot(*aim)
  way = (aim[0] / length, 0.0, aim[1] / length)
  adversary.decided(BALLS['white'], way, 3000.0, 0.2, 0.1, 1.5)
  return adversary


def mirrored(joints: dict) -> dict:
  """'joints' in a mirror: what was left is right."""
  other = {'left': 'right', 'right': 'left'}
  out = {}
  for name, place in joints.items():
    side = next((one for one in other if name.startswith(one)), None)
    if side is not None:
      name = other[side] + name[len(side):]
    out[name] = (-place[0], *place[1:])
  return out


class TestManikin(BilliardsTest):
  """Tests for 'Manikin'."""

  def postures(self) -> list:
    """His joints at moments all through two turns."""
    out = []
    for aim in ((0.4, 1.0), (-1.0, -0.2)):
      adversary = turnOf(aim)
      while adversary.over() is None:
        out.append(adversary.joints())
        adversary.advance(0.35, True)
    self.assertGreater(len(out), 12)
    return out

  def test_shape(self) -> None:
    """Every corner is a place near a bone, its way out of length one,
    its spot on his picture ever the same; the triangles hold every corner
    there is and none beside."""
    manikin, plan = Manikin(), BodyPlan()
    faces = manikin.faces()
    count = len(manikin.dressed(self.postures()[0]))
    self.assertEqual((int(faces.min()), int(faces.max())), (0, count - 1))
    self.assertEqual(len(numpy.unique(faces)), count)
    kept = None
    for joints in self.postures():
      rows = manikin.dressed(joints)
      self.assertTrue(numpy.isfinite(rows).all())
      size = numpy.sqrt((rows[:, 3:6] ** 2).sum(1))
      self.assertLess(float(numpy.abs(size - 1.0).max()), 1e-3)
      near = numpy.full(len(rows), numpy.inf)
      for _, first, second, *_ in plan.shapes():
        start = numpy.array(joints[first])
        way = numpy.array(joints[second]) - start
        long = max(float(way @ way), 1e-9)
        share = ((rows[:, 0:3] - start) @ way / long).clip(0.0, 1.0)
        off = rows[:, 0:3] - start - share[:, None] * way
        near = numpy.minimum(near, numpy.sqrt((off * off).sum(1)))
      self.assertLess(float(near.max()), FARTHEST)
      if kept is None:
        kept = rows[:, 6:].copy()
      self.assertTrue((rows[:, 6:] == kept).all())

  def test_faces_out(self) -> None:
    """The triangles are turned the way their corners face, and out of
    him: what they close in is a person's bulk, 50 to 110 litres."""
    manikin = Manikin()
    faces = manikin.faces()
    for joints in self.postures()[::3]:
      rows = manikin.dressed(joints).astype(float)
      one, two, three = (rows[faces[:, k], 0:3] for k in range(3))
      across = numpy.cross(two - one, three - one)
      out = rows[faces, 3:6].mean(1)
      agree = (across * out).sum(1) >= -1e-3
      self.assertGreater(float(agree.mean()), 0.985)
      bulk = float((one * numpy.cross(two, three)).sum()) / 6.0e6
      self.assertGreater(bulk, 50.0)
      self.assertLess(bulk, 110.0)

  def test_stands_on_the_floor(self) -> None:
    """Thinking he stands on the floor, 800 mm under the cloth: his soles
    on it, nothing of him under it."""
    adversary = Adversary('carom')
    adversary.begins('white', BALLS, (), EYE, EYE)
    adversary.advance(6.0, True)
    rows = Manikin().dressed(adversary.joints())
    self.assertAlmostEqual(float(rows[:, 1].min()), -800.0, delta=9.0)
    crown = float(rows[:, 1].max())
    self.assertAlmostEqual(crown, 940.0, delta=40.0)

  def test_left_handed(self) -> None:
    """In the mirror, the stick in his left hand and his fingers out at
    the right, he is dressed the same, mirrored: every bone goes where its
    mirror image does. His skin may not, as no face is alike on both
    sides."""
    manikin, man = Manikin(), Likeness()
    names = sorted(man.numbers, key=man.numbers.get)
    turned = {'L ': 'R ', 'R ': 'L ', 'LE': 'RE', 'RE': 'LE'}
    other = man.of(*(turned.get(name[:2], name[:2]) + name[2:]
                     for name in names))
    bones = numpy.arange(len(names))
    for joints in self.postures()[::4]:
      right = manikin.motionOf(joints).went(bones, man.at)
      left = manikin.motionOf(mirrored(joints)).went(bones, man.at)[other]
      left[:, 0] *= -1.0
      apart = numpy.linalg.norm(right - left, None, 1)
      self.assertLess(float(apart.max()), 0.1, names[int(apart.argmax())])

  def test_joints_kept(self) -> None:
    """The bones of the man as made go where the posture has its joints:
    hips, knees and shoulders to a hair; the wrist some mm off, as his hand
    is no longer or shorter for it, and farther where it was asked to bend
    more than one does, the elbow coming along."""
    manikin, man = Manikin(), Likeness()
    for joints in self.postures():
      motion = manikin.motionOf(joints)
      for side, short in (('left', 'L '), ('right', 'R ')):
        for joint, bone, off in (('Hip', 'Thigh', 0.1),
                                 ('Knee', 'Calf', 0.1),
                                 ('Shoulder', 'UpperArm', 0.1),
                                 ('Elbow', 'Forearm', 45.0),
                                 ('Wrist', 'Hand', 60.0),
                                 ('Ankle', 'Foot', 8.0)):
          number = man.of(short + bone)
          place = motion.went(number, man.at[number])[0]
          self.assertLess(math.dist(place, joints[side + joint]), off,
                          side + joint)

  def test_nothing_drawn_out(self) -> None:
    """No side of a triangle is drawn out to more than twice and some of
    what it was as he was made: no cloth or skin tears. The most is at
    the back of his neck, his chin over the stick."""
    manikin, man = Manikin(), Likeness()
    faces = man.faces
    sides = numpy.concatenate((faces[:, :2], faces[:, 1:], faces[:, ::2]))
    made = numpy.linalg.norm(man.places[sides[:, 0]]
                             - man.places[sides[:, 1]], None, 1)
    for joints in self.postures():
      places = manikin.dressed(joints)[:, :3]
      long = numpy.linalg.norm(places[sides[:, 0]] - places[sides[:, 1]],
                               None, 1)
      self.assertLess(float((long - 2.0 * made).max()), 90.0)

  def test_stick_in_the_fist(self) -> None:
    """Down on the stick, it goes through his shut hand: palm, thumb and
    fingers all round it there, some mm off it and not much in it."""
    adversary = turnOf((0.4, 1.0))
    adversary.advance(adversary.meets - adversary.clock, True)
    joints = adversary.joints()
    manikin, man = Manikin(), Likeness()
    rows = manikin.dressed(joints)
    fist = man.of('R Hand', *('R Finger%d%s' % (k, part) for k in range(5)
                              for part in ('', '1', '2')))
    skin = rows[man.weights[:, fist].sum(1) > 0.9, :3]
    tip, butt = (numpy.array(joints[name]) for name in ('tip', 'butt'))
    way = (butt - tip) / numpy.linalg.norm(butt - tip)
    off = skin - tip
    off -= (off @ way)[:, None] * way
    first = numpy.cross(way, (0.0, 1.0, 0.0))
    first /= numpy.linalg.norm(first)
    angles = numpy.degrees(numpy.arctan2(off @ numpy.cross(way, first),
                                         off @ first))
    filled = numpy.unique((angles // 30.0).astype(int))
    self.assertGreaterEqual(len(filled), 11)
    apart = numpy.linalg.norm(off, None, 1)
    self.assertLess(float(numpy.median(apart)), 45.0)
    self.assertGreater(float(numpy.percentile(apart, 5.0)), 8.0)

  def test_no_jump(self) -> None:
    """From frame to frame no corner goes much farther than his joints do:
    nothing of him flips over."""
    adversary, manikin = turnOf((-1.0, -0.2)), Manikin()
    last = before = None
    while adversary.over() is None:
      joints = adversary.joints()
      places = manikin.dressed(joints)[:, :3].copy()
      if last is not None:
        went = float(numpy.linalg.norm(places - last, None, 1).max())
        moved = max(math.dist(joints[name], before[name])
                    for name in joints)
        self.assertLess(went, 2.5 * moved + 12.0,
                        '%.2f s' % adversary.clock)
      last, before = places, joints
      adversary.advance(FRAME, True)
