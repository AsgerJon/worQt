"""
How the cloth acts on a ball lying on it, compiled: the research's
'ClothLaw', function for function; and what follows from it for a ball
going nowhere, 'holds' and 'creepOf', which the research does not ask.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import warp as wp

from ._measures import TableMeasures
from ._parts import BallChange, NetShape, TableBall, lengthOf, real, timesOf

wp.config.log_level = wp.LOG_WARNING
wp.set_module_options({'enable_backward': False})


@wp.struct
class ClothLaw:
  """The cloth's numbers and nets, each by the name it has in the
  research's 'ClothLaw'."""
  GRIP: real
  DRAG: real
  TWIST: real
  SPAN: real
  GRIP_SPAN: real
  gripNet: NetShape
  dragNet: NetShape
  twistNet: NetShape


@wp.func
def gripOf(law: ClothLaw, numbers: wp.array(dtype=real),
           hidden: wp.array(dtype=real), slip: real) -> real:
  """The sliding friction, a share of the ball's weight, at a slip of
  'slip' m/s."""
  return law.GRIP * timesOf(law.gripNet, numbers, hidden, slip,
                            law.GRIP_SPAN)


@wp.func
def dragOf(law: ClothLaw, numbers: wp.array(dtype=real),
           hidden: wp.array(dtype=real), roll: real) -> real:
  """The rolling resistance, a share of the radius, of a ball whose
  surface turns at 'roll' m/s."""
  return law.DRAG * timesOf(law.dragNet, numbers, hidden, roll, law.SPAN)


@wp.func
def twistOf(law: ClothLaw, numbers: wp.array(dtype=real),
            hidden: wp.array(dtype=real), turn: real) -> real:
  """How fast a spin about the upright wears off, in rad/s a second,
  the ball's rim turning at 'turn' m/s."""
  return law.TWIST * timesOf(law.twistNet, numbers, hidden, turn, law.SPAN)


@wp.func
def rubbed(law: ClothLaw, given: TableMeasures,
           numbers: wp.array(dtype=real), hidden: wp.array(dtype=real),
           ball: TableBall, seconds: real, load: real) -> TableBall:
  """'ball' with speed and spin as the cloth leaves them 'seconds'
  later, its place and its height untouched, pressed on the cloth 'load'
  times as hard as its weight presses it; with no load it keeps them."""
  if load <= real(0.0):
    return ball
  radius = given.RADIUS
  vx = ball[2]
  vy = ball[3]
  pressed = given.GRAVITY * seconds * load
  #  The speed of the ball's surface about its middle, at its lowest
  #  point: the slip there is the ball's speed plus this.
  tx = -ball[5] * radius
  ty = ball[4] * radius
  roll = lengthOf(tx, ty, real(0.0))
  eased = wp.min(roll, real(2.5) * dragOf(law, numbers, hidden, roll)
                 * pressed)
  tx = tx - tx * (eased / roll)
  ty = ty - ty * (eased / roll)
  sx = vx + tx
  sy = vy + ty
  slipping = lengthOf(sx, sy, real(0.0))
  cut = wp.min(slipping, real(3.5) * gripOf(law, numbers, hidden, slipping)
               * pressed)
  cx = -sx * (cut / slipping)
  cy = -sy * (cut / slipping)
  vx = vx + cx * (real(2.0) / real(7.0))
  vy = vy + cy * (real(2.0) / real(7.0))
  tx = tx + cx * (real(5.0) / real(7.0))
  ty = ty + cy * (real(5.0) / real(7.0))
  upright = ball[6]
  if upright != real(0.0):
    twist = twistOf(law, numbers, hidden, wp.abs(upright) * radius)
    gone = wp.min(wp.abs(upright), twist * pressed / given.GRAVITY)
    if upright > real(0.0):
      upright = upright - gone
    else:
      upright = upright + gone
  return TableBall(ball[0], ball[1], vx, vy, ty / radius, -tx / radius,
                   upright, ball[7], ball[8])


@wp.func
def creepOf(change: BallChange) -> real:
  """How fast a ball the cloth holds ('holds') goes all the same, its roll
  too, in m/s, where 'change' is what each step gives it and 'rubbed'
  takes back: each step leaves it five sevenths of its speed and of what it
  got, so it comes to two and a half times that. The shorter the steps the
  slower: in no time at all it goes nowhere."""
  return real(2.5) * wp.sqrt(change[0] * change[0] + change[1] * change[1])


@wp.func
def holds(law: ClothLaw, given: TableMeasures,
          numbers: wp.array(dtype=real), hidden: wp.array(dtype=real),
          change: BallChange, load: real, seconds: real) -> bool:
  """Whether the cloth holds a ball going nowhere against all that pushes
  it, 'change' being what that makes of its speed and spin in 'seconds' and
  'load' how hard it is pressed on the cloth, as a multiple of its weight:
  the friction under it takes up what sends its middle on, and the push
  ahead of its lowest point what is left to turn it, neither having to be
  harder than it is at no slip and at no roll. It is what 'rubbed' makes of
  such a push in shorter and shorter steps."""
  pressed = given.GRAVITY * seconds * load
  if wp.sqrt(change[0] * change[0] + change[1] * change[1]) > gripOf(
      law, numbers, hidden, real(0.0)) * pressed:
    return False
  tipX = change[0] + real(0.4) * given.RADIUS * change[3]
  tipY = change[1] - real(0.4) * given.RADIUS * change[2]
  return wp.sqrt(tipX * tipX + tipY * tipY) <= dragOf(
    law, numbers, hidden, real(0.0)) * pressed
