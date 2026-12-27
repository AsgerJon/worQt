"""
TableTurn is the computer opponent's turn at the table, every joint of him
at any moment: by geometry alone, no search and no state kept from one
frame to the next. The interface is told at the head of the shared
'posture_check.py'.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math

from ._arm_posture import ArmPosture
from ._attention import Attention
from ._body_plan import ANKLE_UP, BodyPlan
from ._footwork import Footwork
from ._posture import HIP, STICK_LONG, Posture
from ._shot_decision import ShotDecision
from ._standing_figure import StandingFigure
from ._stroke_posture import StrokePosture
from ._stroke_rhythm import ADDRESSED, NEAR, StrokeRhythm
from ._table_room import pushedOut
from ._vectors import (UP, cross, dot, eased, less, lengthOf, mixed, plus,
                     softened, swung, unit)
from ._walk_route import STROLLING, WalkRoute

#  s and mm, ALL CHOICES.
BEND = 0.86  # from upright to down on the stick
RISE = 1.0  # and up again
LEAD = 0.30  # the stick is on its way this long before he bends
ROUND = 190.0  # the fist goes this far round his side
NOTICED = 0.06  # from the decision to his first move
OVERLAP = 0.46  # he begins to bend this long before the last foot is down
HOP = 62.0  # mm the stick is lifted at once as he gets up
HELD = 0.75  # he stays down this long after the strike, the balls allowing
STRAIGHTER = 0.9  # how far the wrist straightens as the stick swings by
SOONEST = 0.24  # and this long at the least
WATCHED = 2.6  # after the strike he steps back
MELTED = 0.62  # one walk goes over into another in this time
SETTLED = 0.7  # the last turn's posture into this one's
STROLL = 0.35  # before he goes to where he expects to stand
UPRIGHT = 230.0  # from the rails, upright beside them
WAITING = 330.0  # from the rails, where he thinks
AWAY = 690.0  # from the rails, where he ends
EYE_ROOM = 900.0  # he keeps from the player's eye
CHALK = (0.55, 1.75)  # after coming to a stand he chalks, from and to
HANDING = (0.90, 1.25)  # s the stick takes from hand to hand, as there is
LIFTING = 0.42  # and before that up by the butt, over the rail
FACED = 80.0  # degrees the face turns from the chest at most


class TableTurn:
  """
  TableTurn is one turn: he thinks, going to where he expects to play from,
  looks from ball to ball and chalks; walks round to the ball and bends
  down onto the line; feathers, draws, strikes and follows through; gets
  up, watches, and steps back.

  Everything is a function of the moment and of what was told: 'decided',
  'struck' and 'situation'. The times:

  - 'strolls', the walk before the decision, 'walks' the one after it,
    'leaves' the one at the end, each a 'WalkRoute'; one goes over into
    the next, so there is no jump when the decision comes in mid-stride;
  - 'bends', when he begins to go down; 'strike'; 'rises', when he begins
    to get up, sooner if a ball comes back at his hand.

  'handed' is 'right', or 'left' for a stroke the right hand does not
  reach and the left does: then the stick goes over into his left hand as
  he walks, all of the address is that of one right-handed in the mirror,
  and as he has stepped back it goes over to the right again.
  """

  def __init__(self, situation: object) -> None:
    """The '__init__' method takes the turn as it begins."""
    self.situation, self.geometry = situation, situation.geometry
    self.floor = situation.geometry.floor
    self.begun = (None if situation.before is None
                  else Posture.ofJoints(situation.before))
    self.figure = StandingFigure(self.geometry)
    self.address, self.rhythm, self.shown = None, None, None
    self.told = self.strike = self.bends = self.rises = math.inf
    self.hands = self.returns = math.inf
    self.handing = HANDING[1]
    #  s from upright to down on the stick, and up again, this time.
    self.bend, self.rise = BEND, RISE
    self.away, self.settled = math.inf, (0.0, (0.0, 0.0))
    place, yaw, feet = self._stood()
    names = [situation.cueName] + [name for name in situation.balls
                                   if name != situation.cueName]
    self.balls = Attention(tuple(situation.balls[name] for name in names))
    self.footwork = Footwork(self.geometry, feet)
    there, facing = self._expected(place)
    begins = STROLL if self.begun is None else SETTLED
    if math.dist(place, there) < 420.0:
      there, facing = place, yaw
    self.routes = [(-math.inf, WalkRoute(
      self.geometry, place, yaw, there, facing, begins, True,
      STROLLING))]
    walk = self.routes[0][1]
    if walk.long > 1.0:
      self.footwork.walked(begins, walk.ends, self._feetOf(there, facing),
                           self._whereAt, 'left')
    self.chalks = max(self.footwork.swings[-1][2]
                      if self.footwork.swings else 0.0, begins)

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

  def decided(self, seconds: float, decision: object) -> float:
    """The 'decided' method takes the stroke and returns the moment the
    tip will meet the ball."""
    situation = self.situation
    others = tuple(place for name, place in situation.balls.items()
                   if name != situation.cueName)
    address = StrokePosture.easiest(decision, self.geometry, others,
                                    situation.pins)
    self.told = seconds
    place, way = address.standing()
    place = self._outTo(place, UPRIGHT)
    begins = seconds + NOTICED
    here = self._coasted(seconds)
    yaw = self._yawAt(seconds)
    walk = WalkRoute(self.geometry, here, yaw, place, _yawOf(way), begins,
                     True)
    if walk.long > 1.0:  # walking the other way he must stop first
      begins += self._stopping(seconds, walk)
      walk = WalkRoute(self.geometry, here, yaw, place, _yawOf(way), begins,
                       True)
    self.routes.append((seconds, walk))
    feet = address.stands()
    hold = 'left' if address.frame.mirrored else 'right'
    #  The feet think again at once, also while he comes to a stop.
    down = self.footwork.walked(
      seconds + NOTICED, max(walk.ends + 0.1, begins + 0.72), feet,
      self._whereAt,
      'left' if hold == 'right' else 'right')
    #  By the rail he waits for the foot: a knee in the air bends into it.
    room = self.geometry.outOf(*address.hips())
    overlap = OVERLAP - 0.14 * softened((220.0 - room) / 90.0)
    self.bends = max(max(down, walk.ends - 0.1) - overlap, begins)
    if address.frame.mirrored:  # the other hand has the stick before then
      self.hands = seconds + 0.6 * LIFTING
      self.handing = min(max(self.bends - self.hands - 0.18, HANDING[0]),
                         HANDING[1])
      self.bends = max(self.bends, self.hands + self.handing + 0.18)
    more = (0.12 * address.strained + 0.20 * address.raised
            + (0.20 if address.laid > 0.0 else 0.0))
    self.bend, self.rise = BEND + more, RISE + more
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
    facing = _yawOf(unit((-there[0], 0.0, -0.4 * there[1])))
    walk = WalkRoute(self.geometry, place, self._yawAt(self.away), there,
                     facing, self.away, False, STROLLING)
    self.routes.append((self.away, walk))
    self.footwork.walked(self.away, max(walk.ends, self.away + 0.8),
                         self._feetOf(there, facing), self._whereAt, 'left')
    self.returns = self.away + 1.15

  def phaseAt(self, seconds: float) -> str:
    """The 'phaseAt' method returns the word for what he does."""
    if seconds < self.told:
      return 'thinking'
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
    posture = self._upright(seconds)
    down, ready = self._downAt(seconds)
    if ready > 0.0:
      posture = self._bent(posture, down, ready, seconds)
    if self.begun is not None and seconds < SETTLED:
      posture = self._goneOn(posture, softened(seconds / SETTLED))
    joints = posture.joints(self.geometry)
    self._look(joints, posture, down, seconds)
    return joints

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PRIVATE METHODS  # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  Where he stands  # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _stood(self, ) -> tuple:
    """Returns where he stands as the turn begins, the way he faces and
    his feet: as last drawn, or as the situation has it."""
    if self.begun is None:
      x, z, yaw = self.situation.stand
      yaw = math.radians(yaw)
      return (x, z), yaw, self._feetOf((x, z), yaw)
    feet = self.begun.feet
    right = self.begun.hipway
    middle = mixed(feet['left'][0], feet['right'][0], 0.5)
    return (middle[0], middle[2]), _yawOf((right[2], 0.0, -right[0])), feet

  def _feetOf(self, place: tuple, yaw: float) -> dict:
    """Returns the feet of one standing at ease at 'place'."""
    out, ahead = {}, _wayOf(yaw)
    for side, sign, turn in (('left', -1.0, 0.16), ('right', 1.0, -0.16)):
      across = 104.0 * sign
      out[side] = ((place[0] - across * ahead[2], self.floor + ANKLE_UP,
                    place[1] + across * ahead[0]), _wayOf(yaw + turn), 0.0)
    return out

  def _expected(self, place: tuple) -> tuple:
    """Returns where he goes to think, (x, z), and the way he faces
    there: behind the cue ball for a plain shot at one of the others, the
    one he is nearer to, a step out from the rail."""
    situation = self.situation
    ball = situation.balls[situation.cueName]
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
      room = math.hypot(there[0] - situation.watcher[0],
                        there[1] - situation.watcher[2])
      walk = WalkRoute(self.geometry, place, 0.0, there, 0.0, 0.0, True)
      found.append((walk.long + (1e5 if room < EYE_ROOM else 0.0), there))
    if not found or min(found)[0] >= 1e5:
      return place, 0.0
    there = min(found)[1]
    return there, _yawOf((ball[0] - there[0], 0.0, ball[2] - there[1]))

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

  def _coasted(self, seconds: float) -> tuple:
    """Returns where he would come to a stand if he stopped now."""
    one = self._placeAt(seconds)
    last = self._placeAt(seconds - 0.02)
    share = 0.5 * MELTED / 0.02
    return (one[0] + share * (one[0] - last[0]),
            one[1] + share * (one[1] - last[1]))

  def _stopping(self, seconds: float, walk: WalkRoute) -> float:
    """Returns how long he takes to stop before he can go the way of
    'walk', nought where he goes on as he went."""
    one, last = self._placeAt(seconds), self._placeAt(seconds - 0.02)
    wentX, wentZ = (one[0] - last[0]) / 0.02, (one[1] - last[1]) / 0.02
    start = walk.placeAt(walk.begins)
    on = walk.placeAt(walk.begins + 0.35)
    wayX, wayZ = on[0] - start[0], on[1] - start[1]
    against = -(wentX * wayX + wentZ * wayZ) / max(math.hypot(wayX, wayZ),
                                                   1.0)
    return 0.34 * min(max(against, 0.0) / 1400.0, 1.0)

  def _placeAt(self, seconds: float) -> tuple[float, float]:
    """Returns where he stands, (x, z), one walk going over into the
    next."""
    x, z = self.routes[0][1].placeAt(seconds)
    for told, route in self.routes[1:]:
      if seconds < told:
        break
      share = eased((seconds - told) / MELTED)
      other = route.placeAt(seconds)
      x, z = x + share * (other[0] - x), z + share * (other[1] - z)
    return x, z

  def _yawAt(self, seconds: float) -> float:
    """Returns the way he faces, in radians, never jumping."""
    yaw = self.routes[0][1].yawAt(seconds)
    for told, route in self.routes[1:]:
      if seconds < told:
        break
      share = eased((seconds - told) / MELTED)
      yaw += share * (route.yawAt(seconds) - yaw)
    return yaw

  def _speedAt(self, seconds: float) -> float:
    """Returns how fast he walks."""
    one, other = self._placeAt(seconds - 0.03), self._placeAt(seconds + 0.03)
    return math.dist(one, other) / 0.06

  def _whereAt(self, seconds: float) -> tuple:
    """Returns his place, the way he faces and his speed."""
    return (self._placeAt(seconds), _wayOf(self._yawAt(seconds)),
            self._speedAt(seconds))

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  How he stands  # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _upright(self, seconds: float) -> Posture:
    """Returns him upright at that moment."""
    place, facing, speed = self._whereAt(seconds)
    #  The hips rise and fall more evenly than the steps would have them.
    high = sum(share * self._highAt(seconds + off)
               for off, share in ((-0.10, 0.12), (-0.05, 0.22), (0.0, 0.32),
                                  (0.05, 0.22), (0.10, 0.12)))
    return self.figure.posture(
      place, facing, speed, self.footwork.gaitAt(seconds),
      self.footwork.feetAt(seconds), high, seconds,
      self._carryingAt(seconds, speed), self._grippingAt(seconds),
      self._chalkingAt(seconds), self._handingAt(seconds))

  def _highAt(self, seconds: float) -> float:
    """Returns how high the hips would be at that one moment."""
    return self.figure.heightAt(*self._whereAt(seconds),
                                self.footwork.gaitAt(seconds),
                                self.footwork.feetAt(seconds))

  def _carryingAt(self, seconds: float, speed: float) -> float:
    """Returns how far the stick is off the floor, nought to one: while he
    walks, and from the decision on until he stands back at the end."""
    walking = softened((speed - 60.0) / 500.0)
    if seconds < self.told:
      return walking
    held = softened((self._speedAt(self.told) - 60.0) / 500.0)
    held += (1.0 - held) * softened((seconds - self.told) / 0.4)
    if self.away < math.inf:
      held *= 1.0 - softened((seconds - self.away - 0.9) / 0.6)
    return max(walking, held) if seconds > self.strike else held

  def _grippingAt(self, seconds: float) -> float:
    """Returns how far he has the stick up by the butt, nought to one: from
    a little before he goes down on it until he steps back."""
    if self.bends == math.inf:
      return 0.0
    begins = max(self.told, self.bends - 0.80)
    span = min(max(self.bends - 0.10 - begins, 0.25), 0.45)
    if self.handed == 'left':  # and all the while it goes from hand to hand
      begins, span = self.told + 0.02, LIFTING
    held = softened((seconds - begins) / span)
    if self.away < math.inf:
      held *= 1.0 - softened((seconds - self.away - 0.25) / 0.6)
    return held

  def _chalkingAt(self, seconds: float) -> float:
    """Returns how far he is at chalking, nought to one: the hand goes up,
    turns the chalk, and down again; a decision ends it."""
    since = seconds - self.chalks - CHALK[0]
    share = softened(since / 0.5) * softened((CHALK[1] + 0.5 - since) / 0.5)
    return share * (1.0 - softened((seconds - self.told) / 0.4))

  def _handingAt(self, seconds: float) -> float:
    """Returns how far the stick is gone over into the left hand, nought to
    one: for a stroke of the left hand, from the decision on, and back
    again as he has stepped back."""
    if self.handed == 'right' or seconds <= self.hands:
      return 0.0
    over = softened((seconds - self.hands) / self.handing)
    if self.returns < math.inf:
      over *= 1.0 - softened((seconds - self.returns) / HANDING[1])
    return over

  def _downAt(self, seconds: float) -> tuple[float, float]:
    """Returns how far down on the stick he is, nought to one, in even
    time, the parts of him ease it each in its own way; and how far the
    stick is, which is on its way before he bends and behind him as he
    gets up."""
    if seconds <= self.bends - LEAD:
      return 0.0, 0.0
    if seconds <= self.rises:
      since = seconds - self.bends
      return (min(max(since / self.bend, 0.0), 1.0),
              min((since + LEAD) / (self.bend + LEAD), 1.0))
    since = seconds - self.rises
    return (max(1.0 - since / self.rise, 0.0),
            max(1.0 - since / (self.rise + LEAD), 0.0))

  def _bent(self, upright: Posture, down: float, ready: float,
            seconds: float) -> Posture:
    """Returns him 'down' of the way from 'upright' to the address, the
    stick 'ready' of its own."""
    drawn = (self.rhythm.drawnAt(seconds - self.strike)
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
    hop = HOP * placed * softened((seconds - self.rises) / 0.24)
    held = self._swungStick(posture, upright, ways, ready, placed, hop)
    arm = posture.arms[hold]
    arm.hand = plus(held, UP, placed * self.address.pinched)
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
    hand.hand = (hand.hand[0], high + hop, hand.hand[2])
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
    angle, there = self._yawAt(seconds) - yaw, self._placeAt(seconds)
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
    last = plus(ways.arms[self.handed].hand, UP, -self.address.pinched)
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
    from it: lifted a
    little over them or, where the butt would hang in the rail, moved out
    from it."""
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

  def _goneOn(self, posture: Posture, share: float) -> Posture:
    """Returns the posture going on from the one last drawn."""
    first = self.begun
    start = lengthOf(less(first.arms['right'].hand, first.tip))
    end = lengthOf(less(posture.arms['right'].hand, posture.tip))
    out = first.blended(posture, share, share,
                        {'left': share, 'right': share},
                        (posture.tip, posture.butt))
    out.butt = swung(first.butt, posture.butt, share)
    off = mixed(less(first.arms['right'].hand,
                     plus(first.tip, first.butt, start)),
                less(posture.arms['right'].hand,
                     plus(posture.tip, posture.butt, end)), share)
    out.tip = plus(less(out.arms['right'].hand, off), out.butt,
                   -(start + share * (end - start)))
    return out

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  What he looks at   # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _look(self, joints: dict, posture: Posture, down: float,
            seconds: float) -> None:
    """Turns the face: to the balls, down the stick at the address, after
    the cue ball when it is gone, as far as a neck turns."""
    head = joints['head']
    if self.begun is not None and seconds <= 0.0:
      return
    point = self._pointAt(seconds)
    face = unit(less(point, head))
    if down > 0.0:
      aimed = eased(min(down / 0.8, 1.0))
      if seconds > self.strike:
        aimed = 1.0 - softened((seconds - self.strike - 0.12) / 0.5)
      face = swung(face, self.address.posture(0.0).face, aimed) \
          if aimed < 1.0 else posture.face
    up = unit(less(joints['neck'], joints['chest']))
    right = less(joints['rightShoulder'], joints['leftShoulder'])
    ahead = cross(up, unit(plus(right, up, -dot(right, up))))
    if down < 1.0 or seconds > self.strike:
      angle = math.degrees(math.acos(min(max(dot(face, ahead), -1.0), 1.0)))
      if angle > FACED:
        face = swung(ahead, face, FACED / angle)
    if self.begun is not None and seconds < SETTLED:
      face = swung(self.begun.face, face, softened(seconds / SETTLED))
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


def _wayOf(yaw: float) -> tuple:
  """Returns the way one faces turned 'yaw', radians."""
  return -math.sin(yaw), 0.0, -math.cos(yaw)


def _yawOf(way: tuple) -> float:
  """Returns how far one facing along 'way' is turned, radians."""
  return math.atan2(-way[0], -way[2])
