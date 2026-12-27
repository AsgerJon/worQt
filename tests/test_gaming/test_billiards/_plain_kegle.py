"""
PlainKegle is a plain, slow reckoning of one step of keglebillard on the
stepped table, for the tests to hold the compiled kernel to where the
research has nothing to say: the cushions' ends at the slots, the holes,
and a ball at whatever height among the pins.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
from typing import TYPE_CHECKING

import torch

from worQt.billiards_physics import _measures as given
from worQt.billiards_physics._heights import lineOf
from worQt.gaming.billiards import Ball
from worQt.gaming.billiards._kegle_pins import _cross, _distance, _dot
from worQt.gaming.billiards._kegle_pins import _spring

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from worQt.billiards_physics import Physics
  from worQt.gaming.billiards import KegleTable, PinField

#  mm in a metre, and a ball's weight in the pins' grams.
MILLI = 1000.0
MASS = 1000.0 * given.MASS


class PlainKegle:
  """
  PlainKegle moves balls and pins on the table 'kegle' by one step of time,
  in plain Python: 'stepped'. The balls' laws are the research's own
  'physics', in torch, asked for what they say of one ball; the pins are
  moved by 'PinField.step'; and what is new is written out here from what
  it means, not from the kernel:

  - A cushion is six straight noses, 'noses', and behind each end of one
    the cut's edge, sloping up to the cushion's top. A ball is pushed from
    the nearest place of the nearest of them ('_met'): along the cloth from
    it, or, at a cut, square off the sloping edge.
  - The push has the strength the law gives a ball as deep there, sinking
    in as fast ('_pushed').
  - A ball whose middle is over a hole is borne by no slate.
  - A ball and a pin's spheres push each other along the line between
    their middles, whichever way that leans ('_pinned').

  All that acts in a step acts from the balls and pins as it begins, and
  is summed. It knows no balls that touch each other, and none at rest.
  """

  __slots__ = ('kegle', 'physics', 'noses')

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  CONSTRUCTORS   # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def __init__(self, kegle: KegleTable, physics: Physics) -> None:
    """The '__init__' method keeps the table and the research's laws."""
    self.kegle, self.physics = kegle, physics
    pockets, carom = kegle.pockets(), kegle.table
    wide, long = carom.width, carom.length
    corner, half = pockets.corner, pockets.half
    middle = 0.5 * long
    #  Each nose from where to where, mm, and the way off it.
    self.noses = tuple(
      ((x, y0), (x, y1), (nx, 0.0))
      for x, nx in ((0.0, 1.0), (wide, -1.0))
      for y0, y1 in ((corner, middle - half),
                     (middle + half, long - corner))) + tuple(
      ((corner, y), (wide - corner, y), (0.0, ny))
      for y, ny in ((0.0, 1.0), (long, -1.0)))

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PUBLIC METHODS   # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  @torch.no_grad()
  def stepped(self, balls: tuple[Ball, ...], field: PinField,
              seconds: float) -> tuple[Ball, ...]:
    """The 'stepped' method returns 'balls' 'seconds' later, the pins of
    'field' moved on with them."""
    changes = {ball.name: self._cushioned(ball, seconds) for ball in balls}
    sent = []
    for pin in field.pins:
      speed, spin = [0.0] * 3, [0.0] * 3
      for ball in balls:
        told = self._pinned(field, pin, ball, seconds)
        for k in range(3):
          speed[k] += told[0][k]
          spin[k] += told[1][k]
          changes[ball.name][k] += told[2][k]
          changes[ball.name][k + 3] += told[3][k]
      sent.append((pin, speed, spin))
    for pin, speed, spin in sent:
      if any(speed):
        pin.v = [pin.v[k] + speed[k] for k in range(3)]
        pin.w = [pin.w[k] + spin[k] for k in range(3)]
        pin.awake = True
    field.step([], seconds)
    return tuple(self._moved(ball, changes[ball.name], seconds)
                 for ball in balls)

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PRIVATE METHODS  # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _met(self, ball: Ball, nose: tuple) -> tuple:
    """Returns how 'ball' meets the 'nose', a cushion's piece: the way it is
    pushed, level, the sine the line to it leans up by, and how deep the
    ball is in it, m."""
    (x0, y0), (x1, y1), (nx, ny) = nose
    long = math.hypot(x1 - x0, y1 - y0)
    ax, ay = (x1 - x0) / long, (y1 - y0) / long
    along = (ball.x - x0) * ax + (ball.y - y0) * ay
    off = (ball.x - x0) * nx + (ball.y - y0) * ny
    slope = 0.0
    if 0.0 <= along <= long:
      way, room = (nx, ny), off
    else:
      ex, ey, out = (x0, y0, -1.0) if along < 0.0 else (x1, y1, 1.0)
      way = ball.x - ex, ball.y - ey
      if off < 0.0:
        #  Beside the cut: its edge is as high as the cushion's top there.
        slope = (given.CREST - given.NOSE) / given.BACK
        way = out * ax, out * ay
        room = way[0] * (ball.x - ex) + way[1] * (ball.y - ey)
      else:
        room = math.hypot(*way)
        way = way[0] / room, way[1] / room
    lower = slope * max(off / MILLI, -given.BACK) if slope else 0.0
    _, _, tangent, reach = (float(each) for each in lineOf(
      torch.tensor(ball.z / MILLI + lower, dtype=torch.float64)))
    #  Square off an edge that slopes: the energy its spring holds rises
    #  the fastest along that way.
    lean = -slope * tangent
    size = math.hypot(1.0, lean)
    push = (way[0] + lean * nx, way[1] + lean * ny)
    deep = reach - given.HAIR - room / MILLI
    return (push[0] / size, push[1] / size), tangent / size, size, deep

  def _cushioned(self, ball: Ball, seconds: float) -> list:
    """Returns what the cushions change of the speed of 'ball', mm/s, and
    of its spin, in 'seconds': three numbers each."""
    out = [0.0] * 6
    for nose in self.noses:
      way, tangent, size, deep = self._met(ball, nose)
      if deep <= 0.0:
        continue
      told = self._pushed(ball, way, tangent, deep, seconds * size)
      out = [one + other for one, other in zip(out, told)]
    return out

  def _pushed(self, ball: Ball, way: tuple, tangent: float, deep: float,
              seconds: float) -> list:
    """Returns what a cushion pushing 'ball', 'deep' m in it, along 'way'
    and down by 'tangent' of that changes of its speed and spin in
    'seconds'."""
    law = self.physics.cushion
    cosine = 1.0 / math.hypot(1.0, tangent)
    #  From the ball's middle to where it is touched, and the line back.
    line = (-way[0] * cosine, -way[1] * cosine, tangent * cosine)
    speed = [value / MILLI for value in (ball.vx, ball.vy, ball.vz)]
    spin = ball.wx, ball.wy, ball.wz
    rate = _dot(speed, line) / cosine
    half = torch.tensor(deep + 0.5 * rate * seconds, dtype=torch.float64)
    stiff = float(law.stiffnessOf(half))
    damper = 2.0 * float(law.dampingOf(half, torch.tensor(
      rate, dtype=torch.float64))) * math.sqrt(stiff * given.MASS) * (
        cosine / given.COSINE)
    push = max(stiff * float(half) + law.HARD * float(law.packedOf(half))
               + damper * rate, 0.0)
    press = push / cosine
    #  The slip where it is touched: along the cushion, and up the nose.
    arm = tuple(given.RADIUS * value for value in line)
    slip = tuple(a + b for a, b in zip(speed, _cross(spin, arm)))
    across = (way[1], -way[0], 0.0)
    up = (tangent * cosine * way[0], tangent * cosine * way[1], cosine)
    aside, rising = _dot(slip, across), _dot(slip, up)
    grips = float(law.upGrip()), float(law.alongGrip())
    held = press / max(
      math.sqrt(aside ** 2 + rising ** 2 + law.EASE ** 2),
      3.5 * max(grips) * press * given.FINE / given.MASS)
    force = tuple(-press * line[k] - grips[0] * held * rising * up[k]
                  - grips[1] * held * aside * across[k] for k in range(3))
    turned = _cross(arm, force)
    return [MILLI * each * seconds / given.MASS for each in force] + [
      each * seconds / given.INERTIA for each in turned]

  def _pinned(self, field: PinField, pin: object, ball: Ball,
              seconds: float) -> tuple:
    """Returns what 'pin' of 'field' and 'ball' change of each other in
    'seconds': the pin's speed and spin and the ball's, three numbers
    each, mm/s and rad/s."""
    contacts, radius = field.contacts, self.kegle.table.radius
    mass, inertia = field.shape.mass, 0.4 * MASS * radius * radius
    stiff, damp = _spring(mass * MASS / (mass + MASS), contacts.ballTime,
                          contacts.ballLively)
    inverse = field._invInertia(pin)
    middle = ball.x, ball.y, radius + ball.z
    v, w = list(pin.v), list(pin.w)
    speed, spin = [ball.vx, ball.vy, ball.vz], [ball.wx, ball.wy, ball.wz]
    if not pin.off:
      for x, y, z, size in field.spheres:
        place, arm = field._world(pin, (x, y, z))
        apart = _distance(place, middle)
        deep = radius + size - apart
        if deep <= 0.0:
          continue
        way = tuple((place[k] - middle[k]) / apart for k in range(3))
        reach = tuple(arm[k] - size * way[k] for k in range(3))
        ballArm = tuple(radius * each for each in way)

        def slipOf() -> tuple:
          """How fast the ball's surface goes over the pin's there."""
          mine, theirs = _cross(spin, ballArm), _cross(w, reach)
          return tuple(speed[k] + mine[k] - v[k] - theirs[k]
                       for k in range(3))

        def given_(impulse: tuple) -> None:
          """Gives the pin 'impulse', and the ball the opposite."""
          turn, back = _cross(reach, impulse), _cross(ballArm, impulse)
          for k in range(3):
            speed[k] -= impulse[k] / MASS
            spin[k] -= back[k] / inertia
            if moves:
              v[k] += impulse[k] / mass
              w[k] += _dot(inverse[k], turn)

        closing = _dot(slipOf(), way)
        push = max(stiff * deep + damp * closing, 0.0) * seconds
        moves = pin.awake or closing > contacts.still
        given_(tuple(push * each for each in way))
        slip = slipOf()
        level = _dot(slip, way)
        slip = tuple(slip[k] - level * way[k] for k in range(3))
        fast = math.sqrt(_dot(slip, slip))
        if push > 0.0 and fast > 0.0:
          unit = tuple(each / fast for each in slip)
          give = 3.5 / MASS
          if moves:
            give += field._give(pin, reach, unit, inverse)
          held = min(contacts.ballFriction * push, fast / give)
          given_(tuple(held * each for each in unit))
    was = ball.vx, ball.vy, ball.vz
    turned = ball.wx, ball.wy, ball.wz
    return ([v[k] - pin.v[k] for k in range(3)],
            [w[k] - pin.w[k] for k in range(3)],
            [speed[k] - was[k] for k in range(3)],
            [spin[k] - turned[k] for k in range(3)])

  def _moved(self, ball: Ball, change: list, seconds: float) -> Ball:
    """Returns 'ball' 'seconds' later, its speed and spin changed by
    'change' as the time begins, but what lifts it or presses it down:
    that the slate bears, or gravity takes, through it."""
    vx, vy = ball.vx + change[0], ball.vy + change[1]
    wx, wy, wz = (each + more for each, more in zip(
      (ball.wx, ball.wy, ball.wz), change[3:]))
    load = 1.0 - change[2] / MILLI / (given.GRAVITY * seconds)
    pockets = self.kegle.pockets()
    if any(math.hypot(ball.x - hx, ball.y - hy) <= pockets.radius
           for hx, hy in pockets.holes):
      vz = ball.vz - MILLI * given.GRAVITY * load * seconds
      z = ball.z + 0.5 * (ball.vz + vz) * seconds
    else:
      def told(value: float) -> torch.Tensor:
        """'value' as the laws take it."""
        return torch.tensor([value], dtype=torch.float64)
      pushed, high, rising, _ = self.physics.slate.carried(
        told(ball.z / MILLI), told(ball.vz / MILLI), told(load), seconds)
      z, vz = MILLI * float(high), MILLI * float(rising)
      rubbed = self.physics.cloth.rubbed(torch.tensor(
        [[0.0, 0.0, vx / MILLI, vy / MILLI, wx, wy, wz]],
        dtype=torch.float64), seconds, pushed)[0].tolist()
      vx, vy = MILLI * rubbed[2], MILLI * rubbed[3]
      wx, wy, wz = rubbed[4:]
    return Ball(ball.name, ball.x + 0.5 * (ball.vx + vx) * seconds,
                ball.y + 0.5 * (ball.vy + vy) * seconds, ball.turn, vx, vy,
                wx, wy, wz, False, z, vz)
