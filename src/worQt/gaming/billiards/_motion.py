"""
Motion moves the balls on a carom table: over the cloth exactly, and
through their hits on the cushions and on each other step by step.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import functools
import math
from typing import TYPE_CHECKING, NamedTuple

import numpy

from ._carom import Carom
from ._carom_table import Ball, CaromTable
from ._cloth import STILL_SPEED, Cloth, turned
from ._cushion import Cushion, softplus
from ._kernel_loading import kernelsLoaded

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from ._stroke_lanes import StrokeLanes

_TOUCH = 1e-6  # mm: nearer than this, a ball touches a cushion or ball
_PRESS = 1e-9  # mm: pressed in further, it presses, whichever way it moves
#  Within the touch, short of pressing, a ball touches only what it
#  closes on faster than this, mm/s: the cloth's own 'STILL_SPEED',
#  under which a speed is none. Slower is no moving in: what rounding
#  leaves of a ball struck exactly along the cushion it lies flush to,
#  1e-15 mm/s, held it in contact for ever, never pressing, never at
#  rest. One closing slower is the cloth's, and is watched as one
#  lying there is ('Motion.hitTime', 'Motion.meetTime').
_CLOSING = STILL_SPEED
_SUNK = 1e-3  # mm: a glide leaving a ball in deeper has missed a contact
_DOZE = 1e-4  # s: a ball that cannot touch anything for longer sleeps
_EVENTS = 256  # contacts beginning: the least room a kernel launch has
_HALVED = 5  # times a stretch is halved to tell that it holds no root

#  A cushion seen from a ball: how far its middle is from the cushion's
#  nose across the cloth, and the way into the table, across and along.
Side = tuple[float, float, float]

#  The cushions by name, in the order 'sidesOf' gives them: x nought, x
#  the width, y nought, y the length.
CUSHIONS = ('left', 'right', 'foot', 'head')


class Touch(NamedTuple):
  """
  Touch is a contact beginning: 'kind' is 'cushion' or 'ball'; 'first'
  is the ball's name; 'second' is the cushion's name, one of
  'CUSHIONS', or the other ball's. A ball leaving the table is 'off', its
  'second' empty: on the stepped table it can ('SteppedMotion').
  """

  kind: str
  first: str
  second: str


class Pockets(NamedTuple):
  """
  Pockets are holes drilled into a table at its cushions, as
  keglebillard has them: the cushions cut away over each in a straight
  slot, the corners' slots running 'corner' along each cushion from the
  noses' corner, the long cushions' middles' 'half' either side of the
  middle; the slots' ends, the 'jaws', meeting a ball as the nose does;
  and the holes, 'radius' round about their middles 'holes', each
  taking a ball whose middle comes over it.
  """

  corner: float
  half: float
  holes: tuple
  radius: float


class Glide(NamedTuple):
  """
  Glide is the balls moving on over the cloth, none touching anything,
  from now until the next thing happens: each ball's 'phases' all
  through it; how long it lasts, 'span'; the balls at its end, 'after',
  each one whose phase ends there settled into the next; and the
  contacts beginning there, 'touches', in order.
  """

  phases: tuple
  span: float
  after: tuple
  touches: tuple


class Motion(NamedTuple):
  """
  Motion moves the balls on its 'table', over its 'cloth', off its
  cushions as 'cushion' has them push back, and off each other as
  'carom' has them meet.

  On the cloth each ball moves exactly, phase to phase, as 'Cloth' has
  it, and the next thing to happen is found exactly: a ball's phase
  ending; a ball reaching a cushion's nose, which is 'table.nose' above
  the cloth, so the ball touches it with its middle 'reach' from it; or
  two balls meeting, a root of a quartic, their paths being quadratic.
  Through hits, the balls touching anything are followed step by step,
  the others moving on exactly. A cushion pushes along the line from its
  nose to the ball's middle, so down into the slate as well, with
  friction against the slip along it and up and down it; balls push
  apart along the line between their middles, with friction at the point
  they touch; the slate bears each ball's weight and every push down,
  with friction against the slip there, and the side spin dies the
  faster for it. A ball may touch two cushions in a corner, or a cushion
  and a ball. Once clear, all are back on the cloth. 'glided' and
  'collided' are the two pieces 'played' strings together: a 'Glide'
  on the cloth to the next event, and the steps through hits.
  'playedAll' plays many shots of three balls in one go, compiled from
  end to end ('StrokeLanes'), each as 'played' would to the last digit
  but for the balls' turns: for whoever plays them in its head.

  A ball touches a cushion or a ball while it presses it by more than
  '_PRESS', more than rounding makes of a ball laid flush, or while,
  within '_TOUCH' of the touch, it moves in, closing on it faster than
  '_CLOSING', more than rounding makes of a ball struck exactly along
  it ('touching', 'meeting'; the kernels alike). One lying flush,
  leaving within that hair, or closing no faster, touches nothing, so
  it rests, or rolls on over the cloth; but it is watched: should its
  slide turn it round, or it creep on in, the glide ends as it has
  sunk half of '_TOUCH' in ('hitTime', 'meetTime'), and whatever a
  glide's end finds touching is logged, a ball crept in to press as
  its phase ended too. A glide ends as things touch, so one that
  leaves a moving ball sunk deeper than '_SUNK' has missed a contact,
  and raises rather than play on ('glided').

  Not here: a ball lifted off the slate, which a hard ball with heavy
  top spin can be, flying: that is 'SteppedMotion's, and one handed in
  off the bed raises ('Cloth.phaseTime'). Not yet: balls frozen together
  or to a cushion, the wedged ones, whose stored push comes from their
  history.

  With 'pockets', keglebillard's holes ('Pockets'), the cushions are
  open over the slots, the slots' jaws meet a ball as the nose does, and
  'hitTime' finds a ball reaching a jaw too; the holes taking the balls
  are 'KegleMotion's. 'Hits', compiled or not, knows no pockets: the
  steps through hits on such a table are 'KegleHits's, so 'hitsOf',
  and 'collided', 'played' and 'advanced' with it, refuse a motion
  with pockets rather than roll a ball out through a slot.
  """

  table: CaromTable = CaromTable()
  cloth: Cloth = Cloth()
  cushion: Cushion = Cushion()
  carom: Carom = Carom()
  pockets: Pockets | None = None

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PUBLIC METHODS   # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def reach(self, ) -> float:
    """The 'reach' method returns how far a ball's middle is from a
    cushion's nose, across the cloth, as it touches it."""
    radius, nose = self.table.radius, self.table.nose
    return math.sqrt(radius * radius - (nose - radius) ** 2)

  def sidesOf(self, x: float, y: float) -> tuple[Side, ...]:
    """The 'sidesOf' method returns, for a ball with its middle at 'x',
    'y', each cushion as the ball sees it: how far the ball's middle is
    from its nose across the cloth, and the way into the table."""
    width, length = self.table.width, self.table.length
    return ((x, 1.0, 0.0), (width - x, -1.0, 0.0),
            (y, 0.0, 1.0), (length - y, 0.0, -1.0))

  def contactSides(self, x: float, y: float) -> list:
    """The 'contactSides' method returns, for a ball with its middle at
    'x', 'y', what of the cushions it may touch, each how far its middle
    is from it across the cloth, the way from it to the ball, and the
    cushion's place in 'CUSHIONS': the four noses, but where a pocket's
    slot opens the cushion, and the slots' jaws."""
    sides = self.sidesOf(x, y)
    if self.pockets is None:
      return [(*side, k) for k, side in enumerate(sides)]
    out = [(*side, k) for k, side in enumerate(sides)
           if not self.isOpen(k, x, y)]
    for jx, jy, k in self.jawsOf():
      dx, dy = x - jx, y - jy
      away = math.sqrt(dx * dx + dy * dy)
      if away > 0.0:
        out.append((away, dx / away, dy / away, k))
    return out

  def isOpen(self, side: int, x: float, y: float) -> bool:
    """The 'isOpen' method tells whether cushion 'side', by its place in
    'CUSHIONS', is cut away where a ball with its middle at 'x', 'y'
    would meet it: over a pocket's slot."""
    pockets = self.pockets
    if pockets is None:
      return False
    along, full = (y, self.table.length) if side < 2 else (
      x, self.table.width)
    if along < pockets.corner or along > full - pockets.corner:
      return True
    return side < 2 and abs(along - 0.5 * full) < pockets.half

  def jawsOf(self, ) -> tuple:
    """The 'jawsOf' method returns the slots' jaws, where the cushions
    are cut off over the pockets, each where on the noses' line it is
    and its cushion's place in 'CUSHIONS'; none without pockets."""
    return _jawsOf(self)

  def pressedOf(self, first: Ball, second: Ball) -> float:
    """The 'pressedOf' method returns how far two balls are pressed
    together, in mm; below nought when apart. The distance between
    them is summed as the steps through hits and the kernels sum it,
    the root of the squares added, so all agree on who meets."""
    dx, dy = second.x - first.x, second.y - first.y
    return 2.0 * self.table.radius - math.sqrt(dx * dx + dy * dy)

  def touching(self, ball: Ball) -> bool:
    """The 'touching' method tells whether 'ball' presses a cushion, or
    touches it moving into it. Pressing is more than rounding makes of
    a ball lying against a cushion, '_PRESS': nearer than that, and
    anywhere within '_TOUCH' of the touch, only a ball moving in
    touches, one closing on the cushion faster than '_CLOSING', more
    than rounding makes of a ball sent exactly along it."""
    radius, drop = self.table.radius, self.table.radius - self.table.nose
    for away, ix, iy, _ in self.contactSides(ball.x, ball.y):
      given = radius - math.sqrt(away * away + drop * drop)
      if given > _PRESS:
        return True
      if given > -_TOUCH and ix * ball.vx + iy * ball.vy < -_CLOSING:
        return True
    return False

  def meeting(self, first: Ball, second: Ball) -> bool:
    """The 'meeting' method tells whether two balls press together, by
    more than rounding makes of two lying against each other
    ('_PRESS'), or touch moving into each other, closing faster than
    '_CLOSING', more than rounding makes of one struck exactly along
    the other it lies against."""
    pressed = self.pressedOf(first, second)
    if pressed > _PRESS:
      return True
    if pressed <= -_TOUCH:
      return False
    reach = 2.0 * self.table.radius
    dx, dy = second.x - first.x, second.y - first.y
    closing = dx * (second.vx - first.vx) + dy * (second.vy - first.vy)
    return closing < -_CLOSING * reach

  def cushionsTouched(self, ball: Ball) -> tuple[int, ...]:
    """The 'cushionsTouched' method returns the cushions, by their
    place in 'CUSHIONS', 'ball' presses, or touches moving into, as
    'touching' tells."""
    radius, drop = self.table.radius, self.table.radius - self.table.nose
    out = []
    for away, ix, iy, index in self.contactSides(ball.x, ball.y):
      given = radius - math.sqrt(away * away + drop * drop)
      if index in out:
        continue
      if given > _PRESS:
        out.append(index)
      elif given > -_TOUCH and ix * ball.vx + iy * ball.vy < -_CLOSING:
        out.append(index)
    return tuple(sorted(out))

  def touchesOf(self, balls: tuple[Ball, ...]) -> frozenset:
    """The 'touchesOf' method returns the contacts among 'balls' now,
    each a 'Touch'."""
    out = set()
    for ball in balls:
      for index in self.cushionsTouched(ball):
        out.add(Touch('cushion', ball.name, CUSHIONS[index]))
    for i, one in enumerate(balls):
      for other in balls[i + 1:]:
        if self.meeting(one, other):
          out.add(Touch('ball', one.name, other.name))
    return frozenset(out)

  def inContact(self, balls: tuple[Ball, ...]) -> bool:
    """The 'inContact' method tells whether any of 'balls' touches a
    cushion or another ball."""
    if any(self.touching(ball) for ball in balls):
      return True
    count = len(balls)
    return any(self.meeting(balls[i], balls[j]) for i in range(count)
               for j in range(i + 1, count))

  def energyOf(self, balls: tuple[Ball, ...]) -> float:
    """The 'energyOf' method returns the energy of 'balls', in J a
    kilogram of ball: moving, spinning, and stored in the cushions and
    between the balls they press; a cushion's spring counted as it
    pushes, along its fixed line ('_storedIn'), so what is counted in
    is what comes back out."""
    radius, drop = self.table.radius, self.table.radius - self.table.nose
    stored = 0.0
    for ball in balls:
      for away, _, _, _ in self.contactSides(ball.x, ball.y):
        if radius - math.sqrt(away * away + drop * drop) > 0.0:
          stored += self._storedIn(away)
    for i, first in enumerate(balls):
      for second in balls[i + 1:]:
        stored += self.carom.storedOf(self.pressedOf(first, second))
    moving = sum(self.cloth.energyOf(ball, radius) for ball in balls)
    return moving + 1e-6 * stored

  def hitTime(self, ball: Ball, phase: str, span: float) -> float | None:
    """The 'hitTime' method returns how long until 'ball', in 'phase' on
    the cloth, reaches a cushion's nose, if it does within 'span';
    'None' if it does not. A ball within '_TOUCH' of a nose already,
    leaving it, lying there or creeping in more slowly than counts as
    moving in ('_CLOSING'), touching nothing ('touching'), is watched
    for coming in, as its slide may turn it round: until it has sunk
    half of '_TOUCH' in, where it presses whichever way it moves. Over
    a pocket's slot, where no cushion is, a ball may be nearer the
    noses' line than that, or past it: it is watched for coming out of
    the slot clear of its jaw and back down to the cushion beyond
    ('_fallRoot', '_overSlot')."""
    if phase not in ('sliding', 'rolling'):
      return None
    ax, ay = self.cloth.accelerationOf(ball, phase, self.table.radius)
    reach, first = self.reach(), None
    sides = self.sidesOf(ball.x, ball.y)
    for side, (away, ix, iy) in enumerate(sides):
      gap = away - reach
      half, into = 0.5 * (ix * ax + iy * ay), ix * ball.vx + iy * ball.vy
      if gap > _TOUCH:
        time = _firstRoot(half, into, gap)
      elif self.isOpen(side, ball.x, ball.y):
        time = _fallRoot(half, into, gap)
        if time is not None and self._overSlot(ball, ax, ay, side, time):
          time = None
      else:
        time = _firstRoot(half, into, max(gap, 0.0) + 0.5 * _TOUCH)
      if time is not None and time <= span:
        first = time if first is None else min(first, time)
    for jx, jy, _ in self.jawsOf():
      time = _pointTime(ball, ax, ay, jx, jy, reach, span)
      if time is not None:
        first = time if first is None else min(first, time)
    return first

  def meetTime(self, first: Ball, second: Ball,
               span: float) -> float | None:
    """The 'meetTime' method returns how long until two balls on the
    cloth meet, if they do within 'span'; 'None' if they do not. Their
    paths are quadratic, so the square of the distance between them is a
    quartic in the time. Two within '_TOUCH' of each other already,
    parting, lying so or creeping together more slowly than counts as
    moving in ('_CLOSING'), not meeting ('meeting'), are watched for
    coming in, as their slides may turn them round: until they have
    sunk half of '_TOUCH' into each other, where they press whichever
    way they move ('_watched')."""
    cloth, radius = self.cloth, self.table.radius
    phases = [cloth.phaseOf(ball, radius) for ball in (first, second)]
    resting = ('spinning', 'still')
    if all(phase in resting for phase in phases):
      return None
    ax1, ay1 = cloth.accelerationOf(first, phases[0], radius)
    ax2, ay2 = cloth.accelerationOf(second, phases[1], radius)
    vx1, vy1 = (0.0, 0.0) if phases[0] in resting else (first.vx,
                                                        first.vy)
    vx2, vy2 = (0.0, 0.0) if phases[1] in resting else (second.vx,
                                                        second.vy)
    cx, cy = second.x - first.x, second.y - first.y
    bx, by = vx2 - vx1, vy2 - vy1
    ax, ay = 0.5 * (ax2 - ax1), 0.5 * (ay2 - ay1)
    reach = 2.0 * radius
    gap = _watched(cx * cx + cy * cy - reach * reach, reach)
    coefficients = [ax * ax + ay * ay, 2.0 * (ax * bx + ay * by),
                    bx * bx + by * by + 2.0 * (ax * cx + ay * cy),
                    2.0 * (bx * cx + by * cy), gap]
    return _firstQuarticRoot(coefficients, span)

  def advanced(self, balls: tuple[Ball, ...],
               seconds: float) -> tuple[Ball, ...]:
    """The 'advanced' method returns 'balls' as they are 'seconds'
    later: on the cloth exactly, phase to phase, until one reaches a
    cushion or another ball; through the hits step by step; on the
    cloth again once all are clear."""
    return self.played(balls, seconds)[0]

  def played(self, balls: tuple[Ball, ...],
             seconds: float) -> tuple[tuple[Ball, ...], tuple]:
    """The 'played' method returns 'balls' as 'advanced' does, and the
    contacts that began meanwhile, in the order they began, each a
    'Touch' once: one going on as the time begins is not counted
    again, and contacts beginning at the same moment are all
    counted. A contact going on as the time ends has its last step cut
    short to end there, so the balls played in short pieces differ by a
    hair from the balls played at once, which later hits make more of;
    'Recorder' plays a shot at once. A motion with 'pockets' is
    refused ('hitsOf')."""
    self._noPockets('Motion.played')
    balls, passed, log = tuple(balls), 0.0, []
    while passed < seconds:
      left = seconds - passed
      if self.inContact(balls):
        balls, used, touches = self.collided(balls, left, False)
      else:
        glide = self.glided(balls, left)
        balls, used, touches = glide.after, glide.span, glide.touches
      passed += used
      log.extend(touches)
    return balls, tuple(log)

  def playedAll(self, tables: tuple, seconds: float) -> list[tuple]:
    """The 'playedAll' method plays every one of 'tables', each a tuple
    of balls, for 'seconds', in one go, and returns for each what
    'played' returns of it, to the last digit, but for the balls' turns:
    those only show the dots, no physics reads them, and they stay as
    they were. Three balls on a table and cloth the compiled strokes
    know ('StrokeLanes.knows') are played by them, for some fifteenth of
    what 'played' costs; others are played by 'played' itself, and so is
    one they could not play out, which then raises as it does there. A
    motion with 'pockets' is refused ('hitsOf')."""
    self._noPockets('Motion.playedAll')
    tables = [tuple(balls) for balls in tables]
    lanes, out = _lanesOf(self), [None] * len(tables)
    if lanes is not None:
      threes = [n for n, balls in enumerate(tables) if len(balls) == 3]
      for n, shot in zip(threes, lanes.played([tables[n] for n in threes],
                                              seconds)):
        out[n] = shot
    return [self._playedPlain(balls, seconds) if shot is None else shot
            for balls, shot in zip(tables, out)]

  def glided(self, balls: tuple[Ball, ...], most: float) -> Glide:
    """The 'glided' method returns the 'Glide' of 'balls', touching
    nothing, over the cloth until a ball's phase ends, a ball reaches a
    cushion, or two meet, or for 'most' seconds if none does first. A
    ball whose phase is over as the glide ends is settled into the
    next, whatever ended the glide ('Cloth.phaseEnded'). Whatever
    touches as it ends began to in it, nothing touching as it began,
    and is logged whatever ended it: a ball creeping in more slowly
    than counts as moving in ('_CLOSING') may come to press as a phase
    ends. A glide ends as things touch, so one leaving a moving ball
    sunk into a cushion or a ball has missed a contact, and raises
    ('_SUNK')."""
    cloth, radius = self.cloth, self.table.radius
    phases = tuple(cloth.phaseOf(ball, radius) for ball in balls)
    ends = [cloth.phaseTime(ball, phase, radius)
            for ball, phase in zip(balls, phases)]
    span = min([most, *ends])
    event = self._nextEvent(balls, phases, span)
    if event is not None:
      span = event
    moved = []
    for ball, phase, end in zip(balls, phases, ends):
      after = cloth.moved(ball, phase, span, radius)
      if cloth.phaseEnded(after, phase, end, span):
        after = cloth.settled(after, phase, radius)
        if phase == 'rolling':
          after = cloth.rolledBack(ball, after, radius)
      moved.append(after)
    after = tuple(moved)
    self._neverSunk(phases, after)
    touches = tuple(sorted(self.touchesOf(after)))
    return Glide(phases, span, after, touches)

  def collided(self, balls: tuple[Ball, ...], most: float,
               whole: bool) -> tuple[tuple[Ball, ...], float, tuple]:
    """The 'collided' method follows 'balls' through their hits, step
    by step, until all are clear, or for 'most' seconds; the balls
    touching nothing move on exactly meanwhile. Unless the steps are
    'whole', the last is cut short to end at 'most'; whole, it may end
    up to a step past it. Returns the balls, how long it took, and the
    contacts that began meanwhile, in order. A motion with 'pockets' is
    refused ('hitsOf')."""
    return self.hitsOf(balls).run(most, whole)

  def hitsOf(self, balls: tuple[Ball, ...]) -> Hits:
    """The 'hitsOf' method returns 'Hits' following 'balls', touching
    something, through their hits, to be run on as long as asked: the
    steps come out the same however the runs cut them. A motion with
    'pockets' is refused, loudly: 'Hits' knows no pockets, so a ball
    would roll out through a slot unseen; 'KegleMotion.hitsOf' steps
    the balls of such a table."""
    return Hits(self, balls)

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PRIVATE METHODS  # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _noPockets(self, asked: str) -> None:
    """Raises a 'ValueError' naming 'asked', what was asked of it, if
    this motion has pockets: the steps through hits know none."""
    if self.pockets is not None:
      raise ValueError("'%s' knows no pockets: the balls of a table "
                       "with pockets are stepped through their hits "
                       "by 'KegleMotion'" % asked)

  def _playedPlain(self, balls: tuple[Ball, ...],
                   seconds: float) -> tuple[tuple[Ball, ...], tuple]:
    """Returns what 'played' does, the balls turned as they were, for
    'playedAll'."""
    after, touches = self.played(balls, seconds)
    return tuple(Ball(*new[:3], old.turn, *new[4:])
                 for old, new in zip(balls, after)), touches

  def _nextEvent(self, balls: tuple[Ball, ...], phases: tuple,
                 span: float) -> float | None:
    """Returns how long until the first ball reaches a cushion or meets
    another within 'span'; 'None' if none does."""
    first = None
    for ball, phase in zip(balls, phases):
      time = self.hitTime(ball, phase, span)
      if time is not None:
        first = time if first is None else min(first, time)
    for i, one in enumerate(balls):
      for other in balls[i + 1:]:
        time = self.meetTime(one, other, span)
        if time is not None:
          first = time if first is None else min(first, time)
    return first

  def _overSlot(self, ball: Ball, ax: float, ay: float, side: int,
                time: float) -> bool:
    """Tells whether 'ball', set off as it is and speeding up 'ax',
    'ay', is over a pocket's slot in cushion 'side' 'time' later, the
    cushion cut away where it then meets its line."""
    x = ball.x + ball.vx * time + 0.5 * ax * time * time
    y = ball.y + ball.vy * time + 0.5 * ay * time * time
    return self.isOpen(side, x, y)

  def _neverSunk(self, phases: tuple, after: tuple[Ball, ...]) -> None:
    """Raises if a glide has left a ball of 'after' that moved through
    it, in 'phases', more than '_SUNK' past where it touches a cushion,
    in it or beyond it, or sunk so far into another ball: a glide ends
    as they touch, so a contact was missed, and played on the springs
    would throw the balls about."""
    reach = self.reach()
    for k, (ball, phase) in enumerate(zip(after, phases)):
      if phase not in ('sliding', 'rolling'):
        continue
      for away, _, _, side in self.contactSides(ball.x, ball.y):
        if reach - away > _SUNK:
          raise RuntimeError('a glide left the %s ball %.4f mm past '
                             'where it touches the %s cushion, at (%.3f, '
                             '%.3f): a contact was missed' % (
                               ball.name, reach - away, CUSHIONS[side],
                               ball.x, ball.y))
      for j, other in enumerate(after):
        pressed = self.pressedOf(ball, other)
        if j != k and pressed > _SUNK:
          raise RuntimeError('a glide left the %s ball %.4f mm inside '
                             'the %s ball: a contact was missed' % (
                               ball.name, pressed, other.name))

  def _storedIn(self, away: float) -> float:
    """Returns the energy a cushion's spring holds, a kilogram of ball,
    in mm²/s², pressed by a ball with its middle 'away' from the nose
    across the cloth: the work of its push from the touch to there. The
    push keeps to the line from the nose to the ball's middle as they
    met ('_nosePushed'), so the work is the push's part across the
    cloth summed over the way in, not half the stiffness times the
    square of what the cushion gives: in closed form for a straight
    spring, else by Simpson's rule."""
    radius, drop = self.table.radius, self.table.radius - self.table.nose
    reach, power = self.reach(), self.cushion.stiffening
    scale = self.cushion.stiffness() * reach / radius
    if power == 1.0:
      apart = math.sqrt(away * away + drop * drop)
      work = radius * (reach - away) - 0.5 * (reach * radius
                                              - away * apart)
      if drop != 0.0:
        work -= 0.5 * drop * drop * math.log((reach + radius)
                                             / (away + apart))
      return scale * max(work, 0.0)
    count = 64
    width, work = (reach - away) / count, 0.0
    for k in range(count + 1):
      at = away + k * width
      given = max(radius - math.sqrt(at * at + drop * drop), 0.0)
      weight = 1.0 if k in (0, count) else 4.0 if k % 2 else 2.0
      work += weight * given ** power
    return scale * work * width / 3.0

  def _fastestOf(self, balls: tuple[Ball, ...]) -> float:
    """Returns how fast, in mm/s, any of 'balls' may move while they
    are followed through their hits: no faster than with all their
    energy, stored in the cushions and between them too, in one ball;
    with room for the steps' small error, and for a roll's end, when the
    felt pushes a ball back out of nothing."""
    energy = 1e6 * self.energyOf(balls)
    back = math.sqrt(2.0 * self.cloth.rollingDecay() * self.cloth.rollBack)
    return 1.05 * math.sqrt(2.0 * energy) + back + 1.0

  def _touchesAmong(self, state: list, awake: list,
                    names: list) -> tuple[set, list, list]:
    """Returns the contacts among the balls 'awake' of 'state' now, each
    a 'Touch' as 'touchesOf' has them, the pairs of balls touching, and
    the balls touching a cushion, as 'meeting' and 'touching' tell."""
    table = self.table
    radius, drop = table.radius, table.radius - table.nose
    width, length = table.width, table.length
    reach = 2.0 * radius
    touches, pairs, cushioned = set(), [], []
    for k in awake:
      row = state[k]
      x, y, vx, vy = row[1], row[2], row[4], row[5]
      sides = ((x, 1.0, 0.0), (width - x, -1.0, 0.0), (y, 0.0, 1.0),
               (length - y, 0.0, -1.0))
      found = False
      for side, (away, ix, iy) in enumerate(sides):
        if away >= radius + _TOUCH:
          continue
        given = radius - math.sqrt(away * away + drop * drop)
        if given > _PRESS or (given > -_TOUCH
                              and ix * vx + iy * vy < -_CLOSING):
          touches.add(Touch('cushion', names[k], CUSHIONS[side]))
          found = True
      if found:
        cushioned.append(k)
    for a, i in enumerate(awake):
      one = state[i]
      for j in awake[a + 1:]:
        other = state[j]
        dx, dy = other[1] - one[1], other[2] - one[2]
        pressed = reach - math.sqrt(dx * dx + dy * dy)
        if pressed <= -_TOUCH:
          continue
        if pressed > _PRESS or dx * (other[4] - one[4]) + dy * (
            other[5] - one[5]) < -_CLOSING * reach:
          touches.add(Touch('ball', names[i], names[j]))
          pairs.append((i, j))
    return touches, pairs, cushioned

  def _cushionPush(self, row: list, step: float, fixed: _Fixed) -> float:
    """Pushes the ball in 'row' off each cushion it presses for 'step',
    as Mathavan et al. (2010) have a cushion push, the user's squaring
    past where they hold ('Cushion'); returns the cushions' push up on
    it, a kilogram, below nought pressing down."""
    lift = 0.0
    for away, ix, iy in self.sidesOf(row[1], row[2]):
      lift = _nosePushed(row, away, ix, iy, step, fixed, lift)
    return lift

  def _ballPush(self, one: list, other: list, step: float,
                fixed: _Fixed) -> tuple[float, float]:
    """Pushes the balls in rows 'one' and 'other' apart for 'step', with
    friction where they touch; returns the push up on each, a kilogram,
    below nought pressing down."""
    radius, inertia = fixed.radius, fixed.inertia
    dx, dy = other[1] - one[1], other[2] - one[2]
    apart = math.sqrt(dx * dx + dy * dy)
    if apart <= 0.0:
      return 0.0, 0.0
    nx, ny = dx / apart, dy / apart
    given = 2.0 * radius - apart
    giving = -((other[4] - one[4]) * nx + (other[5] - one[5]) * ny)
    push = 0.0
    if given > 0.0:
      both = fixed.swingSquared * given + fixed.swingDamping * giving
      push = max(0.5 * both, 0.0)
    one[4] -= push * nx * step
    one[5] -= push * ny * step
    other[4] += push * nx * step
    other[5] += push * ny * step
    if push <= 0.0:
      return 0.0, 0.0
    #  Where they touch: 'one' at a radius along n, 'other' against it.
    rx, ry = radius * nx, radius * ny
    c1x = one[4] - one[8] * ry
    c1y = one[5] + one[8] * rx
    c1z = one[6] * ry - one[7] * rx
    c2x = other[4] + other[8] * ry
    c2y = other[5] - other[8] * rx
    c2z = -other[6] * ry + other[7] * rx
    sx, sy, sz = c1x - c2x, c1y - c2y, c1z - c2z
    normal = sx * nx + sy * ny
    sx, sy = sx - normal * nx, sy - normal * ny
    slip = math.sqrt(sx * sx + sy * sy + sz * sz)
    if slip <= 0.0:
      return 0.0, 0.0
    fall = math.exp(-abs(slip) / fixed.slipScale)
    friction = fixed.fastFriction + fixed.frictionSpread * fall
    size = min(friction * push * step, slip / 7.0)
    jx, jy, jz = -sx / slip * size, -sy / slip * size, -sz / slip * size
    one[4] += jx
    one[5] += jy
    other[4] -= jx
    other[5] -= jy
    one[6] += ry * jz / inertia
    one[7] -= rx * jz / inertia
    one[8] += (rx * jy - ry * jx) / inertia
    other[6] += ry * jz / inertia
    other[7] -= rx * jz / inertia
    other[8] += (rx * jy - ry * jx) / inertia
    return jz / step, -jz / step

  def _slate(self, row: list, lift: float, step: float,
             fixed: _Fixed) -> None:
    """Moves the ball in 'row', touching a cushion or ball, on for
    'step' on the slate: friction against the slip under it, bearing its
    weight less 'lift'; its side spin dying the faster for the load;
    turned as it spins. Set going faster than the felt's push back sets
    a ball rolling back, 'settleSpeed', it is hit again, and will be
    pushed back as its next roll ends; nudged no faster, it is still
    coming to rest, pushed back once only: else a ball rolled back
    into a cushion bounced off it, rolled back into it, and so for ever,
    the felt's push given anew each time out of nothing."""
    radius, inertia, gravity = fixed.radius, fixed.inertia, fixed.gravity
    bearing = max(gravity - lift, 0.0)
    sx, sy = row[4] - radius * row[7], row[5] + radius * row[6]
    slip = math.sqrt(sx * sx + sy * sy)
    if slip > 0.0:
      size = min(fixed.sliding * bearing * step, slip / 3.5) / slip
      jx, jy = -sx * size, -sy * size
      row[4] += jx
      row[5] += jy
      row[6] += radius * jy / inertia
      row[7] -= radius * jx / inertia
    spin = fixed.spinDecay * bearing / gravity * step
    row[8] = math.copysign(max(abs(row[8]) - spin, 0.0), row[8])
    row[1] += row[4] * step
    row[2] += row[5] * step
    row[3] = turned(row[3], row[6] * step, row[7] * step, row[8] * step)
    if math.sqrt(row[4] * row[4] + row[5] * row[5]) > fixed.settleSpeed:
      row[9] = False


