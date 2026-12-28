"""
StandingFigure is the person upright: standing, breathing, chalking and
walking, the stick in the right hand.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math

from ._arm_posture import ArmPosture
from ._body_plan import ANKLE_UP
from ._posture import HIP, STICK_LONG, Posture
from ._table_room import pushedOut
from ._vectors import UP, dot, eased, less, mixed, plus, softened, unit

#  ALL CHOICES. mm over the floor of the hips, knees all but straight, what a
#  brisk walk takes off it; the breath, 14 a minute; the weight shifting
#  from foot to foot, mm either way and turns a second, two that never
#  meet; the arms swinging in the walk.
HIPS, SUNK = 925.0, 55.0
BREATH = 14.0 / 60.0
SHIFTS = ((13.0, 0.11), (8.0, 0.29))
SWING = 170.0
BRISK = 1600.0  # mm/s, where all of the walk is in it
#  In his own frame, (right, over the floor, ahead): the tip and the butt
#  of the stick as he stands, carries it, chalks it, and holds it up by
#  the butt, over the rails, before he goes down on it.
STOOD = ((248.0, 1452.0, 205.0), (268.0, 4.0, 225.0))
CARRIED = ((290.0, 1680.0, 195.0), (315.0, 235.0, 245.0))
CHALKED = ((95.0, 1449.0, 300.0), (285.0, 12.0, 260.0))
GRIPPED = ((285.0, 2335.0, 200.0), (300.0, 892.0, 240.0))
HOLD = (450.0, 700.0, 500.0, 1185.0)  # his fist from the tip, in that order
#  As the stick goes from hand to hand it comes round before him: so much
#  farther ahead half way, and the hand that takes it so far over the
#  other.
BULGE, OVER = 135.0, 125.0
HANDED = 1.25  # s it takes, nobody pressed for time
STICK_ROOM = 55.0  # from the rail's edge to the stick beside it
BODY_ROOM = 290.0  # from his own middle to the stick, then
REACH = 829.0  # hip to ankle of a leg in the walk at most
#  From where on a leg straightens ever less, standing and walking.
GIVING = (829.0, 800.0)


class StandingFigure:
  """
  StandingFigure makes the posture of one upright. 'posture' takes where
  he stands, (x, z), the way he faces, how fast he walks, his gait
  ('Footwork.gaitAt'), the feet, how high the hips are ('heightAt'), the
  moment, and how far he has the stick off the floor to carry it, how far
  he has it up by the butt, how far he is at chalking, and how far the
  stick is gone over from his right hand to his left, each nought to one.
  """

  __slots__ = ('floor', 'geometry')

  def __init__(self, geometry: object) -> None:
    """The '__init__' method takes the table and the floor under it."""
    self.floor, self.geometry = geometry.floor, geometry

  def posture(self, place: tuple, facing: tuple, speed: float, gait: tuple,
              feet: dict, high: float, seconds: float, carrying: float,
              gripping: float, chalking: float,
              handing: float) -> Posture:
    """The 'posture' method returns him upright, the hips 'high'."""
    right = (-facing[2], 0.0, facing[0])
    brisk = min(speed / BRISK, 1.0)
    ahead, carried = gait

    def at(across: float, up: float, forth: float) -> tuple:
      """Returns a place by him, still."""
      return (place[0] + across * right[0] + forth * facing[0],
              self.floor + up,
              place[1] + across * right[2] + forth * facing[2])

    def way(across: float, up: float, forth: float) -> tuple:
      """Returns a way told in his frame."""
      return (across * right[0] + forth * facing[0], up,
              across * right[2] + forth * facing[2])

    shift = (1.0 - brisk) * sum(far * math.sin(2.0 * math.pi * often
                                               * seconds)
                                for far, often in SHIFTS)
    breath = math.sin(2.0 * math.pi * BREATH * seconds)
    sway = shift + 17.0 * carried * brisk
    turn = 0.09 * ahead * brisk
    hipway = unit(way(math.cos(turn), 0.0, -math.sin(turn)))
    pelvis = at(sway, high - self.floor, -12.0)
    lean = 0.035 + 0.05 * brisk + 0.0035 * breath + 0.05 * chalking
    trunk = unit(way(-0.25 * sway / 490.0, 1.0, lean))
    back = unit(way(math.cos(1.2 * turn), 0.0, math.sin(1.2 * turn)))
    lifted = -12.0 + 2.5 * breath
    shoulders = {
      'left': plus(plus(way(0.0, lifted, 4.0), back, -172.0), facing, 0.0),
      'right': plus(way(0.0, lifted, 4.0), back, 172.0)}
    stick, hold = self._stick(carrying, gripping, chalking, handing, at)
    stick = self._besideTable(stick, place)
    arms = self._arms(stick, hold, ahead * brisk, chalking, handing, at,
                      way)
    nape = unit(way(0.0, 0.94, 0.30))
    return Posture(pelvis, trunk, 489.2, way(0.0, 0.0, -1.0), hipway,
                   shoulders, nape, facing, arms, feet,
                   GIVING[0] + brisk * (GIVING[1] - GIVING[0]), stick[0],
                   unit(less(stick[1], stick[0])), way(
                     18.0 - 36.0 * handing, -45.0, 10.0), handing)

  def heightAt(self, stood: tuple, ahead: tuple, speed: float, gait: tuple,
               feet: dict) -> float:
    """The 'heightAt' method returns how high the hips are: as high as
    they would be, or as both legs reach their feet, the foot behind him
    on its toe; evened out between the three."""
    brisk = min(speed / BRISK, 1.0)
    high = (self.floor + HIPS - SUNK * brisk * brisk
            + 13.0 * abs(gait[1]) * brisk)
    total = math.exp(-high / 6.0)
    hipway = (-ahead[2], 0.0, ahead[0])
    for side, sign in (('left', -HIP), ('right', HIP)):
      place, flat, _ = feet[side]
      offX = place[0] - stood[0] - sign * hipway[0]
      offZ = place[2] - stood[1] - sign * hipway[2]
      #  Behind him, as it points, its heel lifts, and the ankle comes up
      #  and on.
      lift = softened(-(offX * flat[0] + offZ * flat[2]) / 380.0)
      far = min(math.hypot(offX + 78.0 * lift * flat[0],
                           offZ + 78.0 * lift * flat[2]), 700.0)
      high = place[1] + 105.0 * lift + math.sqrt(REACH * REACH - far * far)
      #  A foot in the air need not be reached.
      high += 2.0 * (place[1] - self.floor - ANKLE_UP)
      total += math.exp(-high / 6.0)
    return -6.0 * math.log(total)

  @staticmethod
  def fistRound(stick: tuple, hold: float, way: object,
                near: float = 0.0) -> ArmPosture:
    """The 'fistRound' method returns the right arm that carries the
    'stick', (tip, butt), the fist round it 'hold' mm from the tip, 'way'
    turning a way told in his frame; 'near', nought to one, is how far
    before the middle of him that is: the elbow goes out to the side
    then."""
    down = unit(less(stick[1], stick[0]))
    fist = plus(stick[0], down, hold)
    fingers = [plus(way(-22.0, 0.0, 20.0), down, -22.0)]
    for spread in (-28.0, -9.0, 10.0, 28.0):
      fingers.append(plus(way(-16.0, 0.0, 28.0), down, spread))
    return ArmPosture(fist, unit(way(0.12 - 0.75 * near, 0.10, 1.0)),
                      way(0.45 + 1.0 * near, -0.5 - 0.3 * near,
                          -1.0 + 0.9 * near), tuple(fingers))

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PRIVATE METHODS  # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _besideTable(self, stick: tuple, place: tuple) -> tuple:
    """Returns the stick, (tip, butt), moved out from the rail where its
    lower end would be in the wood, and along the rail so far that it
    stays clear of his body at 'place'."""
    tip, butt = stick
    offX, offZ = pushedOut(self.geometry, butt[0], butt[2], STICK_ROOM)
    push = math.hypot(offX, offZ)
    if push < 1e-6:
      return stick
    under = softened((self.geometry.table.top + 60.0 - butt[1]) / 120.0)
    offX, offZ = under * offX, under * offZ  # held over the rail it stays
    push *= under
    if push < 1e-6:
      return stick
    outX, outZ = offX / push, offZ / push
    awayX, awayZ = butt[0] + offX - place[0], butt[2] + offZ - place[1]
    near = awayX * outX + awayZ * outZ
    aside = awayX * outZ - awayZ * outX
    #  To the side of him it is on, evenly as that changes.
    side = 2.0 * softened(0.5 + aside / 400.0) - 1.0
    there = side * math.sqrt(max(BODY_ROOM * BODY_ROOM - near * near, 0.0))
    if abs(there) > abs(aside):
      more = (there - aside) * softened(push / 60.0)
      offX, offZ = offX + more * outZ, offZ - more * outX
    return plus(tip, (offX, 0.0, offZ), 1.0), plus(butt, (offX, 0.0, offZ),
                                                   1.0)

  def _arms(self, stick: tuple, hold: float, ahead: float, chalking: float,
            handing: float, at: object, way: object) -> dict:
    """Returns both arms, by side: the one with the stick, the other free;
    while the stick goes over from the right hand to the left, 'handing' of
    the way, the left takes hold of it over the right, and then the right
    lets go."""
    if handing <= 0.0:
      return {'left': self._left(ahead, chalking, at, way),
              'right': self.fistRound(stick, hold, way, 0.6 * chalking)}
    middle, right = at(0.0, 0.0, 0.0), way(1.0, 0.0, 0.0)
    free = self._left(-ahead, 0.0, at, way).turnedOver(middle, right)
    free = self._overRail(free)
    if handing >= 1.0:
      held = self.fistRound(tuple(_over(end, middle, right)
                                  for end in stick), hold, way)
      return {'left': held.turnedOver(middle, right), 'right': free}
    near = 1.0 - abs(math.cos(math.pi * handing))
    taken = self.fistRound(
      tuple(_over(end, middle, right) for end in stick),
      hold - OVER * (1.0 - eased((handing - 0.6) / 0.4)), way,
      near).turnedOver(middle, right)
    takes = softened(handing / 0.48)
    lets = softened((handing - 0.52) / 0.48)
    left = self._left(ahead, chalking, at, way).blended(taken, takes)
    right = self.fistRound(stick, hold, way, near).blended(free, lets)
    #  Round before him, not through him, the elbows out by his sides.
    for arm, sign, share in ((left, -1.0, takes), (right, 1.0, lets)):
      middle = 4.0 * share * (1.0 - share)
      arm.pole = plus(arm.pole, way(2.0 * sign, -0.3, 0.2), middle)
      arm.hand = plus(arm.hand, way(0.35 * sign, 0.0, 1.0), 150.0 * middle)
    return {'left': left, 'right': right}

  def _overRail(self, arm: ArmPosture) -> ArmPosture:
    """Returns the hanging right 'arm' with its hand over the rail, not
    through it, where he stands close to it."""
    hand = arm.hand
    near = softened((270.0 - self.geometry.outOf(hand[0], hand[2])) / 230.0)
    if near <= 0.0:
      return arm
    up = near * max(self.geometry.table.top + 135.0 - hand[1], 0.0)
    return ArmPosture(plus(hand, UP, up), arm.point, arm.pole, arm.fingers)

  @staticmethod
  def _stick(walks: float, grips: float, chalking: float, handing: float,
             at: object) -> tuple:
    """Returns the tip and the butt of the stick, and how far from the
    tip the fist holds it. Going over to the left hand it comes round
    before him."""
    ends = [mixed(mixed(mixed(stood, carried, walks), gripped, grips),
                  chalked, chalking)
            for stood, carried, chalked, gripped in zip(
              STOOD, CARRIED, CHALKED, GRIPPED)]
    if handing > 0.0:
      over = math.cos(math.pi * handing)
      forth = BULGE * math.sin(math.pi * handing)
      ends = [(over * end[0], end[1], end[2] + forth) for end in ends]
    tip, butt = at(*ends[0]), at(*ends[1])
    way = unit(less(tip, butt))
    hold = HOLD[0] + walks * (HOLD[1] - HOLD[0])
    hold += grips * (HOLD[3] - hold)
    hold += chalking * (HOLD[2] - hold)
    return (plus(butt, way, STICK_LONG), butt), hold

  def _left(self, ahead: float, chalking: float, at: object,
            way: object) -> ArmPosture:
    """Returns the free arm: hanging, swinging against the step, or
    holding the chalk on the tip."""
    swing = SWING * ahead
    hand = at(-238.0, 815.0 + 0.0009 * swing * swing, 45.0 + swing)
    #  Over the rail, not through it, where he stands close to it.
    near = softened((270.0 - self.geometry.outOf(hand[0], hand[2])) / 230.0)
    hand = plus(hand, (0.0, 1.0, 0.0), near * (
      self.geometry.table.top + 135.0 - hand[1]))
    hanging = ArmPosture(
      hand, unit(way(0.08, 0.9 * near - 1.0, 0.16 + 0.002 * swing + near)),
      way(-0.45, 0.0, -1.0),
      #  At rest every finger is a little bent, the more the farther from
      #  the thumb.
      (way(22.0, -42.0, 40.0), way(42.0, -66.0, 27.0),
       way(49.0, -67.0, 9.0), way(50.0, -60.0, -9.0),
       way(43.0, -46.0, -25.0)))
    if chalking <= 0.0:
      return hanging
    tip = at(*CHALKED[0])  # the chalk is held on it
    hand = plus(plus(tip, way(-1.0, 0.0, 0.35), 52.0), UP, 24.0)
    chalk = ArmPosture(
      hand, unit(way(0.82, 0.25, 0.42)), way(-0.75, -1.0, 0.1),
      (way(40.0, -16.0, -16.0), way(52.0, -2.0, 2.0), way(48.0, -14.0, 20.0),
       way(28.0, -34.0, 28.0), way(12.0, -42.0, 26.0)))
    return hanging.blended(chalk, chalking)


def _over(place: tuple, middle: tuple, right: tuple) -> tuple:
  """Returns 'place' in the mirror through 'middle' square to 'right'."""
  return plus(place, right, -2.0 * dot(less(place, middle), right))
