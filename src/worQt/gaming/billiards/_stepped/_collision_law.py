"""
How two balls push and rub each other while they are pressed together,
compiled: the research's 'CollisionLaw', function for function.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import warp as wp

from ._measures import TableMeasures
from ._parts import NetShape, SeenBall, real, sigmoid, timesOf, told

wp.config.log_level = wp.LOG_WARNING
wp.set_module_options({'enable_backward': False})


@wp.struct
class CollisionLaw:
  """The numbers and nets of two balls' meeting, each by the name it
  has in the research's 'CollisionLaw'."""
  LASTS: real
  SPAN: real
  SPRING_SPAN: real
  DAMPEST: real
  LEAST_DAMPED: real
  SOFT: real
  TIGHTEST: real
  GRIP: real
  SLOW_GRIP: real
  FADES: real
  EASE: real
  DEEP: real
  FAINT: real
  springRaw: real
  damperRaw: real
  damperNet: NetShape
  gripNet: NetShape


@wp.func
def plainGrip(law: CollisionLaw, slip: real) -> real:
  """The friction between two balls at a slip of 'slip' m/s until taught,
  a share of their push."""
  return law.GRIP + law.SLOW_GRIP * wp.exp(-law.FADES * slip)


@wp.func
def gripOf(law: CollisionLaw, numbers: wp.array(dtype=real),
           hidden: wp.array(dtype=real), slip: real) -> real:
  """The friction between two balls whose surfaces slip past each other
  at 'slip' m/s, a share of their push."""
  return wp.min(plainGrip(law, slip) * timesOf(
    law.gripNet, numbers, hidden, slip, law.SPAN), law.TIGHTEST)


@wp.func
def springTimes(law: CollisionLaw) -> real:
  """How many times as stiff as the plain one the spring between two balls
  is: a number of the law's own."""
  return wp.exp(wp.log(law.SPRING_SPAN) * wp.tanh(law.springRaw))


@wp.func
def stiffnessOf(law: CollisionLaw, given: TableMeasures,
                overlap: real) -> real:
  """How stiff the spring between two balls is with them 'overlap'
  metres into each other, in newtons a metre, their push over the
  overlap: by the square root of the overlap."""
  swing = real(wp.PI) / law.LASTS
  plain = real(0.5) * given.MASS * (swing * swing)
  return plain * springTimes(law) * wp.sqrt(
    wp.max(overlap, law.FAINT) / law.DEEP)


@wp.func
def dampingOf(law: CollisionLaw, numbers: wp.array(dtype=real),
              hidden: wp.array(dtype=real), overlap: real,
              rate: real) -> real:
  """How strong the damper between two balls is with them 'overlap'
  metres into each other and closing at 'rate' m/s, as a share of what
  would stop them dead: nought as they first touch."""
  return _pressedDamping(law, numbers, hidden, overlap, rate) * overlap / (
    overlap + law.SOFT)


@wp.func
def _pressedDamping(law: CollisionLaw, numbers: wp.array(dtype=real),
                    hidden: wp.array(dtype=real), overlap: real,
                    rate: real) -> real:
  """What the net makes of the damper at 'overlap' and 'rate', its share
  well in."""
  says = told(law.damperNet, numbers, hidden, overlap / law.DEEP, rate)
  return law.LEAST_DAMPED + (law.DAMPEST - law.LEAST_DAMPED) * sigmoid(
    says + law.damperRaw)


@wp.func
def forces(law: CollisionLaw, given: TableMeasures,
           numbers: wp.array(dtype=real), hidden: wp.array(dtype=real),
           one: SeenBall, other: SeenBall, overlap: real) -> wp.vec3d:
  """The forces on the ball 'other' from the ball 'one', the two
  'overlap' into each other: the friction across the line of middles,
  the push along it and the friction up, in newtons; 'one' feels the
  opposite. Two balls not touching feel none."""
  if overlap <= real(0.0):
    return wp.vec3d(real(0.0), real(0.0), real(0.0))
  radius = given.RADIUS
  closing = one[1] - other[1]
  stiff = stiffnessOf(law, given, overlap)
  damper = real(2.0) * dampingOf(law, numbers, hidden, overlap,
                                 closing) * wp.sqrt(
    stiff * real(0.5) * given.MASS)
  push = wp.max(stiff * overlap + damper * closing, real(0.0))
  #  How the first ball's surface slips past the second's where they
  #  touch: across the line of middles and up.
  across = one[0] - other[0] - radius * (one[4] + other[4])
  up = radius * (one[2] + other[2]) + (one[6] - other[6])
  slip = wp.sqrt(across * across + up * up + law.EASE * law.EASE)
  rub = gripOf(law, numbers, hidden, slip) * push
  #  The slip it ends in one of the finest steps: three and a half times
  #  what it moves either ball.
  held = rub / wp.max(slip, real(7.0) * rub * given.FINEST / given.MASS)
  return wp.vec3d(held * across, push, held * up)


@wp.func
def loadsOf(given: TableMeasures, forces: wp.vec3d, sine: real,
            cosine: real) -> wp.vec2d:
  """What the slate would have to bear under the first ball and under the
  second for them to stay as high as they are while 'forces' act between
  them, each as a multiple of a ball's weight: what lifts the second
  presses the first down, the friction up and, where the line of the
  middles leans up by 'sine' and 'cosine', the push along it. Below nought
  a ball is lifted."""
  lift = (sine * forces[1] + cosine * forces[2]) / (
    given.MASS * given.GRAVITY)
  return wp.vec2d(real(1.0) + lift, real(1.0) - lift)
