"""
Trench is the way a ball goes on the cloth as a shot sends it, a ball
wide, to where it first meets a cushion or a ball or comes to rest;
'Trenches' finds ball 1's along the aim and, when it meets a ball, that
ball's, ball 2's, and ball 1's on from the hit.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
from functools import lru_cache
from typing import NamedTuple

import numpy

from ._carom_table import STILL, Ball, CaromTable, isParked
from ._cloth import Cloth
from ._cue import Cue
from ._trails import ribbonMesh

#  Phases a ball goes through on the cloth before it rests, at most.
_PHASES = 4
#  Places a slide is followed by: a slide curves, a roll runs straight.
_SLIDE_PLACES = 48
#  The least speed, mm/s, and spin, rad/s, a ball leaves a hit with to
#  have a way after it.
_LEAST_SPEED = 1.0
_LEAST_SPIN = 0.05
#  Halvings that find the moment ball 1 meets a ball on its way
#  ('_metAt'): each halves a stretch of seconds at the most, so the
#  moment is known as fine as a number holds.
_HALVINGS = 60


class Trench(NamedTuple):
  """
  Trench is the way ball 'name' goes, 'points', where its middle passes,
  (x, y) on the table, from where it sets off to where it 'end's: at a
  'cushion', touching it; at a 'ball', 'met', touching it; at a 'stop',
  at rest before it meets anything; or, on the stepped table alone,
  'off', gone over a cushion, or a 'pocket', gone into it.
  """

  name: str
  points: tuple[tuple[float, float], ...]
  end: str
  met: str = ''

  def startPlace(self, ) -> tuple[float, float]:
    """The 'startPlace' method returns where the ball sets off."""
    return self.points[0]

  def endPlace(self, ) -> tuple[float, float]:
    """The 'endPlace' method returns where the ball's middle is as the
    trench ends."""
    return self.points[-1]

  def distance(self, ) -> float:
    """The 'distance' method returns how far the ball's middle goes
    along the trench."""
    places = numpy.asarray(self.points, float)
    steps = numpy.diff(places, axis=0)
    return float(numpy.hypot(steps[:, 0], steps[:, 1]).sum())


class Trenches(NamedTuple):
  """
  Trenches finds the ways balls go on 'table' as a shot struck with
  'cue' sends them over 'cloth' (the user: the shadow both eyes see, a
  trench, telling whereabouts ball 1 stops, and ball 2's too, and both
  after the hit). Ball 1, sent along the aim at a speed and a point
  struck as 'Cue.sent' sends it, the stick level or its butt lifted,
  goes on to the first cushion it would touch, the first ball it would
  meet, or where it comes to rest on the cloth, as 'Cloth' moves it
  exactly, sliding then rolling ('trenchesOf'): straight, or bending
  while it slides when it spins about its own way, as a ball struck to
  the side with the butt up does (the user: the dissipation of that
  rotation takes the ball off its straight path), and a little as one
  struck level with both top and side. Meeting a ball, the two part as
  frictionless equal
  balls: the ball met sets off along the line of their middles with
  ball 1's speed along it, sliding without spin; ball 1 keeps its speed
  across that line and all its spin, so follow and draw bend its way
  till it rolls; each on to the first cushion, ball or rest. A guide:
  the cushions, the balls' throw and the spin passed on in the hit are
  not in it.
  """

  table: CaromTable = CaromTable()
  cloth: Cloth = Cloth()
  cue: Cue = Cue()

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PUBLIC METHODS   # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def trenchesOf(self, balls: tuple[Ball, ...], cue: str, aimX: float,
                 aimY: float, speed: float, top: float, side: float,
                 rise: float = 0.0) -> tuple[Trench, ...]:
    """The 'trenchesOf' method returns the trenches of a shot, 'cue' of
    'balls' sent along 'aimX', 'aimY' at 'speed' mm/s, struck at 'top'
    and 'side' as shares of the radius, the butt lifted 'rise' degrees:
    ball 1's, along the way the cloth takes it, to the first thing it
    meets or its rest; if that is a ball, that ball's on from the hit
    and, if it goes on at all, ball 1's on from it. None if there is no
    such ball or no aim."""
    named = {ball.name: ball for ball in balls}
    first = named.get(cue)
    size = math.hypot(aimX, aimY)
    if first is None or size <= 0.0 or isParked(first.x, first.y):
      return ()
    dx, dy = aimX / size, aimY / size
    radius = self.table.radius
    places, stretches = _sentWay(self.cloth, self.cue, speed, top, side,
                                 radius, rise)
    way = tuple((first.x + px * dx - py * dy, first.y + px * dy + py * dx)
                for px, py in places)
    others = [ball for ball in balls if ball.name != cue]
    trench = self._trenchOf(cue, way, others)
    if trench.end != 'ball':
      return (trench,)
    met = named[trench.met]
    #  Where and how ball 1 is as it meets the ball, on the cloth's own
    #  way, not on the chord the trench was cut on: in the aim's axes.
    cx, cy = met.x - first.x, met.y - first.y
    (px, py), (qx, qy) = trench.points[-2:]
    x, y, vx, vy, wx, wy, wz = _metAt(
      self.cloth, stretches[len(trench.points) - 2],
      math.hypot(qx - px, qy - py),
      (cx * dx + cy * dy, cy * dx - cx * dy), radius)
    gx, gy = first.x + x * dx - y * dy, first.y + x * dy + y * dx
    trench = Trench(cue, trench.points[:-1] + ((gx, gy),), 'ball',
                    trench.met)
    nx, ny = met.x - gx, met.y - gy
    apart = math.hypot(nx, ny)
    if apart <= 0.0:
      return (trench,)
    nx, ny = nx / apart, ny / apart
    vx, vy = vx * dx - vy * dy, vx * dy + vy * dx
    wx, wy = wx * dx - wy * dy, wx * dy + wy * dx
    passed = vx * nx + vy * ny
    if passed <= 0.0:
      return (trench,)
    rest = [ball for ball in others if ball.name != met.name]
    hit = Ball(met.name, met.x, met.y, STILL, passed * nx, passed * ny)
    out = [trench, self._trenchOf(met.name, self._wayOf(hit), rest)]
    on = Ball(cue, gx, gy, STILL, vx - passed * nx, vy - passed * ny, wx,
              wy, wz)
    moving = math.hypot(on.vx, on.vy) > _LEAST_SPEED
    spinning = math.hypot(on.wx, on.wy) > _LEAST_SPIN
    if moving or spinning:
      after = self._trenchOf(cue, self._wayOf(on), rest)
      if after.distance() > 0.0:
        out.append(after)
    return tuple(out)

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PRIVATE METHODS  # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _wayOf(self, ball: Ball) -> tuple[tuple[float, float], ...]:
    """Returns where the middle of 'ball' passes on the cloth until it
    rests, cushions and balls left out: each slide followed by
    '_SLIDE_PLACES' places, each roll, straight, by its ends."""
    return _followed(self.cloth, ball, self.table.radius)[0]

  def _trenchOf(self, name: str, way: tuple,
                others: list[Ball]) -> Trench:
    """Returns the trench of ball 'name' going along 'way': cut where it
    first touches a cushion or meets one of 'others', else to its end,
    where it rests."""
    table = self.table
    radius = table.radius
    rise = table.nose - radius
    inside = math.sqrt(max(radius * radius - rise * rise, 0.0))
    walls = ((0, inside, -1.0), (0, table.width - inside, 1.0),
             (1, inside, -1.0), (1, table.length - inside, 1.0))
    circles = [(ball.x, ball.y, ball.name) for ball in others
               if not isParked(ball.x, ball.y)]
    reach = 2.0 * radius
    points = [way[0]]
    for (px, py), (qx, qy) in zip(way[:-1], way[1:]):
      first, end, met = math.inf, 'stop', ''
      for axis, line, out in walls:
        start, stop = (px, qx) if axis == 0 else (py, qy)
        going = (stop - start) * out
        if going <= 0.0:
          continue
        beyond = (start - line) * out
        if beyond >= 0.0:
          share = 0.0
        else:
          share = -beyond / going
        if share <= 1.0 and share < first:
          first, end, met = share, 'cushion', ''
      ex, ey = qx - px, qy - py
      square = ex * ex + ey * ey
      for cx, cy, other in circles:
        fx, fy = px - cx, py - cy
        near = fx * ex + fy * ey
        gap = fx * fx + fy * fy - reach * reach
        if gap <= 0.0:
          share = 0.0 if near < 0.0 else math.inf
        elif square <= 0.0 or near >= 0.0:
          continue
        else:
          room = near * near - square * gap
          if room < 0.0:
            continue
          share = (-near - math.sqrt(room)) / square
        if share <= 1.0 and share < first:
          first, end, met = share, 'ball', other
      if first <= 1.0:
        points.append((px + ex * first, py + ey * first))
        return Trench(name, tuple(points), end, met)
      points.append((qx, qy))
    return Trench(name, tuple(points), 'stop')


def _phaseEnded(cloth: Cloth, ball: Ball, phase: str, span: float,
                radius: float) -> Ball:
  """Returns 'ball' as 'phase', 'span' long, ends and the next begins."""
  x, y, vx, vy, wx, wy = cloth.motionAt(ball, phase, span, radius)
  wz = cloth.spinAt(ball, span, radius)
  ended = Ball(ball.name, x, y, STILL, vx, vy, wx, wy, wz)
  return cloth.settled(ended, phase, radius)


def _followed(cloth: Cloth, ball: Ball, radius: float) -> tuple:
  """Returns how 'ball' goes over 'cloth' until it rests, cushions and
  balls left out: the places its middle passes, each slide followed by
  '_SLIDE_PLACES' places, each roll, straight, by its ends; and, one
  for each stretch between two places, (ball, phase, first, last): the
  ball as the phase the stretch is of begins, and the moments in that
  phase at the stretch's two ends."""
  points, stretches = [(ball.x, ball.y)], []
  for _ in range(_PHASES):
    phase = cloth.phaseOf(ball, radius)
    if phase not in ('sliding', 'rolling'):
      break
    span = cloth.phaseTime(ball, phase, radius)
    count = _SLIDE_PLACES if phase == 'sliding' else 1
    for k in range(1, count + 1):
      moment = cloth.motionAt(ball, phase, span * k / count, radius)
      points.append((moment[0], moment[1]))
      stretches.append((ball, phase, span * (k - 1) / count,
                        span * k / count))
    ball = _phaseEnded(cloth, ball, phase, span, radius)
  return tuple(points), tuple(stretches)


