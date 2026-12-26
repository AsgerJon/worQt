"""
CushionLaw is how a cushion pushes and rubs a ball pressing into it.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
from typing import TYPE_CHECKING

import torch
from torch import nn

from ._measures import COSINE, GRAVITY, MASS, RADIUS, SINE, TANGENT
from ._parts import denseNet, logit

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from torch import Tensor


class CushionLaw(nn.Module):
  """
  CushionLaw is how a cushion pushes and rubs a ball while the ball
  presses into it, moment by moment (the user: "a proper physics
  simulation that steps through time increments such that spin, speed
  and etc. are preserved from step to step"; and of the cushion: "a
  very UNDER-damped mass-spring-damper"). It is a law of forces: what
  they do to the ball over a step of time is the table's to work out
  ('Physics').

  A ball is (vt, vn, wt, wn, wz) along the last axis, seen from the
  cushion: its speed along the cushion and off it, below nought going
  in; its spin about the cushion's line, about the line square to it
  along the cloth, and about the upright. The cushion's line, its
  inward normal and the upright are a right hand's thumb, first and
  second fingers. 'depth' is how far the ball's middle has sunk past
  the place where it first touches the nose, in metres.

  'forces' returns three forces on the ball, in newtons: the push off
  the cushion along the cloth; the nose's friction up the nose; its
  friction along the cushion. The push is a spring's and a damper's:
  so much for the depth, and so much more or less for how fast the
  ball sinks or rises; never a pull. The spring's part hangs on the
  depth alone, so it gives back what it took and no more ('storedIn'
  is what it holds meanwhile); the
  damper's is against the motion, between 'LEAST_DAMPED' and 'DAMPEST'
  of what would stop the ball dead: so the cushion gives back less
  than it took, always. Two small nets tell how stiff the spring is at
  a depth, within 'SPAN' times either way, and how strong the damper
  at a depth and a rate.

  The friction is against the slip of the ball's surface at the nose
  as it is at that instant, a share of the nose's press on the ball:
  'upGrip' of it for the slip up and down the nose, 'alongGrip' for
  the slip along the cushion, each a number of the law's own, at most
  'TIGHTEST'. Under a slip of 'EASE' it eases off, a grip becoming a
  hold. So no friction ever works for the slip it acts on.

  The nose touches the ball above its middle: its press along the line
  to the ball's middle is the push over that line's cosine, and it
  presses the ball into the slate by the line's sine; the friction up
  the nose lifts the ball. The slate bears that ('loadOf'), and the
  cloth rubs the harder for it ('ClothLaw').

  Until taught the nets say nothing, and the law is a plain one: a
  spring that keeps a ball about 'LASTS' seconds, a damper that sends
  it back 'LIVELY' of its speed, and one grip both ways.
  """

  LASTS = 0.01
  LIVELY = 0.9
  SPAN = 4.0
  DAMPEST = 0.3
  LEAST_DAMPED = 0.005
  TIGHTEST = 0.6
  UP_GRIP = 0.14
  ALONG_GRIP = 0.14
  EASE = 0.01
  DEEP = 0.006

  def __init__(self, ) -> None:
    """The '__init__' method makes the two nets and the law's own
    numbers, each as the plain law has it."""
    nn.Module.__init__(self)
    self.springNet = denseNet(1, 8, 1)
    self.damperNet = denseNet(2, 16, 1)
    bounce = -math.log(self.LIVELY)
    plain = bounce / math.hypot(math.pi, bounce)
    self.damperRaw = nn.Parameter(torch.tensor(logit(
      (plain - self.LEAST_DAMPED) / (self.DAMPEST - self.LEAST_DAMPED))))
    self.upGripRaw = nn.Parameter(torch.tensor(
      logit(self.UP_GRIP / self.TIGHTEST)))
    self.alongGripRaw = nn.Parameter(torch.tensor(
      logit(self.ALONG_GRIP / self.TIGHTEST)))

  def upGrip(self, ) -> Tensor:
    """The 'upGrip' method returns the friction the nose gives against
    a slip up or down it, a share of its press."""
    return self.TIGHTEST * torch.sigmoid(self.upGripRaw)

  def alongGrip(self, ) -> Tensor:
    """The 'alongGrip' method returns the friction the nose gives
    against a slip along the cushion, a share of its press."""
    return self.TIGHTEST * torch.sigmoid(self.alongGripRaw)

  def stiffnessOf(self, depth: Tensor) -> Tensor:
    """The 'stiffnessOf' method returns how stiff the cushion's spring
    is with the ball 'depth' metres in, in newtons a metre."""
    plain = MASS * (math.pi / self.LASTS) ** 2
    told = self.springNet((depth / self.DEEP).unsqueeze(-1)).squeeze(-1)
    return plain * torch.exp(math.log(self.SPAN) * torch.tanh(told))

  def storedIn(self, depth: Tensor) -> Tensor:
    """The 'storedIn' method returns the energy the cushion's spring
    holds with a ball 'depth' metres in, in joules: what it took to
    press it so far, and what it has to give back. None for a ball
    not in the cushion."""
    sunk = depth.clamp_min(0.0)
    parts = 16
    held = torch.zeros_like(sunk)
    for part in range(parts):
      at = sunk * ((part + 0.5) / parts)
      held = held + self.stiffnessOf(at) * at
    return held * sunk / parts

  def dampingOf(self, depth: Tensor, rate: Tensor) -> Tensor:
    """The 'dampingOf' method returns how strong the cushion's damper
    is with the ball 'depth' metres in and sinking 'rate' m/s, as a
    share of what would stop the ball dead."""
    told = self.damperNet(torch.stack((depth / self.DEEP, rate), -1)
                          ).squeeze(-1)
    return self.LEAST_DAMPED + (self.DAMPEST - self.LEAST_DAMPED) * (
      torch.sigmoid(told + self.damperRaw))

  def forces(self, ball: Tensor, depth: Tensor) -> Tensor:
    """The 'forces' method returns the forces on 'ball', 'depth' in the
    cushion, three along the last axis: the push off the cushion along
    the cloth, the nose's friction up the nose, and its friction along
    the cushion, in newtons. A ball not in the cushion feels none."""
    vt, vn, wt, wn, wz = ball.unbind(-1)
    sunk = depth.clamp_min(0.0)
    stiff = self.stiffnessOf(sunk)
    damper = 2.0 * self.dampingOf(sunk, -vn) * torch.sqrt(stiff * MASS)
    push = (stiff * sunk - damper * vn).clamp_min(0.0)
    push = torch.where(depth > 0.0, push, torch.zeros_like(push))
    #  The slip of the ball's surface at the nose, up it and along the
    #  cushion, and the nose's press along the line to the ball's middle.
    up = vn * SINE - RADIUS * wt
    along = vt + RADIUS * (wn * SINE + wz * COSINE)
    held = push / COSINE / torch.sqrt(up * up + along * along
                                      + self.EASE * self.EASE)
    return torch.stack((push, -self.upGrip() * held * up,
                        -self.alongGrip() * held * along), -1)

  @staticmethod
  def loadOf(forces: Tensor) -> Tensor:
    """The 'loadOf' method returns how hard the slate is pressed under
    a ball the cushion acts on with 'forces', as a multiple of the
    ball's weight: its weight, the nose's press down into the slate,
    less the lift of the friction up the nose; never below nought, the
    slate only pushing."""
    push, up = forces[..., 0], forces[..., 1]
    return (1.0 + (push * TANGENT - up * COSINE) / (MASS * GRAVITY)
            ).clamp_min(0.0)
