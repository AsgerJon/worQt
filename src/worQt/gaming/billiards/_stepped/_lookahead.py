"""
What the balls of a table are about to touch, and how long a step it may
be played by until then, compiled, as the research's '_lookahead' has it:
there told of every table at once, here of one ball or of two, and the
table's step is the shortest any of them asks for ('_spanOf',
'_physics').
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import warp as wp

from ._geometry import NEVER, fromNose, meetingOf
from ._heights import flies, lineOf
from ._measures import TableMeasures, cushionOf
from ._parts import TableBall, real

wp.config.log_level = wp.LOG_WARNING
wp.set_module_options({'enable_backward': False})

#  A touch nearer in time than this is now, in seconds: a step that would
#  go past a touch ends half as long before it. The research's own number.
SOONEST = 2e-7


@wp.struct
class Foresight:
  """What is seen coming: whether a touch may come within a step, 'soon',
  or within a fine one, 'now', one for yes and nought for no; how long a
  fine step is, 'brief'; and how long the table goes on for the touch not
  to come within the step, 'touch'."""
  soon: wp.int32
  now: wp.int32
  brief: real
  touch: real


@wp.func
def halfWay(deep: real, into: real, seconds: real) -> real:
  """How deep a contact is half-way through 'seconds', that is 'deep' as
  they begin and gone further into at 'into' m/s; below nought where the
  two do not touch yet."""
  if deep + into * real(SOONEST) > real(0.0):
    return deep + real(0.5) * into * seconds
  return real(-1.0)


@wp.func
def landingAhead(given: TableMeasures, sink: real,
                 ball: TableBall) -> Foresight:
  """What is coming of 'ball' and the slate: 'soon' where the ball is on
  the slate's spring, which touches one lower than 'sink', or lands
  now."""
  seen = Foresight()
  seen.brief = given.FINE
  seen.touch = given.STEP
  if not flies(ball):
    return seen
  if ball[7] < sink:
    seen.soon = 1
    return seen
  fall = (ball[8] + wp.sqrt(ball[8] * ball[8] + real(2.0) * given.GRAVITY
                            * (ball[7] - sink))) / given.GRAVITY
  if fall <= real(SOONEST):
    seen.soon = 1
  seen.touch = justBefore(fall, given.STEP)
  return seen


@wp.func
def cushionsAhead(given: TableMeasures, ball: TableBall, owed: wp.vec2d,
                  pull: real) -> Foresight:
  """What is coming of 'ball' and the cushions, at its speed and pulled as
  hard as 'pull': 'soon' where it is in one or may touch one within a
  step. One in the air at a cushion, or on its top, sinks into it the
  faster and comes out the sooner the steeper the line to it is: its fine
  steps are the shorter for it."""
  step = given.STEP
  seen = Foresight()
  seen.brief = given.FINE
  loose = flies(ball)
  line = lineOf(given, ball[7])
  nearer = real(0.0)
  if loose:
    #  How much nearer a cushion the ball may come to be touched within the
    #  step: its reach at the lowest it gets, but that no reach is more
    #  than the one level with the nose.
    lowest = wp.max(wp.min(ball[7], ball[7] + (
      ball[8] - real(0.5) * given.GRAVITY * step) * step),
                    given.NOSE - given.RADIUS)
    nearer = lineOf(given, lowest).reach - line.reach
  when = real(NEVER)
  for side in range(4):
    way = cushionOf(side)
    room = fromNose(given, side, ball, owed) - (line.reach - given.HAIR)
    into = -(ball[2] * way[0] + ball[3] * way[1])
    if room - nearer < (wp.max(into, real(0.0)) + pull * step) * step:
      seen.soon = 1
    into = into + line.tangent * ball[8]
    if loose and room < wp.max(into, real(0.0)) * given.FINE:
      seen.soon = 1
      seen.brief = given.FINE * (line.cosine / given.COSINE)
    if room > real(0.0) and into > real(0.0):
      when = wp.min(when, room / wp.max(into, real(1e-9)))
  seen.touch = justBefore(when, step)
  return seen


@wp.func
def ballsAhead(given: TableMeasures, gap: wp.vec3d, one: TableBall,
               other: TableBall, drawn: real) -> Foresight:
  """What is coming of two balls 'gap' apart, at their speeds and pulled
  together as hard as 'drawn': 'now' where they are together or may meet
  within a fine step."""
  step = given.STEP
  fine = given.FINE
  meeting = meetingOf(given, gap, one, other)
  seen = Foresight()
  seen.brief = fine
  if meeting.room < (meeting.closing + drawn * step) * step:
    seen.soon = 1
  if meeting.room < real(0.0) or meeting.room < (
      meeting.closing + drawn * fine) * fine:
    seen.now = 1
  seen.touch = justBefore(meeting.when, step)
  return seen


@wp.func
def justBefore(when: real, step: real) -> real:
  """How long the step is that ends just before a touch 'when' seconds
  from now: 'step' where it is not within that, and one that is now does
  not count, the step is to go through it."""
  if when > real(SOONEST):
    return wp.min(when - real(0.5) * real(SOONEST), step)
  return step
