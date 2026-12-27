"""
How two balls push and rub each other while they are pressed together,
compiled: the research's 'CollisionLaw', function for function.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import warp as wp

from ._measures import TableMeasures
from ._parts import NetShape, SeenBall, real, sigmoid, spanned, told

wp.config.log_level = wp.LOG_WARNING
wp.set_module_options({'enable_backward': False})


@wp.struct
class CollisionLaw:
  """The numbers and nets of two balls' meeting, each by the name it
  has in the research's 'CollisionLaw'."""
  LASTS: real
  SPAN: real
  DAMPEST: real
  LEAST_DAMPED: real
  TIGHTEST: real
  GRIP: real
  EASE: real
  DEEP: real
  damperRaw: real
  springNet: NetShape
  damperNet: NetShape
  gripNet: NetShape


@wp.func
def gripOf(law: CollisionLaw, numbers: wp.array(dtype=real),
           hidden: wp.array(dtype=real), slip: real) -> real:
  """The friction between two balls whose surfaces slip past each other
  at 'slip' m/s, a share of their push."""
  says = told(law.gripNet, numbers, hidden, slip, real(0.0))
  return wp.min(law.GRIP * spanned(law.SPAN, says),
                law.TIGHTEST)


@wp.func
def stiffnessOf(law: CollisionLaw, given: TableMeasures,
                numbers: wp.array(dtype=real),
                hidden: wp.array(dtype=real), overlap: real) -> real:
  """How stiff the spring between two balls is with them 'overlap'
  metres into each other, in newtons a metre."""
  swing = real(wp.PI) / law.LASTS
  says = told(law.springNet, numbers, hidden, overlap / law.DEEP,
              real(0.0))
  return real(0.5) * given.MASS * (swing * swing) * spanned(
    law.SPAN, says)


@wp.func
def dampingOf(law: CollisionLaw, numbers: wp.array(dtype=real),
              hidden: wp.array(dtype=real), overlap: real,
              rate: real) -> real:
  """How strong the damper between two balls is with them 'overlap'
  metres into each other and closing at 'rate' m/s, as a share of what
  would stop them dead."""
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
  stiff = stiffnessOf(law, given, numbers, hidden, overlap)
  damper = real(2.0) * dampingOf(law, numbers, hidden, overlap,
                                 closing) * wp.sqrt(
    stiff * real(0.5) * given.MASS)
  push = wp.max(stiff * overlap + damper * closing, real(0.0))
  #  How the first ball's surface slips past the second's where they
  #  touch: across the line of middles and up.
  across = one[0] - other[0] - radius * (one[4] + other[4])
  up = radius * (one[2] + other[2])
  slip = wp.sqrt(across * across + up * up + law.EASE * law.EASE)
  held = gripOf(law, numbers, hidden, slip) * push / slip
  return wp.vec3d(held * across, push, held * up)


@wp.func
def loadsOf(given: TableMeasures, forces: wp.vec3d) -> wp.vec2d:
  """How hard the slate is pressed under the first ball and under the
  second while 'forces' act between them, each as a multiple of a
  ball's weight; never below nought, the slate only pushing."""
  lift = forces[2] / (given.MASS * given.GRAVITY)
  return wp.vec2d(wp.max(real(1.0) + lift, real(0.0)),
                  wp.max(real(1.0) - lift, real(0.0)))
