"""
StillLens is a lens drawn over a picture: the round glass a small spot
is shown enlarged in, its rim, and the lines from it to the spot.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math

import numpy


class StillLens:
  """
  StillLens is where in a picture 'size' pixels across and down a lens
  is, as a drawing has one: its glass round 'middle', 'reach' to its
  rim, all pixels; a ring 'near' round the 'spot' it shows enlarged; and
  the two lines that touch both. The rim is 'thick' and the ring and the
  lines 'thin'.

  'window' is the part of the picture they lie in, 'glassWindow' the
  square of the glass, and 'glass', 'rim' and 'leads' tell how much of
  each pixel there they cover, nought to one.
  """

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  NAMESPACE  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  __slots__ = ('__lens_window__', '__lens_glass__', '__lens_off__',
               '__lens_leads__', '__lens_reach__', '__lens_lines__')

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  CONSTRUCTORS   # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def __init__(self, size: tuple[int, int], middle: tuple, reach: float,
               spot: tuple, near: float, thick: float,
               thin: float) -> None:
    """The '__init__' method lays the lens where it is told, its middle
    on the nearest corner between four pixels; one reaching out of the
    picture raises a 'ValueError'."""
    (wide, tall), half = size, math.ceil(reach + thick)
    x, y = (round(part) for part in middle)
    if not (half <= x <= wide - half and half <= y <= tall - half):
      raise ValueError('a lens %d wide at %d, %d reaches out of a picture '
                       'of %d by %d' % (2 * half, x, y, wide, tall))
    self.__lens_reach__, self.__lens_lines__ = reach, (thick, thin)
    self.__lens_glass__ = slice(y - half, y + half), slice(x - half,
                                                           x + half)
    room, (at, down) = near + thin + 1.0, spot
    self.__lens_window__ = window = tuple(
      slice(max(int(min(low, spotted - room)), 0),
            min(int(max(high, spotted + room)) + 1, most))
      for low, high, spotted, most in ((y - half, y + half, down, tall),
                                       (x - half, x + half, at, wide)))
    rows, columns = numpy.mgrid[window].astype(numpy.float32) + 0.5
    self.__lens_off__ = numpy.hypot(columns - x, rows - y)
    leads = numpy.abs(numpy.hypot(columns - at, rows - down) - near)
    for side in (-1.0, 1.0):
      leads = numpy.minimum(leads, _offLine(columns, rows, *_touching(
        (at, down, near), (x, y, reach), side)))
    self.__lens_leads__ = leads

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  GETTERS  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def window(self, ) -> tuple[slice, slice]:
    """The 'window' method returns the rows and the columns of the
    picture the lens, the ring and the lines lie in."""
    return self.__lens_window__

  def glassWindow(self, ) -> tuple[slice, slice]:
    """The 'glassWindow' method returns the rows and the columns of the
    square round the glass and its rim, as many of each, its middle the
    lens'."""
    return self.__lens_glass__

  def glass(self, ) -> numpy.ndarray:
    """The 'glass' method returns how much of each pixel of
    'glassWindow' the glass covers, to the middle of its rim."""
    down, across = self.__lens_window__
    rows, columns = self.__lens_glass__
    off = self.__lens_off__[rows.start - down.start:rows.stop - down.start,
                            columns.start - across.start:
                            columns.stop - across.start]
    return numpy.clip(self.__lens_reach__ - off + 0.5, 0.0, 1.0)

  def rim(self, wider: float = 0.0) -> numpy.ndarray:
    """The 'rim' method returns how much of each pixel of 'window' the
    glass' rim covers, 'wider' pixels to either side than it is."""
    thick, _ = self.__lens_lines__
    return numpy.clip(0.5 * thick + wider + 0.5 - numpy.abs(
      self.__lens_off__ - self.__lens_reach__), 0.0, 1.0)

  def leads(self, wider: float = 0.0) -> numpy.ndarray:
    """The 'leads' method returns how much of each pixel of 'window' the
    ring round the spot and the lines from it to the glass cover, 'wider'
    pixels to either side than they are."""
    _, thin = self.__lens_lines__
    return numpy.clip(0.5 * thin + wider + 0.5 - self.__lens_leads__,
                      0.0, 1.0)


def _touching(small: tuple, large: tuple, side: float) -> tuple:
  """Returns the ends of a line that touches two rounds, each its middle
  and how far it reaches, on the same 'side' of both, -1 or 1."""
  (ax, ay, near), (bx, by, far) = small, large
  dx, dy = bx - ax, by - ay
  apart = math.hypot(dx, dy)
  if apart <= abs(far - near):
    raise ValueError('no line touches a round inside another')
  lean = (near - far) / apart
  flat = side * math.sqrt(1.0 - lean * lean)
  nx = (dx * lean - dy * flat) / apart
  ny = (dy * lean + dx * flat) / apart
  return (ax + near * nx, ay + near * ny), (bx + far * nx, by + far * ny)


def _offLine(columns: numpy.ndarray, rows: numpy.ndarray, start: tuple,
             stop: tuple) -> numpy.ndarray:
  """Returns how far each pixel is from the line from 'start' to
  'stop'."""
  (ax, ay), (bx, by) = start, stop
  dx, dy = bx - ax, by - ay
  share = ((columns - ax) * dx + (rows - ay) * dy) / (dx * dx + dy * dy)
  share = numpy.clip(share, 0.0, 1.0)
  return numpy.hypot(columns - ax - share * dx, rows - ay - share * dy)
