"""
StrokePosture is the person down on the stick: every joint of the address
for one stroke, by geometry alone.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math

from ._arm_posture import FORE, PALM, UPPER, ArmPosture, twistOf
from ._body_plan import ANKLE_UP, SKULL, SOLE, TOE_AHEAD
from ._bridge_hand import BridgeHand
from ._posture import HIP, NAPE, SHANK, THIGH, Posture, legLaid
from ._stroke_frame import StrokeFrame
from ._vectors import (dot, eased, less, lengthOf, mixed, plus, softened,
                     stepped, swung, unit)

#  EVERY NUMBER HERE IS A CHOICE, most of them read off the study of how
#  players stand; mm and degrees.
#
#  By the rise of the stick: where the fist holds it from the tip, how
#  steep the trunk is over level, and how high the head is over the neck.
GRIP = ((0.0, 1215.0), (10.0, 1100.0), (20.0, 940.0), (28.0, 850.0),
         (34.0, 840.0), (34.1, 980.0), (48.0, 930.0), (60.0, 850.0))
LEAN = ((0.0, 31.0), (10.0, 37.0), (20.0, 50.0), (28.0, 58.0),
         (34.0, 62.0), (34.1, 77.0), (60.0, 80.0))
#  A neck carries the head up from the shoulders, bent back over a level
#  trunk; it does not reach down and out. MEASURED on 'NeckBones'.
NOD = ((0.0, 100.0), (6.0, 122.0), (28.0, 118.0), (60.0, 150.0))
BEHIND = 262.0  # the shoulder of the grip ahead of the fist
TURNED = 25.0  # the trunk comes from this far left of the stick
TWIST = 15.0  # the shoulders are turned this much farther than the hips
SPINE = 485.0  # hips to neck of a back a little rounded, bent
PELVIS = 102.0  # the hips' height over the cloth, knees a little soft
NEARBY = 16.0  # and as much higher, knees straighter, close to the rail
ROOM = 110.0  # from the rail's edge to the hips' middle, touching nothing
BESIDE = 200.0  # hips' middle left of the stick, their width clear of it
LEFTMOST = 135.0  # and the neck no farther left for that
#  At the farthest reach: how level the trunk gets, how high the hips are,
#  up on the toes, how near the rail; and how far the neck goes back
#  along the stick, out to its left, to keep the hips off the table, and
#  how far the shoulder of the bridge arm is pushed forward.
FLAT, TIPTOE, CLOSE = 479.0, 164.0, 44.0
#  And beyond that: half lying on the rail, the hip of the hand that
#  strikes so far in over it, the leg on that side off the floor.
LAID, SEATED = 62.0, 172.0
SLID, SWAYED, PUSHED = 330.0, 183.0, 75.0
SQUARE = 23.0  # and the shoulders' line then, so far off square to the shot
GIRDLE = 172.0  # neck to shoulder
FIST = FORE + PALM  # elbow to the fist's middle, the wrist straight
HELD = (775.0, 1400.0)  # the fist is on the butt between these, at rest
FAR_BACK = 1385.0  # and he stands for one no farther back than here
#  How far from plumb the fist may be moved, back, 17 degrees, and ahead.
OFF, FORE_OFF = 105.0, 80.0
FISTED = 36.0  # how thick the fist is, 'BodyPlan's own
PINCHED = 11.9  # how far from the stick's middle its own is at the most
#  So far into the wood it may graze; and how far along the stick the hold
#  is moved, mm, for a fist deeper in it all through the swing.
GRAZED, WOODEN = 4.5, 200.0
#  Where the stick is, by the time it is there: shares of the backswing,
#  and below nought gone on past the ball.
SWING = (-1.0, -1.0, 0.1, 0.1, 0.4, 0.7, 1.0)
ARM = 554.0  # shoulder to wrist of the bridge arm, all but straight
#  How far from the tip the bridge is at the most, and the wrist from there.
FARTHEST, WRIST = 440.0, (112.0, -80.0, 10.0)
#  The feet from the hips, (right, ahead) of the way the trunk leans, and
#  how far out the toes turn: standing at ease, and at full stretch.
FEET = {'left': ((-135.0, 95.0), (-95.0, -265.0), -9.0),
        'right': ((235.0, 25.0), (165.0, -370.0), 18.0)}
STRAIGHT = 831.0  # hip to ankle of a leg held straight
LEGGED = (82.0, 56.0)  # how thick a thigh is, 'BodyPlan's own
CLEAR = 72.0  # a hip joint from the rail's edge, the thigh beside it
#  By the rise: how far the forearm leans out to the right of the stick,
#  in degrees. The higher the stick the more upright he stands, and no
#  shoulder has an elbow high up behind an upright back: it goes out to
#  the side, till it is beside him at the height of the hand.
ASIDE = ((24.9, 0.0), (25.0, 28.0), (34.0, 30.0), (34.1, 86.0),
         (90.0, 88.0))
STOOD = 34.05  # from that rise on he stands upright, and his elbow hangs
#  The trunk come so far, in degrees, from the left of the stick, that is by
#  his side: then the elbow may have to go this way, not up; and how far, in
#  radians, the upper arm may be twisted.
BESIDE_FROM, BACKWARDS, WRUNG = 70.0, (1.0, 0.0, 0.3), math.radians(109.0)
#  And from a rise of 20 on: how far ahead of the fist the neck is, how far
#  left of the stick, and how far side on to it he stands.
AHEAD = ((20.0, 369.0), (28.0, 400.0), (34.0, 410.0), (34.1, 100.0),
         (44.0, 145.0), (60.0, 150.0))
LEFTWARD = ((20.0, 117.0), (28.0, 100.0), (34.0, 90.0), (34.1, 220.0),
         (40.0, 226.0), (46.0, 248.0), (60.0, 256.0))
FACING = ((12.0, 25.0), (34.0, 32.0), (34.1, 65.0), (90.0, 68.0))


HANGING = math.radians(56.0)  # the toes of a foot off the floor hang so
_FLAT = math.atan2(ANKLE_UP - SOLE, TOE_AHEAD)
_SOLE = math.hypot(ANKLE_UP - SOLE, TOE_AHEAD)


class StrokePosture:
  """
  StrokePosture is the address at one stroke, built from the stick
  outwards, each rule a player's own:

  1. The stick lies where the stroke has it. The bridge is a hand's
     breadth and a half behind the ball, farther only for the backswing or
     to reach.
  2. The shoulder of the grip is over the stick, ahead of the fist by an
     upper arm; the neck is left of it and the trunk comes from behind and
     from the left, so that the hips are clear of the stick. The more the
     stick is raised, the more upright and side on he stands.
  3. The hips are outside the table. Where they would not be he goes to
     'edge', the rail that asks the least of him: turns the trunk towards
     it, then lies down lower, slides back along the stick and goes up on
     his toes, all by the one share 'strained'. Beyond that he lies on the
     rail with one hip, 'laid' mm in over it, and lifts the leg on that
     side, 'lifted'; the other foot stays on the floor.
  4. The fist holds the stick where the forearm hangs plumb from there,
     but not where it would strike the rail or a ball: he moves along.
  5. The head goes over the stick, whatever the trunk does.
  6. The feet stand either side of the way the trunk leans, outside the
     rails; a heel lifts where a leg is stretched.

  'cost' is how much is asked of him: nought standing at ease, up to one
  at full stretch, two and more where he cannot reach. 'posture' returns the
  'Posture', the stick drawn back as far as asked.
  """

  __slots__ = ('frame', 'edge', 'lying', 'cost', 'strained', 'short',
               'laid', 'lifted', 'hung', 'square',
               'raised', 'turned', 'facing', 'lean', 'pelvis', 'neck',
               'shoulders', 'nape', 'face', 'hand', 'grip', 'forearm',
               'pole', 'elbowOut', 'feet', 'pinched', 'follow')

  def __init__(self, frame: StrokeFrame, edge: tuple | None,
               lying: tuple) -> None:
    """The '__init__' method places the trunk for 'edge', or freely; the
    rest waits for 'finished', since most are never taken. 'lying' is what
    lies on the table, (back, side, radius, high) each."""
    self.frame, self.edge, self.lying = frame, edge, lying
    self.cost = self.strained = self.laid = 0.0
    self.lifted = self.hung = None
    self.follow = self._followed()
    self.raised = min(max((frame.rise - 12.0) / 22.0, 0.0), 1.0)
    self._trunk()

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  CONSTRUCTORS   # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  @classmethod
  def easiest(cls, decision: object, geometry: object, balls: tuple,
              pins: tuple) -> StrokePosture:
    """The 'easiest' method returns the address that asks the least of
    him, at one of the four rails; with the stick in the left hand only
    where the right cannot get there and the left can. 'balls' are the
    middles of the balls not struck, 'pins' the feet of the pins."""
    found = []
    for mirrored in (False, True):
      frame = StrokeFrame(decision, geometry, mirrored)
      lying = tuple((*frame.placeOf(ball)[:2], decision.radius,
                     2.0 * decision.radius) for ball in balls)
      lying += tuple((*frame.placeOf(pin)[:2], 10.0, 120.0) for pin in pins)
      best = cls(frame, None, lying)
      if frame.outside(best.pelvis[0], best.pelvis[1]) < ROOM - 0.1:
        best = min((cls(frame, edge, lying) for edge in frame.edges),
                   key=lambda one: one.cost)
      if best.cost < 2.0 and best.laid <= 0.0 and not mirrored:
        return best.finished()
      found.append(best)
    right, left = found
    return (left if left.cost + 0.4 < right.cost else right).finished()

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PUBLIC METHODS   # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def finished(self, ) -> StrokePosture:
    """The 'finished' method returns this address with shoulders, head,
    hands and feet laid."""
    self._turnHips()
    self._shoulders()
    self._reachOut()
    self._fist()
    self._head()
    self._bridge()
    self._feet()
    self._elbowBack()
    return self

  def posture(self, drawn: float) -> Posture:
    """The 'posture' method returns the posture with the stick drawn back
    'drawn' mm; only the stick and the arm that moves it differ."""
    frame = self.frame
    place, way = frame.scenePlace, frame.sceneWay
    hold, bridging = (('left', 'right') if frame.mirrored
                      else ('right', 'left'))
    trunk = less(self.neck, self.pelvis)
    right = self._ways(self.facing)[1]
    sign = -1.0 if frame.mirrored else 1.0
    knuckles = self.hand.hand
    fist = plus(frame.stickAt(self.grip + drawn), self.pinched, 1.0)
    arms = {
      hold: ArmPosture(place(fist), way(plus((0.0, 0.0, 0.0), self.forearm,
                                             -1.0)), way(self.pole),
                       tuple(way(tip) for tip in self._closed())),
      bridging: ArmPosture(place(knuckles), way(self.hand.point),
                           way(self.elbowOut),
                           tuple(way(less(tip, knuckles))
                                 for tip in self.hand.fingers))}
    return Posture(
      place(self.pelvis), way(unit(trunk)), lengthOf(trunk),
      way((0.3, 0.0, 1.0)), way((sign * right[0], sign * right[1], 0.0)),
      {hold: way(self.shoulders['right']),
       bridging: way(self.shoulders['left'])},
      way(self.nape), way(self.face), arms,
      self.stoodOn(self.stands(), 1.0, self.hung),
      STRAIGHT + 3.4 * self.strained,
      place(frame.stickAt(drawn)), way((frame.cosine, 0.0, frame.sine)),
      way(less(self.hand.bridge, knuckles)),
      1.0 if frame.mirrored else 0.0)

  def offStick(self, ) -> tuple:
    """The 'offStick' method returns the way from the stick's middle to the
    fist's, in the scene."""
    return self.frame.sceneWay(self.pinched)

  def hips(self, ) -> tuple[float, float]:
    """The 'hips' method returns where the hips are, (x, z)."""
    x, _, z = self.frame.scenePlace(self.pelvis)
    return x, z

  def stands(self, ) -> dict:
    """The 'stands' method returns the feet, by side, (place, way,
    lift)."""
    if self.frame.mirrored:
      return {'left': self.feet['right'], 'right': self.feet['left']}
    return dict(self.feet)

  def stoodOn(self, feet: dict, down: float, hip: tuple) -> dict:
    """The 'stoodOn' method returns 'feet' as they are 'down' of the way
    to the address, nought to one: the leg to be lifted swings up and out
    behind him, all but straight, about 'hip'."""
    if self.lifted is None or down <= 0.5:
      return feet
    side = 'left' if self.frame.mirrored else 'right'
    place, way, lift = feet[side]
    there, last, high = self.lifted
    share = eased((down - 0.52) / 0.46)
    first, final = less(place, hip), less(there, self.hung)
    one, other = lengthOf(first), lengthOf(final)
    foot = plus(hip, swung(unit(first), unit(final), share),
                one + share * (other - one))
    hop = 30.0 * softened((down - 0.52) / 0.08) * (1.0 - share)
    return {**feet, side: ((foot[0], foot[1] + hop, foot[2]),
                           swung(way, last, share),
                           lift + share * (high - lift))}

  def seated(self, ) -> tuple:
    """The 'seated' method returns how far, a way in the scene, the hips are
    still out from the rail before the one is laid on it, and the way from
    the left hip to the right there."""
    if self.laid <= 0.0:
      raise ValueError('he lies on no rail')
    side = self._ways(self.square)[1]
    sign = -1.0 if self.frame.mirrored else 1.0
    return (self.frame.sceneWay((self.laid * self.edge[0],
                                 self.laid * self.edge[1], 0.0)),
            self.frame.sceneWay((sign * side[0], sign * side[1], 0.0)))

  def standing(self, ) -> tuple:
    """The 'standing' method returns where he stands before he bends down,
    (x, z), between his feet, and the way he faces."""
    left, right = self.feet['left'][0], self.feet['right'][0]
    ahead = self._ways(self.facing)[0]
    return (0.5 * (left[0] + right[0]), 0.5 * (left[2] + right[2])), \
        self.frame.sceneWay((ahead[0], ahead[1], 0.0))

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PRIVATE METHODS  # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _followed(self, ) -> float:
    """Returns how far the stick goes on past the ball: farther the harder
    the stroke, but not into the cloth, nor where the cue ball may stop at
    a ball close ahead."""
    frame = self.frame
    far = 0.55 * frame.decision.backswing + 30.0
    far = min(far, (frame.tipHigh - 9.0) / max(frame.sine, 1e-3))
    for back, side, radius, _ in self.lying:
      if back < 0.0 and abs(side) < 2.0 * radius:
        reach = math.sqrt(max(4.0 * radius * radius - side * side, 0.0))
        far = min(far, -back - reach - radius)
    for edge in frame.edges:  # or come back off a cushion close ahead
      if edge[0] < -0.2:
        far = min(far, (edge[2] - 180.0) / -edge[0] - 75.0)
    return max(far, 0.2 * frame.decision.backswing + 1.0)

  @staticmethod
  def _ways(degrees: float) -> tuple:
    """Returns the ways ahead and to the right, (back, side), of one
    turned so many degrees to the right of the shot."""
    cosine = math.cos(math.radians(degrees))
    sine = math.sin(math.radians(degrees))
    return (-cosine, sine), (sine, cosine)

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  The trunk: rules 2 and 3   # # # # # # # # # # # # # # # # # # # # # #

  def _trunk(self, ) -> None:
    """Places neck and hips."""
    frame, rise = self.frame, self.frame.rise
    lean = math.radians(stepped(rise, LEAN))
    level, high = SPINE * math.cos(lean), PELVIS + SPINE * math.sin(lean)
    fist = self._freeGrip(stepped(rise, GRIP), 1060.0 if rise < 12.0
                          else HELD[0], FAR_BACK) * frame.cosine
    neck = (fist - BEHIND - 85.0 - 60.0 * self.raised,
            -95.0 - 60.0 * self.raised)
    if rise > 20.0:
      neck = fist - stepped(rise, AHEAD), -stepped(rise, LEFTWARD)
    turned, near, over = TURNED, ROOM, 0.0
    self.short = 0.0
    if self.edge is not None:
      out = self.edge[:2]
      need = frame.depthOf(self.edge, *neck) + ROOM
      slid, swayed = SLID * max(out[0], 0.0), SWAYED * max(-out[1], 0.0)
      gain = FLAT - level + ROOM - CLOSE + slid * out[0] - swayed * out[1]
      share = max(need - level, 0.0) / gain
      self.strained = min(share, 1.0)
      over = max(share - 1.0, 0.0) * gain
      neck = (neck[0] + self.strained * slid,
              neck[1] - self.strained * swayed)
      self.laid = min(over, LAID)
      near = ROOM + self.strained * (CLOSE - ROOM) - self.laid
      over -= self.laid
      #  Out of reach: he stays where he is, and short of the stick.
      self.short = over
      neck = neck[0] + over * out[0], neck[1] + over * out[1]
      need = frame.depthOf(self.edge, *neck) + near
      level = min(max(level, need), FLAT)
      turned = self._turnedTo(out, min(need / level, 1.0))
    self._stood(neck, turned, level)
    self.cost = self.strained + abs(self.turned - TURNED) / 130.0
    self.cost += 0.5 * self.laid / LAID
    if over > 0.0 or not -8.0 < self.turned < 102.0:
      self.cost += 2.0 + over / 60.0

  def _turnedTo(self, out: tuple, most: float) -> float:
    """Returns how far left of the stick, in degrees, the trunk comes
    from, nearest to 'TURNED', so that the hips are outside the edge whose
    way out is 'out': the way back from the neck may part from it by the
    angle whose cosine is 'most' and no more."""
    middle = math.degrees(math.atan2(-out[1], out[0]))
    part = math.degrees(math.acos(max(most, -1.0)))
    return min(max(TURNED, middle - part), middle + part)

  def _stood(self, neck: tuple, turned: float, level: float) -> None:
    """Lays the hips 'level' mm from under the neck, on the way 'turned'
    degrees left of straight back, and clear of the stick: where they are
    not, he stands farther to the left."""
    frame, self.turned = self.frame, turned
    ahead = self._ways(turned)[0]
    back, side = neck[0] - level * ahead[0], neck[1] - level * ahead[1]
    butt = 1450.0 * frame.cosine + 140.0 + 115.0
    if side > -BESIDE and back < butt:
      off, side, fall = -BESIDE - side, -BESIDE, 0.0
      if self.edge is not None and self.edge[1] > 0.0:
        #  Left is over the table here: farther back as well.
        fall = -off * self.edge[1] / max(self.edge[0], 0.2)
        back += fall
      moved = min(neck[1], max(neck[1] + off, -LEFTMOST))
      across = side - moved
      neck = (back - math.sqrt(max(level * level - across * across, 1.0)),
              moved)
    near = min(max((190.0 - frame.outside(back, side)) / 75.0, 0.0), 1.0)
    up = PELVIS + max(near, 0.6 * self.raised) * NEARBY
    up += self.strained * (TIPTOE - up)
    up += min(self.laid / 40.0, 1.0) * (SEATED - up)
    rise = math.sqrt(max(SPINE * SPINE - level * level, 0.0))
    self.pelvis = (back, side, up)
    self.neck = self._over((neck[0], neck[1], up + rise))
    self.lean = math.degrees(math.atan2(self.neck[2] - up, level))

  def _over(self, neck: tuple) -> tuple:
    """Returns the neck lifted, if need be, for the chest to clear what
    lies under it."""
    lifted = 0.0
    for back, side, radius, high in self.lying:
      #  How near it is to the line from the hips to the neck, from above.
      way = neck[0] - self.pelvis[0], neck[1] - self.pelvis[1]
      long = math.hypot(*way)
      off = back - self.pelvis[0], side - self.pelvis[1]
      share = (off[0] * way[0] + off[1] * way[1]) / (long * long)
      if not 0.0 < share < 1.25:
        continue
      share = min(share, 1.0)
      apart = math.hypot(off[0] - share * way[0], off[1] - share * way[1])
      thick = 125.0 - 45.0 * max(share - 0.55, 0.0) / 0.45
      if apart < thick + radius:
        clear = high + math.sqrt(max(thick * thick - max(
          apart - radius, 0.0) ** 2, 0.0)) + 12.0
        there = self.pelvis[2] + share * (neck[2] - self.pelvis[2]) + 25.0
        lifted = max(lifted, (clear - there) / max(share, 0.4))
    return neck[0], neck[1], neck[2] + lifted

  def _turnHips(self, ) -> None:
    """Turns the hips and the feet: the way the trunk leans; side on to a
    raised stick; but along the rail as far as they are close to it."""
    facing = max(self.turned, stepped(self.frame.rise, FACING))
    frame = self.frame
    edge = min(frame.edges, key=lambda one: frame.depthOf(
      one, *self.pelvis[:2]))
    room = -frame.depthOf(edge, *self.pelvis[:2])
    middle = math.degrees(math.atan2(-edge[1], edge[0]))
    if room < CLEAR + HIP and -90.0 < middle < 120.0:
      part = math.degrees(math.asin(max(room - CLEAR, 0.0) / HIP))
      facing = min(max(facing, middle - part), middle + part)
    self.square = facing
    if self.laid > 0.0:  # the one hip in, the other stays outside
      facing = middle - math.degrees(math.asin(
        min(max(CLOSE - room, 0.0) / HIP, 1.0)))
    self.facing = facing

  def _shoulders(self, ) -> None:
    """Lays the shoulders square to the spine, turned so that the left is
    forward and low and the right one back over the stick; reaching, the
    left one is pushed forward."""
    trunk = unit(less(self.neck, self.pelvis))
    turned = min(max(self.facing, self.turned if self.laid else -180.0)
                 + TWIST, 74.0)
    slid = self.strained * (max(self.edge[0], 0.0) if self.edge else 0.0)
    right = self._ways(turned + slid * (SQUARE - turned))[1]
    roll = stepped(self.turned, ((25.0, 0.36), (70.0, 0.0), (95.0, -0.15)))
    roll *= 1.0 - 0.6 * self.raised
    way = (right[0], right[1], roll)
    way = unit(plus(way, trunk, -dot(way, trunk)))
    left = plus((-PUSHED * self.strained, 0.0, 0.0), way, -GIRDLE)
    if lengthOf(left) > 226.0:
      left = plus((0.0, 0.0, 0.0), unit(left), 226.0)
    #  The other one is pushed too, forward or, leaning over from the side,
    #  towards the stick.
    beside = min(2.0 * self.strained, 1.0) * max(
      math.sin(math.radians(self.turned)), 0.0)
    right = plus((-PUSHED * slid, 0.8 * PUSHED * beside, 0.0), way, GIRDLE)
    if lengthOf(right) > 226.0:
      right = plus((0.0, 0.0, 0.0), unit(right), 226.0)
    wide = lengthOf(less(right, left))
    if wide > 398.0:  # as wide as a pair of shoulders gets
      right = mixed(left, right, 398.0 / wide)
    self.shoulders = {'right': right, 'left': left}

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  The fist: rule 4   # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _reachOut(self, ) -> None:
    """Moves him towards the ball, as far as the rail lets his hips, where
    the arm of the bridge hand is short of the farthest that hand lies
    behind the ball."""
    frame, room = self.frame, self.frame.outside(*self.pelvis[:2]) - CLOSE
    wrist = plus(frame.stickAt(FARTHEST), WRIST, 1.0)
    short = lengthOf(less(wrist, plus(self.neck, self.shoulders['left'],
                                      1.0))) - ARM
    if self.strained and min(short, room) > 0.0:
      self.pelvis = plus(self.pelvis, (1.0, 0.0, 0.0), -min(short, room))
      self.neck = plus(self.neck, (1.0, 0.0, 0.0), -min(short, room))

  def _fist(self, ) -> None:
    """Puts the fist on the butt where the forearm hangs plumb from an
    elbow an upper arm behind the shoulder, a square equation; where the
    rail or a ball is in its way he holds nearer or farther, and moves
    along himself for what the forearm would hang too far from plumb."""
    frame, rise, raised = self.frame, self.frame.rise, self.raised
    way = (frame.cosine, 0.0, frame.sine)
    #  Plumb; square to a raised stick, and out to the side of it.
    square = unit(plus((0.0, 0.0, 1.0), way, -way[2]))
    square = unit(mixed((0.0, 0.0, 1.0), square, raised))
    aside = math.radians(stepped(rise, ASIDE))
    self.forearm = unit(plus((0.0, math.sin(aside), 0.0), square,
                             math.cos(aside)))
    self.pole = (0.25 * (1.0 - raised) + 0.1 * raised,
                 0.12 + 1.6 * math.sin(aside), math.cos(aside))
    if rise > STOOD:  # his hand at the height of his shoulder, it hangs
      self.pole = plus((0.0, 0.2, 0.0), square, -1.0)
    start = less(plus(frame.stickAt(0.0), self.forearm, FIST),
                 plus(self.neck, self.shoulders['right'], 1.0))
    half = dot(start, way)
    under = half * half - dot(start, start) + UPPER * UPPER
    plumb = -half + math.sqrt(max(under, 0.0))
    usual = stepped(rise, GRIP)
    if raised > 0.6:  # near where a raised stick is held
      plumb = min(max(plumb, usual - 60.0), usual + 70.0)
    wish = min(max(plumb, HELD[0]), HELD[1])
    #  Forward he can move only while the hips stay off the table.
    room = max(frame.outside(*self.pelvis[:2]) - ROOM, 0.0)
    ahead = FORE_OFF + (room if self.edge is None else 0.0)
    #  Back as far as the bridge hand still gets there.
    spare = 160.0 * max(1.0 - 2.0 * self.strained, 0.0)
    self.grip = self._freeGrip(wish, min(max(plumb - ahead, HELD[0]), wish),
                               min(wish + OFF + spare, HELD[1]))
    off = self.grip - plumb
    if abs(off) > OFF and raised < 0.6:
      moved = min(off - math.copysign(OFF, off), spare)
      moved = max(moved, -max(frame.outside(*self.pelvis[:2]) - (
        CLOSE if self.strained else ROOM), 0.0))
      self.pelvis = plus(self.pelvis, (1.0, 0.0, 0.0), moved)
      self.neck = plus(self.neck, (1.0, 0.0, 0.0), moved)
    self.pinched = self._pinch()

  def _elbowBack(self, ) -> None:
    """Has the elbow of the arm with the stick, reaching far out to his
    side, go back instead of up, by as little of the way as the shoulder
    asks for."""
    if self.turned < BESIDE_FROM or self.raised >= 1.0:
      return
    hold = 'left' if self.frame.mirrored else 'right'
    draw, first = self.frame.decision.backswing, self.pole
    for tenth in range(11):
      self.pole = mixed(first, BACKWARDS, 0.1 * tenth)
      if all(twistOf(self.posture(drawn).joints(self.frame.geometry), hold)
             < WRUNG for drawn in (-self.follow, 0.0, 0.5 * draw, draw)):
        return

  def _freeGrip(self, wish: float, least: float, most: float) -> float:
    """Returns where on the stick, nearest to 'wish', the fist goes
    through the whole swing without striking rail or ball; where there is
    no such place, where it is least in the wood for how far off that
    is."""
    draw, follow = self.frame.decision.backswing, self.follow + 3.0
    bands = []
    for back, side, radius, high in self.lying:
      if (abs(side) < radius + 46.0
          and self.frame.stickHighAt(back) - 38.0 < high):
        middle, wide = back / self.frame.cosine, radius + 44.0
        bands.append((middle - wide - draw, middle + wide + follow))

    def costOf(grip: float) -> float:
      """Returns how ill the fist goes at 'grip'."""
      barred = any(low < grip < high for low, high in bands)
      wood = 0.0
      for place in self._fistAt(grip, (0.0, 0.0, 0.0)):
        deep = FISTED - PINCHED - GRAZED - self.frame.gapAt(place)
        wood += 0.0 if deep <= 0.0 else 1.0 + 0.2 * deep
      return (abs(grip - wish) + (1e3 if barred else 0.0)
              + WOODEN * wood / len(SWING))

    if least <= wish <= most and not costOf(wish):
      return wish
    ends = [least, most] + [end for band in bands for end in band
                            if least <= end <= most]
    count = max(int((most - least) / 12.0), 1)
    ends += [least + (most - least) * k / count for k in range(1, count)]
    return min(ends, key=costOf)

  def _fistAt(self, grip: float, off: tuple) -> list:
    """Returns where the fist is, 'off' from the stick's middle at 'grip',
    through the swing: at 'SWING' of the way from the ball to all the way
    back, and gone on past the ball."""
    draw = self.frame.decision.backswing
    return [plus(self.frame.stickAt(grip + (
      share * draw if share >= 0.0 else -self.follow)), off, 1.0)
            for share in SWING]

  def _pinch(self, ) -> tuple:
    """Returns the way from the stick's middle to the fist's: over the wood
    he holds the stick from above with the fingertips, and close along a
    cushion from the other side, through all of the stroke."""
    off = (0.0, 0.0, 0.0)
    for _ in range(6):
      gap, place = min((self.frame.gapAt(one), one)
                       for one in self._fistAt(self.grip, off))
      if gap >= FISTED - 0.1:
        break
      #  The way out of the wood, square to the stick as good as.
      back, side, high = place
      ways = ((0.0, 1.0, 0.0), (0.0, 0.0, 1.0))
      out = [self.frame.gapAt(plus(place, way, 0.5)) - gap for way in ways]
      if math.hypot(*out) < 0.1:
        out = [0.0, 0.5]
      way = unit((0.0, *out))
      off = plus(off, way, FISTED - gap)
      if lengthOf(off) > PINCHED:
        off = plus((0.0, 0.0, 0.0), unit(off), PINCHED)
    return off

  def _closed(self, ) -> tuple:
    """Returns the fingertips of the fist, from its middle: closed round
    the stick, the thumb on the near side."""
    way = (self.frame.cosine, 0.0, self.frame.sine)
    down = self.forearm
    out = [plus(plus((0.0, -26.0, 0.0), way, -22.0), down, -20.0)]
    for spread in (-30.0, -10.0, 10.0, 30.0):
      out.append(plus(plus((0.0, -18.0, 0.0), way, spread), down, -30.0))
    return tuple(out)

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  The head: rule 5   # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _head(self, ) -> None:
    """Lays the head over the stick and turns the face down it, to the
    ball and what lies beyond."""
    frame, neck = self.frame, self.neck
    side = min(max(-5.0 - neck[1], -198.0), 198.0)
    high = stepped(frame.rise, NOD)
    ahead = math.sqrt(max(NAPE * NAPE - side * side - high * high, 900.0))
    #  No nearer the stick than the skull is thick.
    under = frame.stickHighAt(max(neck[0] - ahead, 0.0)) \
        + (SKULL[0] + 40.0) / frame.cosine
    high = max(high, under - neck[2])
    ahead = math.sqrt(max(NAPE * NAPE - side * side - high * high, 900.0))
    self.nape = unit((-ahead, side, high))
    head = plus(neck, self.nape, NAPE)
    beyond = stepped(frame.rise, ((0.0, 350.0), (30.0, 0.0)))
    face = unit(less((-28.0 - beyond, 0.0, 30.0), head))
    off = min(max(-(head[1] + 95.0 * face[1]) / 95.0, -0.3), 0.3)
    self.face = unit((face[0], face[1] + off, face[2]))

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  The bridge: rule 1   # # # # # # # # # # # # # # # # # # # # # # # # #

  def _bridge(self, ) -> None:
    """Puts the bridge hand down behind the ball: where it is wont to be
    if there is room, else a little nearer, farther or on its fingertips,
    the first that is clear."""
    shoulder = plus(self.neck, self.shoulders['left'], 1.0)
    least, along = self._bridgeAlong(shoulder)
    best = None
    for arched in (0.0, 45.0, 85.0):
      for wish in (along, along - 40.0, along + 45.0, along - 80.0,
                   along + 90.0, along + 140.0):
        if not least <= wish <= 445.0 + self.short:
          continue
        hand = BridgeHand(self.frame, wish, shoulder, arched, self.raised)
        elbow = self._elbowOf(shoulder, hand)
        deep = self._deepOf(shoulder, elbow, hand)
        if best is None or deep < best[0] - 0.5:
          best = deep, hand, elbow
        if deep <= 0.0:
          break
      if best[0] <= 0.0:
        break
    _, self.hand, elbow = best
    axis = unit(less(self.hand.wrist, shoulder))
    bow = less(elbow, shoulder)
    self.elbowOut = plus(bow, axis, -dot(bow, axis))

  def _bridgeAlong(self, shoulder: tuple) -> tuple[float, float]:
    """Returns the least and the usual way from the tip to the hand."""
    frame = self.frame
    least = frame.decision.backswing + (24.0 if frame.rise < 25.0 else 4.0)
    nose = frame.edgeBehind(180.0) / frame.cosine
    along = max(230.0, least)
    if nose < along + 110.0:  # the heel of the hand on the rail
      along = max(least, min(along, nose - 45.0), min(120.0, least + 20.0))
    if frame.rise > 12.0:  # no higher than a hand stands on its tips
      lies = max(frame.surfaceAt(along * frame.cosine, -40.0), 0.0)
      along = max(min(along, (lies + 104.0 - frame.tipHigh) / frame.sine),
                  least)
    #  As far as the arm reaches, and no farther.
    off = less(plus(frame.stickAt(0.0), WRIST, 1.0), shoulder)
    way = (frame.cosine, 0.0, frame.sine)
    half = dot(off, way)
    under = half * half - dot(off, off) + ARM * ARM
    if under > 0.0:
      along = max(along, min(-half - math.sqrt(under),
                             FARTHEST + self.short))
    return least, along

  def _elbowOf(self, shoulder: tuple, hand: BridgeHand) -> tuple:
    """Returns the elbow of the bridge arm: hanging, but no lower than the
    forearm clears cloth and wood; where hanging or level it does not, the
    elbow goes out and up."""
    frame, wrist = self.frame, hand.wrist
    axis = unit(less(wrist, shoulder))
    apart = min(lengthOf(less(wrist, shoulder)), UPPER + FORE - 0.05)
    along = (UPPER * UPPER - FORE * FORE + apart * apart) / (2.0 * apart)
    bow = math.sqrt(max(UPPER * UPPER - along * along, 0.0))
    middle = plus(shoulder, axis, along)
    down = unit(plus((0.0, 0.0, -1.0), axis, axis[2]))
    out = (axis[1] * down[2] - axis[2] * down[1],
           axis[2] * down[0] - axis[0] * down[2],
           axis[0] * down[1] - axis[1] * down[0])
    if out[1] > 0.0:
      out = (-out[0], -out[1], -out[2])
    least = -1e3
    for far, thick in ((60.0, 33.0), (100.0, 36.0), (150.0, 39.0),
                       (200.0, 42.0), (260.0, 46.0)):
      x = wrist[0] - far / FORE * (wrist[0] - middle[0])
      y = wrist[1] - far / FORE * (wrist[1] - middle[1])
      lies = frame.surfaceAt(x, y) + thick
      least = max(least, wrist[2] + (lies - wrist[2]) * FORE / far)
    for far, thick in ((50.0, 46.0), (110.0, 49.0), (170.0, 50.0)):
      share = far / UPPER
      x = middle[0] + share * (shoulder[0] - middle[0])
      y = middle[1] + share * (shoulder[1] - middle[1])
      lies = frame.surfaceAt(x, y) + thick
      least = max(least, (lies - share * shoulder[2]) / (1.0 - share))
    lean = 0.65  # as far down as it hangs of itself, the rest out
    if bow > 1.0 and down[2] < -0.05:
      lean = min(max((middle[2] - least) / (-down[2] * bow), -1.0), lean)
    #  Beside a cushion that is not enough: out and up till it is clear.
    best, clear = None, -math.inf
    while lean >= -1.0:
      side = math.sqrt(1.0 - lean * lean)
      elbow = plus(plus(middle, down, lean * bow), out, side * bow)
      room = min(frame.gapAt(mixed(elbow, end, share)) - thick - share * more
                 for end, thick, more in ((wrist, 41.0, -13.0),
                                          (shoulder, 42.0, 8.0))
                 for share in (0.0, 0.12, 0.25, 0.4, 0.6, 0.8))
      if room > clear + 0.5:
        best, clear = elbow, room
      if room >= -2.0:
        break
      lean -= 0.1
    return best

  def _deepOf(self, shoulder: tuple, elbow: tuple,
              hand: BridgeHand) -> float:
    """Returns how deep the bridge hand and its arm lie in a ball or a
    pin, below nought when clear of all, and a little where the arm does
    not reach."""
    deep = max(lengthOf(less(hand.wrist, shoulder)) - ARM - 8.0, 0.0)
    pieces = [(hand.wrist, hand.hand, 28.0, 20.0),
              (elbow, hand.wrist, 41.0, 28.0),
              (shoulder, elbow, 50.0, 42.0)]
    pieces += [(hand.hand, tip, 13.0, 9.0) for tip in hand.fingers]
    for share in (0.0, 0.2, 0.4, 0.6, 0.8, 1.0):  # the forearm, over wood
      x, y, z = mixed(elbow, hand.wrist, share)
      deep = max(deep, self.frame.surfaceAt(x, y) + 40.0 - 13.0 * share - z)
    for back, side, radius, high in self.lying:
      for start, end, thick, slim in pieces:
        for share in (0.0, 0.17, 0.33, 0.5, 0.67, 0.83, 1.0):
          x, y, z = mixed(start, end, share)
          wide = thick + share * (slim - thick) + 3.0
          if radius > 20.0:
            apart = math.dist((x, y, z), (back, side, radius)) - radius
          else:
            flat = math.hypot(x - back, y - side) - radius
            apart = math.hypot(max(flat, 0.0), max(z - high, 0.0)) \
                if z > high or flat > 0.0 else flat
          deep = max(deep, wide - apart)
    return deep

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  The feet: rule 6   # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _feet(self, ) -> None:
    """Stands the feet either side of the way he leans, the left one
    ahead, both outside the rails."""
    frame, share = self.frame, self.strained
    ahead, right = self._ways(self.facing)
    bent = math.cos(math.radians(self.lean)) / 0.85
    self.feet = {}
    for side, (ease, stretch, out) in FEET.items():
      across = ease[0] + share * (stretch[0] - ease[0])
      forth = ease[1] * bent + share * (stretch[1] - ease[1] * bent)
      back = self.pelvis[0] + across * right[0] + forth * ahead[0]
      beside = self.pelvis[1] + across * right[1] + forth * ahead[1]
      way = self._ways(self.facing + out)[0]
      hip = plus(self.pelvis, (right[0], right[1], 0.0),
                 math.copysign(HIP, across))
      back, beside = self._clear(back, beside, way, hip)
      place = frame.scenePlace((back, beside, 0.0))
      foot = ((place[0], frame.geometry.floor + ANKLE_UP, place[2]),
              frame.sceneWay((way[0], way[1], 0.0)), 0.0)
      self.feet[side] = self._steppedBack(foot, frame.scenePlace(hip),
                                          frame.sceneWay((*ahead, 0.0)))
    if self.laid > 0.0:
      self.lifted = self._legUp(ahead, right)

  def _steppedBack(self, foot: tuple, hip: tuple, ahead: tuple) -> tuple:
    """Returns 'foot' so much farther out from the rail that the leg from
    'hip' leans clear of its edge, up on the toes if it must be."""
    geometry, edge = self.frame.geometry, self._nearestEdge()
    out = self.frame.sceneWay((edge[0], edge[1], 0.0))
    best, least = foot, math.inf
    for far in range(0, 170, 10):
      moved = plus(foot[0], out, far), foot[1], foot[2]
      knee = legLaid(hip, moved, ahead, STRAIGHT + 3.4 * self.strained)[0]
      deep = 0.0
      for share in (0.25, 0.4, 0.55, 0.7, 0.85, 1.0):
        x, y, z = mixed(hip, knee, share)
        deep = max(deep, LEGGED[0] + share * (LEGGED[1] - LEGGED[0])
                   - geometry.gapOver(geometry.outOf(x, z), y))
      if deep + 0.02 * far < least:
        best, least = moved, deep + 0.02 * far
      if deep <= 0.0:
        break
    return best

  def _nearestEdge(self, ) -> tuple:
    """Returns the rail he leans over, or the one he is nearest to."""
    return self.edge or min(self.frame.edges, key=lambda one:
                            self.frame.depthOf(one, *self.pelvis[:2]))

  def _legUp(self, ahead: tuple, right: tuple) -> tuple:
    """Returns the foot of the leg off the floor, (place, way, lift):
    stretched out behind him, as low as it is clear of the rail, of the
    stick and of the other leg."""
    frame = self.frame
    hip = plus(self.pelvis, (right[0], right[1], 0.0), HIP)
    self.hung = frame.scenePlace(hip)
    other = plus(self.pelvis, (right[0], right[1], 0.0), -HIP)
    awayX, awayY = self.pelvis[0] - self.neck[0], \
        self.pelvis[1] - self.neck[1]
    size = max(math.hypot(awayX, awayY), 1e-6)
    awayX, awayY = awayX / size, awayY / size
    best, least = None, math.inf
    for turn in (0.0, 0.25, -0.25, 0.5, -0.5, 0.8, -0.8, 1.1):
      cosine, sine = math.cos(turn), math.sin(turn)
      out = (cosine * awayX - sine * awayY, sine * awayX + cosine * awayY)
      for drop in (60.0, 52.0, 44.0, 36.0, 28.0, 20.0):
        thigh, shank = math.radians(drop), math.radians(drop - 18.0)
        knee = plus(hip, (math.cos(thigh) * out[0], math.cos(thigh)
                          * out[1], -math.sin(thigh)), THIGH)
        ankle = plus(knee, (math.cos(shank) * out[0], math.cos(shank)
                            * out[1], -math.sin(shank)), SHANK)
        deep = 0.0
        for start, end, one, two in ((hip, knee, 82.0, 56.0),
                                     (knee, ankle, 54.0, 40.0)):
          for share in (0.1, 0.3, 0.5, 0.75, 1.0):
            x, y, z = mixed(start, end, share)
            thick = one + share * (two - one) + 5.0
            deep += max(thick - math.hypot(
              max(frame.outside(x, y), 0.0),
              max(z - frame.geometry.table.top, 0.0)), 0.0)
            along = min(max(x / frame.cosine, 700.0), 1580.0)
            deep += 0.5 * max(thick + 15.0 - math.dist(
              (x, y, z), frame.stickAt(along)), 0.0)
        for place in (knee, ankle):
          deep += max(150.0 - math.hypot(place[0] - other[0],
                                         place[1] - other[1]), 0.0)
        cost = deep + 14.0 * abs(turn) + 0.5 * (60.0 - drop)
        cost -= 20.0 * (right[0] * out[0] + right[1] * out[1])
        if cost < least:
          best, least = ankle, cost
    #  The foot hangs from the ankle, toes down, the way he faces.
    flat = _FLAT + HANGING
    toe = plus(best, (ahead[0], ahead[1], 0.0), _SOLE * math.cos(flat))
    place = plus(toe, (ahead[0], ahead[1], 0.0), -TOE_AHEAD)
    return (frame.scenePlace((place[0], place[1], best[2]
                              - _SOLE * math.sin(flat) + ANKLE_UP - SOLE)),
            frame.sceneWay((ahead[0], ahead[1], 0.0)), HANGING)

  def _clear(self, back: float, side: float, way: tuple,
             hip: tuple) -> tuple:
    """Returns the place of a foot moved straight out over the nearest
    rail until its toe and heel are clear of the table and, with the hip
    close to the rail, until the leg is straight: a bent knee would be in
    the wood."""
    frame = self.frame
    edge = self._nearestEdge()
    out = 0.0
    least = min(frame.outside(back + far * way[0], side + far * way[1])
                for far in (150.0, 0.0, -55.0))
    if least < 14.0:
      out = max(frame.depthOf(edge, back + far * way[0],
                              side + far * way[1])
                for far in (150.0, 0.0, -55.0)) + 14.0
    room = -frame.depthOf(edge, hip[0], hip[1])
    if room < 150.0:
      fall = hip[2] - (frame.geometry.floor + 95.0)
      along = ((back - hip[0]) * edge[1] - (side - hip[1]) * edge[0])
      apart = math.sqrt(max(STRAIGHT ** 2 - fall ** 2 - along ** 2, 0.0))
      there = -frame.depthOf(edge, back, side)
      out = max(out, room + apart - there)
    return back + out * edge[0], side + out * edge[1]
