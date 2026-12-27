"""
The Warp kernels 'StanceLibrary' asks what the stick does with: 'blowRun'
follows the cue's blow at many points of the ball at once, as
'_cue._contactOf' follows it at one, and 'riseRun' seeks the least rise
of the stick's butt at many stances at once, as '_clearance._leastRise'
seeks it at one: the same sums in the same order, so they come out the
same to the last digit. The plain Python stays, the reference the tests
hold these to ('test_stance_library'), and is what the window asks. Each
function here is the twin of the one it names; a change to one is a
change to both.

Units are those of the twins: the blow of a ball of radius one and
weight one at a stick's speed of one; the rise in mm and degrees.
float64 throughout, every number named, as Warp keeps float64 and
float32 apart. Sums are never fused with products ('fuse_fp'), which
would round otherwise than Python does where a processor can.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import warp as wp

wp.config.log_level = wp.LOG_WARNING
wp.set_module_options({'enable_backward': False, 'fuse_fp': False})

real = wp.float64
ZERO = wp.constant(real(0.0))
ONE = wp.constant(real(1.0))
HALF = wp.constant(real(0.5))
ROLL = wp.constant(real(3.5))  # 1 + R²/I, a share
INERTIA = wp.constant(real(0.4))  # of a ball of radius and weight one
TINY = wp.constant(real(1e-18))
ENDLESS = wp.constant(real(1e300))

#  A blow: the ball's speed and its spin, to the right, along the stick
#  and across it upwards, as '_cue.Contact'.
Blow = wp.types.vector(6, real)
#  An edge of a rail's cross-section, as '_clearance._crossSection' has
#  it, and where a stick lies, as '_clearance._laid' has it.
Edge = wp.types.vector(7, real)
Lying = wp.types.vector(6, real)


@wp.struct
class BlowRules:
  """What a blow is followed with, as '_contactOf' works it out before
  its first step: what the stick weighs to the right, along and across,
  'masses', shares of the ball's weight; the contact's spring 'stiff'
  and damper 'damp', the chalk's 'grip', the 'step', and the 'most'
  steps it is followed."""
  masses: wp.vec3d
  stiff: real
  damp: real
  grip: real
  step: real
  most: wp.int32


@wp.struct
class RiseRules:
  """What a rise is sought with: the table's 'width', 'length' and ball
  'radius', how far a rail reaches 'past' the nose line, the 'air' the
  stick keeps, and '_clearance's own '_FAR', '_STEEPEST', '_FINE' and
  '_TENTH'; 'radian' is a degree in radians."""
  width: real
  length: real
  radius: real
  past: real
  air: real
  far: real
  steepest: real
  fine: real
  tenth: real
  radian: real


@wp.func
def summed(parts: wp.vec3d) -> real:
  """The sum of 'parts' as Python's own 'sum' has it since 3.12: what
  each adding rounds off is carried along and added last."""
  two = parts[0] + parts[1]
  low = (parts[1] - two) + parts[0]
  if wp.abs(parts[0]) >= wp.abs(parts[1]):
    low = (parts[0] - two) + parts[1]
  three = two + parts[2]
  if wp.abs(two) >= wp.abs(parts[2]):
    low = low + ((two - three) + parts[2])
  else:
    low = low + ((parts[2] - three) + two)
  if low != ZERO:
    return three + low
  return three


@wp.func
def pointSpeed(speed: wp.vec3d, spin: wp.vec3d, point: wp.vec3d) -> wp.vec3d:
  """As '_cue._pointSpeed'."""
  return wp.vec3d(speed[0] + spin[1] * point[2] - spin[2] * point[1],
                  speed[1] + spin[2] * point[0] - spin[0] * point[2],
                  speed[2] + spin[0] * point[1] - spin[1] * point[0])


@wp.func
def grippedOf(slip: wp.vec3d, masses: wp.vec3d, most: real) -> wp.vec3d:
  """The impulse of '_cue._gripped' on the ball, against 'slip', the
  slip across the normal, 'most' at the most."""
  size = wp.sqrt(summed(wp.cw_mul(slip, slip)))
  if size <= ZERO:
    return wp.vec3d(ZERO, ZERO, ZERO)
  way = slip / size
  give = ROLL + summed(wp.cw_div(wp.cw_mul(way, way), masses))
  held = wp.min(most, size / give)
  return -held * way


@wp.kernel
def blowRun(rules: BlowRules, points: wp.array(dtype=wp.vec2d),
            out: wp.array(dtype=Blow)):
  """The cue's blow at each of 'points', (top, side), as
  '_cue._contactOf' follows it, into 'out'."""
  lane = wp.tid()
  top = points[lane][0]
  side = points[lane][1]
  back = wp.sqrt(wp.max(ONE - top * top - side * side, ZERO))
  point = wp.vec3d(side, -back, top)
  normal = wp.vec3d(-side, back, -top)
  masses = rules.masses
  speed = wp.vec3d(ZERO, ZERO, ZERO)
  spin = wp.vec3d(ZERO, ZERO, ZERO)
  tip = wp.vec3d(ZERO, ONE, ZERO)
  step = rules.step
  given = real(0.0)
  pressed = int(0)
  for _ in range(rules.most):
    meet = pointSpeed(speed, spin, point)
    closing = summed(wp.cw_mul(tip - meet, normal))
    push = ZERO
    if given > ZERO:
      push = rules.stiff * given + rules.damp * closing
    if push > ZERO:
      pressed = 1
      impulse = push * step
      speed = speed + impulse * normal
      tip = tip - wp.cw_div(impulse * normal, masses)
      slip = pointSpeed(speed, spin, point) - tip
      across = summed(wp.cw_mul(slip, normal))
      j = grippedOf(slip - across * normal, masses,
                    rules.grip * push * step)
      speed = speed + j
      tip = tip - wp.cw_div(j, masses)
      spin = spin + wp.vec3d(point[1] * j[2] - point[2] * j[1],
                             point[2] * j[0] - point[0] * j[2],
                             point[0] * j[1] - point[1] * j[0]) / INERTIA
    meet = pointSpeed(speed, spin, point)
    given = given + summed(wp.cw_mul(tip - meet, normal)) * step
    if pressed != 0 and given <= ZERO:
      break
  out[lane] = Blow(speed[0], speed[1], speed[2], spin[0], spin[1], spin[2])


@wp.func
def gapTo(edges: wp.array(dtype=Edge), out: real, up: real) -> real:
  """As '_clearance._gapTo'."""
  inside = int(1)
  nearest = real(ENDLESS)
  deepest = real(-ENDLESS)
  for k in range(edges.shape[0]):
    edge = edges[k]
    offOut = out - edge[0]
    offUp = up - edge[1]
    over = offOut * edge[5] + offUp * edge[6]
    if over > ZERO:
      inside = 0
    deepest = wp.max(deepest, over)
    along = wp.min(wp.max(offOut * edge[2] + offUp * edge[3], ZERO),
                   edge[4])
    apartOut = offOut - along * edge[2]
    apartUp = offUp - along * edge[3]
    nearest = wp.min(nearest, apartOut * apartOut + apartUp * apartUp)
  if inside != 0:
    return deepest
  return wp.sqrt(nearest)


@wp.func
def radiusAt(stick: wp.array(dtype=wp.vec2d), along: real) -> real:
  """As '_clearance._radiusAt'."""
  last = stick.shape[0] - 1
  for k in range(last):
    if along <= stick[k + 1][0]:
      return stick[k][1] + (stick[k + 1][1] - stick[k][1]) * (
        along - stick[k][0]) / (stick[k + 1][0] - stick[k][0])
  return stick[last][1]


@wp.func
def gapAt(edges: wp.array(dtype=Edge), stick: wp.array(dtype=wp.vec2d),
          out: real, up: real, outStep: real, upStep: real,
          along: real) -> real:
  """The gap 'along' the stick, as '_gapAlong's own 'gapAt'."""
  return gapTo(edges, out + along * outStep, up + along * upStep) - \
    radiusAt(stick, along)


@wp.func
def gapAlong(edges: wp.array(dtype=Edge), corners: wp.array(dtype=wp.vec2d),
             stick: wp.array(dtype=wp.vec2d), out: real, up: real,
             outStep: real, upStep: real, first: real, last: real) -> real:
  """As '_clearance._gapAlong'."""
  least = wp.min(gapAt(edges, stick, out, up, outStep, upStep, first),
                 gapAt(edges, stick, out, up, outStep, upStep, last))
  for k in range(1, stick.shape[0] - 1):
    along = stick[k][0]
    if first < along and along < last:
      least = wp.min(least, gapAt(edges, stick, out, up, outStep, upStep,
                                  along))
  speed = outStep * outStep + upStep * upStep
  if speed <= TINY:
    return least
  for corner in range(corners.shape[0]):
    offOut = corners[corner][0] - out
    offUp = corners[corner][1] - up
    foot = (offOut * outStep + offUp * upStep) / speed
    apart = wp.abs(offOut * upStep - offUp * outStep) / wp.sqrt(speed)
    for k in range(stick.shape[0] - 1):
      near = stick[k]
      further = stick[k + 1]
      widening = (further[1] - near[1]) / (further[0] - near[0])
      if speed <= widening * widening:
        continue
      nearest = foot + widening * apart / wp.sqrt(
        speed * (speed - widening * widening))
      low = wp.max(first, near[0])
      high = wp.min(last, further[0])
      if low <= high:
        least = wp.min(least, gapAt(edges, stick, out, up, outStep, upStep,
                                    wp.min(wp.max(nearest, low), high)))
  return least


@wp.func
def passes(rules: RiseRules, edges: wp.array(dtype=Edge),
           corners: wp.array(dtype=wp.vec2d),
           stick: wp.array(dtype=wp.vec2d), at: Lying, rise: real) -> bool:
  """Whether the stick lying at 'at', its butt lifted 'rise' degrees,
  passes with its air: the gap of '_clearance._gapOf' held to it."""
  hx = at[2]
  hy = at[3]
  top = at[4]
  side = at[5]
  radius = rules.radius
  lean = rise * rules.radian
  sine = wp.sin(lean)
  cosine = wp.cos(lean)
  deep = wp.sqrt(wp.max(ONE - top * top - side * side, ZERO))
  forward = (top * sine - deep * cosine) * radius
  tipX = at[0] + hx * forward + hy * side * radius
  tipY = at[1] + hy * forward - hx * side * radius
  tipZ = radius + (deep * sine + top * cosine) * radius
  backX = -hx * cosine
  backY = -hy * cosine
  butt = stick[stick.shape[0] - 1]
  least = real(rules.far)
  for rail in range(4):
    out = -tipX
    outStep = -backX
    run = tipY
    runStep = backY
    extent = rules.length
    if rail == 1:
      out = tipX - rules.width
      outStep = backX
    if rail >= 2:
      out = -tipY
      outStep = -backY
      run = tipX
      runStep = backX
      extent = rules.width
    if rail == 3:
      out = tipY - rules.length
      outStep = backY
    first = ZERO
    last = butt[0]
    if runStep != ZERO:
      one = (-rules.past - run) / runStep
      other = (extent + rules.past - run) / runStep
      first = wp.max(first, wp.min(one, other))
      last = wp.min(last, wp.max(one, other))
    elif run < -rules.past or run > extent + rules.past:
      continue
    if first > last:
      continue
    if wp.max(out + first * outStep, out + last * outStep) < -(
        butt[1] + rules.far):
      continue
    least = wp.min(least, gapAlong(edges, corners, stick, out, tipZ,
                                   outStep, sine, first, last))
  return least >= rules.air


@wp.kernel
def riseRun(rules: RiseRules, edges: wp.array(dtype=Edge),
            corners: wp.array(dtype=wp.vec2d),
            stick: wp.array(dtype=wp.vec2d), tenths: wp.array(dtype=real),
            lying: wp.array(dtype=Lying), out: wp.array(dtype=real)):
  """The least rise of the stick at each of 'lying', in degrees, as
  '_clearance._leastRise' closes in on it, into 'out'; below nought
  where no stick passes, however steep. 'tenths' are the tenths of a
  degree as Python rounds them, nought first."""
  lane = wp.tid()
  at = lying[lane]
  if passes(rules, edges, corners, stick, at, ZERO):
    out[lane] = ZERO
    return
  if not passes(rules, edges, corners, stick, at, rules.steepest):
    out[lane] = -ONE
    return
  low = real(0.0)
  high = real(rules.steepest)
  while high - low > rules.fine:
    middle = HALF * (low + high)
    if passes(rules, edges, corners, stick, at, middle):
      high = middle
    else:
      low = middle
  k = int(wp.floor(high / rules.tenth))
  while not passes(rules, edges, corners, stick, at,
                   wp.min(tenths[k], rules.steepest)):
    k += 1
  out[lane] = wp.min(tenths[k], rules.steepest)