@lru_cache(maxsize=256)
def _sentWay(cloth: Cloth, cue: Cue, speed: float, top: float,
             side: float, radius: float, rise: float) -> tuple:
  """Returns how ball 1, sent along +x from the origin at 'speed' mm/s
  struck at 'top' and 'side', the butt lifted 'rise' degrees, goes over
  'cloth' until it rests, as '_followed' gives it: its places and its
  stretches. The same along any aim, turned, so worked out once."""
  ball = cue.sent(Ball('cue', 0.0, 0.0), 1.0, 0.0, speed, top, side,
                  radius, rise)
  return _followed(cloth, ball, radius)


def _metAt(cloth: Cloth, stretch: tuple, far: float, middle: tuple,
           radius: float) -> tuple:
  """Returns how the ball of 'stretch' ('_followed') is as it comes to
  touch a ball whose middle is at 'middle', in the same axes: (x, y,
  vx, vy, wx, wy, wz). The trench was cut 'far' mm along the chord of
  that stretch; a roll runs along its chord, a slide's arc a hair off
  it. So first the moment the ball is 'far' along the chord is found,
  by halving; then, the ball touching or overlapping the other there,
  the first moment before it that the two middles are two radii apart
  on the cloth's own way, by halving again; the arc keeping a hair
  clear of the other there, the ball is taken as it is at that
  moment."""
  ball, phase, first, last = stretch
  begun = cloth.motionAt(ball, phase, first, radius)
  ended = cloth.motionAt(ball, phase, last, radius)
  ex, ey = ended[0] - begun[0], ended[1] - begun[1]
  size = math.hypot(ex, ey)
  reach = 4.0 * radius * radius

  def alongAt(time: float) -> float:
    """Returns how far along the chord the ball is at 'time'."""
    moment = cloth.motionAt(ball, phase, time, radius)
    return ((moment[0] - begun[0]) * ex + (moment[1] - begun[1]) * ey
            ) / size

  def gapAt(time: float) -> float:
    """Returns how far past touching the two are at 'time', squared
    lengths: above nought apart, below it overlapping."""
    moment = cloth.motionAt(ball, phase, time, radius)
    return (moment[0] - middle[0]) ** 2 + (
      moment[1] - middle[1]) ** 2 - reach

  near = first
  if size > 0.0:
    low, near = first, last
    for _ in range(_HALVINGS):
      mid = 0.5 * (low + near)
      if alongAt(mid) < far:
        low = mid
      else:
        near = mid
  if gapAt(near) <= 0.0 and gapAt(first) > 0.0:
    low = first
    for _ in range(_HALVINGS):
      mid = 0.5 * (low + near)
      if gapAt(mid) > 0.0:
        low = mid
      else:
        near = mid
  elif gapAt(first) <= 0.0:
    near = first
  moment = cloth.motionAt(ball, phase, near, radius)
  return (*moment, cloth.spinAt(ball, near, radius))


