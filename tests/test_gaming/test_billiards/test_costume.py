"""
TestCostume covers 'Costume', what the opponent is seen in, laid round
his joints: every corner a place, near a bone of his, the ways out of
him of length one and out of him, every triangle turned out, the same
triangles whatever he does; his shoes on the floor as he stands; and in
the mirror a left-handed stroke, dressed as a right-handed one is.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math

import numpy

from worQt.gaming.billiards._person import Adversary, BodyPlan, Costume

from . import BilliardsTest

BALLS = {'white': (-210.0, 30.75, -480.0), 'yellow': (0.0, 30.75, 20.0),
         'red': (-400.0, 30.75, 720.0)}
EYE = (0.0, 850.0, 2900.0)
FARTHEST = 175.0  # mm from the nearest bone the clothes hang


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


class TestCostume(BilliardsTest):
  """Tests for 'Costume'."""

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
    """Every corner is a place near a bone, its way out of length one;
    piece, colour and spot stay as they were cut; the triangles hold
    every corner there is and none beside."""
    costume, plan = Costume(), BodyPlan()
    faces = costume.faces()
    self.assertEqual((int(faces.min()), int(faces.max())),
                     (0, costume.corners() - 1))
    self.assertEqual(len(numpy.unique(faces)), costume.corners())
    kept = None
    for joints in self.postures():
      rows = costume.dressed(joints)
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
    costume = Costume()
    faces = costume.faces()
    for joints in self.postures()[::3]:
      rows = costume.dressed(joints).astype(float)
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
    rows = Costume().dressed(adversary.joints())
    self.assertAlmostEqual(float(rows[:, 1].min()), -800.0, delta=2.0)
    crown = float(rows[:, 1].max())
    self.assertAlmostEqual(crown, 940.0, delta=40.0)

  def test_left_handed(self) -> None:
    """In the mirror, the stick in his left hand and his fingers out at
    the right, he is dressed the same, mirrored: every piece fills the
    place its mirror image does."""
    costume = Costume()
    for joints in self.postures()[::4]:
      right = costume.dressed(joints)[:, 0:3].copy()
      left = costume.dressed(mirrored(joints))[:, 0:3].copy()
      left[:, 0] *= -1.0
      for k in range(3):
        self.assertAlmostEqual(float(right[:, k].min()),
                               float(left[:, k].min()), delta=6.0)
        self.assertAlmostEqual(float(right[:, k].max()),
                               float(left[:, k].max()), delta=6.0)
      self.assertLess(float(numpy.abs(right.mean(0)
                                      - left.mean(0)).max()), 2.0)
