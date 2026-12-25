"""
Outcome tells from when in a shot recorded nothing more is to come of
it, as a player at the table sees it: no touch that counts, the pins
counted as they end, and no ball moving towards a ball, a pin or a
pocket.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
from typing import TYPE_CHECKING

import numpy

from ._carom_table import PARKED_BELOW
from ._cloth import STILL_SPEED
from ._kegle_pins import _STANDS
from ._kegle_table import HOLE_NAMES
from ._motion import Touch
from ._recorder import PIN_STATE, STATE, _rowsOf

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from ._carom_table import Ball
  from ._kegle_pins import PinField
  from ._motion import Motion
  from ._recorder import Recording

#  The kinds of touch that change what a shot comes to: a ball meeting a
#  ball or a pin, going into a pocket or off the table. A cushion's
#  touch alone changes nothing.
DECIDING = ('ball', 'pin', 'pocket', 'off')
#  How many times a second, at least, a recording is looked at for the
#  pins' count and for balls heading at goals, where it holds that many
#  samples ('Outcome'): a hundred, each look under a frame of the view
#  apart. A value of this piece's own, no physics: more looks cost time
#  (every sample of a 20 s shot at 1000 a second takes over 10 ms),
#  fewer make the outcome settle up to a look later than it did.
LOOKS = 100.0
#  How a pin counts in a look: standing as it was set up, down, or gone
#  off the table.
_STANDING, _DOWN, _GONE = 0, 1, 2
#  mm: a ball's middle this near a nose's line, or past it, is over it
#  ('Outcome._pocketed'), whatever rounding left of the way there.
_OVER = 1e-6


class Outcome:
  """
  Outcome tells from when in a shot recorded its outcome is settled as
  a player at the table sees it (the user: "A situation when no ball is
  moving towards a goal, whether it be a carom or pins"): three-cushion
  on the table of 'motion', or keglebillard with the pins of 'field',
  whose table has the pockets.

  SETTLED. A recording, over, is settled at the time T that
  'settledAt' returns, the least for which both hold.

  (a) Nothing that changes the outcome happens after T. No touch of a
  kind in 'DECIDING' begins after T: a ball meeting a ball or a pin,
  going into a pocket or off the table ('touchedLast'); a cushion's
  touch alone is no outcome. And in keglebillard every pin counts from
  T on as it does in the last sample ('countedFrom'): standing as it
  was set up, down, or gone off the table, as 'PinField.stands' and
  'Pin.off' have it, and credited to the ball it ends credited to.

  (b) From T on to the end no ball moves towards a goal
  ('headedUntil', 'headingsOf'). A ball moves while it is on the
  table, faster than the cloth's 'STILL_SPEED', and not 'settling': a
  ball rolling back as its roll ends moves a mm and a half, towards
  nothing. A goal is another ball on the table, wherever it is at that
  moment; a pin standing at that moment; or, in keglebillard, a
  pocket. A ball heads at a goal when the strip its own body sweeps,
  straight along its speed from where it is as far as the first
  cushion's line, reaches the goal's body while it closes on it: its
  middle comes within two radii of a ball's middle, or within its
  radius and the pin's widest of a standing pin's middle, before its
  middle is the cushion's 'reach' from a nose. And it heads at a pocket
  when its middle, going straight on, would come over a nose's line in
  the pocket's slot, where the cushion is cut away ('Pockets',
  'Motion.isOpen'), or less than its radius beside the slot: where the
  strip ends, at the cushion's line, it laps the pocket's mouth. So a
  ball rolling at a pin and stopping short of it was moving towards a
  goal until it stopped, a ball rolling off to nowhere holds nothing
  up, and a ball heading at a goal anew after a cushion puts T after
  that: T is never regretted.

  T is the end of the recording at the latest, and nought for a shot
  in which nothing counted and no ball ever headed at a goal.

  LOOKS. The touches are timed as the recording has them. The pins'
  count and the headings are not reckoned in every sample (that takes
  over 10 ms for a 20 s shot of 1000 samples a second) but in looks:
  every 'n'th sample, counted from the first, 'n' the recording's rate
  over 'LOOKS' rounded down, one at the least, and the last sample; so
  100 looks a second of a recording at 1000, every sample of one at
  100 or coarser. T is put at the look after the last one in which a
  pin counted otherwise than it ends or a ball headed at a goal: up to
  one look, a hundredth of a second, later than the truth and never
  earlier, but for a count or a heading that both begins and ends
  between two looks, shorter than a hundredth of a second, which is
  not seen.
  """

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  NAMESPACE  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  __slots__ = ('__outcome_motion__', '__outcome_field__')

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  CONSTRUCTORS   # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def __init__(self, motion: Motion, field: PinField = None) -> None:
    """The '__init__' method keeps the 'motion' whose table the balls
    are on, and keglebillard's pins, 'field', as a shot begins with
    them ('KegleRecorder.fieldOf'); none for three-cushion."""
    self.__outcome_motion__ = motion
    self.__outcome_field__ = field

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  GETTERS  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def motion(self, ) -> Motion:
    """The 'motion' method returns the motion whose table the balls are
    on."""
    return self.__outcome_motion__

  def field(self, ) -> PinField | None:
    """The 'field' method returns keglebillard's pins, 'None' for
    three-cushion."""
    return self.__outcome_field__

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PUBLIC METHODS   # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def settledAt(self, recording: Recording) -> float:
    """The 'settledAt' method returns from when, in seconds, the outcome
    of 'recording' is settled, as the class has it: the later of its
    last touch that counts, the pins counting as they end, and no ball
    heading at a goal from then on; the end of the recording at the
    latest, nought for a shot in which nothing ever counted. A
    recording not over raises: its end is not known."""
    if not recording.over:
      raise ValueError('only a recording that is over has an outcome '
                       'to settle: this one has %d samples and more to '
                       'come' % (recording.count(),))
    if not recording.count():
      return 0.0
    looks = self._looksOf(recording)
    since = max(self.touchedLast(recording), self._countedIn(looks))
    since = max(since, self._headedIn(looks, since))
    return min(since, recording.known())

  def touchedLast(self, recording: Recording) -> float:
    """The 'touchedLast' method returns when the last touch of
    'recording' that changes its outcome began, a kind in 'DECIDING';
    nought if there is none."""
    times = [time for time, touch in recording.touches
             if touch.kind in DECIDING]
    return max(times) if times else 0.0

  def countedFrom(self, recording: Recording) -> float:
    """The 'countedFrom' method returns from when in 'recording' every
    pin counts as it does in the last sample, standing, down or gone,
    and is credited as there: the time of the look after the last one
    in which some pin did not; nought if every pin counted so all
    through, and in three-cushion."""
    if not recording.count():
      return 0.0
    return self._countedIn(self._looksOf(recording))

  def headedUntil(self, recording: Recording,
                  since: float = 0.0) -> float:
    """The 'headedUntil' method returns from when in 'recording', at
    'since' at the soonest, no ball heads at a goal any more: the time
    of the look after the last one, at 'since' or later, in which one
    did; 'since' itself if none did."""
    if not recording.count():
      return since
    return self._headedIn(self._looksOf(recording), since)

  def headingsOf(self, balls: tuple[Ball, ...],
                 pins: object = None) -> tuple[Touch, ...]:
    """The 'headingsOf' method returns what the moving 'balls' head at
    at one moment, the pins as the rows 'pins' hold them
    ('Recording.pinsAt'), none by default: each a 'Touch' it would
    begin, of kind 'ball', 'pin' or 'pocket', its 'first' the ball
    moving, its 'second' the ball, the pin's number or the pocket's
    name it heads at; in the order of the balls, each ball's goals the
    balls first, then the pins, then the pockets."""
    names = [ball.name for ball in balls]
    lain = _ballsIn(numpy.array([_rowsOf(balls)], float))
    rows = numpy.zeros((0, PIN_STATE)) if pins is None else pins
    rows = numpy.reshape(numpy.array(rows, float), (1, -1, PIN_STATE))
    stood = self._pinsIn(rows)
    out = []
    for mover, name in enumerate(names):
      found, toBalls, toPins, toHoles = self._headedBy(mover, lain,
                                                       stood)
      if not len(found):
        continue
      out.extend(Touch('ball', name, names[k])
                 for k in numpy.nonzero(toBalls[0])[0])
      out.extend(Touch('pin', name, str(int(rows[0][k][0])))
                 for k in numpy.nonzero(toPins[0])[0])
      out.extend(Touch('pocket', name, HOLE_NAMES[k])
                 for k in numpy.nonzero(toHoles[0])[0])
    return tuple(out)

  def standsIn(self, pins: object) -> tuple[bool, ...]:
    """The 'standsIn' method tells of each pin in the rows 'pins'
    ('Recording.pinsAt') whether it stands as it was set up, as
    'PinField.stands' tells of a pin."""
    rows = numpy.reshape(numpy.array(pins, float), (1, -1, PIN_STATE))
    return tuple(bool(stands) for stands in self._pinsIn(rows)[2][0])

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PRIVATE METHODS  # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _looksOf(self, recording: Recording) -> tuple:
    """Returns the looks 'recording' is given: the number of the sample
    each is of, the samples' time apart, the balls in them ('_ballsIn')
    and the pins ('_pinsIn')."""
    count = recording.count()
    stride = max(1, int(recording.rate // LOOKS))
    numbers = numpy.arange(0, count, stride)
    tail = (count - 1) % stride != 0
    if tail:
      numbers = numpy.append(numbers, count - 1)
    lain = _ballsIn(_thinned(recording.parts, recording.starts, stride,
                             tail, STATE))
    pinParts = recording.pinParts
    if pinParts and pinParts[0].ndim == 3 and pinParts[0].shape[1]:
      rows = _thinned(pinParts, recording.starts, stride, tail,
                      PIN_STATE)
    else:
      rows = numpy.zeros((len(numbers), 0, PIN_STATE))
    return numbers, 1.0 / recording.rate, lain, self._pinsIn(rows)

  def _pinsIn(self, rows: numpy.ndarray) -> tuple:
    """Returns the pins of 'rows', looks by pins by 'PIN_STATE', as the
    looks are reckoned on, each an array of looks by pins: where each
    one's middle is, 'x' and 'y'; whether it stands as it was set up,
    as 'PinField.stands' has it for one pin: not off the table, leaning
    under '_STANDS', its foot on the cloth and wholly inside its ring
    ('KegleTable.pinStands'); how it counts, standing, down or gone;
    and the ball it is credited to. Pins recorded where this outcome
    was given none raise."""
    field = self.__outcome_field__
    if not rows.shape[1]:
      none = numpy.zeros(rows.shape[:2])
      return none, none, none > 0.0, none, none
    if field is None:
      raise ValueError('pins were recorded, but this outcome was given '
                       'no pins: three-cushion has none')
    kegle, centre = field.table, field.centre
    spots = numpy.array(kegle.pinSpots())[rows[0, :, 0].astype(int)]
    cols = tuple(rows[:, :, index] for index in range(PIN_STATE))
    w, x, y, z = cols[4], cols[5], cols[6], cols[7]
    up = 1.0 - 2.0 * (x * x + y * y)
    offX = cols[1] - centre * 2.0 * (x * z + w * y) - spots[:, 0]
    offY = cols[2] - centre * 2.0 * (y * z - w * x) - spots[:, 1]
    slack = 0.5 * (kegle.ring - kegle.pinFoot)
    stands = (up > math.cos(_STANDS)) & (cols[3] - centre * up < 1.0) & (
      offX * offX + offY * offY <= slack * slack)
    if slack < 0.0:
      stands = numpy.zeros(stands.shape, bool)
    gone = cols[8] > 1.5
    stands = stands & ~gone
    count = _DOWN - stands.astype(numpy.int8) + gone.astype(numpy.int8)
    return cols[1], cols[2], stands, count, cols[9]

  def _countedIn(self, looks: tuple) -> float:
    """Returns from when every pin of 'looks' ('_looksOf') counts and
    is credited as in the last of them ('countedFrom')."""
    numbers, every, _, (_, _, _, count, credit) = looks
    if not count.shape[1]:
      return 0.0
    other = (count != count[-1]) | (credit != credit[-1])
    late = numpy.nonzero(other.any(1))[0]
    if not len(late):
      return 0.0
    return float(numbers[late[-1] + 1]) * every

  def _headedIn(self, looks: tuple, since: float) -> float:
    """Returns from when, 'since' at the soonest, no ball of 'looks'
    ('_looksOf') heads at a goal any more ('headedUntil')."""
    numbers, every, lain, stood = looks
    first = int(numpy.searchsorted(numbers * every, since - 1e-12))
    if first >= len(numbers):
      return since
    lain = tuple(each[first:] for each in lain)
    stood = tuple(each[first:] for each in stood)
    last = -1
    for mover in range(lain[0].shape[1]):
      found, toBalls, toPins, toHoles = self._headedBy(mover, lain,
                                                       stood)
      if not len(found):
        continue
      heads = toBalls.any(1) | toPins.any(1) | toHoles.any(1)
      held = found[heads]
      if len(held):
        last = max(last, int(held[-1]))
    if last < 0:
      return since
    after = min(first + last + 1, len(numbers) - 1)
    return max(since, float(numbers[after]) * every)

  def _headedBy(self, mover: int, lain: tuple, stood: tuple) -> tuple:
    """Returns the looks in which ball 'mover' of the balls 'lain'
    ('_ballsIn') moves, by their place among the looks, and, look by
    look of those, whether it heads at each ball, at each pin of
    'stood' ('_pinsIn') that stands, and at each pocket: three arrays,
    those looks by balls, by pins and by pockets; 'None' for the three
    where it never moves."""
    motion = self.__outcome_motion__
    table, radius = motion.table, motion.table.radius
    x, y, vx, vy, settling = lain
    vx, vy = vx[:, mover], vy[:, mover]
    speed = numpy.sqrt(vx * vx + vy * vy)
    moves = (speed > STILL_SPEED) & (settling[:, mover] < 0.5) & (
      y[:, mover] >= PARKED_BELOW)
    found = numpy.nonzero(moves)[0]
    if not len(found):
      return found, None, None, None
    px, py = x[found, mover][:, None], y[found, mover][:, None]
    ux = (vx[found] / speed[found])[:, None]
    uy = (vy[found] / speed[found])[:, None]
    reach = motion.reach()
    far = _farTo(px, py, ux, uy, reach, table.width - reach,
                 table.length - reach)
    ballsY = y[found]
    toBalls = _reached(px, py, ux, uy, x[found], ballsY, 2.0 * radius,
                       far) & (ballsY >= PARKED_BELOW)
    toBalls[:, mover] = False
    return found, toBalls, self._pinned(found, px, py, ux, uy, far,
                                        stood), self._pocketed(px, py,
                                                               ux, uy)

  def _pinned(self, found: numpy.ndarray, px: numpy.ndarray,
              py: numpy.ndarray, ux: numpy.ndarray, uy: numpy.ndarray,
              far: numpy.ndarray, stood: tuple) -> numpy.ndarray:
    """Returns whether a ball at 'px', 'py', going straight along 'ux',
    'uy', of length one, for 'far' at most, heads at each pin of
    'stood' ('_pinsIn') in the looks 'found', those that stand there:
    a column of looks in, looks by pins out. Only the looks in which
    its strip comes by the cross at all are held against the pins one
    by one: a pin that stands is in its ring, leaning little, so no
    further from the cross's middle than its spot, the ring's slack
    round its foot, and what its lean moves its middle."""
    pinsX, pinsY, stands, _, _ = stood
    toPins = numpy.zeros((len(found), pinsX.shape[1]), bool)
    if not pinsX.shape[1]:
      return toPins
    field = self.__outcome_field__
    kegle = field.table
    apart = kegle.table.radius + field.widest
    spread = kegle.pinApart + abs(0.5 * (kegle.ring - kegle.pinFoot)) + (
      field.centre * math.sin(_STANDS))
    near = numpy.nonzero(_passed(px, py, ux, uy, *kegle.middle(),
                                 apart + spread, far))[0]
    if len(near):
      rows = found[near]
      toPins[near] = _reached(px[near], py[near], ux[near], uy[near],
                              pinsX[rows], pinsY[rows], apart,
                              far[near]) & stands[rows]
    return toPins

  def _pocketed(self, px: numpy.ndarray, py: numpy.ndarray,
                ux: numpy.ndarray, uy: numpy.ndarray) -> numpy.ndarray:
    """Returns whether a ball at 'px', 'py', going straight along 'ux',
    'uy', of length one, heads at each pocket, as 'HOLE_NAMES' names
    them: its middle would come over a nose's line in the pocket's slot
    there or less than a ball's radius beside it; a column of looks in,
    looks by pockets out, by none in three-cushion."""
    field = self.__outcome_field__
    if field is None:
      return numpy.zeros((len(px), 0), bool)
    table, pockets = field.table.table, field.table.pockets()
    width, length = table.width, table.length
    over = _farTo(px, py, ux, uy, 0.0, width, length)
    x, y = (px + over * ux)[:, 0], (py + over * uy)[:, 0]
    left, right = x <= _OVER, x >= width - _OVER
    foot, head = y <= _OVER, y >= length - _OVER
    corner = pockets.corner + table.radius
    west, east = x < corner, x > width - corner
    low, high = y < corner, y > length - corner
    middle = numpy.abs(y - 0.5 * length) < pockets.half + table.radius
    return numpy.stack(((left & low) | (foot & west),
                        (right & low) | (foot & east),
                        (left & high) | (head & west),
                        (right & high) | (head & east),
                        left & middle, right & middle), 1)


def _thinned(parts: tuple, starts: tuple, stride: int, tail: bool,
             width: int) -> numpy.ndarray:
  """Returns every 'stride'th sample of 'parts', the arrays of a
  recording's stretches beginning at the samples 'starts', counted from
  the recording's first, and, 'tail', its last sample too: samples by
  bodies by the 'width' numbers of a state."""
  pieces = [part[(-start) % stride::stride]
            for start, part in zip(starts, parts)]
  if tail:
    pieces.append(parts[-1][-1:])
  joined = numpy.concatenate(pieces)
  if joined.ndim != 3 or joined.shape[2] != width:
    raise ValueError('a recording holds %d numbers a body, not an '
                     'array of %r' % (width, joined.shape))
  return joined


def _ballsIn(states: numpy.ndarray) -> tuple:
  """Returns the balls of 'states', looks by balls by 'STATE', as the
  looks are reckoned on, each an array of looks by balls: where each
  one's middle is, 'x' and 'y'; how fast it moves, across and along;
  and whether it is 'settling', past a half."""
  return tuple(states[:, :, index] for index in (0, 1, 6, 7, 11))


def _farTo(px: numpy.ndarray, py: numpy.ndarray, ux: numpy.ndarray,
           uy: numpy.ndarray, low: float, highX: float,
           highY: float) -> numpy.ndarray:
  """Returns how far a ball at 'px', 'py' goes along its way 'ux',
  'uy', of length one, until its middle leaves the cloth between 'low'
  and 'highX' across and 'low' and 'highY' along: nought where it is
  outside already, going out. A way with no part across never leaves
  it across, nor one with none along along."""
  safeX = numpy.where(ux != 0.0, ux, 1.0)
  safeY = numpy.where(uy != 0.0, uy, 1.0)
  alongX = (numpy.where(ux > 0.0, highX, low) - px) / safeX
  alongY = (numpy.where(uy > 0.0, highY, low) - py) / safeY
  alongX = numpy.where(ux != 0.0, alongX, numpy.inf)
  alongY = numpy.where(uy != 0.0, alongY, numpy.inf)
  return numpy.maximum(numpy.minimum(alongX, alongY), 0.0)


def _passed(px: numpy.ndarray, py: numpy.ndarray, ux: numpy.ndarray,
            uy: numpy.ndarray, x: float, y: float, within: float,
            far: numpy.ndarray) -> numpy.ndarray:
  """Returns whether a ball at 'px', 'py', going straight along 'ux',
  'uy', of length one, for 'far', is or comes 'within' of the place
  'x', 'y'; a column of looks in, an array of looks out."""
  dx, dy = x - px, y - py
  along = numpy.minimum(numpy.maximum(dx * ux + dy * uy, 0.0), far)
  dx, dy = dx - along * ux, dy - along * uy
  return (dx * dx + dy * dy <= within * within)[:, 0]


def _reached(px: numpy.ndarray, py: numpy.ndarray, ux: numpy.ndarray,
             uy: numpy.ndarray, goalX: numpy.ndarray,
             goalY: numpy.ndarray, apart: float,
             far: numpy.ndarray) -> numpy.ndarray:
  """Returns whether a ball at 'px', 'py', going straight along 'ux',
  'uy', of length one, for 'far' at most, comes within 'apart' of each
  goal at 'goalX', 'goalY' while closing on it: the goal ahead of it,
  nearer than 'apart' to its line, and the place where the two are
  'apart' no further on than 'far' (reckoned without a root: the goal
  no further on than 'far', or past it by no more than the room 'apart'
  leaves beside the line). The balls a column of looks, the goals looks
  by goals or one row of them."""
  dx, dy = goalX - px, goalY - py
  along = dx * ux + dy * uy
  across = dx * uy - dy * ux
  room = apart * apart - across * across
  past = along - far
  near = (past <= 0.0) | (past * past <= room)
  return (along > 0.0) & (room > 0.0) & near