def trenchMesh(points: tuple, half: float, lift: float,
               pieces: int = 24) -> numpy.ndarray:
  """The 'trenchMesh' function returns the triangles of a trench seen on
  the cloth, 'points' its middle's way, each its 'x' and 'z', in the
  plane 'lift' above nought, as 'ribbonMesh' returns them: a band
  'half' either side of the way, ending round in half a disc of radius
  'half' about its last place, the ball's own outline where it stops or
  touches; 'pieces' triangles round that half."""
  places = numpy.asarray(points, float).reshape(-1, 2)
  band = ribbonMesh(places, half, lift)
  x1, z1 = places[-1]
  dx, dz = 1.0, 0.0
  for x0, z0 in places[-2::-1]:
    size = math.hypot(x1 - x0, z1 - z0)
    if size > 1e-9:
      dx, dz = (x1 - x0) / size, (z1 - z0) / size
      break
  sx, sz = -dz * half, dx * half
  ax, az = dx * half, dz * half
  corners = []
  for k in range(pieces):
    for angle in (math.pi * k / pieces, math.pi * (k + 1) / pieces):
      c, s = math.cos(angle), math.sin(angle)
      corners.append((x1 + c * sx + s * ax, z1 + c * sz + s * az))
    corners.append((x1, z1))
  cap = numpy.zeros((len(corners), 6))
  cap[:, 0] = [corner[0] for corner in corners]
  cap[:, 1] = lift
  cap[:, 2] = [corner[1] for corner in corners]
  cap[:, 4] = 1.0
  return numpy.vstack((band, cap))
