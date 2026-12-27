"""
How a cushion pushes and rubs a ball pressing into it, compiled: the
research's 'CushionLaw', function for function.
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
class CushionLaw:
  """The cushion's numbers and nets, each by the name it has in the
  research's 'CushionLaw'."""
  LASTS: real
  SPAN: real
  DAMPEST: real
  LEAST_DAMPED: real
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
def stiffnessOf(law: CushionLaw, given: TableMeasures,
                numbers: wp.array(dtype=real),
                hidden: wp.array(dtype=real), depth: real) -> real:
  """How stiff the cushion's spring is with the ball 'depth' metres in,
  in newtons a metre."""
  swing = real(wp.PI) / law.LASTS
  says = told(law.springNet, numbers, hidden, depth / law.DEEP, real(0.0))
  return given.MASS * (swing * swing) * spanned(
    law.SPAN, says)


@wp.func
def dampingOf(law: CushionLaw, numbers: wp.array(dtype=real),
              hidden: wp.array(dtype=real), depth: real,
              rate: real) -> real:
  """How strong the cushion's damper is with the ball 'depth' metres in
  and sinking 'rate' m/s, as a share of what would stop it dead."""
  says = told(law.damperNet, numbers, hidden, depth / law.DEEP, rate)
  return law.LEAST_DAMPED + (law.DAMPEST - law.LEAST_DAMPED) * sigmoid(
    says + law.damperRaw)


@wp.func
def forces(law: CushionLaw, given: TableMeasures,
           numbers: wp.array(dtype=real), hidden: wp.array(dtype=real),
           ball: SeenBall, depth: real) -> wp.vec3d:
  """The forces on 'ball', 'depth' in the cushion: the push off the
  cushion along the cloth, the nose's friction up the nose, and its
  friction along the cushion, in newtons. A ball not in the cushion
  feels none."""
  if depth <= real(0.0):
    return wp.vec3d(real(0.0), real(0.0), real(0.0))
  vt = ball[0]
  vn = ball[1]
  stiff = stiffnessOf(law, given, numbers, hidden, depth)
  damper = real(2.0) * dampingOf(law, numbers, hidden, depth, -vn) * (
    wp.sqrt(stiff * given.MASS))
  push = wp.max(stiff * depth - damper * vn, real(0.0))
  #  The slip of the ball's surface at the nose, up it and along the
  #  cushion, and the nose's press along the line to the ball's middle.
  up = vn * given.SINE - given.RADIUS * ball[2]
  along = vt + given.RADIUS * (ball[3] * given.SINE
                               + ball[4] * given.COSINE)
  held = push / given.COSINE / wp.sqrt(up * up + along * along
                                       + law.EASE * law.EASE)
  return wp.vec3d(push, -upGrip(law) * held * up,
                  -alongGrip(law) * held * along)


@wp.func
def loadOf(given: TableMeasures, forces: wp.vec3d) -> real:
  """How hard the slate is pressed under a ball the cushion acts on
  with 'forces', as a multiple of the ball's weight; never below
  nought, the slate only pushing."""
  return wp.max(real(1.0) + (forces[0] * given.TANGENT
                             - forces[1] * given.COSINE)
                / (given.MASS * given.GRAVITY), real(0.0))
