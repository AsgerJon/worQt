"""
MirrorGeometry is a table and its room seen in a mirror.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

from worQt.gaming.billiards._club_chair import ClubChair
from worQt.gaming.billiards._person._table_geometry import TableGeometry


class MirrorGeometry(TableGeometry):
  """
  MirrorGeometry is the 'TableGeometry' of 'kind' with left and right
  changed over: the table is the same, the walls, the other table and the
  chair are on the other side.
  """

  __slots__ = ()

  def __init__(self, kind: str) -> None:
    """The '__init__' method lays the table out and turns the room."""
    super().__init__(kind)
    self.otherX = -self.otherX
    chair = self.chair
    self.chair = ClubChair(-chair.x, chair.z, -chair.yaw, chair.floor)

  def walls(self, ) -> tuple[float, float, float, float]:
    """The 'walls' method returns where the walls are in the mirror."""
    left, right, far, near = super().walls()
    return -right, -left, far, near
