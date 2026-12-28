"""
Intermission is the opponent while the table is not his: on his way to his
chair, sitting down, and in it.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
from typing import Callable

from ._body_plan import BodyPlan
from ._carryover import Carryover
from ._facing import FACED, faceOf
from ._lookout import Lookout
from ._posture import Posture
from ._route_choice import RouteChoice
from ._seated_figure import SeatedFigure
from ._vectors import less, plus, softened, swung, unit, wayOf
from ._whereabouts import Whereabouts

#  CHOICES. s before he sets off, nobody waiting for him, and mm/s he goes
#  at. He goes up to the chair so many mm short of where he sits down, the
#  stick clear of it as he turns his back to it, which is done so many s
#  after; steps back, at so many mm/s; and sits down s after his last step.
LEISURE, HOMEWARDS = 0.3, 1150.0
SHORT, LATE, BACKWARDS, SETTLES = 330.0, 0.6, 650.0, 0.25
#  Radians a second he turns his back to it, evened out: nobody waits.
TURNED = math.radians(105.0)
#  mm from where he stands to sit down: there already; and near enough, no
#  more than so far off the way he then faces, radians, to step back there.
NEAR, CLOSE, ABOUT = 1.0, 480.0, 0.9
#  mm from the rails: up by the butt from a stroke he keeps the stick so,
#  over the wood as he turns away from it, up to there, and has it down
#  from there on.
OVER_RAIL, PAST_RAIL = 290.0, 440.0
#  As he walks he looks where he goes, a little down, and back at the balls
#  while they roll, and at a glance: s from one to the next, and how long it
#  takes; his face no more than so many degrees off his chest till he sits
#  down, and mm/s from which he is at a walk.
DOWN, GLANCES, GLANCED = 0.16, 3.1, 1.1
WALKING, ABOUT_FACE = 500.0, 45.0
LOOKS_ROUND = 0.9  # s, sitting down, till he turns it as far as it goes


class Intermission:
  """
  Intermission is what he does from the moment the table is the other
  player's: he goes to his chair, turns his back to it, sits down with his
  stick, and sits, breathing, his eyes on the balls ('lookout'), until his
  next turn takes over from it. Without a 'carryover' he sits there from
  the start.

  Everything is a function of the moment, as in 'TableTurn', which it is
  the like of: 'phaseAt' has the words 'returning', 'sitting down' and
  'seated', and while he is still getting up from a stroke that turn's
  own; 'at' is where he is; 'sits' when he begins to sit down. Told where
  the player's eye is, he goes there by a way that is not in its way, if
  there is one ('RouteChoice').
  """

  __slots__ = ('geometry', 'carryover', 'at', 'lookout', 'sits')

  def __init__(self, geometry: object, carryover: Carryover = None,
               eyeAt: Callable[[float], tuple] = None) -> None:
    """The '__init__' method has him go to the chair of 'geometry' from
    what he was at, or sit in it; 'eyeAt' tells where the player's eye is
    so many seconds from now, 'None' where he need not mind it."""
    self.geometry, self.carryover = geometry, carryover
    self.lookout = Lookout()
    self.sits = -math.inf
    if carryover is None:
      self.at = Whereabouts.seated(geometry)
      return
    self.at = carryover.whereabouts()
    self._goes(None if eyeAt is None else RouteChoice(geometry, eyeAt))
    self.at.evened(0.0, carryover.high)

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PUBLIC METHODS   # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def plan(self, ) -> BodyPlan:
    """The 'plan' method returns the person."""
    return BodyPlan()

  def phaseAt(self, seconds: float) -> str:
    """The 'phaseAt' method returns the word for what he does."""
    before = self.carryover
    if before is not None and seconds < before.begins:
      return before.stance.phaseAt(before.since + seconds)
    if seconds < self.sits:
      return 'returning'
    return ('sitting down' if self.at.course.shareAt(seconds) < 1.0
            else 'seated')

  def jointsAt(self, seconds: float) -> dict:
    """The 'jointsAt' method returns every joint of him, in the scene's
    mm, by name."""
    upright = self.at.postureAt(
      seconds, self.carryingAt(seconds), self.grippingAt(seconds),
      self.chalkingAt(seconds), self.handingAt(seconds))
    joints = self.leantAt(upright, seconds).joints(self.geometry)
    face = self._facedAt(joints, seconds)
    if self.carryover is not None:
      face = self.carryover.faced(face, seconds)
    joints['eyes'] = plus(joints['head'], face, 95.0)
    return joints

  def leantAt(self, upright: Posture, seconds: float) -> Posture:
    """The 'leantAt' method returns him as far down on the stick as he
    still is from a stroke, 'upright' if he is up."""
    if self.carryover is None:
      return upright
    return self.carryover.leant(upright, seconds)

  def carryingAt(self, seconds: float) -> float:
    """The 'carryingAt' method returns how far the stick is off the floor,
    nought to one: until he stands before the chair."""
    if self.carryover is None:
      return 0.0
    walking = softened((seconds - self.carryover.walks) / 0.5)
    return (self.carryover.carrying(walking, seconds)
            * softened((self.sits - seconds) / 0.45))

  def grippingAt(self, seconds: float) -> float:
    """The 'grippingAt' method returns how far he still has it up by the
    butt, nought to one: until he is clear of the rail."""
    before = self.carryover
    if before is None:
      return 0.0
    out = self.geometry.outOf(*self.at.placeAt(seconds))
    near = softened((PAST_RAIL - out) / (PAST_RAIL - OVER_RAIL))
    if near > 0.0:
      near *= before.gripped
    return before.gripping(near, seconds)

  def chalkingAt(self, seconds: float) -> float:
    """The 'chalkingAt' method returns how far he still is at chalking
    it, nought to one."""
    if self.carryover is None:
      return 0.0
    return self.carryover.chalking(0.0, seconds)

  def handingAt(self, seconds: float) -> float:
    """The 'handingAt' method returns how far the stick is still over in
    his left hand, nought to one."""
    if self.carryover is None:
      return 0.0
    return self.carryover.handing(0.0, seconds)

  def uprightFrom(self, seconds: float) -> float:
    """The 'uprightFrom' method returns when he is free to do something
    else, asked at 'seconds': at once, or up from the stroke he was at."""
    if self.carryover is None:
      return seconds
    return max(seconds, self.carryover.up)

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PRIVATE METHODS  # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _facedAt(self, joints: dict, seconds: float) -> tuple:
    """Returns the way he looks: at the balls, and as he walks where he
    goes, but for a glance back at them."""
    point, rolls = self.lookout.seenAt(seconds)
    wish = unit(less(point, joints['head']))
    down = softened((seconds - self.sits) / LOOKS_ROUND)
    face = faceOf(joints, wish, ABOUT_FACE + down * (FACED - ABOUT_FACE))
    walks = softened(self.at.speedAt(seconds) / WALKING)
    if walks <= 0.0 or down >= 1.0:
      return face
    since = seconds % GLANCES
    back = softened(since / 0.35) * softened((GLANCED - since) / 0.35)
    back = max(back, rolls)
    ahead = wayOf(self.at.yawAt(seconds))
    return swung(face, unit((ahead[0], -DOWN, ahead[2])),
                 walks * (1.0 - back))

  def _goes(self, choice: RouteChoice = None) -> None:
    """Plans his way to the chair, the one 'choice' has him take, and down
    into it."""
    at, begins = self.at, self.carryover.begins
    there, yaw = SeatedFigure(self.geometry).before()
    here, down = at.coastedAt(0.0), at.course.shareAt(0.0)
    if down > 0.0 and math.dist(here, there) < NEAR:
      #  Hardly out of it he sits down again.
      self.sits = begins
      at.course.sits(begins)
      return
    #  Getting up, he stands before he turns back.
    begins = max(begins + LEISURE, at.course.over())
    turn = abs((at.yawAt(0.0) - yaw + math.pi) % (2.0 * math.pi) - math.pi)
    if math.dist(here, there) < CLOSE and turn < ABOUT:
      walk = at.walks(0.0, there, yaw, begins, False, BACKWARDS)
      self.carryover.walks, ends = walk.begins, walk.ends
    else:
      ends = self._comes(there, yaw, begins, choice)
    lands = at.steps(0.0, self.carryover.walks, ends,
                     at.feetOf(there, yaw), 'left')
    self.sits = max(lands, ends) + SETTLES
    at.course.sits(self.sits)

  def _comes(self, there: tuple, yaw: float, begins: float,
             choice: RouteChoice = None) -> float:
    """Has him come up to the chair, turn his back to it and step back to
    'there', and returns when he is there."""
    at, way = self.at, wayOf(yaw)
    short = there[0] + SHORT * way[0], there[1] + SHORT * way[2]
    walk = at.walks(0.0, short, yaw, begins, True, HOMEWARDS, LATE, TURNED,
                    choice)
    self.carryover.walks = walk.begins
    return at.backs(there, BACKWARDS).ends
