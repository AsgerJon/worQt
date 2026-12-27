"""
The height of a ball, compiled, as the research's '_heights' has it: the
line from a ball at any height to the cushion it touches, a ball seen
along a line that leans, and which balls are off the table.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import warp as wp

from ._measures import TableMeasures
from ._parts import SeenBall, TableBall, real

wp.config.log_level = wp.LOG_WARNING
wp.set_module_options({'enable_backward': False})


@wp.struct
class NoseLine:
  """The line from a ball's middle to the cushion it touches: the sine it
  leans up by, its cosine and its tangent, and the ball's 'reach', how
  near the nose line its middle is as it first touches."""
  sine: real
  cosine: real
  tangent: real
  reach: real


@wp.func
def lineOf(given: TableMeasures, height: real) -> NoseLine:
  """The line from the middle of a ball at 'height' to the cushion it
  touches: up from it on the bed, down from one above the nose, the
  steeper the higher the ball, until it is square to the cushion's top
  ('STEEPEST'), which such a ball touches and no longer the nose."""
  line = NoseLine()
  if height == real(0.0):
    line.sine = given.SINE
    line.cosine = given.COSINE
    line.tangent = given.TANGENT
    line.reach = given.REACH
    return line
  told = given.SINE - height / given.RADIUS
  sine = wp.max(told, -given.STEEPEST)
  cosine = wp.sqrt(real(1.0) - sine * sine)
  tangent = sine / cosine
  line.sine = sine
  line.cosine = cosine
  line.tangent = tangent
  line.reach = given.RADIUS * (cosine + tangent * (sine - told))
  return line


@wp.func
def reachOf(given: TableMeasures, height: real) -> real:
  """How near the nose line the middle of a ball at 'height' is as a
  cushion begins to press it: its reach less 'HAIR'."""
  return lineOf(given, height).reach - given.HAIR


@wp.func
def offOf(given: TableMeasures, ball: TableBall) -> bool:
  """Whether 'ball' is off the table: its middle more than 'BACK' past a
  nose line, where the wood of the rail begins. The place alone says it."""
  back = given.BACK
  if ball[0] < -back or ball[0] > given.WIDTH + back:
    return True
  return ball[1] < -back or ball[1] > given.LENGTH + back


@wp.func
def flies(ball: TableBall) -> bool:
  """Whether 'ball' is not lying on the bed: over it, pressed into the
  cloth or on its way up or down."""
  return ball[7] != real(0.0) or ball[8] != real(0.0)


@wp.func
def tilted(ball: SeenBall, sine: real, cosine: real) -> SeenBall:
  """'ball', seen along a level line, as it is seen along a line leaning
  up from it by 'sine' and 'cosine': its speed and its spin along that
  line and square to it."""
  return SeenBall(ball[0], cosine * ball[1] + sine * ball[6], ball[2],
                  cosine * ball[3] + sine * ball[4],
                  cosine * ball[4] - sine * ball[3], ball[5],
                  cosine * ball[6] - sine * ball[1])