class Hits:
  """
  Hits follows balls through their hits, step by step, for its 'motion':
  made of the balls as a contact begins ('Motion.hitsOf'), 'run' steps
  them on for so long, as often as asked, until all are clear, 'over';
  'balls' are the balls now. The steps are whole and the same however
  the runs cut them, so a shot sampled at any rate comes out as played
  at once, to the last digit. It knows no pockets: a 'motion' with
  them is refused, a 'ValueError', 'KegleHits' stepping those.

  A ball touching nothing moves on exactly, as the cloth has it. One
  that cannot touch anything for a while sleeps meanwhile, untouched,
  and is moved on exactly, at once, when it wakes: it cannot reach a
  cushion before its phase on the cloth would have it there, nor
  another ball sooner than the two could close the gap between them at
  the most any ball can move, all the energy there is in one ball
  ('Motion._fastestOf'). A ball asked for while it sleeps is reckoned
  from where it fell asleep, and sleeps on.

  'compiled', the steps are taken in the Warp kernel
  ('_hits_kernels.hitsRun'), many a launch: the balls awake that touch
  something, and with them, untouched, any lying wholly still, which
  needs no stepping, though it cannot sleep, at a cushion or a hair
  from another ball. The plain Python here is the reference, and
  takes the step itself whenever a ball awake, touching nothing, moves
  or spins: the cloth moves that one exactly. Both do the same sums in
  the same order, and both leave a ball lying wholly still, no speed
  and no spin at all, as it lies, awake once it has woken, never put
  to sleep by a step: who sleeps, and since when, bounds another
  ball's sleep, and so where its way over the cloth is cut, which
  shows in the last digits. So who sleeps follows from the balls
  alone, and which of the two takes a step never shows, not in the
  last digit of a step nor of a whole shot; a shot is as slow to work
  out as its steps in plain Python are many.
  """

  __slots__ = ('motion', 'fixed', 'state', 'names', 'fastest', 'going',
               'asleep', 'used', 'over', 'compiled')

  def __init__(self, motion: Motion, balls: tuple[Ball, ...],
               compiled: bool = True) -> None:
    motion._noPockets('Hits')
    self.compiled = True if compiled else False
    self.motion = motion
    self.fixed = _fixedOf(motion)
    self.state = [list(ball) for ball in balls]
    self.names = [ball.name for ball in balls]
    self.fastest = motion._fastestOf(balls)
    self.going = motion.touchesOf(balls)
    self.asleep = {}
    self.used = 0.0
    self.over = False
    touched = {name for touch in self.going for name in (touch.first,
                                                         touch.second)}
    for k, name in enumerate(self.names):
      if name not in touched:
        self._doze(k, 0.0)

  def balls(self, ) -> tuple[Ball, ...]:
    """The 'balls' method returns the balls now: those asleep reckoned
    from where they fell asleep, left asleep."""
    cloth, radius = self.motion.cloth, self.motion.table.radius
    out = []
    for k, row in enumerate(self.state):
      if k in self.asleep:
        ball, when, _ = self.asleep[k]
        out.append(cloth.advanced(ball, self.used - when, radius))
      else:
        out.append(Ball(*row))
    return tuple(out)

  def run(self, seconds: float,
          whole: bool) -> tuple[tuple[Ball, ...], float, tuple]:
    """The 'run' method steps the balls on through their hits for
    'seconds', or until all are clear, 'over'; unless the steps are
    'whole', the last is cut short to end at 'seconds'; whole, it may
    end up to a step past it. Returns the balls, how long it took, and
    the contacts that began meanwhile, in order."""
    motion, fixed = self.motion, self.fixed
    cloth, radius = motion.cloth, fixed.radius
    state, log, begun = self.state, [], self.used
    while not self.over and self.used - begun < seconds:
      used = self.used
      for k in [k for k, slept in self.asleep.items() if slept[2] <= used]:
        self._wake(k)
      awake = [k for k in range(len(state)) if k not in self.asleep]
      if self.compiled and not self._loose(awake):
        #  The kernel decides each step itself, wherever a run is cut,
        #  so a shot sampled at any rate comes out the same.
        if self._compiledRun(awake, begun, seconds, whole, log):
          continue
        if self.over:
          break
      touches, pairs, cushioned = motion._touchesAmong(state, awake,
                                                       self.names)
      log.extend(sorted(touches - self.going))
      self.going = touches
      if not pairs and not cushioned:
        self.over = True
        break
      fine = fixed.caromStep if pairs else fixed.cushionStep
      step = fine if whole else min(fine, seconds - (used - begun))
      lifts = dict.fromkeys(awake, 0.0)
      for k in cushioned:
        lifts[k] += motion._cushionPush(state[k], step, fixed)
      for i, j in pairs:
        lift, other = motion._ballPush(state[i], state[j], step, fixed)
        lifts[i] += lift
        lifts[j] += other
      pushed = set(cushioned) | {k for pair in pairs for k in pair}
      self.used = used + step
      for k in awake:
        row = state[k]
        if k in pushed:
          motion._slate(row, lifts[k], step, fixed)
          continue
        #  One lying wholly still is left as it lies, awake, as the
        #  kernel leaves it ('stirs'): put to sleep here and not there,
        #  it bounded another ball's sleep otherwise, and that ball's
        #  exact way over the cloth was cut into other pieces.
        if not any(row[4:9]):
          continue
        state[k] = list(cloth.advanced(Ball(*row), step, radius))
        self._doze(k, self.used)
    return self.balls(), self.used - begun, tuple(log)

  def _loose(self, awake: list) -> bool:
    """Tells whether one of the balls 'awake' touched nothing as the
    contacts were last found, and moves or spins: the cloth is to move
    it, so the kernel would hand back at once, a launch wasted. Should
    it touch something by now, the plain step finds that, and the
    kernel goes on from the next."""
    going, names = self.going, self.names
    touched = {touch.first for touch in going} | {
      touch.second for touch in going if touch.kind == 'ball'}
    return any(names[k] not in touched and any(self.state[k][4:9])
               for k in awake)

  def _compiledRun(self, awake: list, begun: float, seconds: float,
                   whole: bool, log: list) -> int:
    """Steps the balls 'awake' through their hits in the compiled
    kernel ('_hits_kernels.hitsRun'), those touching nothing and lying
    wholly still left as they lie, the run begun at 'begun' going on
    'seconds' at most, handing back once all are clear, one touching
    nothing moves or spins, a ball asleep is due to wake, or its room
    for the contacts beginning might not take another step's
    ('_EVENTS', and never less than one step can begin), so none is
    ever dropped; logs the contacts beginning meanwhile, in order.
    Returns how many steps it took, nought if none."""
    import warp as wp

    from . import _hits_kernels as kernels
    kernelsLoaded(kernels)
    state, names = self.state, self.names
    rows = [state[k] for k in awake]
    going = []
    for a, k in enumerate(awake):
      bits = 0
      for touch in self.going:
        if touch.kind == 'cushion' and touch.first == names[k]:
          bits |= 1 << CUSHIONS.index(touch.second)
        elif touch.kind == 'ball' and names[k] in (touch.first,
                                                   touch.second):
          other = touch.second if touch.first == names[k] else touch.first
          b = next((b for b, j in enumerate(awake) if names[j] == other),
                   None)
          if b is not None:
            bits |= 1 << (4 + b)
      going.append(bits)
    wake = min((slept[2] for slept in self.asleep.values()),
               default=math.inf)
    arrays = {
      'place': (wp.vec2d, [(row[1], row[2]) for row in rows]),
      'turn': (wp.vec4d, [tuple(row[3]) for row in rows]),
      'speed': (wp.vec2d, [(row[4], row[5]) for row in rows]),
      'spin': (wp.vec3d, [(row[6], row[7], row[8]) for row in rows]),
      'settling': (wp.int32, [1 if row[9] else 0 for row in rows]),
      'going': (wp.int32, going)}
    made = {name: wp.array(values, dtype, None, None, None, None, 'cpu')
            for name, (dtype, values) in arrays.items()}
    room = max(_EVENTS, 4 * len(rows) + len(rows) * len(rows))
    events = wp.zeros(room, wp.vec4i, 'cpu')
    out = wp.zeros(4 + len(rows), wp.float64, 'cpu')
    wp.launch(kernels.hitsRun, 1,
              [_rulesOf(self.motion), made['place'], made['turn'],
               made['speed'], made['spin'], made['settling'],
               made['going'], float(begun), float(self.used),
               float(seconds), 1 if whole else 0, float(min(wake, 1e9)),
               100000000, events, out], [], [], [], 'cpu')
    used, steps, clear, logged = (float(value)
                                  for value in out.numpy()[:4])
    got = {name: array.numpy() for name, array in made.items()}
    for a, k in enumerate(awake):
      row = state[k]
      row[1], row[2] = (float(value) for value in got['place'][a])
      row[3] = tuple(float(value) for value in got['turn'][a])
      row[4], row[5] = (float(value) for value in got['speed'][a])
      row[6], row[7], row[8] = (float(value) for value in got['spin'][a])
      row[9] = bool(got['settling'][a])
    groups = {}
    for step, kind, first, second in events.numpy()[:int(logged)]:
      one = names[awake[first]]
      if kind == 0:
        touch = Touch('cushion', one, CUSHIONS[second])
      else:
        touch = Touch('ball', one, names[awake[second]])
      groups.setdefault(int(step), []).append(touch)
    for step in sorted(groups):
      log.extend(sorted(groups[step]))
    touches = set()
    for a, k in enumerate(awake):
      bits = int(got['going'][a])
      for side in range(4):
        if bits >> side & 1:
          touches.add(Touch('cushion', names[k], CUSHIONS[side]))
      for b, j in enumerate(awake):
        if j > k and bits >> (4 + b) & 1:
          touches.add(Touch('ball', names[k], names[j]))
    self.going = touches
    self.used = used
    if clear:
      self.over = True
    return int(steps)

  def _doze(self, k: int, now: float) -> None:
    """Puts ball 'k', touching nothing 'now', to sleep until it might
    touch something, if that is a while away: until its phase on the
    cloth ends, or it reaches a cushion's nose, or another ball could
    reach it, both at 'fastest'. A ball moving at a cushion, within
    '_TOUCH' of touching it, stays awake, looked at every step; one
    lying there, still or spinning in place, cannot come to touch it
    and may sleep. It is asked of a ball as the hits begin, and of one
    a step has moved over the cloth; never of one lying wholly still
    through a step, which the kernel could not ask it of ('run')."""
    motion, fastest = self.motion, self.fastest
    cloth, radius = motion.cloth, motion.table.radius
    ball = Ball(*self.state[k])
    phase = cloth.phaseOf(ball, radius)
    if phase in ('sliding', 'rolling'):
      reach = motion.reach()
      for away, _, _ in motion.sidesOf(ball.x, ball.y):
        if away - reach <= _TOUCH:
          return
    until = cloth.phaseTime(ball, phase, radius)
    hit = motion.hitTime(ball, phase, until)
    if hit is not None:
      until = hit
    until += now
    for j, row in enumerate(self.state):
      if j == k:
        continue
      x, y, when = row[1], row[2], now
      if j in self.asleep:
        other, when, _ = self.asleep[j]
        x, y = other.x, other.y
      gap = math.hypot(ball.x - x, ball.y - y) - 2.0 * radius
      until = min(until, (gap + fastest * (now + when)) / (2.0 * fastest))
    if until - now > _DOZE:
      self.asleep[k] = (ball, now, until)

  def _wake(self, k: int) -> None:
    """Wakes ball 'k', moving it on exactly from where it fell asleep to
    now."""
    ball, when, _ = self.asleep.pop(k)
    self.state[k] = list(self.motion.cloth.advanced(
      ball, self.used - when, self.motion.table.radius))


