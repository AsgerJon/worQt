"""
How keglebillard's pins and the balls of the stepped table go through a
step together, compiled: which of them may meet in it and how long it may
be for that, what they do to each other, and the pins moved on.

One clock: balls and pins that may meet within the shortest of the pins'
own steps take one step together, everything in it acting from where it is
as the step begins. Where none can, the balls take their own step, which
is mostly far longer, and the pins as many of theirs as that takes, by
themselves; and where a pin among them, knocked on by another, comes near
a ball sooner than was foreseen, the balls' step ends there.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import warp as wp

from .._kegle_kernels import (Feet, PinRules, pinOnCloth, pinsOnPin)
from ._heights import offOf
from ._measures import TableMeasures
from ._parts import BallChange, TableBall, real
from ._physics import among
from ._pin_contacts import (ASLEEP, AWAKE, AWAY, MILLI, Pins, aroundOf,
                            leaningOn, paceOf, pinGap, pinPushed, pinsOwn,
                            quicknessOf, surfaceGap)
from ._play import DONE, PlayRules

wp.config.log_level = wp.LOG_WARNING
wp.set_module_options({'enable_backward': False})

#  The kind of touch a ball at a pin is ('_play' has the others).
PIN = 3
#  mm: how near a ball and a pin are that take their steps together, beside
#  what they may close in one; how far short of touching a longer step
#  ends; and how far off a pin a ball is that touches it no more, as the
#  game's own engine has it ('ZONE').
GRAZE = 0.02
SHORT = 0.01
CLEAR = 1.0
#  Seconds: how little left of a step is not taken.
LEAST = 1e-12


@wp.struct
class Encounter:
  """What balls and pins may come of within a step: whether any may meet
  in the pins' own longest, 'joint', and then how fast the fastest close,
  'fastest', mm/s, and whether a pin bears a ball off the bed, 'borne';
  and how long the balls may go on by themselves, 'free', in seconds."""
  joint: wp.int32
  borne: wp.int32
  fastest: real
  free: real


@wp.func
def encounterOf(given: TableMeasures, sink: real, rules: PinRules,
                spheres: wp.array(dtype=wp.vec2d),
                balls: wp.array(dtype=TableBall), held: int,
                pulls: wp.array(dtype=real), pinP: wp.array(dtype=wp.vec3d),
                pinV: wp.array(dtype=wp.vec3d),
                pinQ: wp.array(dtype=wp.quatd),
                pinW: wp.array(dtype=wp.vec3d),
                awake: wp.array(dtype=wp.int32), span: real) -> Encounter:
  """What may come of the 'balls', pulled as hard as 'pulls', and the pins,
  each where it is and as it moves ('Pins'), within a step of 'span'
  seconds. A ball 'held' and a pin asleep do nothing to each other; a ball
  higher than 'sink' is off the bed."""
  seen = Encounter()
  seen.free = span
  longer = wp.max(span, rules.coarse)
  for k in range(balls.shape[0]):
    ball = balls[k]
    if offOf(given, ball):
      continue
    quick = real(MILLI) * (quicknessOf(ball) + pulls[k] * span)
    for i in range(pinP.shape[0]):
      if awake[i] == AWAY or (awake[i] == ASLEEP and among(held, k)):
        continue
      p = pinP[i]
      q = pinQ[i]
      both = quick
      if awake[i] == AWAKE:
        both = both + paceOf(rules, pinV[i], pinW[i])
      soon = both * longer + real(1.0)
      if not aroundOf(rules, p, ball, soon):
        continue
      if pinGap(rules, p, q, ball) >= soon:
        continue
      gap = surfaceGap(rules, spheres, p, q, ball)
      if gap < both * rules.coarse + real(GRAZE):
        seen.joint = 1
        seen.fastest = wp.max(seen.fastest, wp.max(both, real(1.0)))
        if gap < real(0.0) and ball[7] > sink:
          seen.borne = 1
      else:
        seen.free = wp.min(seen.free, (gap - real(SHORT)) / wp.max(
          both, real(1e-9)))
  return seen


@wp.func
def jointSpan(rules: PinRules, spheres: wp.array(dtype=wp.vec2d),
              pins: Pins, seen: Encounter, span: real) -> real:
  """How long the step is balls and pins take together, 'span' at most: so
  nothing about to meet a pin closes more than 'closeBy' in it, nor a pin
  another; and while a pin bears a ball off the bed a 'fine' one: such a
  ball, its weight twenty times a pin's, stands on springs made for less,
  and longer steps gave it energy."""
  out = wp.min(span, wp.clamp(rules.closeBy / seen.fastest, rules.fine,
                              rules.coarse))
  if seen.borne != 0:
    out = wp.min(out, rules.fine)
  return wp.min(out, pinsOwn(rules, spheres, pins))


@wp.func
def ballsOnPins(given: TableMeasures, rules: PinRules,
                spheres: wp.array(dtype=wp.vec2d),
                balls: wp.array(dtype=TableBall), held: int, pins: Pins,
                red: int, clock: real, span: real,
                goings: wp.array(dtype=wp.int32),
                pushes: wp.array(dtype=BallChange),
                lifts: wp.array(dtype=real),
                events: wp.array(dtype=wp.vec4d), logged: int) -> int:
  """Pushes the balls and the pins that meet apart for 'span' seconds, all
  as they are now: the pins' speed and spin are changed, what the balls
  get is added to 'pushes' and 'lifts' ('_slotted_physics.stepped'). A pin
  is credited to the first ball to set it going, and to red, ball 'red',
  where red meets it within a 'coarse' step of the first: at once, as the
  rules have it (8.1). Each touch beginning is written to 'events', timed
  at 'clock'; 'goings' holds those going on, a ball's as bits. Returns how
  many events there are now."""
  out = logged
  for i in range(pins.p.shape[0]):
    pins.held[i] = 0
    if pins.awake[i] == AWAY:
      continue
    met = int(-1)
    speed = wp.vec3d()
    spin = wp.vec3d()
    for k in range(balls.shape[0]):
      if offOf(given, balls[k]) or (pins.awake[i] == ASLEEP
                                    and among(held, k)):
        continue
      if not aroundOf(rules, pins.p[i], balls[k], real(0.0)):
        continue
      told = pinPushed(rules, spheres, pins.p[i], pins.v[i], pins.q[i],
                       pins.w[i], pins.awake[i], balls[k], span)
      if told.presses == 0:
        continue
      pins.held[i] = 1
      if not among(goings[k], i):
        goings[k] = goings[k] | (1 << i)
        events[out] = wp.vec4d(clock, real(PIN), real(k), real(i))
        out = out + 1
      pushes[k] = pushes[k] + told.kick
      lifts[k] = lifts[k] - told.up / (given.GRAVITY * span)
      speed = speed + told.speed
      spin = spin + told.spin
      if told.moves != 0 and (met < 0 or k == red):
        met = k
    if met < 0:
      continue
    pins.v[i] = pins.v[i] + speed
    pins.w[i] = pins.w[i] + spin
    pins.awake[i] = AWAKE
    pins.mover[i] = met
    if pins.credit[i] < 0:
      pins.credit[i] = met
      pins.since[i] = clock
    elif met == red and clock - pins.since[i] <= rules.coarse:
      pins.credit[i] = red
  return out


@wp.func
def letGo(rules: PinRules, balls: wp.array(dtype=TableBall),
          pinP: wp.array(dtype=wp.vec3d), pinQ: wp.array(dtype=wp.quatd),
          goings: wp.array(dtype=wp.int32)):
  """Ends the touches in 'goings' of each ball that is 'CLEAR' of the pin
  now: a ball shoving a pin along touches it once."""
  for k in range(balls.shape[0]):
    if goings[k] == 0:
      continue
    for i in range(pinP.shape[0]):
      if among(goings[k], i):
        if pinGap(rules, pinP[i], pinQ[i], balls[k]) > real(CLEAR):
          goings[k] = goings[k] & ~(1 << i)


@wp.func
def pinSampled(pins: Pins, i: int, share: real, row: wp.array(dtype=real)):
  """Writes pin 'i' to 'row' as a sample holds a pin, 'share' of the way
  from where it was as its step began to where it is."""
  p = pins.p[i]
  q = pins.q[i]
  moved = p - pins.wasP[i]
  turned = q - pins.wasQ[i]
  if share < real(1.0) and (wp.dot(moved, moved) > real(0.0)
                            or wp.dot(turned, turned) > real(0.0)):
    p = pins.wasP[i] + share * moved
    q = wp.normalize(pins.wasQ[i] + share * turned)
  row[0] = real(i)
  row[1] = p[0]
  row[2] = p[1]
  row[3] = p[2]
  row[4] = q[3]
  row[5] = q[0]
  row[6] = q[1]
  row[7] = q[2]
  row[8] = real(pins.awake[i])
  row[9] = real(pins.credit[i])


@wp.func
def pinsSampled(play: PlayRules, pins: Pins, begun: real, until: real,
                due: int, row: int,
                states: wp.array3d(dtype=real)) -> int:
  """Writes the samples of the pins due in their step from 'begun' to
  'until', the first the 'due'th of the shot, from the 'row'th of 'states'
  on; there is a rate. Returns the number of the next."""
  out = int(due)
  every = real(1.0) / play.rate
  last = wp.min(until, play.longest) + real(DONE)
  while real(out) * every <= last:
    share = wp.clamp((real(out) * every - begun) / (until - begun),
                     real(0.0), real(1.0))
    for i in range(pins.p.shape[0]):
      pinSampled(pins, i, share, states[row + out - due][i])
    out = out + 1
  return out


@wp.func
def pinsLeft(pins: Pins):
  """Notes where every pin is as a step begins, for its samples."""
  for i in range(pins.p.shape[0]):
    pins.wasP[i] = pins.p[i]
    pins.wasQ[i] = pins.q[i]


@wp.func
def nearing(given: TableMeasures, rules: PinRules,
            spheres: wp.array(dtype=wp.vec2d),
            balls: wp.array(dtype=TableBall), pulls: wp.array(dtype=real),
            pins: Pins, spent: real, span: real) -> bool:
  """Whether any pin moving, 'spent' seconds into a step of the balls' of
  'span', may meet one within the longest of the pins' own steps, the
  'balls' still told as they were as it began."""
  for i in range(pins.p.shape[0]):
    if pins.awake[i] != AWAKE:
      continue
    p = pins.p[i]
    q = pins.q[i]
    pace = paceOf(rules, pins.v[i], pins.w[i])
    for k in range(balls.shape[0]):
      ball = balls[k]
      if offOf(given, ball):
        continue
      gone = real(MILLI) * (quicknessOf(ball) + pulls[k] * span) * (
        spent + rules.coarse) + pace * rules.coarse
      if not aroundOf(rules, p, ball, gone + real(1.0)):
        continue
      if pinGap(rules, p, q, ball) < gone + real(1.0):
        if surfaceGap(rules, spheres, p, q, ball) < gone + real(GRAZE):
          return True
  return False


@wp.func
def pinsMoved(given: TableMeasures, rules: PinRules, play: PlayRules,
              spheres: wp.array(dtype=wp.vec2d),
              balls: wp.array(dtype=TableBall),
              pulls: wp.array(dtype=real), none: wp.array(dtype=wp.vec2d),
              pins: Pins, joint: int, begun: real, span: real,
              feetAcross: Feet, feetAlong: Feet, due: int, row: int,
              states: wp.array3d(dtype=real)) -> real:
  """Moves the pins on for 'span' seconds from 'begun', against each other,
  the cloth and the cushions, as '_kegle_kernels' has it, and writes their
  samples ('pinsSampled'): in one step where it is a 'joint' one, else in
  as many of their own as it takes, till one of them comes near a ball.
  Returns how long they went, which is how long the balls' step is."""
  whole = real(span)
  spent = real(0.0)
  sample = int(due)
  while spent < whole:
    step = whole
    if joint == 0:
      for i in range(pins.p.shape[0]):
        pins.held[i] = 0
      step = wp.min(pinsOwn(rules, spheres, pins), whole - spent)
    if play.rate > real(0.0):
      pinsLeft(pins)
    for i in range(pins.p.shape[0]):
      if pins.awake[i] == AWAKE:
        pinsOnPin(rules, spheres, pins.p, pins.v, pins.q, pins.w,
                  pins.awake, pins.held, pins.credit, pins.mover, i, step)
    for i in range(pins.p.shape[0]):
      if pins.awake[i] == AWAKE:
        pinOnCloth(rules, spheres, pins.p, pins.v, pins.q, pins.w,
                   pins.awake, pins.held, pins.quiet, i, step, feetAcross,
                   feetAlong)
        if pins.awake[i] == ASLEEP:
          pins.propped[i] = leaningOn(rules, spheres, balls, none, pins, i)
    was = begun + spent
    spent = spent + step
    if whole - spent < real(LEAST):
      spent = whole
    if play.rate > real(0.0):
      sample = pinsSampled(play, pins, was, begun + spent, sample,
                           row + sample - due, states)
    if spent < whole:
      if nearing(given, rules, spheres, balls, pulls, pins, spent, whole):
        whole = spent
  return whole
