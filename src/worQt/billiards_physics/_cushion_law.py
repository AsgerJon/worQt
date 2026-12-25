"""
CushionLaw is how a cushion sends a ball back.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

from typing import TYPE_CHECKING

import torch
from torch import nn
from torch.nn.functional import softplus

from ._measures import COSINE, INERTIA, MASS, RADIUS, SINE
from ._parts import denseNet, logit, withinDisc

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from torch import Tensor


class CushionLaw(nn.Module):
  """
  CushionLaw is how a cushion sends a ball back: the ball as it comes,
  seen from the cushion, to the ball as it leaves. A ball is (vt, vn,
  wt, wn, wz) along the last axis: its speed along the cushion and off
  it, below nought coming in; its spin about the cushion's line, about
  the line square to it along the cloth, and about the upright. The
  cushion's line, its inward normal and the upright are a right hand's
  thumb, first and second fingers.

  The net does not tell the ball's state. It tells five things, and the
  rigid sphere's own sums do the rest ('impulsesOf', 'struck'): how
  lively the bounce is, the speed off the cushion as a share of the
  speed into it, up to 'LIVELIEST'; how far the friction at the nose is
  used, up the nose and along the cushion, a point within a disc; and
  the same for the friction at the slate under the ball, towards the
  table and along the cushion. The nose touches the ball above its
  middle, so its push presses the ball into the slate, and the slate
  pushes back and may rub. From those the push at the nose follows,
  then the frictions as shares of the pushes they belong to, the
  slate's upward push from the ball staying on the bed, and so the
  changes of speed and spin, each impulse acting where it touches.

  So, whatever the net says: the cushion and the slate only push; each
  friction is at most its share of its push, 'noseGrip' and
  'slateGrip', themselves at most 'TIGHTEST'; the ball leaves the
  cushion; and a situation mirrored along the cushion comes out
  mirrored, the net averaged with its own mirror image. And no energy
  comes of nothing: the outcome is drawn towards the plain bounce
  without friction, which never gains any, by exactly as much as keeps
  the ball's energy from rising.

  Until taught the net says nothing, and the law is a plain one: a
  bounce 'LIVELY' of the speed in, each friction working against the
  slip where it acts, the more of its share the larger the slip is
  beside the speed into the cushion ('noseHold', 'slateHold').
  """

  LIVELY = 0.9
  LIVELIEST = 1.5
  TIGHTEST = 0.6
  NOSE_GRIP = 0.14
  SLATE_GRIP = 0.2
  HOLD = 1.5

  def __init__(self, width: int = 32) -> None:
    """The '__init__' method makes the net, 'width' wide, and the
    law's own numbers, each as the plain law has it."""
    nn.Module.__init__(self)
    self.net = denseNet(5, width, 5)
    self.lively = nn.Parameter(torch.tensor(
      logit(self.LIVELY / self.LIVELIEST)))
    self.noseGripRaw = nn.Parameter(torch.tensor(
      logit(self.NOSE_GRIP / self.TIGHTEST)))
    self.slateGripRaw = nn.Parameter(torch.tensor(
      logit(self.SLATE_GRIP / self.TIGHTEST)))
    self.noseHoldRaw = nn.Parameter(torch.tensor(self.HOLD))
    self.slateHoldRaw = nn.Parameter(torch.tensor(self.HOLD))
    self.register_buffer('mirrorIn', torch.tensor(
      (-1.0, 1.0, 1.0, -1.0, -1.0)))
    self.register_buffer('mirrorOut', torch.tensor(
      (1.0, 1.0, -1.0, 1.0, -1.0)))

  def noseGrip(self, ) -> Tensor:
    """The 'noseGrip' method returns the most friction the nose gives,
    a share of its push."""
    return self.TIGHTEST * torch.sigmoid(self.noseGripRaw)

  def slateGrip(self, ) -> Tensor:
    """The 'slateGrip' method returns the most friction the slate gives
    during the bounce, a share of its push."""
    return self.TIGHTEST * torch.sigmoid(self.slateGripRaw)

  def impulsesOf(self, inward: Tensor) -> Tensor:
    """The 'impulsesOf' method returns the six impulses the ball
    'inward' takes, along the last axis: the nose's push, its friction
    up the nose and along the cushion, the slate's push, its friction
    towards the table and along the cushion; in N s."""
    return self._settled(inward)[1]

  def struck(self, inward: Tensor) -> Tensor:
    """The 'struck' method returns the ball 'inward' as it leaves the
    cushion."""
    return self._settled(inward)[0]

  def _settled(self, inward: Tensor) -> tuple[Tensor, Tensor]:
    """Returns the ball leaving and the impulses it took: what the net
    tells, drawn towards the plain bounce without friction by as much
    as keeps the ball's energy from rising."""
    told = self._told(inward)
    plain = torch.zeros_like(told)
    plain[..., 0] = told[..., 0].clamp_max(1.0)
    wished = self._impulses(inward, told)
    sure = self._impulses(inward, plain)
    one, other = self._left(inward, wished), self._left(inward, sure)
    share = shareKept(self._energy(inward), other, one - other,
                      self._energy)
    share = share.unsqueeze(-1)
    return other + share * (one - other), sure + share * (wished - sure)

  def _told(self, inward: Tensor) -> Tensor:
    """Returns what the net tells of the ball 'inward', five numbers:
    the liveliness, the nose's friction up and along as shares of its
    most, the slate's towards the table and along."""
    scale = inward.new_tensor((1.0, 1.0, RADIUS, RADIUS, RADIUS))
    seen = inward * scale
    raw = 0.5 * (self.net(seen) + self.net(seen * self.mirrorIn)
                 * self.mirrorOut)
    vt, vn, wt, wn, wz = inward.unbind(-1)
    into = (-vn).clamp_min(1e-4)
    lively = self.LIVELIEST * torch.sigmoid(raw[..., 0] + self.lively)
    #  The slip of the ball's surface at the nose, up the nose and
    #  along the cushion, and at the slate, towards the table and along.
    noseSlip = torch.stack((vn * SINE - RADIUS * wt,
                            vt + RADIUS * (wn * SINE + wz * COSINE)), -1)
    slateSlip = torch.stack((vn + RADIUS * wt, vt - RADIUS * wn), -1)
    nose = withinDisc(raw[..., 1:3] - softplus(self.noseHoldRaw)
                      * noseSlip / into.unsqueeze(-1))
    slate = withinDisc(raw[..., 3:5] - softplus(self.slateHoldRaw)
                       * slateSlip / into.unsqueeze(-1))
    #  The slate only pushes: the nose's friction up it lifts the ball
    #  no more than its push presses it down.
    most = 0.999 * SINE / (COSINE * self.noseGrip())
    up = torch.minimum(nose[..., 0], most)
    return torch.stack((lively, up, nose[..., 1], slate[..., 0],
                        slate[..., 1]), -1)

  def _impulses(self, inward: Tensor, told: Tensor) -> Tensor:
    """Returns the six impulses of the bounce 'told' of the ball
    'inward' ('impulsesOf')."""
    lively, up, along, toTable, slateAlong = told.unbind(-1)
    noseGrip, slateGrip = self.noseGrip(), self.slateGrip()
    into = (-inward[..., 1]).clamp_min(0.0)
    pressed = SINE - COSINE * up * noseGrip
    turned = COSINE + SINE * up * noseGrip + toTable * slateGrip * pressed
    push = MASS * (1.0 + lively) * into / turned
    floor = push * pressed
    return torch.stack((push, up * noseGrip * push, along * noseGrip * push,
                        floor, toTable * slateGrip * floor,
                        slateAlong * slateGrip * floor), -1)

  def _left(self, inward: Tensor, impulses: Tensor) -> Tensor:
    """Returns the ball 'inward' after 'impulses', each acting where it
    touches a rigid sphere: the nose's at the nose, the slate's at the
    ball's lowest point."""
    vt, vn, wt, wn, wz = inward.unbind(-1)
    push, up, along, _, toTable, slateAlong = impulses.unbind(-1)
    reach = RADIUS / INERTIA
    return torch.stack((
      vt + (along + slateAlong) / MASS,
      vn + (COSINE * push + SINE * up + toTable) / MASS,
      wt + reach * (toTable - up),
      wn + reach * (SINE * along - slateAlong),
      wz + reach * COSINE * along), -1)

  @staticmethod
  def _energy(ball: Tensor) -> Tensor:
    """Returns the energy of 'ball', its motion's and its spin's."""
    moving = (ball[..., 0:2] ** 2).sum(-1)
    spinning = (ball[..., 2:5] ** 2).sum(-1)
    return 0.5 * MASS * moving + 0.5 * INERTIA * spinning


def shareKept(had: Tensor, sure: Tensor, wish: Tensor,
              energyOf: object) -> Tensor:
  """Returns how much of 'wish', from nought to all of it, may be added
  to the outcome 'sure' without the energy passing 'had': all of it
  where that keeps under, else the share at which the energy is just
  'had'. The energy is a square in the share, so the share is told
  exactly. 'sure' itself never has more than 'had'."""
  low = energyOf(sure)
  high = energyOf(sure + wish)
  square = energyOf(wish)
  cross = high - low - square
  room = (had - low).clamp_min(0.0)
  root = (cross * cross + 4.0 * square * room).clamp_min(0.0).sqrt()
  #  The larger root of the square, each way written so that nothing
  #  near in size is taken from anything.
  rising = 2.0 * room / (cross + root).clamp_min(1e-30)
  falling = (root - cross) / (2.0 * square).clamp_min(1e-30)
  share = torch.where(cross >= 0.0, rising, falling)
  share = torch.where(high <= had, torch.ones_like(share), share)
  #  A hair under, so that rounding never lets the energy rise.
  return (share * (1.0 - 1e-6)).clamp(0.0, 1.0)
