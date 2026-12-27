"""
How the slate, with the cloth on it, bears a ball, compiled: the
research's 'SlateLaw', function for function.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import warp as wp

from ._measures import TableMeasures
from ._parts import real

wp.config.log_level = wp.LOG_WARNING
wp.set_module_options({'enable_backward': False})


@wp.struct
class SlateLaw:
  """The slate's numbers, each by the name it has in the research's
  'SlateLaw'; none of them is learned."""
  BEAT: real
  turn: real
  sink: real
  eased: real


@wp.func
def holds(load: real) -> bool:
  """Whether a ball lying on the bed stays as it lies under 'load', what
  there is for the slate to bear as a multiple of the ball's weight: from
  none to twice its weight."""
  return load >= real(0.0) and load <= real(2.0)


@wp.func
def carried(law: SlateLaw, given: TableMeasures, height: real, rising: real,
            load: real, seconds: real) -> wp.vec3d:
  """How hard the slate pushes a ball over the next 'seconds', the mean of
  it as a multiple of the ball's weight, and the ball's height and its
  speed up after them. 'load' is what the slate would have to bear for the
  ball to stay as it is. A ball the cloth touches within the time is taken
  through it in beats, one in the air falls exactly as a thing does, and
  one in touch with the cloth that has too little motion up and down left
  to come off it again is laid on the bed."""
  held = holds(load)
  if height == real(0.0) and rising == real(0.0) and held:
    return wp.vec3d(load, real(0.0), real(0.0))
  ahead = height + (rising - real(0.5) * given.GRAVITY * load * seconds) * (
    seconds)
  beats = real(1.0)
  if wp.min(height, ahead) < law.sink:
    beats = wp.max(wp.ceil(seconds / law.BEAT - real(1e-3)), real(1.0))
  part = seconds / beats
  pushed = real(0.0)
  high = height
  fast = rising
  for _ in range(int(beats)):
    #  The spring is pressed as the ball presses it half-way through the
    #  beat, and the ball goes by the mean of its speeds before and after:
    #  so the spring gives no energy.
    push = real(0.0)
    if high < law.sink:
      half = high + real(0.5) * fast * part
      push = wp.max(real(1.0) - half / law.sink - law.eased * fast,
                    real(0.0))
    after = fast + given.GRAVITY * (push - load) * part
    high = high + real(0.5) * (fast + after) * part
    pushed = pushed + push
    fast = after
  swing = law.turn * high
  if high < law.sink and held and (
      fast * fast + swing * swing < given.GRAVITY * law.sink):
    high = real(0.0)
    fast = real(0.0)
  return wp.vec3d(pushed / beats, high, fast)
