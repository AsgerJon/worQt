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
from ._parts import denseNet, logit, shareWorked, turnedBy, withinDisc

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
  speed into it, at most all of it; how far the friction at the nose is
  used, and how far it is turned from straight against the slip there;
  and the same two for the friction at the slate under the ball. The
  nose touches the ball above its middle, so its push presses the ball
  into the slate, and the slate pushes back and may rub. From those the
  push at the nose follows, then the frictions as shares of the pushes
  they belong to, the slate's upward push from the ball staying on the
  bed, and so the changes of speed and spin, each impulse acting where
  it touches.

  So, whatever the net says: the cushion and the slate only push; each
  friction is at most its share of its push, 'noseGrip' and
  'slateGrip', themselves at most 'TIGHTEST'; the ball leaves the
  cushion; and a situation mirrored along the cushion comes out
  mirrored, the net averaged with its own mirror image. And no contact
  gives energy. The nose gives back no more speed than it took. Each
  friction is aimed within 'WIDEST' of straight against the slip its
  touching point has, taken as the mean of before the bounce and after
  it were there no friction; and the frictions are then used only as
  far as leaves the work of each on its own slip, reckoned over the
  whole bounce, at nought or below ('shareWorked'). The ball's energy
  is what those works leave of it, so it never rises.

  Until taught the net says nothing, and the law is a plain one: a
  bounce 'LIVELY' of the speed in, each friction straight against its
  slip, the more of its share the larger the slip is beside the speed
  into the cushion ('noseHold', 'slateHold').
  """

  LIVELY = 0.9
  TIGHTEST = 0.6
  NOSE_GRIP = 0.14
  SLATE_GRIP = 0.2
  HOLD = 1.5
  WIDEST = 1.3

  def __init__(self, width: int = 32) -> None:
    """The '__init__' method makes the net, 'width' wide, and the
    law's own numbers, each as the plain law has it."""
    nn.Module.__init__(self)
    self.net = denseNet(5, width, 5)
    self.lively = nn.Parameter(torch.tensor(logit(self.LIVELY)))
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
    """Returns the ball leaving and the impulses it took: the bounce
    without friction, and of the frictions the net tells as much as
    leaves the work of each on its own slip at nought or below."""
    told = self._told(inward)
    plain = torch.zeros_like(told)
    plain[..., 0] = told[..., 0]
    wished = self._impulses(inward, told)
    sure = self._impulses(inward, plain)
    one, other = self._left(inward, wished), self._left(inward, sure)
    #  Along the way from no friction to all of it, the work of each
    #  friction is its impulse times the mean of its slip before and
    #  after: so much times the share, so much times its square.
    rubs = torch.stack((wished[..., 1:3], wished[..., 4:6]), -2)
    bare = self._slips(other)
    first = 0.5 * (rubs * (self._slips(inward) + bare)).sum(-1)
    second = 0.5 * (rubs * (self._slips(one) - bare)).sum(-1)
    share = shareWorked(first, second).min(-1).values.unsqueeze(-1)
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
    into = (-vn).clamp_min(1e-4).unsqueeze(-1)
    lively = torch.sigmoid(raw[..., 0] + self.lively)
    #  The ball half way through the bounce without friction, which
    #  changes only its speed off the cushion: its slips are the means
    #  of the slips before and after, and each friction is aimed
    #  against its own.
    half = 0.5 * (vn + lively * (-vn).clamp_min(0.0))
    slips = self._slips(torch.stack((vt, half, wt, wn, wz), -1))
    nose = withinDisc(
      -softplus(self.noseHoldRaw + raw[..., 1:2]) * turnedBy(
        slips[..., 0, :], self.WIDEST * torch.tanh(raw[..., 2])) / into)
    slate = withinDisc(
      -softplus(self.slateHoldRaw + raw[..., 3:4]) * turnedBy(
        slips[..., 1, :], self.WIDEST * torch.tanh(raw[..., 4])) / into)
    #  The slate only pushes: the nose's friction up it lifts the ball
    #  no more than its push presses it down. Its aim is kept.
    most = 0.999 * SINE / (COSINE * self.noseGrip())
    nose = nose * (most / nose[..., 0:1].clamp_min(most))
    return torch.stack((lively, nose[..., 0], nose[..., 1],
                        slate[..., 0], slate[..., 1]), -1)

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
  def _slips(ball: Tensor) -> Tensor:
    """Returns how the surface of 'ball' slips where it is touched, two
    rows of two along the last axes: at the nose, up it and along the
    cushion; at the slate, towards the table and along the cushion."""
    vt, vn, wt, wn, wz = ball.unbind(-1)
    return torch.stack((
      torch.stack((vn * SINE - RADIUS * wt,
                   vt + RADIUS * (wn * SINE + wz * COSINE)), -1),
      torch.stack((vn + RADIUS * wt, vt - RADIUS * wn), -1)), -2)
