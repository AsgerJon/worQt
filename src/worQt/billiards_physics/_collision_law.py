"""
CollisionLaw is how two balls push and rub each other while they are
pressed together.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
from typing import TYPE_CHECKING

import torch
from torch import nn

from ._measures import GRAVITY, MASS, RADIUS
from ._parts import denseNet, logit

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from torch import Tensor


class CollisionLaw(nn.Module):
  """
  CollisionLaw is how two balls push and rub each other while they are
  pressed together, moment by moment (the user: "a proper physics
  simulation that steps through time increments such that spin, speed
  and etc. are preserved from step to step"). It is a law of forces:
  what they do to the balls over a step of time is the table's to work
  out ('Physics').

  Each ball is (vt, vn, wt, wn, wz) along the last axis, seen along
  the line from the first ball's middle to the second's: its speed
  across that line and along it, its spin about the line across, about
  the line itself, and about the upright; across, along and up a right
  hand's thumb, first and second fingers. 'overlap' is how much nearer
  than two radii the two middles are, in metres.

  'forces' returns three forces on the second ball, in newtons: the
  friction across the line of middles, the push along it, and the
  friction up; the first ball feels the opposite of each. The push is
  a spring's and a damper's: so much for the overlap, and so much more
  or less for how fast the balls close or part; never a pull. The
  spring's part hangs on the overlap alone, so it gives back what it
  took and no more ('storedIn' is what it holds meanwhile); the
  damper's is against the motion, between 'LEAST_DAMPED' and 'DAMPEST'
  of what would stop the two dead. Two small nets tell how stiff the
  spring is at an overlap, within 'SPAN' times either way, and how
  strong the damper at an overlap and a rate.

  The friction drags each ball's surface the way the other's slips
  past it where they touch, as that slip is at that instant, a share
  of the push: 'gripOf' the speed of the slip, a small net round
  'GRIP' within 'SPAN' times either way and at most 'TIGHTEST'; under
  a slip of 'EASE' it eases off. So no friction ever works for the
  slip it acts on, and what one ball gets the other loses.

  The friction up on one ball is a friction down on the other: it
  lifts the one off the slate and presses the other into it, and the
  cloth rubs each as hard as it is pressed ('loadsOf', 'ClothLaw').

  Until taught the nets say nothing, and the law is a plain one: a
  spring that keeps two balls together about 'LASTS' seconds, a damper
  that parts them at 'LIVELY' of the speed they closed at, and one
  grip at any slip.
  """

  LASTS = 0.00025
  LIVELY = 0.95
  SPAN = 4.0
  DAMPEST = 0.3
  LEAST_DAMPED = 0.005
  TIGHTEST = 0.3
  GRIP = 0.06
  EASE = 0.01
  DEEP = 0.0002

  def __init__(self, ) -> None:
    """The '__init__' method makes the three nets and the damper's own
    number, each as the plain law has it."""
    nn.Module.__init__(self)
    self.springNet = denseNet(1, 8, 1)
    self.damperNet = denseNet(2, 16, 1)
    self.gripNet = denseNet(1, 8, 1)
    bounce = -math.log(self.LIVELY)
    plain = bounce / math.hypot(math.pi, bounce)
    self.damperRaw = nn.Parameter(torch.tensor(logit(
      (plain - self.LEAST_DAMPED) / (self.DAMPEST - self.LEAST_DAMPED))))

  def gripOf(self, slip: Tensor) -> Tensor:
    """The 'gripOf' method returns the friction between two balls
    whose surfaces slip past each other at 'slip' m/s, a share of
    their push."""
    told = self.gripNet(slip.unsqueeze(-1)).squeeze(-1)
    return (self.GRIP * torch.exp(math.log(self.SPAN) * torch.tanh(told))
            ).clamp_max(self.TIGHTEST)

  def stiffnessOf(self, overlap: Tensor) -> Tensor:
    """The 'stiffnessOf' method returns how stiff the spring between
    two balls is with them 'overlap' metres into each other, in
    newtons a metre."""
    plain = 0.5 * MASS * (math.pi / self.LASTS) ** 2
    told = self.springNet((overlap / self.DEEP).unsqueeze(-1)).squeeze(-1)
    return plain * torch.exp(math.log(self.SPAN) * torch.tanh(told))

  def storedIn(self, overlap: Tensor) -> Tensor:
    """The 'storedIn' method returns the energy the spring between two
    balls holds with them 'overlap' metres into each other, in joules;
    none for two not touching."""
    sunk = overlap.clamp_min(0.0)
    parts = 16
    held = torch.zeros_like(sunk)
    for part in range(parts):
      at = sunk * ((part + 0.5) / parts)
      held = held + self.stiffnessOf(at) * at
    return held * sunk / parts

  def dampingOf(self, overlap: Tensor, rate: Tensor) -> Tensor:
    """The 'dampingOf' method returns how strong the damper between
    two balls is with them 'overlap' metres into each other and
    closing at 'rate' m/s, as a share of what would stop them dead."""
    told = self.damperNet(torch.stack((overlap / self.DEEP, rate), -1)
                          ).squeeze(-1)
    return self.LEAST_DAMPED + (self.DAMPEST - self.LEAST_DAMPED) * (
      torch.sigmoid(told + self.damperRaw))

  def forces(self, one: Tensor, other: Tensor, overlap: Tensor) -> Tensor:
    """The 'forces' method returns the forces on the ball 'other' from
    the ball 'one', the two 'overlap' into each other, three along the
    last axis: the friction across the line of middles, the push along
    it and the friction up, in newtons; 'one' feels the opposite. Two
    balls not touching feel none."""
    closing = one[..., 1] - other[..., 1]
    sunk = overlap.clamp_min(0.0)
    stiff = self.stiffnessOf(sunk)
    damper = 2.0 * self.dampingOf(sunk, closing) * torch.sqrt(
      stiff * 0.5 * MASS)
    push = (stiff * sunk + damper * closing).clamp_min(0.0)
    push = torch.where(overlap > 0.0, push, torch.zeros_like(push))
    #  How the first ball's surface slips past the second's where they
    #  touch: across the line of middles and up.
    across = one[..., 0] - other[..., 0] - RADIUS * (one[..., 4]
                                                     + other[..., 4])
    up = RADIUS * (one[..., 2] + other[..., 2])
    slip = torch.sqrt(across * across + up * up + self.EASE * self.EASE)
    held = self.gripOf(slip) * push / slip
    return torch.stack((held * across, push, held * up), -1)

  @staticmethod
  def loadsOf(forces: Tensor) -> tuple[Tensor, Tensor]:
    """The 'loadsOf' method returns how hard the slate is pressed
    under the first ball and under the second while 'forces' act
    between them, each as a multiple of a ball's weight: the friction
    up on the second lifts it and presses the first down; never below
    nought, the slate only pushing."""
    lift = forces[..., 2] / (MASS * GRAVITY)
    return (1.0 + lift).clamp_min(0.0), (1.0 - lift).clamp_min(0.0)
