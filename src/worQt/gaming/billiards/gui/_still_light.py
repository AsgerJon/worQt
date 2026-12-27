"""
The light in a still picture of a billiards table: 'linearOf' and
'writtenOf' between the screen's writing of a colour and its light,
'lightOn' how much falls on a surface, 'shadeOn' what balls and pins
keep from it, 'mirrored' and 'lampsSeen' what shows in a polished one.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math

import numpy

from .. import KeglePin

#  The lamps over the table: the way to each, y towards the viewer and up
#  from the cloth by one, and its share of the light; how wide each is
#  seen, radians; the share of the light that is the room's, from all
#  round; and a fainter light from the viewer's side, its way and share.
LAMPS = (((0.62, 0.30, 1.0), 0.24), ((0.16, 0.52, 1.0), 0.20),
         ((-0.30, 0.74, 1.0), 0.14))
_LAMP_WIDE = 0.20
_ROOM = 0.42
_FRONT = ((0.10, 0.95, 0.28), 0.36)
#  How many shades the light is told apart in as it is written for the
#  screen: so many that a colour in full light comes out as it went in.
_SHADES = 65535


def linearOf(colour: str) -> numpy.ndarray:
  """The 'linearOf' function returns the light, red, green and blue,
  nought to one, that 'colour', '#rrggbb', is the screen's writing
  of."""
  parts = numpy.array([int(colour[k:k + 2], 16) for k in (1, 3, 5)],
                      numpy.float64) / 255.0
  return numpy.where(parts <= 0.04045, parts / 12.92,
                     ((parts + 0.055) / 1.055) ** 2.4).astype(numpy.float32)


def _written() -> numpy.ndarray:
  """Returns the screen's writing, nought to 255, of each of the shades
  of light told apart."""
  light = numpy.arange(_SHADES + 1) / _SHADES
  parts = numpy.where(light <= 0.0031308, 12.92 * light,
                      1.055 * light ** (1.0 / 2.4) - 0.055)
  return (parts * 255.0 + 0.5).astype(numpy.uint32)


_WRITTEN = _written()


def writtenOf(light: numpy.ndarray) -> numpy.ndarray:
  """The 'writtenOf' function returns 'light', a red, a green and a blue
  picture, none below nought, as a screen's 32 bit one has it, a number
  a pixel; light past one is written as one."""
  light = numpy.minimum(light, 1.0) * _SHADES + 0.5
  red, green, blue = (_WRITTEN[part.astype(numpy.uint16)] for part in light)
  return 0xff000000 | (red << 16) | (green << 8) | blue


def eased(share: numpy.ndarray) -> numpy.ndarray:
  """The 'eased' function returns 'share', kept from nought to one,
  eased at both ends."""
  share = numpy.clip(share, 0.0, 1.0)
  return share * share * (3.0 - 2.0 * share)


def pinOutline() -> tuple[numpy.ndarray, numpy.ndarray]:
  """The 'pinOutline' function returns a pin's outline, heights and
  radii, going on past its top and its foot, the radii falling below
  nought off the pin."""
  pin = KeglePin()
  heights = [height for height, _ in pin.profile]
  radii = [radius for _, radius in pin.profile]
  return (numpy.array([-20.0, -1.6, *heights, pin.height() + 30.0]),
          numpy.array([-30.0, 0.0, *radii, -30.0]))


def _unit(way: tuple) -> numpy.ndarray:
  """Returns 'way' at length one."""
  way = numpy.array(way, numpy.float32)
  return way / numpy.linalg.norm(way)


def _levelLight() -> float:
  """Returns the light that falls on flat cloth in the open, before it
  is made one."""
  front, share = _FRONT
  return (_ROOM + share * float(_unit(front)[2])
          + sum(part * float(_unit(way)[2]) for way, part in LAMPS))


def lightOn(normals: numpy.ndarray,
            shade: tuple | None = None) -> numpy.ndarray:
  """The 'lightOn' function returns how much light falls on what faces
  'normals', one on flat cloth in the open; in 'shade', if any, as
  'shadeOn' tells it: how much of the room's light is left, and how much
  of each lamp's."""
  front, share = _FRONT
  out = _ROOM * (0.62 + 0.38 * normals[:, 2])
  facing = numpy.maximum(normals @ _unit(front), 0.0) * share
  out = out + facing
  if shade is not None:
    out = out * shade[0]
  for k, (way, part) in enumerate(LAMPS):
    lamp = part * numpy.maximum(normals @ _unit(way), 0.0)
    out = out + (lamp if shade is None else lamp * shade[1 + k])
  return (out / _levelLight()).astype(numpy.float32)