def _nosePushed(row: list, away: float, ix: float, iy: float,
                step: float, fixed: _Fixed, lift: float) -> float:
  """Pushes the ball in 'row' off a cushion's nose 'away' from its middle
  across the cloth, 'ix', 'iy' the way from the nose to the ball, for
  'step': the nose's spring and damper along the line from it to the
  ball's middle as the ball meets it, one Coulomb friction 'grip'
  against the slip at the nose, whichever way (Mathavan et al. 2010),
  and, past where they hold, the user's squaring at the ball's middle;
  returns 'lift' with the nose's push up on it added. The compiled
  'sidePushed' does the same, sum for sum."""
  radius = fixed.radius
  if away >= radius:
    return lift
  apart = math.sqrt(away * away + fixed.drop * fixed.drop)
  given = radius - apart
  if given <= 0.0:
    return lift
  ex, ey, ez = ix * fixed.across, iy * fixed.across, fixed.down
  giving = -away * (ix * row[4] + iy * row[5]) / apart
  spring = fixed.stiffness * given ** fixed.stiffening
  push = max(spring + fixed.damping * giving, 0.0)
  row[4] += push * ex * step
  row[5] += push * ey * step
  lift += push * ez
  if push <= 0.0:
    return lift
  rx, ry, rz = -radius * ex, -radius * ey, -radius * ez
  wx, wy, wz = row[6], row[7], row[8]
  cx = row[4] + wy * rz - wz * ry
  cy = row[5] + wz * rx - wx * rz
  cz = wx * ry - wy * rx
  normal = cx * ex + cy * ey + cz * ez
  sx, sy, sz = cx - normal * ex, cy - normal * ey, cz - normal * ez
  slip = math.sqrt(sx * sx + sy * sy + sz * sz)
  if slip > 0.0:
    size = min(fixed.grip * push * step, slip / 3.5)
    jx, jy, jz = -sx / slip * size, -sy / slip * size, -sz / slip * size
    row[4] += jx
    row[5] += jy
    lift += jz / step
    inertia = fixed.inertia
    row[6] += (ry * jz - rz * jy) / inertia
    row[7] += (rz * jx - rx * jz) / inertia
    row[8] += (rx * jy - ry * jx) / inertia
  if fixed.squaring <= 0.0:
    return lift
  ax, ay = -iy, ix
  along = row[4] * ax + row[5] * ay
  stored = fixed.storingShare * given ** fixed.storing
  comes = math.sqrt(giving * giving + 2.0 * stored) / fixed.across
  over = comes - fixed.squaringFrom
  if over <= 0.0 or along == 0.0:
    return lift
  hard = over * over / (over + fixed.squaringOnset)
  angle = math.atan2(abs(along), comes)
  near = softplus((fixed.squaringBelow - angle) / fixed.squaringWidth)
  share = fixed.squaring * hard * near / fixed.squaringNorm
  size = min(share * push * step, abs(along))
  held = -size if along > 0.0 else size
  row[4] += held * ax
  row[5] += held * ay
  return lift


