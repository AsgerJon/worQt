"""
Viewpoint is where a picture is seen from: which way each of its pixels
looks, and where in it a point is.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import numpy


class Viewpoint:
  """
  Viewpoint is where a picture 'wide' by 'tall' pixels is seen from:
  from 'place' towards 'target', upright, taking in 'across' mm from its
  left edge to its right where the target is; in true perspective. The
  points are in mm, x to the right, y towards the viewer and z up.

  'rays' are the ways its pixels look, 'meeting' where they meet a
  plane, 'seen' where in the picture a point is, and 'cover' how much of
  each pixel a flat shape covers.
  """

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  NAMESPACE  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  __slots__ = ('__view_place__', '__view_axes__', '__view_size__',
               '__view_reach__', '__view_rays__')

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  CONSTRUCTORS   # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def __init__(self, place: tuple, target: tuple, across: float, wide: int,
               tall: int) -> None:
    """The '__init__' method stands at 'place' and looks at
    'target'."""
    self.__view_place__ = numpy.array(place, numpy.float32)
    ahead = numpy.array(target, numpy.float32) - self.__view_place__
    apart = float(numpy.linalg.norm(ahead))
    ahead = ahead / apart
    up = numpy.array((0.0, 0.0, 1.0), numpy.float32)
    right = numpy.cross(up, ahead)
    right = right / numpy.linalg.norm(right)
    self.__view_axes__ = right, numpy.cross(ahead, right), ahead
    self.__view_size__ = int(wide), int(tall)
    #  Pixels a mm takes a mm in front of the viewer.
    self.__view_reach__ = wide * apart / float(across)
    sides = numpy.arange(wide, None, 1, numpy.float32) + 0.5 - 0.5 * wide
    downs = numpy.arange(tall, None, 1, numpy.float32) + 0.5 - 0.5 * tall
    first, second, third = self.__view_axes__
    reach = self.__view_reach__
    rays = (third[None, None, :]
            + sides[None, :, None] / reach * first[None, None, :]
            - downs[:, None, None] / reach * second[None, None, :])
    self.__view_rays__ = rays.astype(numpy.float32)

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PUBLIC METHODS   # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def place(self, ) -> numpy.ndarray:
    """The 'place' method returns where the picture is seen from."""
    return self.__view_place__

  def rays(self, ) -> numpy.ndarray:
    """The 'rays' method returns the way each pixel looks, down by
    across by three, as far as one mm ahead."""
    return self.__view_rays__

  def pixelsAt(self, point: tuple) -> float:
    """The 'pixelsAt' method returns how many pixels a mm takes at
    'point'."""
    _, _, ahead = self.__view_axes__
    away = float(numpy.dot(numpy.array(point) - self.__view_place__, ahead))
    return self.__view_reach__ / away

  def seen(self, point: tuple) -> tuple[float, float]:
    """The 'seen' method returns where in the picture 'point' is, pixels
    from its left and from its top; a point not in front of the viewer
    raises."""
    way = numpy.array(point, numpy.float64) - self.__view_place__
    right, up, ahead = (float(numpy.dot(way, axis))
                        for axis in self.__view_axes__)
    if ahead <= 0.0:
      raise ValueError('%r is behind the viewer' % (point,))
    wide, tall = self.__view_size__
    return (0.5 * wide + self.__view_reach__ * right / ahead,
            0.5 * tall - self.__view_reach__ * up / ahead)

  def meeting(self, normal: tuple, level: float,
              where: tuple) -> numpy.ndarray:
    """The 'meeting' method returns where the pixels 'where', their rows
    and columns, look at the plane 'level' mm out along 'normal', a
    point each."""
    rays = self.__view_rays__[where]
    normal = numpy.array(normal, numpy.float32)
    far = (level - float(normal @ self.__view_place__)) / (rays @ normal)
    return self.__view_place__ + far[:, None] * rays

  def cover(self, corners: tuple) -> numpy.ndarray:
    """The 'cover' method returns how much of each pixel the flat shape
    of 'corners', points in order round it, covers: nought to one, its
    edges smooth. It bulges nowhere inwards."""
    points = [self.seen(corner) for corner in corners]
    turning = sum(ax * by - bx * ay for (ax, ay), (bx, by) in zip(
      points, points[1:] + points[:1]))
    if turning < 0.0:
      points.reverse()
    wide, tall = self.__view_size__
    sides = numpy.arange(wide, None, 1, numpy.float32) + 0.5
    downs = numpy.arange(tall, None, 1, numpy.float32)[:, None] + 0.5
    inside = numpy.full((tall, wide), 1e6, numpy.float32)
    for (ax, ay), (bx, by) in zip(points, points[1:] + points[:1]):
      dx, dy = bx - ax, by - ay
      size = (dx * dx + dy * dy) ** 0.5
      if size > 1e-9:
        inside = numpy.minimum(
          inside, ((downs - ay) * dx - (sides - ax) * dy) / size)
    return numpy.clip(inside + 0.5, 0.0, 1.0)