def shadeOn(normal: numpy.ndarray, points: numpy.ndarray, balls: tuple,
            pins: tuple) -> tuple[numpy.ndarray, ...]:
  """The 'shadeOn' function returns how much of the light is left at
  'points' on a surface facing 'normal': of the room's, then of each
  lamp's, soft, as a lamp is some way across. 'balls' have a middle and
  a radius each, 'pins' stand at an x and a y."""
  room = numpy.ones(points.shape[0], numpy.float32)
  lamps = [room.copy() for _ in LAMPS]
  for middle, radius in balls:
    way = numpy.array(middle, numpy.float32) - points
    far = numpy.maximum(numpy.sqrt(numpy.einsum('ij,ij->i', way, way)),
                        radius)
    share = radius / far
    room *= 1.0 - numpy.clip((way @ normal) / far, 0.0, 1.0) * share * share
    seen = numpy.arcsin(share) + _LAMP_WIDE
    for lamp, (to, _) in zip(lamps, LAMPS):
      apart = numpy.arccos(numpy.clip((way @ _unit(to)) / far, -1.0, 1.0))
      lamp *= 1.0 - eased((seen - apart) / (2.0 * _LAMP_WIDE))
  heights, radii = pinOutline()
  for x, y in pins:
    dx, dy = x - points[:, 0], y - points[:, 1]
    near = numpy.maximum(numpy.hypot(dx, dy), 9.0)
    room *= 1.0 - 0.75 * (9.0 / near) ** 2
    for lamp, (to, _) in zip(lamps, LAMPS):
      flat = math.hypot(to[0], to[1])
      far = (dx * to[0] + dy * to[1]) / flat
      aside = numpy.abs(dx * to[1] - dy * to[0]) / flat
      wide = numpy.interp(points[:, 2] + far * to[2] / flat, heights,
                          radii)
      soft = numpy.maximum(_LAMP_WIDE * numpy.abs(far)
                           * math.hypot(flat, 1.0) / flat, 1.0)
      #  A pin seen narrower than the lamp hides only some of it.
      hidden = eased(0.5 + 0.5 * (wide - aside) / soft) * numpy.minimum(
        numpy.maximum(wide, 0.0) / soft, 1.0)
      lamp *= 1.0 - numpy.where(far > 0.0, hidden, 0.0)
  return (room, *lamps)


def mirrored(rays: numpy.ndarray, normals: numpy.ndarray) -> numpy.ndarray:
  """The 'mirrored' function returns the ways 'rays', each of length
  one, go on from mirrors facing 'normals'."""
  return rays - 2.0 * numpy.einsum('ij,ij->i', rays, normals)[:, None] \
    * normals


def lampsSeen(ways: numpy.ndarray, blur: float) -> numpy.ndarray:
  """The 'lampsSeen' function returns how much of the lamps the 'ways'
  look at, nought to one: a row of oblong ones over the table, seen
  'blur' out of focus."""
  up = numpy.maximum(ways[:, 2], 1e-3)
  along, across = ways[:, 0] / up, ways[:, 1] / up
  out = numpy.zeros(up.shape, numpy.float32)
  for (x, y, _), _ in LAMPS:
    past = numpy.maximum(numpy.abs(along - x) - 0.10, 0.0) ** 2
    past = past + numpy.maximum(numpy.abs(across - y) - 0.03, 0.0) ** 2
    out += numpy.exp(-past / (0.5 * blur * blur))
  return numpy.where(ways[:, 2] > 0.0, numpy.minimum(out, 1.0), 0.0)