class _Fixed(NamedTuple):
  """
  _Fixed is what the steps through hits use over and over, worked out
  once for a 'Motion' ('_fixedOf'), each as the cushion, the carom and
  the cloth work it out, so the steps come out the same to the last
  digit: the ball's 'radius', how far its middle is below a cushion's
  nose, 'drop', and its moment of inertia a kilogram, 'inertia'; the
  cushion's 'stiffness', 'damping' and 'stiffening', its 'grip', the
  line from the nose to the ball as it meets it ('across' the cloth and
  'down', shares), its stored energy ('storing' the power,
  'storingShare' the factor), and its squaring ('squaring' a kilogram
  per mm/s past 'squaringFrom', 'squaringOnset', 'squaringBelow' and
  'squaringWidth' in radians, 'squaringNorm' the softplus at no
  angle); the
  carom's spring, 'swingSquared', its damper, 'swingDamping', and its
  friction; the cloth's 'sliding' friction, 'gravity' and 'spinDecay';
  the steps; and how fast the felt sets a ball rolling back as its roll
  ends, 'settleSpeed' ('Cloth.rolledBack').
  """

  radius: float
  drop: float
  inertia: float
  stiffness: float
  damping: float
  stiffening: float
  grip: float
  across: float
  down: float
  storing: float
  storingShare: float
  squaring: float
  squaringFrom: float
  squaringOnset: float
  squaringBelow: float
  squaringWidth: float
  squaringNorm: float
  swingSquared: float
  swingDamping: float
  fastFriction: float
  frictionSpread: float
  slipScale: float
  sliding: float
  gravity: float
  spinDecay: float
  cushionStep: float
  caromStep: float
  settleSpeed: float


