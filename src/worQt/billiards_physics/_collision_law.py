"""
CollisionLaw is how two balls part when they meet.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

from typing import TYPE_CHECKING

import torch
from torch import nn
from torch.nn.functional import softplus

from ._measures import INERTIA, MASS, RADIUS
from ._parts import denseNet, logit, shareWorked, turnedBy, withinDisc

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from torch import Tensor


class CollisionLaw(nn.Module):
  """
  CollisionLaw is how two balls part when they meet. Each ball is (vt,
  vn, wt, wn, wz) along the last axis, seen along the line from the
  first ball's middle to the second's: its speed across that line and
  along it, its spin about the line across, about the line itself, and
  about the upright; across, along and up a right hand's thumb, first
  and second fingers.

  The net tells three things of the meeting, from how fast the balls
  close and how the two surfaces slip past each other where they
  touch, across and up: how lively it is, the speed they part at as a
  share of the speed they closed at, at most all of it; how far the
  friction between them is used; and how far it is turned from
  straight along that slip. From those the push follows, then the
  friction as its share of the push, at most 'grip', itself at most
  'TIGHTEST'. What one ball
  gets the other loses: the two trade momentum exactly, the impulse
  acting on each where they touch, so both are turned the same way by
  it, as two gears. A push up or down on a ball is taken by the slate:
  the balls stay on the bed.

  Whatever the net says, then: the balls only push each other apart;
  the friction is within its share; the two part; mirrored situations
  come out mirrored, and it makes no difference which ball is called
  the first, the net averaged over those images of itself. And no
  contact gives energy: the balls part no faster than they closed; the
  friction drags each surface within 'WIDEST' of the way the other
  slips past it, and is used only as far as leaves its work on that
  slip, reckoned over the whole meeting, at nought or below
  ('shareWorked'). So the two balls' energy never rises. Until taught,
  the law is plain: 'LIVELY' of the closing speed back, the friction
  dragging each surface straight the way the other slips past it, the
  more of its share the larger the slip beside the closing speed
  ('hold').
  """

  LIVELY = 0.95
  TIGHTEST = 0.3
  GRIP = 0.06
  HOLD = 1.5
  WIDEST = 1.3

  def __init__(self, width: int = 24) -> None:
    """The '__init__' method makes the net, 'width' wide, and the
    law's own numbers, each as the plain law has it."""
    nn.Module.__init__(self)
    self.net = denseNet(3, width, 3)
    self.lively = nn.Parameter(torch.tensor(logit(self.LIVELY)))
    self.gripRaw = nn.Parameter(torch.tensor(
      logit(self.GRIP / self.TIGHTEST)))
    self.holdRaw = nn.Parameter(torch.tensor(self.HOLD))
    #  What a mirror does to what the net sees, across the line of
    #  middles and up; and what either does to what it tells: the
    #  liveliness and the use stay, the turn goes the other way.
    for name, signs in (('flipAcross', (1.0, -1.0, 1.0)),
                        ('flipUp', (1.0, 1.0, -1.0)),
                        ('flipTold', (1.0, 1.0, -1.0))):
      self.register_buffer(name, torch.tensor(signs))

  def grip(self, ) -> Tensor:
    """The 'grip' method returns the most friction between two balls,
    a share of their push."""
    return self.TIGHTEST * torch.sigmoid(self.gripRaw)

  def impulseOf(self, one: Tensor, other: Tensor) -> Tensor:
    """The 'impulseOf' method returns the impulse the ball 'other'
    takes from 'one' as they meet, along the last axis: across the
    line of middles, along it, and up; 'one' takes the opposite."""
    return self._settled(one, other)[2]

  def parted(self, one: Tensor, other: Tensor) -> tuple[Tensor, Tensor]:
    """The 'parted' method returns the balls 'one' and 'other' as they
    part."""
    return self._settled(one, other)[:2]

  def _settled(self, one: Tensor, other: Tensor) -> tuple:
    """Returns the two balls parting and the impulse on the second:
    the plain push, and of the friction the net tells as much as
    leaves its work on the slip between the balls at nought or
    below."""
    wished = self._impulse(one, other, True)
    sure = self._impulse(one, other, False)
    #  The friction on the second ball works against how the first
    #  slips past it: its impulse times the mean of that slip before
    #  and after, so much times the share, so much times its square.
    rub = torch.stack((wished[..., 0], wished[..., 2]), -1)
    bare = self._slip(*self._left(one, other, sure))
    full = self._slip(*self._left(one, other, wished))
    first = -0.5 * (rub * (self._slip(one, other) + bare)).sum(-1)
    second = -0.5 * (rub * (full - bare)).sum(-1)
    share = shareWorked(first, second).unsqueeze(-1)
    impulse = sure + share * (wished - sure)
    first, second = self._left(one, other, impulse)
    return first, second, impulse

  def _impulse(self, one: Tensor, other: Tensor, rubbing: bool) -> Tensor:
    """Returns the impulse on 'other', across, along and up, as the
    net tells it, or, not 'rubbing', the plain push without friction."""
    closing = (one[..., 1] - other[..., 1]).clamp_min(0.0)
    slip = self._slip(one, other)
    seen = torch.cat((closing.unsqueeze(-1), slip), -1)
    raw = 0.25 * (self.net(seen)
                  + self.net(seen * self.flipAcross) * self.flipTold
                  + self.net(seen * self.flipUp) * self.flipTold
                  + self.net(seen * self.flipAcross * self.flipUp))
    lively = torch.sigmoid(raw[..., 0] + self.lively)
    push = 0.5 * MASS * (1.0 + lively) * closing
    if not rubbing:
      return torch.stack((torch.zeros_like(push), push,
                          torch.zeros_like(push)), -1)
    held = softplus(self.holdRaw + raw[..., 1:2]) * turnedBy(
      slip, self.WIDEST * torch.tanh(raw[..., 2])) / closing.clamp_min(
      1e-4).unsqueeze(-1)
    rub = withinDisc(held) * (self.grip() * push).unsqueeze(-1)
    return torch.stack((rub[..., 0], push, rub[..., 1]), -1)

  @staticmethod
  def _slip(one: Tensor, other: Tensor) -> Tensor:
    """Returns how the surface of the ball 'one' slips past that of
    'other' where they touch: across the line of middles and up."""
    return torch.stack((
      one[..., 0] - other[..., 0] - RADIUS * (one[..., 4] + other[..., 4]),
      RADIUS * (one[..., 2] + other[..., 2])), -1)

  @staticmethod
  def _left(one: Tensor, other: Tensor, impulse: Tensor) -> tuple:
    """Returns the two balls after 'impulse' on the second and its
    opposite on the first, each acting where the balls touch."""
    across, along, up = impulse.unbind(-1)
    reach = RADIUS / INERTIA
    turn = torch.stack((torch.zeros_like(up), torch.zeros_like(up),
                        -reach * up, torch.zeros_like(up),
                        reach * across), -1)
    push = torch.stack((across, along, torch.zeros_like(up),
                        torch.zeros_like(up), torch.zeros_like(up)),
                       -1) / MASS
    return one - push + turn, other + push + turn
