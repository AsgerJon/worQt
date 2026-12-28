"""
vectors holds the small sums on places and ways, plain tuples of three,
that the postures are made of.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math

UP = (0.0, 1.0, 0.0)


def less(one: tuple, other: tuple) -> tuple:
  """The 'less' function returns the way from 'other' to 'one'."""
  return one[0] - other[0], one[1] - other[1], one[2] - other[2]


def plus(place: tuple, way: tuple, far: float) -> tuple:
  """The 'plus' function returns 'place' moved 'far' along 'way'."""
  return (place[0] + far * way[0], place[1] + far * way[1],
          place[2] + far * way[2])


def summed(first: float, one: tuple, second: float, other: tuple,
           third: float, last: tuple) -> tuple:
  """The 'summed' function returns three ways added, each so many times."""
  return (first * one[0] + second * other[0] + third * last[0],
          first * one[1] + second * other[1] + third * last[1],
          first * one[2] + second * other[2] + third * last[2])


def dot(one: tuple, other: tuple) -> float:
  """The 'dot' function returns the product of two ways."""
  return one[0] * other[0] + one[1] * other[1] + one[2] * other[2]


def cross(one: tuple, other: tuple) -> tuple:
  """The 'cross' function returns the way square to both."""
  return (one[1] * other[2] - one[2] * other[1],
          one[2] * other[0] - one[0] * other[2],
          one[0] * other[1] - one[1] * other[0])


def lengthOf(way: tuple) -> float:
  """The 'lengthOf' function returns how long 'way' is."""
  return math.sqrt(way[0] * way[0] + way[1] * way[1] + way[2] * way[2])


def unit(way: tuple) -> tuple:
  """The 'unit' function returns 'way' made of length one; a way of no
  length raises."""
  long = lengthOf(way)
  if long < 1e-9:
    raise ValueError('a way of no length points nowhere')
  return way[0] / long, way[1] / long, way[2] / long


def mixed(one: tuple, other: tuple, share: float) -> tuple:
  """The 'mixed' function returns the place 'share' of the way from 'one'
  to 'other'."""
  return (one[0] + share * (other[0] - one[0]),
          one[1] + share * (other[1] - one[1]),
          one[2] + share * (other[2] - one[2]))


def swung(one: tuple, other: tuple, share: float) -> tuple:
  """The 'swung' function returns the way 'share' of the turn from 'one'
  to 'other', both of length one, by the shortest turn, evenly."""
  lean = min(max(dot(one, other), -1.0), 1.0)
  if lean > 0.99999:
    return unit(mixed(one, other, share))
  if lean < -0.9999:
    side = cross(one, UP if abs(one[1]) < 0.9 else (1.0, 0.0, 0.0))
    return unit(plus(_scaled(one, math.cos(math.pi * share)), unit(side),
                     math.sin(math.pi * share)))
  angle = math.acos(lean)
  sine = math.sin(angle)
  return unit(plus(_scaled(one, math.sin((1.0 - share) * angle) / sine),
                   other, math.sin(share * angle) / sine))


def turnedBy(way: tuple, cosine: float, sine: float) -> tuple:
  """The 'turnedBy' function returns 'way' turned to the left about the
  vertical by the angle whose cosine and sine these are."""
  return (cosine * way[0] + sine * way[2], way[1],
          cosine * way[2] - sine * way[0])


def wayOf(yaw: float) -> tuple:
  """The 'wayOf' function returns the way one faces turned 'yaw', radians:
  nought towards the head, to the left above nought."""
  return -math.sin(yaw), 0.0, -math.cos(yaw)


def yawOf(way: tuple) -> float:
  """The 'yawOf' function returns how far one facing along 'way' is
  turned, radians."""
  return math.atan2(-way[0], -way[2])


def bentLimb(start: tuple, end: tuple, upper: float, lower: float,
             pole: tuple) -> tuple:
  """The 'bentLimb' function returns the joint between two bones, 'upper'
  and 'lower' long, from 'start' to 'end', by the cosine rule, bent
  towards 'pole'; and the end, which is 'end' itself unless that is out
  of the bones' reach: then the limb points at it."""
  way = less(end, start)
  apart = lengthOf(way)
  axis = unit(way) if apart > 1e-6 else (0.0, -1.0, 0.0)
  held = min(max(apart, abs(upper - lower) + 1.0), upper + lower - 0.05)
  along = (upper * upper - lower * lower + held * held) / (2.0 * held)
  side = math.sqrt(max(upper * upper - along * along, 0.0))
  off = plus(pole, axis, -dot(pole, axis))
  long = lengthOf(off)
  if long < 1e-6:
    raise ValueError('a limb along its pole %r bends nowhere' % (pole,))
  joint = plus(plus(start, axis, along), off, side / long)
  return joint, end if held == apart else plus(start, axis, held)


def eased(share: float) -> float:
  """The 'eased' function returns 'share', nought to one, as a hand goes
  from one place to another: from rest to rest with the least jerk."""
  if share <= 0.0:
    return 0.0
  if share >= 1.0:
    return 1.0
  return share * share * share * (10.0 + share * (6.0 * share - 15.0))


def softened(share: float) -> float:
  """The 'softened' function returns 'share', nought to one, eased in and
  out, less strongly than 'eased'."""
  if share <= 0.0:
    return 0.0
  if share >= 1.0:
    return 1.0
  return share * share * (3.0 - 2.0 * share)


def stepped(value: float, rows: tuple) -> float:
  """The 'stepped' function returns what 'rows', (value, result) rising
  in value, give at 'value': straight between the rows, the end rows'
  own beyond them."""
  if value <= rows[0][0]:
    return rows[0][1]
  for (low, first), (high, last) in zip(rows, rows[1:]):
    if value <= high:
      return first + (last - first) * (value - low) / (high - low)
  return rows[-1][1]


def _scaled(way: tuple, times: float) -> tuple:
  """Returns 'way' that many times as long."""
  return times * way[0], times * way[1], times * way[2]
