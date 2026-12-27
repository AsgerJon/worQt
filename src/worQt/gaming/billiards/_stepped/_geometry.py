"""
Where the balls of a table lie, compiled, as the research's '_geometry'
has it: how far from the cushions and from each other, along which
lines, and how a ball is seen along such a line. 'owed' is always what
rounding owes a ball's place ('_movedOn', '_physics').
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import warp as wp

from ._measures import TableMeasures
from ._parts import BallChange, SeenBall, TableBall, lengthOf, real

wp.config.log_level = wp.LOG_WARNING
wp.set_module_options({'enable_backward': False})

#  A time without end, in seconds: two balls that never touch.
NEVER = 1e30


@wp.struct
class MiddleLine:
  """The level unit line under the way from one ball's middle to
  another's, 'nx' and 'ny', and how that way leans up from it."""
  nx: real
  ny: real
  sine: real
  cosine: real


@wp.struct
class Meeting:
  """How far two balls are from touching, 'room', below nought where they
  do; how fast they close, below nought where they part; and 'when' they
  touch, in seconds, both going straight on, 'NEVER' where they do not."""
  room: real
  closing: real
  when: real


@wp.func
def fromNose(given: TableMeasures, side: int, ball: TableBall,
             owed: wp.vec2d) -> real:
  """How far the middle of 'ball' is from the nose line of the cushion
  'side', on the table's side of it above nought."""
  if side == 0:
    return ball[0] + owed[0]
  if side == 1:
    return given.WIDTH - ball[0] - owed[0]
  if side == 2:
    return ball[1] + owed[1]
  return given.LENGTH - ball[1] - owed[1]


@wp.func
def gapOf(one: TableBall, other: TableBall, owedOne: wp.vec2d,
          owedOther: wp.vec2d) -> wp.vec3d:
  """The way from the middle of the ball 'one' to that of the 'other':
  across and along the table, and up."""
  return wp.vec3d(other[0] - one[0] + (owedOther[0] - owedOne[0]),
                  other[1] - one[1] + (owedOther[1] - owedOne[1]),
                  other[7] - one[7])


@wp.func
def within(given: TableMeasures, gap: wp.vec3d, more: real) -> bool:
  """Whether two balls, 'gap' from middle to middle, are nearer than two
  radii and 'more', told without a root."""
  far = real(2.0) * given.RADIUS + more
  return gap[0] * gap[0] + gap[1] * gap[1] + gap[2] * gap[2] < far * far


@wp.func
def overlapOf(given: TableMeasures, gap: wp.vec3d) -> real:
  """How far two balls 'gap' apart are pressed into each other: how much
  nearer than two radii less 'HAIR' their middles are, below nought where
  they do not touch."""
  return real(2.0) * given.RADIUS - given.HAIR - lengthOf(gap[0], gap[1],
                                                          gap[2])


@wp.func
def between(gap: wp.vec3d) -> MiddleLine:
  """The line under the way 'gap' from one ball's middle to another's,
  and how it leans; of two straight over each other the one across the
  table."""
  line = MiddleLine()
  apart = lengthOf(gap[0], gap[1], gap[2])
  level = lengthOf(gap[0], gap[1], real(0.0))
  line.nx = gap[0] / level
  line.ny = gap[1] / level
  if gap[0] == real(0.0) and gap[1] == real(0.0):
    line.nx = real(1.0)
  line.sine = gap[2] / apart
  line.cosine = level / apart
  return line


@wp.func
def meetingOf(given: TableMeasures, gap: wp.vec3d, one: TableBall,
              other: TableBall) -> Meeting:
  """How two balls 'gap' apart come together, both going straight on at
  their speeds."""
  fastX = other[2] - one[2]
  fastY = other[3] - one[3]
  fastZ = other[8] - one[8]
  apart = lengthOf(gap[0], gap[1], gap[2])
  touching = real(2.0) * given.RADIUS - given.HAIR
  room = apart - touching
  cross = gap[0] * fastX + gap[1] * fastY + gap[2] * fastZ
  over = room * (apart + touching)
  under = cross * cross - (fastX * fastX + fastY * fastY
                           + fastZ * fastZ) * over
  meeting = Meeting()
  meeting.room = room
  meeting.closing = -cross / apart
  meeting.when = real(NEVER)
  if room > real(0.0) and cross < real(0.0) and under >= real(0.0):
    meeting.when = over / wp.max(wp.sqrt(under) - cross, real(1e-12))
  return meeting


@wp.func
def seenAlong(ball: TableBall, nx: real, ny: real) -> SeenBall:
  """'ball' as a law sees it along the unit line 'nx', 'ny': (vt, vn, wt,
  wn, wz), 'n' along the line and 't' across it, and its height and its
  speed up."""
  tx = ny
  ty = -nx
  return SeenBall(ball[2] * tx + ball[3] * ty, ball[2] * nx + ball[3] * ny,
                  ball[4] * tx + ball[5] * ty, ball[4] * nx + ball[5] * ny,
                  ball[6], ball[7], ball[8])


@wp.func
def turnedBack(seen: BallChange, nx: real, ny: real) -> BallChange:
  """A change of speed and spin 'seen' along the unit line 'nx', 'ny'
  ('seenAlong') as the table has it: (vx, vy, wx, wy, wz)."""
  tx = ny
  ty = -nx
  return BallChange(seen[0] * tx + seen[1] * nx,
                    seen[0] * ty + seen[1] * ny,
                    seen[2] * tx + seen[3] * nx,
                    seen[2] * ty + seen[3] * ny, seen[4])
