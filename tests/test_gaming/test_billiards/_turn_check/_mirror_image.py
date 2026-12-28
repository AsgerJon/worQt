"""
MirrorImage is a turn seen in a mirror: there one who plays with the left
hand plays with the right, so that whatever measures a right hand's stroke
measures his.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

from ._mirror_geometry import MirrorGeometry
from worQt.gaming.billiards._person._carryover import Carryover
from worQt.gaming.billiards._person._shot_decision import ShotDecision
from worQt.gaming.billiards._person._situation import Situation
from worQt.gaming.billiards._person._table_geometry import TableGeometry


def turnedOver(place: tuple) -> tuple:
  """The 'turnedOver' function returns a place in the mirror."""
  return -place[0], place[1], place[2]


def mirroredDecision(decision: ShotDecision) -> ShotDecision:
  """The 'mirroredDecision' function returns the stroke in the mirror."""
  out = ShotDecision(turnedOver(decision.ball), decision.radius,
                     turnedOver(decision.aim), decision.speed, decision.top,
                     -decision.side, decision.rise)
  out.blocked = decision.blocked
  return out


def mirroredJoints(joints: dict) -> dict:
  """The 'mirroredJoints' function returns the joints in the mirror, left
  and right changed over."""
  other = {'left': 'right', 'right': 'left'}
  out = {}
  for name, place in joints.items():
    side = next((one for one in other if name.startswith(one)), None)
    if side is not None:
      name = other[side] + name[len(side):]
    out[name] = turnedOver(place)
  return out


def mirroredSituation(lie: Situation) -> Situation:
  """The 'mirroredSituation' function returns the lie in the mirror; one
  in the mirror comes back as it was."""
  x, z, yaw = lie.stand
  decision = lie.decision
  kind = (TableGeometry if isinstance(lie.geometry, MirrorGeometry)
          else MirrorGeometry)
  return Situation(
    lie.seed, lie.number, lie.sort, lie.kind, kind(lie.kind), lie.cueName,
    {name: turnedOver(place) for name, place in lie.balls.items()},
    lie.radius, tuple(turnedOver(pin) for pin in lie.pins), (-x, z, -yaw),
    turnedOver(lie.watcher), turnedOver(lie.watched),
    None if decision is None else mirroredDecision(decision))


class MirrorImage:
  """
  MirrorImage is any prototype's 'Stance' handed over in the mirror:
  'made' is that class, the situation and the decision come in the mirror,
  are turned back for it, and what it answers is turned over again.
  """

  __slots__ = ('stance',)

  def __init__(self, made: type, situation: Situation,
               carryover: Carryover = None) -> None:
    """The '__init__' method begins the turn, going on, this side of the
    mirror, from the stance of the 'carryover' if there is one."""
    self.stance = made(mirroredSituation(situation), carryover)

  def carryover(self, seconds: float) -> Carryover:
    """The 'carryover' method returns what another turn goes on from at
    'seconds'."""
    return Carryover(self.stance, seconds)

  def plan(self, ) -> object:
    """The 'plan' method returns the person."""
    return self.stance.plan()

  def decided(self, seconds: float, decision: ShotDecision) -> float:
    """The 'decided' method hands the stroke on."""
    return self.stance.decided(seconds, mirroredDecision(decision))

  def struck(self, seconds: float, shown: object) -> None:
    """The 'struck' method hands on where the balls go."""
    self.stance.struck(seconds, lambda moment: {
      name: turnedOver(place) for name, place in shown(moment).items()})

  def phaseAt(self, seconds: float) -> str:
    """The 'phaseAt' method returns the word for what he does."""
    return self.stance.phaseAt(seconds)

  def jointsAt(self, seconds: float) -> dict:
    """The 'jointsAt' method returns the joints in the mirror."""
    return mirroredJoints(self.stance.jointsAt(seconds))
