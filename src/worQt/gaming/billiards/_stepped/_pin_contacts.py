"""
What keglebillard's pins and the balls of the stepped table do to each
other, compiled: the pins' own laws ('_kegle_kernels', 'PinContacts'),
sum for sum, with a ball at whatever height it has, so that a pin pushes
it up and down as well as along: over a lying pin a ball hops. What the
pins do among themselves, to the cloth and to the cushions is asked of
'_kegle_kernels' as it stands.

The pins keep their own units, mm, g and seconds; a ball is told in the
stepped table's, metres, and its height with it. A ball weighs as much
here as on the stepped table ('PinRules.ballMass').
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import warp as wp

from .._kegle_kernels import (BALL_GIVE, INERTIA, UPRIGHT, PinRules, _axis,
                              _footOf, _give, _invTimes, _segments, _tilt,
                              _topOf, _toSegment, blockGap, leaning)
from ._parts import BallChange, TableBall, real

wp.config.log_level = wp.LOG_WARNING
wp.set_module_options({'enable_backward': False})

#  mm in a metre.
MILLI = 1000.0
#  A pin's 'awake': asleep, moving, or out of play, evaporated over a
#  cushion ('_kegle_kernels').
ASLEEP = 0
AWAKE = 1
AWAY = 2
#  What 'propped' says of a pin that fell asleep leaning on something: held
#  by a ball, or not yet looked at, 'LEANS', or by a pin or a cushion's
#  block, which stay where they are while no pin moves, 'FIRM'; nought for
#  one that leans on nothing.
LEANS = 1
FIRM = 2
#  mm: a gap longer than any on a table.
FAR = 1e9


@wp.struct
class Pins:
  """The pins of one table: each one's centre of mass 'p', its speed 'v',
  its turn 'q' and its spin 'w'; whether it is 'awake'; the ball it is
  credited to, 'credit', and from 'since' when, and the ball that pushed
  it last, 'mover', -1 for none; how long it has been still, 'quiet';
  whether anything holds it this step, 'held'; and whether it fell asleep
  leaning on something, 'propped', and on what. 'wasP' and 'wasQ' are
  where it was as a step began."""
  p: wp.array(dtype=wp.vec3d)
  v: wp.array(dtype=wp.vec3d)
  q: wp.array(dtype=wp.quatd)
  w: wp.array(dtype=wp.vec3d)
  awake: wp.array(dtype=wp.int32)
  credit: wp.array(dtype=wp.int32)
  since: wp.array(dtype=real)
  mover: wp.array(dtype=wp.int32)
  quiet: wp.array(dtype=real)
  held: wp.array(dtype=wp.int32)
  propped: wp.array(dtype=wp.int32)
  wasP: wp.array(dtype=wp.vec3d)
  wasQ: wp.array(dtype=wp.quatd)


@wp.struct
class PinImpulse:
  """What a pin and a ball do to each other in a step: the pin's change of
  'speed', mm/s, and of 'spin'; the ball's 'kick', its speed along the
  table and its spin, and its speed 'up', m/s; whether they touch,
  'presses', and whether the pin is moved by it, 'moves'."""
  speed: wp.vec3d
  spin: wp.vec3d
  kick: BallChange
  up: real
  presses: wp.int32
  moves: wp.int32


@wp.func
def middleOf(rules: PinRules, ball: TableBall) -> wp.vec3d:
  """Where the middle of 'ball' is, in mm."""
  return wp.vec3d(ball[0] * real(MILLI), ball[1] * real(MILLI),
                  rules.radius + ball[7] * real(MILLI))


@wp.func
def quicknessOf(ball: TableBall) -> real:
  """How fast 'ball' goes, up and down too, m/s."""
  return wp.sqrt(ball[2] * ball[2] + ball[3] * ball[3] + ball[8] * ball[8])


@wp.func
def paceOf(rules: PinRules, v: wp.vec3d, w: wp.vec3d) -> real:
  """The fastest any point of a pin going at 'v' and spinning at 'w' may be
  going, mm/s."""
  return wp.length(v) + rules.reach * wp.length(w)


@wp.func
def aroundOf(rules: PinRules, p: wp.vec3d, ball: TableBall,
             more: real) -> bool:
  """Whether 'ball' may be within 'more' mm of the pin at 'p', told by
  where the two are seen from above and how long a pin is."""
  dx = ball[0] * real(MILLI) - p[0]
  dy = ball[1] * real(MILLI) - p[1]
  far = wp.max(rules.centre, rules.height - rules.centre) + (
    rules.radius + rules.widest + real(1.0) + more)
  return dx * dx + dy * dy <= far * far


@wp.func
def pinGap(rules: PinRules, p: wp.vec3d, q: wp.quatd,
           ball: TableBall) -> real:
  """How far 'ball' is from the pin at 'p' turned 'q', taken as its axis
  fattened by its widest, mm: no further than from the pin itself."""
  axis = _axis(q)
  return _toSegment(middleOf(rules, ball), _footOf(rules, p, axis),
                    _topOf(rules, p, axis)) - (rules.radius + rules.widest)


@wp.func
def surfaceGap(rules: PinRules, spheres: wp.array(dtype=wp.vec2d),
               p: wp.vec3d, q: wp.quatd, ball: TableBall) -> real:
  """How far 'ball' is from the surface of the pin at 'p' turned 'q', the
  spheres it is made of, mm; below nought where they press."""
  axis = _axis(q)
  middle = middleOf(rules, ball)
  gap = real(FAR)
  for k in range(spheres.shape[0]):
    gap = wp.min(gap, wp.length(p + spheres[k][0] * axis - middle)
                 - spheres[k][1])
  return gap - rules.radius


@wp.func
def pinPushed(rules: PinRules, spheres: wp.array(dtype=wp.vec2d),
              p: wp.vec3d, v: wp.vec3d, q: wp.quatd, w: wp.vec3d,
              awake: int, ball: TableBall, seconds: real) -> PinImpulse:
  """What a pin, its place, speed, turn, spin and whether it is 'awake' as
  'Pins' has them, and 'ball' do to each other in 'seconds', both as they
  are as it begins: '_kegle_kernels.ballsOnPin's sums, a ball free to be
  pushed up and down as well. Asleep, a pin met no faster than 'still'
  holds, the ball alone pushed. Neither is changed here."""
  out = PinImpulse()
  if pinGap(rules, p, q, ball) > real(0.0):
    return out
  middle = middleOf(rules, ball)
  axis = _axis(q)
  #  Both as the step begins, and what it has changed of them so far.
  speed = wp.vec3d(ball[2], ball[3], ball[8]) * real(MILLI)
  spin = wp.vec3d(ball[4], ball[5], ball[6])
  sent = wp.vec3d()
  spun = wp.vec3d()
  inertia = INERTIA * rules.ballMass * rules.radius * rules.radius
  for k in range(spheres.shape[0]):
    size = spheres[k][1]
    arm = spheres[k][0] * axis
    off = (p + arm) - middle
    gap = wp.length(off)
    depth = rules.radius + size - gap
    if depth <= real(0.0) or gap <= real(0.0):
      continue
    out.presses = 1
    way = off / gap
    reach = arm - size * way
    ballArm = rules.radius * way
    closing = wp.dot(speed + sent + wp.cross(spin + spun, ballArm)
                     - v - out.speed
                     - wp.cross(w + out.spin, reach), way)
    push = wp.max(rules.ballStiff * depth + rules.ballDamp * closing,
                  real(0.0)) * seconds
    if push <= real(0.0):
      continue
    moved = real(1.0)
    if awake == ASLEEP and closing <= rules.still:
      moved = real(0.0)
    else:
      out.moves = 1
    impulse = push * way
    out.speed = out.speed + moved * impulse / rules.mass
    out.spin = out.spin + moved * _invTimes(rules, axis,
                                            wp.cross(reach, impulse))
    sent = sent - impulse / rules.ballMass
    spun = spun - wp.cross(ballArm, impulse) / inertia
    #  The rub is against both as the push leaves them.
    slip = speed + sent + wp.cross(spin + spun, ballArm) - v - (
      out.speed) - wp.cross(w + out.spin, reach)
    slip = slip - wp.dot(slip, way) * way
    slipSize = wp.length(slip)
    if slipSize > real(0.0):
      unit = slip / slipSize
      give = moved * _give(rules, axis, reach, unit) + (
        BALL_GIVE / rules.ballMass)
      grip = wp.min(rules.ballFriction * push, slipSize / give) * unit
      out.speed = out.speed + moved * grip / rules.mass
      out.spin = out.spin + moved * _invTimes(rules, axis,
                                              wp.cross(reach, grip))
      sent = sent - grip / rules.ballMass
      spun = spun - wp.cross(ballArm, grip) / inertia
  out.kick = BallChange(sent[0] / real(MILLI), sent[1] / real(MILLI),
                        spun[0], spun[1], spun[2])
  out.up = sent[2] / real(MILLI)
  return out


@wp.func
def pinsOwn(rules: PinRules, spheres: wp.array(dtype=wp.vec2d),
            pins: Pins) -> real:
  """How long a step the pins may take by themselves, as 'kegleRun' has
  it: so none about to meet another, or to knock a cushion's block, closes
  more than 'closeBy' in it, between a 'fine' and a 'coarse' step."""
  one = real(1.0)
  two = real(2.0)
  fastest = real(0.0)
  arms = wp.max(rules.centre, rules.height - rules.centre)
  for i in range(pins.p.shape[0]):
    if pins.awake[i] != AWAKE:
      continue
    pace = paceOf(rules, pins.v[i], pins.w[i])
    axis = _axis(pins.q[i])
    foot = _footOf(rules, pins.p[i], axis)
    top = _topOf(rules, pins.p[i], axis)
    for j in range(pins.p.shape[0]):
      if j == i or pins.awake[j] == AWAY:
        continue
      apart = pins.p[j] - pins.p[i]
      wide = two * (arms + rules.widest + one + pace * rules.coarse)
      if wp.dot(apart, apart) > wide * wide:
        continue
      axisJ = _axis(pins.q[j])
      gap = _segments(foot, top, _footOf(rules, pins.p[j], axisJ),
                      _topOf(rules, pins.p[j], axisJ)) - two * rules.widest
      if gap < two * pace * rules.coarse + one:
        fastest = wp.max(fastest, wp.max(two * pace, one))
    soon = pace * rules.coarse + one
    inside = wp.min(
      wp.min(pins.p[i][0], rules.width - pins.p[i][0]),
      wp.min(pins.p[i][1], rules.length - pins.p[i][1]))
    if inside - rules.reach < soon:
      if blockGap(rules, spheres, pins.p[i], pins.q[i]) < soon:
        fastest = wp.max(fastest, wp.max(pace, one))
  if fastest > real(0.0):
    return wp.clamp(rules.closeBy / fastest, rules.fine, rules.coarse)
  return rules.coarse


@wp.func
def leaningOn(rules: PinRules, spheres: wp.array(dtype=wp.vec2d),
              balls: wp.array(dtype=TableBall),
              none: wp.array(dtype=wp.vec2d), pins: Pins, i: int) -> int:
  """'_kegle_kernels.leaning' with the 'balls' at their heights: whether
  pin 'i' leans or lies on a ball, 'LEANS', or on a pin, or leans on a
  cushion's block, 'FIRM', or none of it, nought. 'none' is an array of no
  balls."""
  if _tilt(pins.q[i]) < UPRIGHT:
    return 0
  for b in range(balls.shape[0]):
    if pinGap(rules, pins.p[i], pins.q[i], balls[b]) < rules.slack:
      if surfaceGap(rules, spheres, pins.p[i], pins.q[i],
                    balls[b]) < rules.slack:
        return LEANS
  return FIRM * leaning(rules, spheres, none, pins.p, pins.q, pins.awake, i)
