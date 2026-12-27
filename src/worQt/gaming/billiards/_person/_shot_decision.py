"""
ShotDecision is a stroke as the game has it once it is decided on: the
ball, the aim, the power, the point struck and the rise; and the stick
as the game lays it for that stroke.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math

from .._table_shapes import (
  CUE_BUTT, CUE_FERRULE, CUE_SHAFT, CUE_TIP)

#  The stick as it is drawn, (along it from the tip, radius) in mm: the
#  tip, the ferrule, the joint at 720, the butt, its end at 1450.
STICK = ((0.0, CUE_TIP[0][1]), CUE_FERRULE[-1], CUE_SHAFT[-1],
         (CUE_BUTT[-1][0], CUE_BUTT[-2][1]))
STICK_LENGTH = STICK[-1][0]
JOINT = CUE_SHAFT[-1][0]  # mm from the tip, where the butt begins
#  The swing the game has, copied from 'gui/_hand_picture.py', which needs
#  Qt: how far the stick is ever drawn back, how long and how far it goes
#  on past the ball, and the shares of the time before the ball at which
#  it leaves the address, is all the way back, and is sent on.
STROKE_MOST = 140.0
FOLLOW_SECONDS = 0.15
FOLLOW_SHARE = 0.4
SWING_SHARES = (0.12, 0.62, 0.76)
SWING_LEAD = 1.0  # s, the window's '__stroke_lead__'


class ShotDecision:
  """
  ShotDecision is the stroke the computer plays, in the scene's mm. The
  ball struck lies with its middle at 'ball'; the aim is 'aim', a way
  along the cloth of length one, (x, 0, z), its turn about the vertical
  'yaw' degrees (nought towards the head, to the left above nought);
  'speed' is the power in mm/s; the tip meets the ball at 'top' up and
  'side' to the right of its middle, shares of the radius on the face the
  ball shows the stick; the butt is lifted 'rise' degrees.

  THE STICK, as 'TableView.setStick' lays it, to the digit: with s, c the
  sine and cosine of the rise, R the radius, deep = sqrt(1 - top^2 -
  side^2) and right = the aim turned to the right, (-aim z, 0, aim x),

    tip = ball + aim R (top s - deep c) + right R side
               + up R (deep s + top c)
    way = -aim c + up s                          (tip to butt, length one)

  and 'back' mm drawn back the whole stick lies 'back' along 'way'; below
  nought it has gone on past where the ball was. It lies along the AIM,
  not off it by the squirt, up to some 3 degrees with all the English
  ('Cue.laid'), as the game draws it.

  'backswing' is how far back the game draws it for this power, 30 + 0.015
  speed, at most 140; 'swingAt' the game's own swing. 'blocked' names
  the balls and pins the game's own stick lies in as it swings: the rise
  asks only about the cushions, so that is the game's doing and no
  posture's.
  """

  __slots__ = ('ball', 'radius', 'aim', 'yaw', 'speed', 'top', 'side',
               'rise', 'tip', 'way', 'backswing', 'blocked')

  def __init__(self, ball: tuple, radius: float, aim: tuple, speed: float,
               top: float, side: float, rise: float) -> None:
    """The '__init__' method takes the ball's middle, its radius, the aim
    (x, 0, z), which need not be of length one, the power, the point
    struck and the rise in degrees."""
    length = math.hypot(aim[0], aim[2])
    if not length > 0.0 or top * top + side * side > 1.0:
      raise ValueError('a stroke has an aim and a point on the ball, not '
                       '%r and %r' % (aim, (top, side)))
    ax, az = aim[0] / length, aim[2] / length
    self.ball, self.radius = tuple(ball), float(radius)
    self.aim = (ax, 0.0, az)
    self.yaw = math.degrees(math.atan2(-ax, -az))
    self.speed = float(speed)
    self.top, self.side = float(top), float(side)
    self.rise = float(rise)
    lean = math.radians(self.rise)
    sine, cosine = math.sin(lean), math.cos(lean)
    deep = math.sqrt(max(1.0 - top * top - side * side, 0.0))
    ahead = (top * sine - deep * cosine) * radius
    up = (deep * sine + top * cosine) * radius
    self.tip = (ball[0] + ax * ahead - az * side * radius, ball[1] + up,
                ball[2] + az * ahead + ax * side * radius)
    self.way = (-ax * cosine, sine, -az * cosine)
    self.backswing = min(30.0 + 0.015 * self.speed, STROKE_MOST)
    self.blocked = ()

  def pointAt(self, along: float, back: float = 0.0) -> tuple:
    """The 'pointAt' method returns the point of the stick's middle line
    'along' mm from its tip, the stick drawn 'back' mm."""
    reach = along + back
    return tuple(self.tip[k] + reach * self.way[k] for k in range(3))

  def tipAt(self, back: float) -> tuple:
    """The 'tipAt' method returns where the tip is, drawn 'back' mm."""
    return self.pointAt(0.0, back)

  def buttAt(self, back: float) -> tuple:
    """The 'buttAt' method returns where the butt's end is, the stick
    drawn 'back' mm."""
    return self.pointAt(STICK_LENGTH, back)

  @staticmethod
  def radiusAt(along: float) -> float:
    """The 'radiusAt' method returns the stick's radius 'along' mm from
    its tip."""
    for (near, slim), (far, wide) in zip(STICK, STICK[1:]):
      if along <= far:
        share = max(along - near, 0.0) / (far - near)
        return slim + (wide - slim) * share
    return STICK[-1][1]

  def swingAt(self, seconds: float) -> float:
    """The 'swingAt' method returns how far back the game itself has the
    stick 'seconds' after the strike, below nought before it: still at
    the ball until 0.88 s before, back by 0.38 s before, held to 0.24 s
    before, then sent on, meeting the ball at nought and going on 0.4 of
    the backswing in 0.15 s ('cueBackAt' with the window's lead)."""
    most = self.backswing
    if seconds >= 0.0:
      after = min(seconds / FOLLOW_SECONDS, 1.0)
      return -FOLLOW_SHARE * most * (1.0 - (1.0 - after) ** 2)
    share = max(SWING_LEAD + seconds, 0.0) / SWING_LEAD
    address, back, hold = SWING_SHARES
    if share <= address:
      return 0.0
    if share < back:
      u = (share - address) / (back - address)
      return most * u * u * (3.0 - 2.0 * u)
    if share < hold:
      return most
    u = (share - hold) / (1.0 - hold)
    return most * (1.0 - u * u)