@functools.lru_cache(maxsize=4)
def _lanesOf(motion: Motion) -> StrokeLanes | None:
  """Returns the lanes the shots of 'motion' are played in compiled, the
  same ones every time; 'None' if it is one they do not know."""
  from ._stroke_lanes import StrokeLanes
  return StrokeLanes(motion) if StrokeLanes.knows(motion) else None


@functools.lru_cache(maxsize=32)
def _rulesOf(motion: Motion) -> object:
  """Returns the compiled kernel's 'HitRules' for 'motion', from
  '_fixedOf'."""
  from . import _hits_kernels as kernels
  fixed, table = _fixedOf(motion), motion.table
  rules = kernels.HitRules()
  for name in fixed._fields:
    setattr(rules, name, float(getattr(fixed, name)))
  rules.width, rules.length = float(table.width), float(table.length)
  return rules


@functools.lru_cache(maxsize=32)
def _fixedOf(motion: Motion) -> _Fixed:
  """Returns what the steps through hits of 'motion' use over and
  over, worked out once."""
  table, cushion, carom = motion.table, motion.cushion, motion.carom
  cloth, radius = motion.cloth, table.radius
  swing = carom.frequency()
  drop = radius - table.nose
  storing = cushion.stiffening + 1.0
  below = math.radians(cushion.squaringBelow)
  width = math.radians(cushion.squaringWidth)
  return _Fixed(radius, drop, 0.4 * radius * radius,
                cushion.stiffness(), cushion.damping(), cushion.stiffening,
                cushion.grip, math.sqrt(radius * radius - drop * drop)
                / radius, drop / radius, storing,
                cushion.stiffness() / storing, 0.001 * cushion.squaring,
                cushion.squaringFrom, cushion.squaringOnset, below, width,
                softplus(below / width), swing * swing,
                2.0 * carom._ratio() * swing, carom.fastFriction,
                carom.slowFriction - carom.fastFriction, carom.slipScale,
                cloth.sliding, cloth.gravity, cloth.spinDecay(radius),
                cushion.step, carom.step,
                math.sqrt(2.0 * max(cloth.rollingDecay(), 0.0)
                          * max(cloth.rollBack, 0.0)))


