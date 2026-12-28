"""
TurnFootage is a whole turn of a posture, asked for frame by frame as the
game will ask for it.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
import random
import time
from typing import TYPE_CHECKING

import numpy

from worQt.gaming.billiards._person._body_plan import JOINTS
from worQt.gaming.billiards._person._carryover import Carryover
from ._mirror_image import MirrorImage
from ._rolling_balls import RollingBalls

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from worQt.gaming.billiards._person._situation import Situation

RATE = 60.0  # frames a second
#  s: how long the computer thinks, at least and at most, and how long the
#  turn is looked at after the strike. CHOICES.
THINKING = (0.5, 5.0)
AFTER = 6.0
#  s: a posture that wants longer than this from the decision to the strike
#  is refused.
_LONGEST = 20.0


class TurnFootage:
  """
  TurnFootage is the turn of 'lie' as 'module's 'Stance' plays it, sixty
  frames a second from nought: 'seconds', the frames' moments; 'joints',
  by name, an array of frames by three; 'phases', the word for each;
  'decided' and 'strike', the moments of the decision, which comes at a
  moment drawn from the lie's seed, and of the tip meeting the ball;
  'atStrike', the joints at that very moment; 'rolling', the shot
  after it, and 'balls', by name, an array of frames by three; the
  processor's ms for making the stance and telling it the decision,
  'madeMs', and for each frame, 'frameMs'; 'stance', as it stands.
  """

  __slots__ = ('lie', 'plan', 'seconds', 'joints', 'phases', 'decided',
               'strike', 'atStrike', 'rolling', 'balls', 'madeMs',
               'frameMs', 'stance')

  def __init__(self, module: object, lie: Situation) -> None:
    """The '__init__' method plays the turn. A joint missing, a joint
    that is no place, a strike before the decision raise."""
    rng = random.Random('%d/%d/thinking' % (lie.seed, lie.number))
    self.lie, self.decided = lie, rng.uniform(*THINKING)
    begun = time.process_time()
    stance = module.Stance(lie.undecided())
    made = time.process_time() - begun
    self.stance, self.plan = stance, stance.plan()
    rows, phases, cost, moments = [], [], [], []
    frame = 0

    def filmed(until: float) -> None:
      """Asks for every frame before 'until'."""
      nonlocal frame
      while frame / RATE < until:
        now = frame / RATE
        if self.rolling is not None:
          self.rolling.now = now
        start = time.process_time()
        joints = stance.jointsAt(now)
        cost.append(1000.0 * (time.process_time() - start))
        rows.append(_rowOf(joints, now))
        phases.append(stance.phaseAt(now))
        moments.append(now)
        frame += 1

    self.rolling = None
    filmed(self.decided)
    begun = time.process_time()
    self.strike = float(stance.decided(self.decided, lie.decision))
    self.madeMs = 1000.0 * (made + time.process_time() - begun)
    if not self.decided < self.strike < self.decided + _LONGEST:
      raise ValueError('decided at %.3f s the stance strikes at %.3f s'
                       % (self.decided, self.strike))
    filmed(self.strike)
    met = _rowOf(stance.jointsAt(self.strike), self.strike)
    self.atStrike = {name: numpy.array(met[k])
                     for k, name in enumerate(JOINTS)}
    self.rolling = RollingBalls(lie, self.strike, AFTER + 3.0)
    stance.struck(self.strike, self.rolling.shown)
    filmed(self.strike + AFTER)
    table = numpy.array(rows)
    self.seconds, self.frameMs = numpy.array(moments), numpy.array(cost)
    self.joints = {name: table[:, k] for k, name in enumerate(JOINTS)}
    self.phases = phases
    places = [lie.balls if now < self.strike else self.rolling.shown(now)
              for now in moments]
    self.balls = {name: numpy.array([where.get(name, (0.0, -1e5, 0.0))
                                     for where in places])
                  for name in lie.balls}

  def carryover(self, ) -> Carryover:
    """The 'carryover' method returns what the next turn goes on from, at
    the last frame."""
    if isinstance(self.stance, MirrorImage):
      return self.stance.carryover(float(self.seconds[-1]))
    return Carryover(self.stance, float(self.seconds[-1]))

  def frameAt(self, seconds: float) -> int:
    """The 'frameAt' method returns the first frame not before
    'seconds'."""
    return min(int(math.ceil(seconds * RATE - 1e-9)), len(self.seconds) - 1)


def _rowOf(joints: dict, now: float) -> list:
  """Returns the places of 'JOINTS' in their order; raises for one missing
  or one that is no place."""
  missing = [name for name in JOINTS if name not in joints]
  if missing:
    raise KeyError('at %.3f s the stance returned no %s'
                   % (now, ', '.join(missing)))
  row = [tuple(float(value) for value in joints[name]) for name in JOINTS]
  for name, place in zip(JOINTS, row):
    if len(place) != 3 or not all(math.isfinite(value) for value in place):
      raise ValueError('at %.3f s the joint %r is at %r'
                       % (now, name, place))
  return row
