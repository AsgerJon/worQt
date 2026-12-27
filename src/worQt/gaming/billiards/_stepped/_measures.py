"""
The measures of the table and its balls, as the research's '_measures'
gives them, in metres, kilograms and seconds; read from the data file.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import warp as wp

from ._parts import real

wp.config.log_level = wp.LOG_WARNING
wp.set_module_options({'enable_backward': False})


@wp.struct
class TableMeasures:
  """What the research takes as given, each by the name it has there;
  'STEEPEST', which '_heights' has there, follows from three of them."""
  RADIUS: real
  MASS: real
  GRAVITY: real
  NOSE: real
  LENGTH: real
  WIDTH: real
  INERTIA: real
  SINE: real
  COSINE: real
  TANGENT: real
  REACH: real
  BACK: real
  CREST: real
  STEP: real
  FINE: real
  FINEST: real
  HAIR: real
  DEEPEST: real
  CLOSEST: real
  SUNK: real
  STEEPEST: real


@wp.func
def cushionOf(side: int) -> wp.vec2d:
  """The way square off the cushion 'side' (left, right, foot, head)
  into the table, across it and along it, as 'CUSHIONS' has it."""
  if side == 0:
    return wp.vec2d(real(1.0), real(0.0))
  if side == 1:
    return wp.vec2d(real(-1.0), real(0.0))
  if side == 2:
    return wp.vec2d(real(0.0), real(1.0))
  return wp.vec2d(real(0.0), real(-1.0))
