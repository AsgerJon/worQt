"""
TableTurn is the computer opponent's turn at the table, every joint of him
at any moment: by geometry alone, no search and no state kept from one
frame to the next.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math

from ._arm_posture import ArmPosture
from ._attention import Attention
from ._body_plan import BodyPlan
from ._carryover import SETTLED, Carryover
from ._facing import faceOf
from ._posture import HIP, STICK_LONG, Posture
from ._shot_decision import ShotDecision
from ._standing_figure import HANDED
from ._stroke_posture import StrokePosture
from ._stroke_rhythm import ADDRESSED, NEAR, StrokeRhythm
from ._table_room import pushedOut
from ._vectors import (UP, cross, dot, eased, less, lengthOf, mixed, plus,
                       softened, swung, unit, yawOf)
from ._walk_route import PACE, STROLLING, WalkRoute
from ._whereabouts import NOTICED, STEPPED, Whereabouts

#  s and mm, ALL CHOICES.
BEND = 0.86  # from upright to down on the stick
RISE = 1.0  # and up again
LEAD = 0.30  # the stick is on its way this long before he bends
ROUND = 190.0  # the fist goes this far round his side
OVERLAP = 0.46  # he begins to bend this long before the last foot is down
#  And the other hand before him, that far, if it has to go over to that
#  side of him by more than so many mm.
AROUND, ACROSS = 150.0, 300.0
HOP = 62.0  # mm the stick is lifted at once as he gets up
HELD = 0.75  # he stays down this long after the strike, the balls allowing
SOONEST = 0.24  # and this long at the least
STRAIGHTER = 0.9  # how far the wrist straightens as the stick swings by
#  The wrist goes the longer way round the stick, by so many radians at the
#  most, to go by below it.
BELOW = 1.0
WATCHED = 2.6  # after the strike he steps back
STROLL = 0.35  # before he goes to where he expects to stand
UPRIGHT = 230.0  # from the rails, upright beside them
WAITING = 330.0  # from the rails, where he thinks
AWAY = 690.0  # from the rails, where he ends
EYE_ROOM = 900.0  # he keeps from the player's eye
BEHIND = 900.0  # behind the ball he plays he stands, about
CHALK = (0.55, 1.75)  # after coming to a stand he chalks, from and to
HANDING = (1.05, HANDED)  # s the stick takes from hand to hand, as there is
LIFTING = 0.42  # and before that up by the butt, over the rail
FROM_CHAIR = 1500.0  # mm/s he walks at from his chair, nobody kept waiting
STEPPING = 0.30  # he takes his first step so long before he is up from it
STRAIGHTENED = 0.35  # a stroke called off, he has turned back up by then
STAYED = 0.25  # and the stick has come to a stand in about this


class TableTurn:
  """
  TableTurn is one turn: he thinks, going to where he expects to play from,
  looks from ball to ball and chalks; walks round to the ball and bends
  down onto the line; feathers, draws, strikes and follows through; gets
  up, watches, and steps back.

  Everything is a function of the moment and of what was told: 'decided',
  'struck', 'drops', the 'situation' and the 'carryover', what he was at
  before: he goes on from there, and gets up from his chair first if he
  sits in it. The times:

  - 'at', his 'Whereabouts': the walk before the decision, the one after
    it and the one at the end, one going over into the next, so there is
    no jump when the decision comes in mid-stride; 'free', from when he
    may walk at all;
  - 'bends', when he begins to go down; 'strike'; 'rises', when he begins
    to get up, sooner if a ball comes back at his hand; 'dropped', when
    the stroke was called off.

  'handed' is 'right', or 'left' for a stroke the right hand does not
  reach and the left does: then the stick goes over into his left hand as
  he walks, all of the address is that of one right-handed in the mirror,
  and as he has stepped back it goes over to the right again.
  """

  def __init__(self, situation: object, carryover: Carryover = None,
               aside: bool = False) -> None:
    """The '__init__' method takes the turn as it begins, and what he was
    at before, to go on from; without it he stands as the situation has
    it. 'aside' has him think beside the table, out of the way of the
    player, who still aims his own shot at it."""
    self.situation, self.geometry = situation, situation.geometry
    self.carryover, self.aside = carryover, True if aside else False
    self.address, self.rhythm, self.shown = None, None, None
    self.told = self.strike = self.bends = self.rises = math.inf
    self.hands = self.returns = self.dropped = math.inf
    self.handing = HANDING[1]
    self.lifted = 0.0  # how far off the floor the stick was as he was told
    #  s from upright to down on the stick, and up again, this time.
    self.bend, self.rise = BEND, RISE
    self.away, self.settled = math.inf, (0.0, (0.0, 0.0))
    names = [situation.cueName] + [name for name in situation.balls
                                   if name != situation.cueName]
    self.balls = Attention(tuple(situation.balls[name] for name in names))
    self.pace, self.free = PACE, 0.0  # his walk, and when he may
    if carryover is None:
      x, z, yaw = situation.stand
      self.at = Whereabouts(self.geometry, (x, z), math.radians(yaw), 0.0)
      begins, pace = STROLL, STROLLING
    else:
      self.at, self.free = carryover.whereabouts(), carryover.begins
      begins, pace = self._setsOff()
    self._strolls(max(begins, self.free), pace)
    if carryover is not None:
      self.at.evened(0.0, carryover.high)

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PUBLIC METHODS   # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  @property
  def handed(self, ) -> str:
    """The 'handed' property is the hand that strikes."""
    mirrored = self.address is not None and self.address.frame.mirrored
    return 'left' if mirrored else 'right'

  def plan(self, ) -> BodyPlan:
    """The 'plan' method returns the person."""
    return BodyPlan()

  def decided(self, seconds: float, decision: object,
              soonest: float = -math.inf) -> float:
    """The 'decided' method takes the stroke and returns the moment the
    tip will meet the ball, not before 'soonest': the balls rolling on
    till then he stands by the ball before he bends."""
    situation = self.situation
    others = tuple(place for name, place in situation.balls.items()
                   if name != situation.cueName)
    address = StrokePosture.easiest(decision, self.geometry, others,
                                    situation.pins)
    self.lifted, self.told = self.carryingAt(seconds), seconds
    high = self.at.highAt(seconds)
    place, way = address.standing()
    place = self._outTo(place, UPRIGHT)
    begins = max(seconds + NOTICED, self.free)
    #  Walking the other way he must stop first.
    walk = self.at.walks(seconds, place, yawOf(way), begins, True, self.pace)
    hold = 'left' if address.frame.mirrored else 'right'
    #  The feet think again at once, also while he comes to a stop.
    down = self.at.steps(
      seconds, begins, max(walk.ends + 0.1, walk.begins + STEPPED),
      address.stands(), 'left' if hold == 'right' else 'right')
    self.at.evened(seconds, high)
    #  By the rail he waits for the foot: a knee in the air bends into it.
    room = self.geometry.outOf(*address.hips())
    overlap = OVERLAP - 0.14 * softened((220.0 - room) / 90.0)
    self.bends = max(max(down, walk.ends - 0.1) - overlap, walk.begins)
    if address.frame.mirrored:  # the other hand has the stick before then
      self.hands = begins - NOTICED + 0.6 * LIFTING
      self.handing = min(max(self.bends - self.hands - 0.18, HANDING[0]),
                         HANDING[1])
      self.bends = max(self.bends, self.hands + self.handing + 0.18)
    elif self.carryover is not None:  # it is back in his right hand first
      self.bends = max(self.bends, self.carryover.handedBack() + LEAD)
    more = (0.12 * address.strained + 0.20 * address.raised
            + (0.20 if address.laid > 0.0 else 0.0))
    self.bend, self.rise = BEND + more, RISE + more
    self.bends = max(self.bends, soonest - self.bend - ADDRESSED)
    self.strike = self.bends + self.bend + ADDRESSED
    self.rises = self.strike + HELD
    self.rhythm = StrokeRhythm(decision.backswing, address.follow)
    self.address = address
    self.settled = walk.yawAt(math.inf), place
    return self.strike

  def struck(self, seconds: float, shown: object) -> None:
    """The 'struck' method takes where the balls go: he gets up before one
    comes back at him, and plans his steps out of the way."""
    self.shown = shown
    self.rhythm = StrokeRhythm(self.rhythm.backswing,
                               self._followRoom(seconds))
    self.rises = min(self.strike + HELD, max(
      self._comesAt(seconds) - 0.42, self.strike + SOONEST))
    place = self._outTo(self.address.standing()[0], UPRIGHT)
    self.away = max(self.strike + WATCHED, self.rises + self.rise + 0.2)
    there = self._awayFrom(place)
    facing = yawOf(unit((-there[0], 0.0, -0.4 * there[1])))
    walk = self.at.walks(self.away, there, facing, self.away, False,
                         STROLLING)
    self.at.footwork.walked(self.away, max(walk.ends, self.away + 0.8),
                            self.at.feetOf(there, facing), self.at.standsAt,
                            'left')
    self.returns = self.away + 1.15

  def drops(self, seconds: float) -> None:
    """The 'drops' method calls his stroke off: he strikes no more, and
    down on the stick or on his way there he gets up again. Told none, or
    the ball struck, there is nothing to drop."""
    if self.told == math.inf or self.shown is not None:
      return
    self.dropped, self.strike = seconds, math.inf

  def phaseAt(self, seconds: float) -> str:
    """The 'phaseAt' method returns the word for what he does."""
    if self.carryover is not None and seconds < self.carryover.begins:
      return self.carryover.stance.phaseAt(self.carryover.since + seconds)
    if self.at.course.shareAt(seconds) > 0.0:
      return 'getting up'
    if seconds < self.told:
      return 'thinking'
    if seconds >= self.dropped:
      return 'rising' if self._downAt(seconds)[0] > 0.0 else 'watching'
    if seconds < self.bends:
      return 'walking'
    if seconds < self.bends + self.bend:
      return 'bending'
    if seconds < self.rises:
      return self.rhythm.phaseAt(seconds - self.strike)
    if seconds < self.rises + self.rise:
      return 'rising'
    return 'watching' if seconds < self.away else 'leaving'

  def jointsAt(self, seconds: float) -> dict:
    """The 'jointsAt' method returns every joint of him, in the scene's
    mm, by name."""
    posture = self.leantAt(self.at.postureAt(
      seconds, self.carryingAt(seconds), self.grippingAt(seconds),
      self.chalkingAt(seconds), self.handingAt(seconds)), seconds)
    joints = posture.joints(self.geometry)
    self._look(joints, posture, seconds)
    return joints

  def leantAt(self, upright: Posture, seconds: float) -> Posture:
    """The 'leantAt' method returns him as far down on the stick as he is,
    'upright' if he is up."""
    if self.carryover is not None:
      upright = self.carryover.leant(upright, seconds)
    down, ready = self._downAt(seconds)
    if ready <= 0.0:
      return upright
    return self._bent(upright, down, ready, seconds)

  def carryingAt(self, seconds: float) -> float:
    """The 'carryingAt' method returns how far the stick is off the floor,
    nought to one: while he walks, and from the decision on until he stands
    back at the end."""
    walking = softened((self.at.speedAt(seconds) - 60.0) / 500.0)
    if seconds < self.told:
      if self.carryover is None:
        return walking
      return self.carryover.carrying(walking, seconds)
    begins = max(self.told, self.free)
    held = self.lifted
    held += (1.0 - held) * softened((seconds - begins) / 0.4)
    if self.away < math.inf:
      held *= 1.0 - softened((seconds - self.away - 0.9) / 0.6)
    return max(walking, held) if seconds > self.strike else held

  def grippingAt(self, seconds: float) -> float:
    """The 'grippingAt' method returns how far he has the stick up by the
    butt, nought to one: from a little before he goes down on it until he
    steps back."""
    held = self._grippedAt(seconds)
    if self.carryover is None:
      return held
    return self.carryover.gripping(held, seconds)

  def handingAt(self, seconds: float) -> float:
    """The 'handingAt' method returns how far the stick is gone over into
    the left hand, nought to one: for a stroke of the left hand, from the
    decision on, and back again as he has stepped back."""
    over = 0.0
    if self.handed == 'left' and seconds > self.hands:
      over = softened((seconds - self.hands) / self.handing)
      if self.returns < math.inf:
        over *= 1.0 - softened((seconds - self.returns) / HANDING[1])
    if self.carryover is None:
      return over
    return self.carryover.handing(over, seconds)

  def chalkingAt(self, seconds: float) -> float:
    """The 'chalkingAt' method returns how far he is at chalking, nought to
    one: the hand goes up, turns the chalk, and down again; a decision ends
    it."""
    since = seconds - self.chalks - CHALK[0]
    share = softened(since / 0.5) * softened((CHALK[1] + 0.5 - since) / 0.5)
    share *= 1.0 - softened((seconds - self.told) / 0.4)
    if self.carryover is None:
      return share
    return self.carryover.chalking(share, seconds)

  def uprightFrom(self, seconds: float) -> float:
    """The 'uprightFrom' method returns when he is up from his stroke and
    free to do something else, asked at 'seconds'; asked while he is still
    at it, it raises."""
    first = 0.0 if self.carryover is None else self.carryover.up
    if self.dropped < math.inf:
      down, _ = self._goneDown(self.dropped)
      return max(seconds, first, self.dropped + down * self.rise)
    if self.told < math.inf:
      if self.shown is None:
        raise RuntimeError('he is at his stroke: it is struck, or it is '
                           'dropped, before he does anything else')
      return max(seconds, first, self.rises + self.rise)
    return max(seconds, first)

  def struckIn(self, seconds: float, ball: tuple, aim: tuple) -> float:
    """The 'struckIn' method returns in how many seconds, some tenths off,
    the tip would meet the ball, were he told at 'seconds' to strike the
    one at 'ball' along 'aim': getting up from his chair, his walk round
    the table, bending and feathering."""
    there = self._outTo((ball[0] - BEHIND * aim[0],
                         ball[2] - BEHIND * aim[2]), UPRIGHT)
    walk = WalkRoute(self.geometry, self.at.coastedAt(seconds),
                     self.at.yawAt(seconds), there, yawOf(aim),
                     max(seconds + NOTICED, self.free), True, self.pace)
    bends = max(walk.ends - 0.5 * OVERLAP, walk.begins)
    return bends + BEND + ADDRESSED - seconds

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PRIVATE METHODS  # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  Where he stands  # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _setsOff(self, ) -> tuple[float, float]:
    """Has him leave what he was at before, and returns when he goes, if he
    is up by then, and how fast: at once and briskly from his chair, at a
    walk if he is on his way to it, turning about in it; from the stroke
    before he takes his time."""
    if self.at.course.shareAt(0.0) > 0.0:
      up = self.at.course.rises(0.0)
      self.free = max(self.free, up - STEPPING)
      self.pace = FROM_CHAIR
    if isinstance(self.carryover.stance, TableTurn):
      return SETTLED, STROLLING
    return NOTICED, self.pace

  def _strolls(self, begins: float, pace: float) -> None:
    """Has him go to where he expects to play from, or stay where he is if
    that is near."""
    at = self.at
    place, yaw = at.coastedAt(0.0), at.yawAt(0.0)
    there, facing = self._expected(place)
    if math.dist(place, there) < 420.0:
      there, facing = place, yaw
    moves = at.speedAt(0.0) > 1.0  # stopping too he takes his steps
    walk = at.walks(0.0, there, facing, begins, True, pace)
    if self.carryover is not None:
      self.carryover.walks = walk.begins
    if moves or walk.long > 1.0:
      at.steps(0.0, begins, max(walk.ends, walk.begins + STEPPED),
               at.feetOf(there, facing), 'left')
    swings = at.footwork.swings
    self.chalks = max(swings[-1][2] if swings else 0.0, begins)

  def _expected(self, place: tuple) -> tuple:
    """Returns where he goes to think, (x, z), and the way he faces
    there: behind the cue ball for a plain shot at one of the others, the
    one he is nearer to, a step out from the rail."""
    situation = self.situation
    ball = situation.balls[situation.cueName]
    if self.aside:  # by the long rail he comes to first, beside his ball
      x = math.copysign(self.geometry.outerX + WAITING,
                        self.geometry.chair.x)
      return (x, ball[2]), yawOf((ball[0] - x, 0.0, 0.0))
    others = tuple(where for name, where in situation.balls.items()
                   if name != situation.cueName)
    found = []
    for other in others:
      aim = (other[0] - ball[0], 0.0, other[2] - ball[2])
      guess = ShotDecision(ball, situation.radius, aim, 3000.0, 0.2, 0.0,
                           2.5)
      there = StrokePosture.easiest(guess, self.geometry, others,
                                    situation.pins).standing()[0]
      there = self._outTo(there, WAITING)
      eye = situation.watcher
      room = (math.inf if eye is None
              else math.hypot(there[0] - eye[0], there[1] - eye[2]))
      walk = WalkRoute(self.geometry, place, 0.0, there, 0.0, 0.0, True)
      found.append((walk.long + (1e5 if room < EYE_ROOM else 0.0), there))
    if not found or min(found)[0] >= 1e5:
      return place, 0.0
    there = min(found)[1]
    return there, yawOf((ball[0] - there[0], 0.0, ball[2] - there[1]))

  def _outTo(self, place: tuple, least: float) -> tuple:
    """Returns 'place' moved straight out over the nearest rail until it
    is 'least' from it."""
    geometry = self.geometry
    x, z = place
    if geometry.outOf(x, z) >= least:
      return x, z
    if abs(x) - geometry.outerX > abs(z) - geometry.outerZ:
      return math.copysign(geometry.outerX + least, x), z
    return x, math.copysign(geometry.outerZ + least, z)

  def _awayFrom(self, place: tuple) -> tuple:
    """Returns where he steps back to: out from the rail, along it too if
    the player's eye is near."""
    eye = self.situation.watcher
    there = self._outTo(place, AWAY)
    off = there[0] - eye[0], there[1] - eye[2]
    apart = math.hypot(*off)
    if apart >= EYE_ROOM:
      return there
    along = (0.0, 1.0) if there[1] == place[1] else (1.0, 0.0)
    sign = math.copysign(1.0, off[0] * along[0] + off[1] * along[1])
    gone = math.sqrt(EYE_ROOM ** 2 - min(
      off[0] * along[1] + off[1] * along[0], EYE_ROOM) ** 2)
    gone -= abs(off[0] * along[0] + off[1] * along[1])
    return there[0] + sign * gone * along[0], \
        there[1] + sign * gone * along[1]

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  How he stands  # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _grippedAt(self, seconds: float) -> float:
    """Returns the same for the stroke of this turn alone."""
    if self.bends == math.inf:
      return 0.0
    if seconds > self.dropped:
      up = self.uprightFrom(self.dropped) - 0.3
      since = seconds - max(up, self.dropped)
      return self._grippedAt(self.dropped) * (
        1.0 - softened(since / 0.6))
    begins = max(self.told, self.bends - 0.80)
    span = min(max(self.bends - 0.10 - begins, 0.25), 0.45)
    if self.handed == 'left':  # and all the while it goes from hand to hand
      begins, span = max(self.told, self.free) + 0.02, LIFTING
    held = softened((seconds - begins) / span)
    if self.away < math.inf:
      held *= 1.0 - softened((seconds - self.away - 0.25) / 0.6)
    return held

  def _downAt(self, seconds: float) -> tuple[float, float]:
    """Returns how far down on the stick he is, nought to one, in even
    time, the parts of him ease it each in its own way; and how far the
    stick is, which is on its way before he bends and behind him as he
    gets up."""
    if seconds <= self.dropped:
      return self._goneDown(seconds)
    #  Called off, he turns back up from wherever he is.
    since = seconds - self.dropped
    down, ready = self._goneDown(self.dropped)
    on, share = self._goneDown(seconds), eased(since / STRAIGHTENED)
    if not ready:
      return 0.0, 0.0
    return (max(on[0] + share * (down - since / self.rise - on[0]), 0.0),
            max(on[1] + share * (ready - since / (self.rise + LEAD)
                                 - on[1]), 0.0))

  def _goneDown(self, seconds: float) -> tuple[float, float]:
    """Returns the same, no stroke called off."""
    if seconds <= self.bends - LEAD:
      return 0.0, 0.0
    if seconds <= self.rises:
      since = seconds - self.bends
      return (min(max(since / self.bend, 0.0), 1.0),
              min((since + LEAD) / (self.bend + LEAD), 1.0))
    since = seconds - self.rises
    return (max(1.0 - since / self.rise, 0.0),
            max(1.0 - since / (self.rise + LEAD), 0.0))

  def _beatAt(self, seconds: float) -> float:
    """Returns where in his feathering and his stroke he is, s from the
    strike; a stroke called off, the stick comes to a stand before that."""
    due = self.bends + self.bend + ADDRESSED
    if seconds <= self.dropped:
      return seconds - due
    stays = max(min(STAYED, 0.5 * (due - self.dropped)), 0.001)
    return self.dropped - due + stays * (
      1.0 - math.exp((self.dropped - seconds) / stays))

  def _bent(self, upright: Posture, down: float, ready: float,
            seconds: float) -> Posture:
    """Returns him 'down' of the way from 'upright' to the address, the
    stick 'ready' of its own."""
    drawn = (self.rhythm.drawnAt(self._beatAt(seconds))
             if seconds > self.bends + self.bend else NEAR)
    address = self.address.posture(drawn)
    if down >= 1.0:
      return address
    hold, reached = self.handed, eased((down - 0.12) / 0.79)
    bridging = 'left' if hold == 'right' else 'right'
    trunk, placed = eased((down - 0.06) / 0.94), eased((ready - 0.17) / 0.77)
    ways = self._broughtHere(address, seconds)
    shares = {hold: eased((ready - 0.05) / 0.85), bridging: reached}
    posture = upright.blended(ways, trunk, trunk, shares,
                              (address.tip, address.butt))
    posture.feet = upright.feet
    if self.address.laid > 0.0:  # up to the rail first, then onto it
      late = eased((down - 0.62) / 0.38)
      off, square = self.address.seated()
      posture.pelvis = plus(posture.pelvis, off, trunk * (1.0 - late))
      posture.hipway = swung(swung(upright.hipway, square, trunk),
                             ways.hipway, late)
      posture.feet = self.address.stoodOn(upright.feet, down, plus(
        posture.pelvis, posture.hipway, HIP if hold == 'right' else -HIP))
    #  Getting up he has stick and hand off the cloth at once.
    since = seconds - min(self.rises, self.dropped)
    hop = HOP * placed * softened(since / 0.24)
    held = self._swungStick(posture, upright, ways, ready, placed, hop)
    arm = posture.arms[hold]
    arm.hand = plus(held, self.address.offStick(), placed)
    self._acrossStick(
      arm, posture.butt, (upright.arms[hold].point, upright.butt),
      (ways.arms[hold].point, ways.butt), shares[hold],
      softened(6.0 * placed * (1.0 - placed)), less(arm.hand, plus(plus(
        posture.pelvis, posture.trunk, posture.long),
        posture.shoulders[hold], 1.0)))
    #  The bridge hand: up first, over the rail, and laid down from above.
    start, end = upright.arms[bridging].hand, ways.arms[bridging].hand
    top = max(start[1], end[1], self.geometry.table.top) + 120.0
    high = start[1] + eased(down / 0.46) * (top - start[1])
    high += eased((down - 0.44) / 0.56) * (end[1] - top)
    hand = posture.arms[bridging]
    #  Far over to his other side it goes round before him, not through him.
    right = posture.hipway if hold == 'right' else less(
      (0.0, 0.0, 0.0), posture.hipway)
    round_ = softened((dot(less(end, start), right) - ACROSS) / ACROSS)
    round_ *= 4.0 * reached * (1.0 - reached) * AROUND
    hand.hand = (hand.hand[0] + round_ * posture.hipway[2], high + hop,
                 hand.hand[2] - round_ * posture.hipway[0])
    return posture

  @staticmethod
  def _acrossStick(arm: ArmPosture, way: tuple, first: tuple, last: tuple,
                   share: float, held: float, reach: tuple) -> None:
    """Turns the fist of 'arm' square across the stick, now along 'way', as
    that swings, so that no wrist lies along it: 'share' of the way round
    the stick from how the fist sits on it at 'first' to how at 'last',
    each the way the fist points and the way of the stick, but some way
    towards where the arm comes from, 'reach' being the way from the
    shoulder to the fist. 'held', nought to one, is how much of it is
    done."""
    axis = cross(first[1], last[1])
    if held <= 0.0 or lengthOf(axis) < 0.05:
      return
    axis = unit(axis)
    ends = [math.atan2(dot(point, cross(stick, axis)), dot(point, axis))
            for point, stick in (first, last)]
    turn = (ends[1] - ends[0] + math.pi) % (2.0 * math.pi) - math.pi
    #  The wrist goes round it by below, where the elbow is, not over it.
    middle, half = swung(first[1], last[1], 0.5), ends[0] + 0.5 * turn
    high = axis[1] * math.cos(half) + cross(middle, axis)[1] * math.sin(half)
    if abs(turn) - BELOW * high > math.pi:
      turn -= math.copysign(2.0 * math.pi, turn)
    angle = ends[0] + share * turn
    straight = math.atan2(dot(reach, cross(way, axis)), dot(reach, axis))
    turn = (straight - angle + math.pi) % (2.0 * math.pi) - math.pi
    angle += STRAIGHTER * held * turn * (1.0 - (turn / math.pi) ** 4)
    square = plus(plus((0.0, 0.0, 0.0), axis, math.cos(angle)),
                  cross(way, axis), math.sin(angle))
    arm.point = swung(arm.point, unit(square), held)

  def _broughtHere(self, address: Posture, seconds: float) -> Posture:
    """Returns the address as if it were where he is by now and the way he
    faces: still coming, and turning, he bends there."""
    yaw, about = self.settled
    if seconds >= self.strike:
      return address
    angle, there = self.at.yawAt(seconds) - yaw, self.at.placeAt(seconds)
    if abs(angle) < 1e-5 and math.dist(there, about) < 1e-3:
      return address
    return address.turned(angle, about, there)

  def _swungStick(self, posture: Posture, upright: Posture, ways: Posture,
                  ready: float, placed: float, hop: float) -> tuple:
    """Lays the stick of 'posture', 'ready' of the way from how he carries
    it to the address, 'hop' mm lifted, and returns the place of the fist
    on it. The fist slides to where it will hold, going round his side,
    and the stick swings level, later and slower one that is to be
    raised."""
    first = upright.arms[self.handed].hand
    last = plus(ways.arms[self.handed].hand, self.address.offStick(), -1.0)
    start = lengthOf(less(first, upright.tip))
    gone = start + eased(ready / 0.6) * (self.address.grip - start)
    steep = self.address.raised
    way = swung(upright.butt, ways.butt,
                eased((ready - 0.02 - 0.06 * steep) / (0.64 + 0.18 * steep)))
    held = mixed(first, last, placed)
    if last[1] > first[1]:  # up early and down late
      held = (held[0], first[1] + eased(ready / 0.6) * (last[1] - first[1]),
              held[2])
    swell = 4.0 * placed * (1.0 - placed)
    held = plus(plus(held, way, 38.0 * swell), upright.hipway, swell * (
      ROUND if self.handed == 'right' else -ROUND))
    held = self._clearOf(plus(held, UP, hop), way, gone,
                         2.0 * (1.0 - placed))
    posture.tip, posture.butt = plus(held, way, -gone), way
    return held

  def _clearOf(self, held: tuple, way: tuple, gone: float,
               air: float) -> tuple:
    """Returns where the fist, 'gone' from the tip of a stick along 'way',
    is to be so that no part of the stick is in cloth or wood, but 'air'
    from it: lifted a little over them or, where the butt would hang in
    the rail, moved out from it."""
    geometry, top, lifted = self.geometry, self.geometry.table.top, 0.0
    for k in range(38):
      along = min(8.0 + 39.0 * k, STICK_LONG)
      x, y, z = plus(held, way, along - gone)
      if y > top + 20.0:
        continue
      out = geometry.outOf(x, z)
      if out >= 60.0:
        continue
      lies = geometry.surfaceAt(x, z) if out < -45.0 else top
      need = lies + ShotDecision.radiusAt(along) + 0.6 + air - y
      if 0.0 < need < 170.0:
        share = softened((60.0 - out) / 60.0) * softened(
          (170.0 - need) / 100.0)
        lifted = max(lifted, share * need)
    butt = plus(held, way, STICK_LONG - gone)
    share = softened((top + 20.0 - butt[1] - 70.0) / 100.0)
    offX, offZ = pushedOut(geometry, butt[0], butt[2], 55.0)
    return held[0] + share * offX, held[1] + lifted, held[2] + share * offZ

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  What he looks at   # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _look(self, joints: dict, posture: Posture, seconds: float) -> None:
    """Turns the face: to the balls, down the stick at the address, after
    the cue ball when it is gone, as far as a neck turns."""
    head, down = joints['head'], self._downAt(seconds)[0]
    face = unit(less(self._pointAt(seconds), head))
    if down > 0.0:
      aimed = eased(min(down / 0.8, 1.0))
      if seconds > self.strike:
        aimed = 1.0 - softened((seconds - self.strike - 0.12) / 0.5)
      face = swung(face, self.address.posture(0.0).face, aimed) \
          if aimed < 1.0 else posture.face
    if down < 1.0 or seconds > self.strike:
      face = faceOf(joints, face)
    if self.carryover is not None:
      face = self.carryover.faced(face, seconds)
    joints['eyes'] = plus(head, face, 95.0)

  def _pointAt(self, seconds: float) -> tuple:
    """Returns the point he looks at when he is not at his stick."""
    point = self.balls.pointAt(seconds)
    if seconds <= self.told:
      return point
    ball = self.situation.balls[self.situation.cueName]
    point = mixed(point, ball, softened((seconds - self.told) / 0.5))
    if self.shown is not None and seconds > self.strike:
      point = self.shown(seconds).get(self.situation.cueName, ball)
    return point

  def _followRoom(self, seconds: float) -> float:
    """Returns how far the stick may go on past the ball without running
    into one: the cue ball stopped by another, or one coming back."""
    decision, follow = self.address.frame.decision, self.address.follow
    least = 0.2 * decision.backswing + 1.0
    while follow > least:
      rhythm = StrokeRhythm(decision.backswing, follow)
      if all(self._clearOfBalls(decision.tipAt(rhythm.drawnAt(since)),
                                self.shown(seconds + since))
             for since in (0.01 * k for k in range(1, 46))):
        return follow
      follow -= 8.0
    return max(follow, least)

  def _clearOfBalls(self, tip: tuple, balls: dict) -> bool:
    """Returns whether the front half of the stick, its tip at 'tip', is
    clear of all 'balls'."""
    decision = self.address.frame.decision
    for place in balls.values():
      off = less(place, tip)
      along = min(max(dot(off, decision.way), 0.0), 700.0)
      apart = lengthOf(plus(off, decision.way, -along))
      if apart < decision.radius + decision.radiusAt(along) + 1.0:
        return False
    return True

  def _comesAt(self, seconds: float) -> float:
    """Returns when the first ball comes to his bridge hand, his arm or
    his stick, within the two seconds anyone knows of; infinite if none
    does."""
    frame = self.address.frame
    clear = {}
    for k in range(4, 49):
      moment = seconds + k / 24.0
      for name, place in self.shown(moment).items():
        back, side, _ = frame.placeOf(place)
        near = -self.address.follow - 60.0 < back < 1500.0 \
            and -250.0 < side < 85.0
        if near and clear.get(name, name != self.situation.cueName):
          return moment
        if not near:
          clear[name] = True
    return math.inf
