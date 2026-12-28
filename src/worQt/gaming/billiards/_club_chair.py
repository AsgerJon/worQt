"""
ClubChair is the chair by the wall the opponent waits in: its sizes, where
it stands, what it is made of.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math

import numpy

from ._table_shapes import prismMesh
from ._upholstery import upholstered

#  mm, ALL CHOICES: a plain club chair, no arm rests. How wide it is, how
#  high the leather one sits on is, sat upon, how high the back ends; from
#  the middle of its floor to the front of the seat and to the face of the
#  back at the seat; how far the back leans, how thick it is.
WIDE, SEAT, HIGH = 480.0, 445.0, 880.0
FRONT, BACK = 272.0, 160.0
LEANS = math.radians(8.0)
THICK = 50.0
CUSHION = 62.0  # the seat's leather, its top down
FRAME = 56.0  # the wood under it
LEG = 36.0  # how thick a leg is at the top, two thirds of it at the floor
SPLAY = 62.0  # how far back a rear leg's foot stands from its top
PADDED = 34.0  # the leather on the back
ABOVE = 24.0  # from the seat up to the back's leather
SOFT = 24.0  # the rounding of the seat's leather, the back's half of it


class ClubChair:
  """
  ClubChair is a chair standing on the floor at height 'floor' with its
  middle at 'x', 'z', turned 'yaw' degrees about the vertical, nought
  facing the head (negative 'z'), to the left above nought: in the scene's
  axes, or the room's.

  'at' tells where a place told in the chair's own measure is: to the right
  of its middle, over the floor, and ahead of it, as one sitting in it has
  them. 'pieces' are what it is made of, each what a 'ConvexPrism' is made
  from; 'boxes' the same, coarser, for a ball falling on it; 'footprint'
  the floor it takes; and 'meshes' its triangles, wood and leather, of one
  standing at nought and facing the head.
  """

  __slots__ = ('x', 'z', 'yaw', 'floor', 'right', 'ahead')

  def __init__(self, x: float, z: float, yaw: float, floor: float) -> None:
    """The '__init__' method stands it there."""
    self.x, self.z, self.yaw, self.floor = x, z, yaw, floor
    turn = math.radians(yaw)
    self.ahead = -math.sin(turn), 0.0, -math.cos(turn)
    self.right = math.cos(turn), 0.0, -math.sin(turn)

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PUBLIC METHODS   # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def at(self, right: float, up: float, ahead: float) -> tuple:
    """The 'at' method returns where a place of the chair's own is."""
    return (self.x + right * self.right[0] + ahead * self.ahead[0],
            self.floor + up,
            self.z + right * self.right[2] + ahead * self.ahead[2])

  def movedBy(self, x: float) -> ClubChair:
    """The 'movedBy' method returns it so far across: the room's chair as
    a table's own scene has it."""
    return ClubChair(self.x + x, self.z, self.yaw, self.floor)

  def pieces(self, ) -> tuple:
    """The 'pieces' method returns its pieces, each (name, cross-section,
    origin, the ways of its two measures and of its length, half the
    length): the cross-section seen from its right, ahead and up."""
    return tuple(
      ('chair ' + name, profile, self.at(middle, 0.0, 0.0), self.ahead,
       (0.0, 1.0, 0.0), self.right, half)
      for name, _, profile, middle, half in _pieces())

  def boxes(self, ) -> tuple:
    """The 'boxes' method returns the seat, the back and the four legs, a
    box each, in the chair's own measure: (least, greatest), each (right,
    up, ahead)."""
    half, under = 0.5 * WIDE, SEAT - CUSHION - FRAME
    rear, thin = rearmost(), LEG * 5.0 / 6.0
    out = [((-half, under, -BACK - THICK), (half, SEAT, FRONT)),
           ((-half, SEAT, -rear), (half, HIGH, -BACK))]
    for side in (-1.0, 1.0):
      right = side * (half - 0.5 * LEG - 10.0)
      for ahead in (FRONT - 18.0 - 0.5 * LEG, -BACK - THICK - 0.25 * SPLAY):
        out.append(((right - 0.5 * thin, 0.0, ahead - 0.5 * thin),
                    (right + 0.5 * thin, under, ahead + 0.5 * thin)))
    return tuple(out)

  def footprint(self, ) -> tuple[float, float, float, float]:
    """The 'footprint' method returns the least and the greatest 'x', the
    least and the greatest 'z' of it seen from above."""
    corners = [self.at(0.5 * side * WIDE, 0.0, ahead)
               for side in (-1.0, 1.0) for ahead in (-rearmost(), FRONT)]
    xs, zs = [place[0] for place in corners], [
      place[2] for place in corners]
    return min(xs), max(xs), min(zs), max(zs)

  @staticmethod
  def meshes() -> dict:
    """The 'meshes' method returns the triangles of its wood, 'chairWood',
    and of its leather, 'chairLeather', as '_table_shapes' makes them,
    standing at nought on the floor at height nought, facing the head."""
    wood = []
    for _, material, profile, middle, half in _pieces():
      if material == 'wood':
        mesh = prismMesh(profile, 2.0 * half, False, 30.0)
        mesh[:, 2] += middle
        wood.append(_stood(mesh))
    deep = FRONT + BACK
    seat = upholstered((WIDE, CUSHION, deep), SOFT)
    seat[:, 1] += SEAT - 0.5 * CUSHION
    seat[:, 2] -= FRONT - 0.5 * deep
    tall = (HIGH - SEAT - ABOVE) / math.cos(LEANS) - LEG
    back = upholstered((WIDE - 2.0 * LEG, tall, PADDED), 0.5 * SOFT)
    #  Leant back, its face where the back's face is.
    cosine, sine = math.cos(LEANS), math.sin(LEANS)
    for k in (1, 4):
      up, behind = back[:, k].copy(), back[:, k + 1].copy()
      back[:, k] = cosine * up - sine * behind
      back[:, k + 1] = cosine * behind + sine * up
    along = 0.5 * tall + ABOVE
    back[:, 1] += SEAT + along * cosine - 0.5 * PADDED * sine
    back[:, 2] += BACK + along * sine + 0.5 * PADDED * cosine
    return {'chairWood': numpy.concatenate(wood),
            'chairLeather': numpy.concatenate((seat, back))}


