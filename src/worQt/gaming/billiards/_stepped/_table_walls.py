"""
What no ball gets through whatever its table has learned, compiled: the
research's 'TableWalls', the walls behind the springs.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import warp as wp

from ._geometry import gapOf, overlapOf, within
from ._heights import offOf, reachOf
from ._measures import TableMeasures
from ._parts import BallChange, TableBall, lengthOf, real

wp.config.log_level = wp.LOG_WARNING
wp.set_module_options({'enable_backward': False})

#  How many times the balls' places are put right in a step at the
#  most, and how little overlap is left alone, in metres.
PASSES = 16
AMISS = 1e-6


@wp.func
def kept(given: TableMeasures, before: wp.array(dtype=TableBall),
         balls: wp.array(dtype=TableBall),
         pushes: wp.array(dtype=BallChange)):
  """Leaves none of 'balls' past a wall, those off the table as the step
  began, 'before', left as they are. Moving two apart may push one of them
  too deep, and putting it back brings them together again by half as much:
  so both are done again, at most 'PASSES' times, until less than 'AMISS'
  is left. 'pushes' is room to reckon in."""
  _inside(given, before, balls)
  for _ in range(PASSES):
    if _deepest(given, before, balls) - given.CLOSEST < real(AMISS):
      break
    _apart(given, before, balls, pushes)
    _inside(given, before, balls)


@wp.func
def _deepest(given: TableMeasures, before: wp.array(dtype=TableBall),
             balls: wp.array(dtype=TableBall)) -> real:
  """How far the two of 'balls' that are the furthest into each other
  are, below nought where none are."""
  count = balls.shape[0]
  worst = real(-1.0)
  for i in range(count):
    for j in range(i + 1, count):
      gap = gapOf(balls[i], balls[j], wp.vec2d(), wp.vec2d())
      if not within(given, gap, real(0.0)):
        continue
      if offOf(given, before[i]) or offOf(given, before[j]):
        continue
      worst = wp.max(worst, overlapOf(given, gap))
  return worst


@wp.func
def _inside(given: TableMeasures, before: wp.array(dtype=TableBall),
            balls: wp.array(dtype=TableBall)):
  """Leaves none of 'balls' too deep in a cushion or in the cloth. A ball
  higher than the nose goes over it."""
  for k in range(balls.shape[0]):
    if offOf(given, before[k]):
      continue
    ball = balls[k]
    least = reachOf(given, ball[7]) - given.DEEPEST
    ball[0] = wp.min(wp.max(ball[0], least), given.WIDTH - least)
    ball[1] = wp.min(wp.max(ball[1], least), given.LENGTH - least)
    ball[7] = wp.max(ball[7], -given.SUNK)
    balls[k] = ball


@wp.func
def _apart(given: TableMeasures, before: wp.array(dtype=TableBall),
           balls: wp.array(dtype=TableBall),
           pushes: wp.array(dtype=BallChange)):
  """Moves any two of 'balls' too deep in each other apart along the line
  of their middles, each as far, every two from where they were found."""
  count = balls.shape[0]
  for k in range(count):
    pushes[k] = BallChange()
  for i in range(count):
    for j in range(i + 1, count):
      if offOf(given, before[i]) or offOf(given, before[j]):
        continue
      gap = gapOf(balls[i], balls[j], wp.vec2d(), wp.vec2d())
      short = (overlapOf(given, gap) - given.CLOSEST) * real(0.5)
      if short <= real(0.0):
        continue
      share = short / lengthOf(gap[0], gap[1], gap[2])
      push = BallChange(gap[0] * share, gap[1] * share, gap[2] * share,
                        real(0.0), real(0.0))
      pushes[i] = pushes[i] - push
      pushes[j] = pushes[j] + push
  for k in range(count):
    ball = balls[k]
    ball[0] = ball[0] + pushes[k][0]
    ball[1] = ball[1] + pushes[k][1]
    ball[7] = ball[7] + pushes[k][2]
    balls[k] = ball
