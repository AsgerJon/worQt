"""
StrokeFrame is the stick's line of one stroke and the table as seen from
it: everything about the address is told in it.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math

from ._shot_decision import STICK_LENGTH, ShotDecision


class StrokeFrame:
  """
  StrokeFrame tells places as a player at his stick would: 'back' mm
  behind the tip along the cloth, 'side' mm to the right of the stick's
  line, 'high' mm over the cloth. The tip, at the ball, is at (0, 0,
  'tipHigh'), and the stick runs from there back and up by 'rise'
  degrees, all of it at 'side' nought.

  'edges' are the four outer edges of the rails, (outBack, outSide, deep):
  the way out over the edge, of length one, and how far inside it the tip
  is, so that a place is 'deep' - back outBack - side outSide inside.

  'mirrored' has the scene turned over, its 'x' the other way: the frame
  of a player who takes this stroke with the stick in his left hand is
  that of a right-handed one in the mirror, and the mirror's left hand is
  his right. The table is its own mirror image.
  """

  __slots__ = ('decision', 'geometry', 'mirrored', 'originX', 'originZ',
               'aimX', 'aimZ', 'rise', 'sine', 'cosine', 'tipHigh',
               'edges', 'sign')

  def __init__(self, decision: ShotDecision, geometry: object,
               mirrored: bool) -> None:
    """The '__init__' method lays the frame for 'decision'."""
    self.decision, self.geometry = decision, geometry
    self.mirrored = True if mirrored else False
    self.sign = -1.0 if mirrored else 1.0
    self.originX = self.sign * decision.tip[0]
    self.originZ = decision.tip[2]
    self.aimX = self.sign * decision.aim[0]
    self.aimZ = decision.aim[2]
    self.rise = decision.rise
    self.sine = math.sin(math.radians(decision.rise))
    self.cosine = math.cos(math.radians(decision.rise))
    self.tipHigh = decision.tip[1]
    self.edges = tuple(
      self._edge(outX, outZ, geometry.outerX if outX else geometry.outerZ)
      for outX, outZ in ((1.0, 0.0), (-1.0, 0.0), (0.0, 1.0), (0.0, -1.0)))

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PUBLIC METHODS   # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def scenePlace(self, place: tuple) -> tuple:
    """The 'scenePlace' method returns 'place', (back, side, high), in the
    scene."""
    back, side, high = place
    return (self.sign * (self.originX - back * self.aimX
                         - side * self.aimZ), high,
            self.originZ - back * self.aimZ + side * self.aimX)

  def sceneWay(self, way: tuple) -> tuple:
    """The 'sceneWay' method returns a way told in the frame in the
    scene."""
    back, side, high = way
    return (self.sign * (-back * self.aimX - side * self.aimZ), high,
            -back * self.aimZ + side * self.aimX)

  def placeOf(self, scene: tuple) -> tuple:
    """The 'placeOf' method returns a place of the scene as (back, side,
    high)."""
    x = self.sign * scene[0] - self.originX
    z = scene[2] - self.originZ
    return (-x * self.aimX - z * self.aimZ, -x * self.aimZ + z * self.aimX,
            scene[1])

  def stickAt(self, along: float) -> tuple:
    """The 'stickAt' method returns the stick's middle line 'along' mm
    from the tip, the tip at the ball."""
    return (along * self.cosine, 0.0, self.tipHigh + along * self.sine)

  def stickHighAt(self, back: float) -> float:
    """The 'stickHighAt' method returns how high the stick's middle line
    is 'back' mm behind the tip."""
    return self.tipHigh + back * self.sine / max(self.cosine, 1e-6)

  def surfaceAt(self, back: float, side: float) -> float:
    """The 'surfaceAt' method returns how high cloth or wood is there."""
    x, _, z = self.scenePlace((back, side, 0.0))
    return self.geometry.surfaceAt(x, z)

  def depthOf(self, edge: tuple, back: float, side: float) -> float:
    """The 'depthOf' method returns how far inside 'edge' a place is."""
    return edge[2] - back * edge[0] - side * edge[1]

  def outside(self, back: float, side: float) -> float:
    """The 'outside' method returns how far outside the rails a place is,
    below nought over the table."""
    return max(-self.depthOf(edge, back, side) for edge in self.edges)

  def gapAt(self, place: tuple) -> float:
    """The 'gapAt' method returns how far 'place', (back, side, high), is
    from cloth and wood, nought and less inside."""
    back, side, high = place
    return self.geometry.gapOver(self.outside(back, side), high)

  def edgeBehind(self, inward: float) -> float:
    """The 'edgeBehind' method returns how far behind the tip the stick's
    line passes a line 'inward' mm inside the rails' outer edges."""
    return min((edge[2] - inward) / edge[0] for edge in self.edges
               if edge[0] > 1e-6)

  @staticmethod
  def radiusAt(along: float) -> float:
    """The 'radiusAt' method returns the stick's radius there."""
    return ShotDecision.radiusAt(min(max(along, 0.0), STICK_LENGTH))

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PRIVATE METHODS  # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _edge(self, outX: float, outZ: float, reach: float) -> tuple:
    """Returns the outer edge whose way out in the frame's own scene is
    'outX', 'outZ', 'reach' mm from the cloth's middle."""
    return (-self.aimX * outX - self.aimZ * outZ,
            -self.aimZ * outX + self.aimX * outZ,
            reach - self.originX * outX - self.originZ * outZ)
