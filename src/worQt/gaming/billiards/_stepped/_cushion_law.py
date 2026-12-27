"""
How a cushion pushes and rubs a ball pressing into it, compiled: the
research's 'CushionLaw', function for function.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import warp as wp

from ._heights import NoseLine
from ._measures import TableMeasures
from ._parts import NetShape, SeenBall, real, sigmoid, timesOf, told

wp.config.log_level = wp.LOG_WARNING
wp.set_module_options({'enable_backward': False})


@wp.struct
class CushionLaw:
  """The cushion's numbers and nets, each by the name it has in the
  research's 'CushionLaw'."""
  LASTS: real
  SPAN: real
  DAMPEST: real
  LEAST_DAMPED: real
  SOFT: real
  PACKED: real
  HARD: real
  TIGHTEST: real
  EASE: real
  DEEP: real
  damperRaw: real
  upGripRaw: real
  alongGripRaw: real
  springNet: NetShape
  damperNet: NetShape


@wp.func
def upGrip(law: CushionLaw) -> real:
  """The friction the nose gives against a slip up or down it, a share
  of its press."""
  return law.TIGHTEST * sigmoid(law.upGripRaw)


@wp.func
def alongGrip(law: CushionLaw) -> real:
  """The friction the nose gives against a slip along the cushion, a
  share of its press."""
  return law.TIGHTEST * sigmoid(law.alongGripRaw)


@wp.func
def plainStiffness(law: CushionLaw, given: TableMeasures) -> real:
  """How stiff the spring is until taught, in newtons a metre."""
  swing = real(wp.PI) / law.LASTS
  return given.MASS * (swing * swing)


@wp.func
def stiffnessOf(law: CushionLaw, given: TableMeasures,
                numbers: wp.array(dtype=real),
                hidden: wp.array(dtype=real), depth: real) -> real:
  """How stiff the cushion's spring is with the ball 'depth' metres in,
  in newtons a metre; the harder one of rubber packed together is not in
  it ('packedOf')."""
  return plainStiffness(law, given) * timesOf(
    law.springNet, numbers, hidden, depth / law.DEEP, law.SPAN)


@wp.func
def packedOf(law: CushionLaw, depth: real) -> real:
  """How far past 'PACKED' a ball 'depth' metres in has got, in metres:
  how far the harder spring is pressed."""
  return wp.max(depth - law.PACKED, real(0.0))


@wp.func
def mostOf(law: CushionLaw, given: TableMeasures, depth: real) -> real:
  """The hardest the cushion's springs push a ball 'depth' metres in
  whatever is learned, in newtons."""
  return plainStiffness(law, given) * law.SPAN * wp.max(
    depth, real(0.0)) + law.HARD * packedOf(law, depth)


@wp.func
def dampingOf(law: CushionLaw, numbers: wp.array(dtype=real),
              hidden: wp.array(dtype=real), depth: real,
              rate: real) -> real:
  """How strong the cushion's damper is with the ball 'depth' metres in
  and sinking 'rate' m/s, as a share of what would stop it dead: nought
  as it first touches."""
  return _pressedDamping(law, numbers, hidden, depth, rate) * depth / (
    depth + law.SOFT)


@wp.func
def _pressedDamping(law: CushionLaw, numbers: wp.array(dtype=real),
                    hidden: wp.array(dtype=real), depth: real,
                    rate: real) -> real:
  """What the net makes of the damper at 'depth' and 'rate', its share
  well in."""
  says = told(law.damperNet, numbers, hidden, depth / law.DEEP, rate)
  return law.LEAST_DAMPED + (law.DAMPEST - law.LEAST_DAMPED) * sigmoid(
    says + law.damperRaw)


@wp.func
def forces(law: CushionLaw, given: TableMeasures,
           numbers: wp.array(dtype=real), hidden: wp.array(dtype=real),
           ball: SeenBall, line: NoseLine, depth: real) -> wp.vec3d:
  """The forces on 'ball', 'depth' in the cushion it touches along 'line'
  ('lineOf'): the push off the cushion along the cloth, the nose's
  friction up the nose, and its friction along the cushion, in newtons. A
  ball not in the cushion feels none."""
  if depth <= real(0.0):
    return wp.vec3d(real(0.0), real(0.0), real(0.0))
  #  How fast the ball sinks into the cushion: by going at it, and by
  #  rising or falling along the nose.
  rate = line.tangent * ball[6] - ball[1]
  stiff = stiffnessOf(law, given, numbers, hidden, depth)
  #  The steeper the line, the less of the ball there is to stop along the
  #  cloth: its mass by the square of the cosine.
  damper = real(2.0) * dampingOf(law, numbers, hidden, depth, rate) * (
    wp.sqrt(stiff * given.MASS)) * (line.cosine / given.COSINE)
  push = wp.max(stiff * depth + law.HARD * packedOf(law, depth)
                + damper * rate, real(0.0))
  #  The slip of the ball's surface at the nose, up it and along the
  #  cushion, and the nose's press along the line to the ball's middle.
  up = ball[1] * line.sine - given.RADIUS * ball[2] + ball[6] * line.cosine
  along = ball[0] + given.RADIUS * (ball[3] * line.sine
                                    + ball[4] * line.cosine)
  press = push / line.cosine
  upward = upGrip(law)
  sideways = alongGrip(law)
  #  The slip that such a press's friction ends in one fine step: a
  #  friction moves a sphere's surface three and a half times as much as
  #  it moves the sphere.
  ends = real(3.5) * wp.max(upward, sideways) * press * given.FINE / (
    given.MASS)
  held = press / wp.max(wp.sqrt(up * up + along * along
                                + law.EASE * law.EASE), ends)
  return wp.vec3d(push, -upward * held * up, -sideways * held * along)


@wp.func
def loadOf(given: TableMeasures, forces: wp.vec3d, line: NoseLine) -> real:
  """What the slate would have to bear for a ball a cushion acts on with
  'forces' along 'line' to stay as high as it is, as a multiple of the
  ball's weight: its weight, the nose's press down, or up for a ball above
  the nose, less the lift of the friction up the nose. Below nought the
  ball is lifted."""
  return real(1.0) + (forces[0] * line.tangent - forces[1] * line.cosine) / (
    given.MASS * given.GRAVITY)
