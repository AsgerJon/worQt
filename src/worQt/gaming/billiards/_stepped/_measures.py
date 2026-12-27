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
  """What the research takes as given, each by the name it has there."""
  RADIUS: real
  MASS: real
  GRAVITY: real
  LENGTH: real
  WIDTH: real
  INERTIA: real
  SINE: real
  COSINE: real
  TANGENT: real
  REACH: real
  STEP: real
  FINE: real
  FINEST: real
  DEEPEST: real
  CLOSEST: real


@wp.func
def cushionOf(given: TableMeasures, side: int) -> wp.vec3d:
  """The cushion 'side' (left, right, foot, head), as 'CUSHIONS' has
  it: its inward normal across and along the table, and how far its
  nose line lies along that normal."""
  if side == 0:
    return wp.vec3d(real(1.0), real(0.0), real(0.0))
  if side == 1:
    return wp.vec3d(real(-1.0), real(0.0), -given.WIDTH)
  if side == 2:
    return wp.vec3d(real(0.0), real(1.0), real(0.0))
  return wp.vec3d(real(0.0), real(-1.0), -given.LENGTH)
