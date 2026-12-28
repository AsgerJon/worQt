"""
TestRoom covers 'Room', the billiard room the game opens in: two tables,
three-cushion's and keglebillard's, side by side inside its walls; a
place inside a wall or a table is moved the least way out, clear of it;
the door is near no table; a player leaving a table stands near it,
facing it. By the wall beside each table is a chair, the one the mirror of
the other, and the walker is kept out of it, never into the wall.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math

from worQt.gaming.billiards import Room
from worQt.gaming.billiards._person import TableGeometry

from . import BilliardsTest

ROOM = Room()


class TestRoom(BilliardsTest):
  """Tests for 'Room'."""

  def test_tables(self) -> None:
    """Both tables stand in the room, apart, inside its walls."""
    carom, kegler = ROOM.tableAt('carom'), ROOM.tableAt('kegler')
    self.assertLess(carom[0], kegler[0])
    self.assertGreater(kegler[0] - carom[0],
                       2.0 * (ROOM.tableHalfWidth + ROOM.keep))
    for x, _ in (carom, kegler):
      self.assertLess(abs(x) + ROOM.tableHalfWidth, ROOM.halfWidth)
    self.assertEqual(ROOM.layout()['tables'], {'carom': carom[0],
                                               'kegler': kegler[0]})

  def test_kept(self) -> None:
    """A place past a wall comes back inside, 'keep' from it; one on a
    table is pushed out the nearest way, 'keep' clear of its rails; one
    clear of all stays."""
    x, z = ROOM.kept(0.0, -1e6)
    self.assertEqual(z, -ROOM.halfLength + ROOM.keep)
    tx, tz = ROOM.tableAt('carom')
    x, z = ROOM.kept(tx + 100.0, tz + 1500.0)
    self.assertAlmostEqual(ROOM.gapTo('carom', x, z), ROOM.keep, 9)
    self.assertAlmostEqual(x, tx + 100.0, 9)
    self.assertEqual(ROOM.kept(0.0, 0.0), (0.0, 0.0))

  def test_near(self) -> None:
    """At the door no table is near; a player leaving a table stands
    near it, facing it."""
    self.assertEqual(ROOM.nearOf(*ROOM.door), '')
    for kind in ROOM.kinds():
      x, z, yaw, _ = ROOM.beside(kind)
      self.assertEqual(ROOM.nearOf(x, z), kind)
      self.assertEqual(ROOM.kept(x, z), (x, z))
      turn = math.radians(yaw)
      fx, fz = -math.sin(turn), -math.cos(turn)
      tx, tz = ROOM.tableAt(kind)
      self.assertGreater(fx * (tx - x) + fz * (tz - z), 0.0)

  def test_chairs(self) -> None:
    """Each table's chair is on its own side of the room, its nearest
    corner by the wall and not in it, towards the foot, facing its table's
    middle, some way off both; the two are each other's mirror; and a
    table's scene has its own where the room has it."""
    for kind in ROOM.kinds():
      chair, (tx, _) = ROOM.chairAt(kind), ROOM.tableAt(kind)
      left, right, far, near = chair.footprint()
      side = math.copysign(1.0, tx)
      self.assertAlmostEqual(max(-left, right), ROOM.halfWidth - 50.0)
      self.assertGreater(side * chair.x, 0.0)
      self.assertTrue(ROOM.tableHalfLength < near < ROOM.halfLength - 500.0)
      self.assertGreater(ROOM.gapTo(kind, chair.x, chair.z), 1200.0)
      toX, toZ = tx - chair.x, -chair.z
      facing = chair.ahead[0] * toX + chair.ahead[2] * toZ
      self.assertGreater(facing / math.hypot(toX, toZ), 0.8)
      scene = TableGeometry(kind).chair
      self.assertAlmostEqual(scene.x, chair.x - tx)
      self.assertEqual((scene.z, scene.yaw, scene.floor),
                       (chair.z, chair.yaw, -ROOM.floor))
    one, other = ROOM.chairAt('carom'), ROOM.chairAt('kegler')
    self.assertAlmostEqual(one.x, -other.x)
    self.assertEqual((one.z, one.yaw), (other.z, -other.yaw))

  def test_kept_off_the_chairs(self) -> None:
    """Wherever in the room one would stand, one is kept clear of the
    chairs, the tables and the walls, never put behind a chair, and one
    kept is kept no further; past a chair there is room to walk."""
    blocks = [ROOM.chairBlock(kind) for kind in ROOM.kinds()]
    for k in range(105):
      for n in range(93):
        x, z = ROOM.kept(-5200.0 + 100.0 * k, -4600.0 + 100.0 * n)
        self.assertLessEqual(abs(x), ROOM.halfWidth - ROOM.keep + 1e-9)
        self.assertLessEqual(abs(z), ROOM.halfLength - ROOM.keep + 1e-9)
        for left, right, far, near in blocks:
          out = max(left - x, x - right, far - z, z - near)
          self.assertGreaterEqual(out, ROOM.keep - 1e-9)
        for kind in ROOM.kinds():
          self.assertGreaterEqual(ROOM.gapTo(kind, x, z), ROOM.keep - 1e-9)
        again = ROOM.kept(x, z)
        self.assertAlmostEqual(math.dist((x, z), again), 0.0)
    left, right, _, _ = blocks[0]
    table = ROOM.tableAt('carom')[0] - ROOM.tableHalfWidth
    self.assertGreater(table - right - 2.0 * ROOM.keep, 600.0)
    self.assertEqual(ROOM.kept(right, 2400.0), (right + ROOM.keep, 2400.0))

  def test_layout(self) -> None:
    """The scene is told of each chair where the room has it."""
    for kind, plan in ROOM.layout()['chairs'].items():
      chair = ROOM.chairAt(kind)
      self.assertEqual((plan['x'], plan['z'], plan['yaw']),
                       (chair.x, chair.z, chair.yaw))
      self.assertEqual(tuple(plan['block']), ROOM.chairBlock(kind))
