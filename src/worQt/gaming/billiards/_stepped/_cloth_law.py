"""
How the cloth acts on a ball lying on it, compiled: the research's
'ClothLaw', function for function.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import warp as wp

from ._measures import TableMeasures
from ._parts import NetShape, TableBall, lengthOf, real, spanned, told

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
  gripNet: NetShape
  dragNet: NetShape
  twistNet: NetShape


@wp.func
def gripOf(law: ClothLaw, numbers: wp.array(dtype=real),
           hidden: wp.array(dtype=real), slip: real, speed: real) -> real:
  """The sliding friction, a share of the ball's weight, at a slip of
  'slip' m/s, the ball moving 'speed'."""
  says = told(law.gripNet, numbers, hidden, slip, speed)
  return law.GRIP * spanned(law.SPAN, says)


@wp.func
def dragOf(law: ClothLaw, numbers: wp.array(dtype=real),
           hidden: wp.array(dtype=real), roll: real) -> real:
  """The rolling resistance, a share of the radius, of a ball whose
  surface turns at 'roll' m/s."""
  says = told(law.dragNet, numbers, hidden, roll, real(0.0))
  return law.DRAG * spanned(law.SPAN, says)


@wp.func
def twistOf(law: ClothLaw, numbers: wp.array(dtype=real),
            hidden: wp.array(dtype=real), turn: real, speed: real) -> real:
  """How fast a spin about the upright wears off, in rad/s a second,
  the ball's rim turning at 'turn' m/s and the ball moving 'speed'."""
  says = told(law.twistNet, numbers, hidden, turn, speed)
  return law.TWIST * spanned(law.SPAN, says)


@wp.func
def rubbed(law: ClothLaw, given: TableMeasures,
           numbers: wp.array(dtype=real), hidden: wp.array(dtype=real),
           ball: TableBall, seconds: real, load: real) -> TableBall:
  """'ball' with speed and spin as the cloth leaves them 'seconds'
  later, its place untouched, pressed on the cloth 'load' times as hard
  as its weight presses it."""
  radius = given.RADIUS
  vx = ball[2]
  vy = ball[3]
  pressed = given.GRAVITY * seconds * load
  #  The speed of the ball's surface about its middle, at its lowest
  #  point: the slip there is the ball's speed plus this.
  tx = -ball[5] * radius
  ty = ball[4] * radius
  roll = lengthOf(tx, ty)
  eased = wp.min(roll, real(2.5) * dragOf(law, numbers, hidden, roll)
                 * pressed)
  tx = tx - tx * (eased / roll)
  ty = ty - ty * (eased / roll)
  sx = vx + tx
  sy = vy + ty
  slipping = lengthOf(sx, sy)
  grip = gripOf(law, numbers, hidden, slipping, lengthOf(vx, vy))
  cut = wp.min(slipping, real(3.5) * grip * pressed)
  cx = -sx * (cut / slipping)
  cy = -sy * (cut / slipping)
  vx = vx + cx * (real(2.0) / real(7.0))
  vy = vy + cy * (real(2.0) / real(7.0))
  tx = tx + cx * (real(5.0) / real(7.0))
  ty = ty + cy * (real(5.0) / real(7.0))
  upright = ball[6]
  twist = twistOf(law, numbers, hidden, wp.abs(upright) * radius,
                  lengthOf(vx, vy))
  gone = wp.min(wp.abs(upright), twist * pressed / given.GRAVITY)
  if upright > real(0.0):
    upright = upright - gone
  elif upright < real(0.0):
    upright = upright + gone
  return TableBall(ball[0], ball[1], vx, vy, ty / radius, -tx / radius,
               upright)
