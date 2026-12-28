"""
TestClubChair covers 'ClubChair', the chair by the wall the opponent waits
in: a chair a person sits in, by its measures; the pieces it is held
against as solids are where its triangles are drawn, and so are the boxes
a ball falls on; its triangles face out and close it in; it stands with
all four legs on the floor, wherever and however turned it is put.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math

import numpy

from worQt.gaming.billiards._club_chair import (
  BACK, FRONT, HIGH, SEAT, WIDE, ClubChair, rearmost)
from worQt.gaming.billiards._person._convex_prism import ConvexPrism

from . import BilliardsTest

#  Standing at nought, facing the head: as its triangles are made.
PLAIN = ClubChair(0.0, 0.0, 0.0, 0.0)


class TestClubChair(BilliardsTest):
  """Tests for 'ClubChair'."""

  def solids(self, chair: ClubChair) -> list:
    """The pieces of 'chair' as solids."""
    return [ConvexPrism(*piece) for piece in chair.pieces()]

  def test_measures(self) -> None:
    """The seat is as high, as deep and as wide as chairs' are, the back
    ends under the shoulder blades of one sitting in it, and there is
    nothing beside or over him."""
    self.assertTrue(400.0 < SEAT < 480.0)
    self.assertTrue(400.0 < FRONT + BACK < 460.0)
    self.assertTrue(420.0 < WIDE < 560.0)
    self.assertTrue(SEAT + 380.0 < HIGH < SEAT + 480.0)
    for _, high in PLAIN.boxes():
      self.assertTrue(high[1] <= SEAT or high[2] <= -BACK)

  def test_faces_out(self) -> None:
    """The triangles of both materials are wound to turn the way their
    corners face, and out: what they close in is some litres."""
    meshes = ClubChair.meshes()
    self.assertEqual(sorted(meshes), ['chairLeather', 'chairWood'])
    for mesh in meshes.values():
      self.assertEqual((mesh.dtype, mesh.shape[1], len(mesh) % 3),
                       (numpy.float32, 6, 0))
      size = numpy.linalg.norm(mesh[:, 3:], None, 1)
      self.assertLess(float(numpy.abs(size - 1.0).max()), 1e-5)
      corners = mesh.reshape(-1, 3, 6).astype(float)
      one, two, three = (corners[:, k, :3] for k in range(3))
      across = numpy.cross(two - one, three - one)
      self.assertGreaterEqual(
        float((across[:, None] * corners[:, :, 3:]).sum(2).min()), -1e-3)
      bulk = float((one * numpy.cross(two, three)).sum()) / 6.0e6
      self.assertTrue(5.0 < bulk < 25.0, bulk)

  def test_solid_where_drawn(self) -> None:
    """No corner of a triangle is out of the solids by more than some mm,
    and every solid is drawn as far as it reaches, but for the rounding of
    the leather."""
    rows = numpy.concatenate(list(ClubChair.meshes().values()))
    places = rows[:, :3].astype(float)
    solids = self.solids(PLAIN)
    gaps = numpy.min([solid.distances(places) for solid in solids], 0)
    self.assertLess(float(gaps.max()), 4.0)
    ends = numpy.concatenate([end for solid in solids
                              for end in solid.corners()])
    for k in range(3):
      self.assertAlmostEqual(float(places[:, k].min()),
                             float(ends[:, k].min()), delta=0.5)
      self.assertAlmostEqual(float(places[:, k].max()),
                             float(ends[:, k].max()), delta=0.5)
    self.assertAlmostEqual(float(places[:, 1].min()), 0.0, 3)
    self.assertAlmostEqual(float(places[:, 1].max()), HIGH, 3)

  def test_boxes(self) -> None:
    """The boxes a ball falls on hold all of the chair but some mm of its
    legs, and are no larger than it is."""
    boxes = PLAIN.boxes()
    rows = numpy.concatenate(list(ClubChair.meshes().values()))
    places = rows[:, :3] * (1.0, 1.0, -1.0)  # right, up, ahead
    gaps = []
    for low, high in boxes:
      off = numpy.maximum(numpy.maximum(numpy.array(low) - places,
                                        places - numpy.array(high)), 0.0)
      gaps.append(numpy.linalg.norm(off, None, 1))
    self.assertLess(float(numpy.min(gaps, 0).max()), 45.0)
    lows, highs = (numpy.array(ends) for ends in zip(*boxes))
    self.assertEqual(float(lows[:, 1].min()), 0.0)
    self.assertLessEqual(float(highs[:, 1].max()), HIGH)
    self.assertLessEqual(float(highs[:, 2].max()), FRONT)
    self.assertGreaterEqual(float(lows[:, 2].min()), -rearmost())

  def test_turned(self) -> None:
    """Turned and moved, its own right, up and ahead go with it; its
    footprint holds all of it; moved across it is the same chair there."""
    chair = ClubChair(-2500.0, 2400.0, -60.0, -800.0)
    for one, other in ((chair.right, chair.ahead),
                       (chair.right, (0.0, 1.0, 0.0))):
      self.assertAlmostEqual(sum(a * b for a, b in zip(one, other)), 0.0)
    self.assertGreater(chair.ahead[0], 0.8)
    self.assertLess(chair.ahead[2], -0.4)
    x, y, z = chair.at(10.0, 20.0, 30.0)
    self.assertAlmostEqual(math.dist((x, y, z), (-2500.0, -800.0, 2400.0)),
                           math.sqrt(1400.0))
    left, right, far, near = chair.footprint()
    ends = numpy.concatenate([end for solid in self.solids(chair)
                              for end in solid.corners()])
    self.assertTrue((ends[:, 0] > left - 0.01).all()
                    and (ends[:, 0] < right + 0.01).all()
                    and (ends[:, 2] > far - 0.01).all()
                    and (ends[:, 2] < near + 0.01).all())
    moved = chair.movedBy(100.0)
    self.assertEqual((moved.x, moved.z, moved.yaw, moved.floor),
                     (-2400.0, 2400.0, -60.0, -800.0))