@functools.lru_cache(maxsize=32)
def _jawsOf(motion: Motion) -> tuple:
  """Returns the jaws of 'motion's pockets, each (x, y, cushion), the
  slots' ends on the noses' line; none without pockets."""
  pockets = motion.pockets
  if pockets is None:
    return ()
  width, length = motion.table.width, motion.table.length
  corner, half = pockets.corner, pockets.half
  out = []
  for side, x in ((0, 0.0), (1, width)):
    for y in (corner, 0.5 * length - half, 0.5 * length + half,
              length - corner):
      out.append((x, y, side))
  for side, y in ((2, 0.0), (3, length)):
    for x in (corner, width - corner):
      out.append((x, y, side))
  return tuple(out)


def _pointTime(ball: Ball, ax: float, ay: float, x: float, y: float,
               reach: float, span: float) -> float | None:
  """Returns how long until 'ball', set off as it is and speeding up
  'ax', 'ay', comes within 'reach' of 'x', 'y' across the cloth, if it
  does within 'span'; 'None' if it does not. Its path is quadratic, so
  the square of the distance is a quartic in the time. That near
  already, within '_TOUCH', it is watched for coming back
  ('_watched')."""
  px, py = ball.x - x, ball.y - y
  gap = _watched(px * px + py * py - reach * reach, reach)
  bx, by, hx, hy = ball.vx, ball.vy, 0.5 * ax, 0.5 * ay
  coefficients = [hx * hx + hy * hy, 2.0 * (hx * bx + hy * by),
                  bx * bx + by * by + 2.0 * (hx * px + hy * py),
                  2.0 * (bx * px + by * py), gap]
  return _firstQuarticRoot(coefficients, span)