def rearmost() -> float:
  """The 'rearmost' function returns how far behind its middle the chair
  ends, mm: the top of its back, or the feet of its rear legs."""
  return max(BACK + (HIGH - SEAT) * math.tan(LEANS) + THICK,
             BACK + THICK + SPLAY)


def _pieces() -> tuple:
  """Returns the chair's pieces, each (name, material, cross-section,
  how far right of its middle, half as wide): the cross-section (ahead,
  up), going round anticlockwise as seen with ahead to the right."""
  low = SEAT - CUSHION
  under = low - FRAME
  half = 0.5 * WIDE
  cosine, sine = math.cos(LEANS), math.sin(LEANS)
  thin = LEG * 2.0 / 3.0

  def leant(up: float, behind: float) -> tuple[float, float]:
    """Returns a place 'behind' the face of the back at height 'up'."""
    return (-BACK - (up - SEAT) * sine / cosine - behind, up)

  seat = [(-BACK, low), (FRONT, low), (FRONT, SEAT), (-BACK, SEAT)]
  frame = [(-BACK - THICK, under), (FRONT - 12.0, under),
           (FRONT - 12.0, low), (-BACK - THICK, low)]
  back = [leant(SEAT + ABOVE, PADDED), leant(SEAT + ABOVE, 0.0),
          leant(HIGH - LEG, 0.0), leant(HIGH - LEG, PADDED)]
  post = [leant(under, THICK), leant(under, 6.0), leant(HIGH, 6.0),
          leant(HIGH, THICK)]
  rail = [leant(HIGH - LEG, THICK), leant(HIGH - LEG, 6.0),
          leant(HIGH, 6.0), leant(HIGH, THICK)]
  fore = FRONT - 18.0
  front = [(fore - thin, 0.0), (fore, 0.0), (fore, under),
           (fore - LEG, under)]
  heel = -BACK - THICK
  rear = [(heel - SPLAY, 0.0), (heel - SPLAY + thin, 0.0),
          (heel + LEG, under), (heel, under)]
  side = half - 0.5 * LEG
  pieces = [('seat', 'leather', seat, 0.0, half),
            ('frame', 'wood', frame, 0.0, half - 8.0),
            ('back', 'leather', back, 0.0, half - LEG),
            ('rail', 'wood', rail, 0.0, half - LEG)]
  for sign in (-1.0, 1.0):
    pieces += [('post', 'wood', post, sign * side, 0.5 * LEG),
               ('front leg', 'wood', front, sign * (side - 10.0),
                0.5 * LEG),
               ('rear leg', 'wood', rear, sign * (side - 10.0), 0.5 * LEG)]
  return tuple(pieces)


def _stood(mesh: numpy.ndarray) -> numpy.ndarray:
  """Returns a piece 'prismMesh' made, its cross-section ahead and up and
  its length to the right, turned into the chair's place in the scene."""
  out = mesh.copy()
  for k in (0, 3):
    out[:, k], out[:, k + 2] = mesh[:, k + 2], -mesh[:, k]
  return out