def _watched(gap: float, reach: float) -> float:
  """Returns 'gap', the square of a distance less the square of
  'reach', the distance at which two things touch, as their meeting is
  to be looked for: as it is while they are more than '_TOUCH' apart;
  nearer, or a hair pressed, half of '_TOUCH' further in than they are
  or than the touch, so things parting, lying or creeping together
  within the touch window, which do not touch unless they close
  faster than '_CLOSING', are found coming in, pressing as they are,
  not passed over."""
  near = 2.0 * reach * _TOUCH
  if gap > near:
    return gap
  return max(gap, 0.0) + 0.5 * near


def _firstRoot(a: float, b: float, c: float) -> float | None:
  """Returns the first time after nought that 'a' t² + 'b' t + 'c'
  falls to nought from 'c' above it; 'None' if it never does."""
  if abs(a) < 1e-12:
    return -c / b if b < 0.0 else None
  disc = b * b - 4.0 * a * c
  if disc < 0.0:
    return None
  root = math.sqrt(disc)
  q = -0.5 * (b + math.copysign(root, b))
  times = [t for t in (q / a, c / q if q != 0.0 else -1.0) if t > 0.0]
  return min(times) if times else None


def _fallRoot(a: float, b: float, c: float) -> float | None:
  """Returns the time after nought that 'a' t² + 'b' t + 'c' falls
  through nought, wherever 'c' is, above or below; 'None' if it never
  does. Of its two roots the one it falls through is the lesser while
  it turns upward, the greater while it turns downward."""
  if abs(a) < 1e-12:
    time = -c / b if b < 0.0 else -1.0
  else:
    disc = b * b - 4.0 * a * c
    if disc < 0.0:
      return None
    root = math.sqrt(disc)
    if b >= 0.0:
      time = -0.5 * (b + root) / a
    else:
      time = 2.0 * c / (root - b)
  return time if time > 0.0 else None


def _firstQuarticRoot(coefficients: list, span: float) -> float | None:
  """Returns the first time in nought to 'span' where the polynomial of
  'coefficients', highest first, its value at nought above nought,
  falls to nought; 'None' if it does not. Most asked have no root, and
  are told so by their size alone ('_rootless'). The roots of the
  others are those 'numpy.roots' finds, asked of numpy at a third of the
  cost ('_rootsOf'), each brought nearer three times by Newton's rule,
  the sums taken in the order 'numpy.polyval' takes them: the same
  float, to the last digit, as asked of numpy whole."""
  if _rootless(coefficients, span):
    return None
  values = [float(c) for c in coefficients]
  scale = max(abs(c) for c in values)
  while values and abs(values[0]) <= 1e-15 * scale:
    values.pop(0)
  if len(values) < 2:
    return None
  degree = len(values) - 1
  slopes = [c * (degree - k) for k, c in enumerate(values[:-1])]
  found = []
  for root in _rootsOf(values):
    if abs(root.imag) > 1e-6 * (1.0 + abs(root.real)):
      continue
    time = root.real
    for _ in range(3):
      slope = _valueAt(slopes, time)
      if slope == 0.0:
        break
      time -= _valueAt(values, time) / slope
    if 0.0 < time <= span and _valueAt(slopes, time) <= 0.0:
      found.append(time)
  return min(found) if found else None


def _rootless(coefficients: list, span: float) -> bool:
  """Tells whether the quartic of 'coefficients', highest first, is
  surely above nought all the way from nought to 'span'; 'False' where
  it cannot tell. Written as Bernstein has it over that stretch, a
  polynomial is nowhere below the least of its five coefficients, and
  halved, each half written so again, it is held closer: up to five
  times. Above nought is by '_hairOf', so none is called rootless whose
  roots '_firstQuarticRoot' would take for real ones."""
  if not span < 1e6:
    return False
  a, b, c, d, e = coefficients
  square = span * span
  hair = _hairOf(a, b, c, d, e, span)
  a, b, c, d = a * square * square, b * square * span, c * square, d * span
  todo = [(e, e + 0.25 * d, e + 0.5 * d + c / 6.0,
           e + 0.75 * d + 0.5 * c + 0.25 * b, e + d + c + b + a, 0)]
  while todo:
    p0, p1, p2, p3, p4, halved = todo.pop()
    if (p0 > hair and p1 > hair and p2 > hair and p3 > hair
        and p4 > hair):
      continue
    if p0 <= hair or p4 <= hair or halved >= _HALVED:
      return False
    q0, q1 = 0.5 * (p0 + p1), 0.5 * (p1 + p2)
    q2, q3 = 0.5 * (p2 + p3), 0.5 * (p3 + p4)
    r0, r1, r2 = 0.5 * (q0 + q1), 0.5 * (q1 + q2), 0.5 * (q2 + q3)
    s0, s1 = 0.5 * (r0 + r1), 0.5 * (r1 + r2)
    middle = 0.5 * (s0 + s1)
    todo.append((p0, q0, r0, s0, middle, halved + 1))
    todo.append((middle, s1, r2, q3, p4, halved + 1))
  return True


def _hairOf(a: float, b: float, c: float, d: float, e: float,
            span: float) -> float:
  """Returns how far above nought the quartic of 'a' to 'e', highest
  first, must stay from nought to 'span' for it to be called rootless:
  more than rounding makes of its sums, and more than it is above
  nought between two roots so near the real line that they are taken
  for real, the square of how far off it they may be, 1e-6 (1 + 'span'),
  times half its bend, here four times over. The shares are choices."""
  square = span * span
  sums = (abs(a) * square * square + abs(b) * square * span
          + abs(c) * square + abs(d) * span + abs(e))
  bend = 6.0 * abs(a) * square + 3.0 * abs(b) * span + abs(c)
  off = 1.0 + span
  return 1e-6 + 1e-9 * sums + 4e-12 * off * off * bend


def _rootsOf(values: list) -> list:
  """Returns the roots of the polynomial of 'values', highest first, the
  first of them not nought, as 'numpy.roots' finds them: the
  eigenvalues of its companion matrix, made here as it is there and
  asked for without the rest of its wrappings. One whose last value is
  nought it takes apart first, and is asked itself."""
  if values[-1] == 0.0:
    return numpy.roots(values).tolist()
  degree = len(values) - 1
  matrix = numpy.zeros((degree, degree))
  for k in range(1, degree):
    matrix[k, k - 1] = 1.0
  matrix[0] = [-value / values[0] for value in values[1:]]
  return numpy.linalg.eigvals(matrix).tolist()


def _valueAt(values: list, time: float) -> float:
  """Returns the polynomial of 'values', highest first, at 'time',
  summed as 'numpy.polyval' sums it."""
  out = 0.0
  for value in values:
    out = out * time + value
  return out
