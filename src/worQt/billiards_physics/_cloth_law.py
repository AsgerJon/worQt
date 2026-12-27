"""
ClothLaw is how the cloth acts on a ball lying on it.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

from typing import TYPE_CHECKING

import torch
from torch import nn

from ._measures import GRAVITY, RADIUS
from ._parts import denseNet, lengthOf, pacesOf, timesOf

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from torch import Tensor


class ClothLaw(nn.Module):
  """
  ClothLaw is how the cloth acts on a ball lying on it: three small
  nets round the textbook's three numbers. 'gripOf' is the friction
  under a sliding ball, a share of its weight, from how fast its lowest
  point slips ('GRIP' until taught); 'dragOf' the rolling resistance,
  the share of the radius the cloth's push sits ahead of the lowest
  point, from how fast the ball turns ('DRAG'); 'twistOf' how fast the
  spin about the upright wears off, in rad/s a second, from that spin
  ('TWIST'). Whatever is learned, the grip stays within 'GRIP_SPAN'
  times either way of its textbook value and the other two within 'SPAN'
  times.

  None of the three knows how fast the ball travels: the cloth feels what
  slips over it, turns on it and presses on it, and nothing else. Told
  the ball's speed as well, and let go to a quarter of the textbook's
  grip, a table once learned a cloth on which a ball struck at its middle
  at 2 m/s slid for 1.8 m, where the textbook's lets it slide half a
  metre, and one that took all the side off a ball above a certain speed
  and hardly any below it.

  'rubbed' moves a ball's speed and spin on by a time, the ball a rigid
  sphere: first the cloth's push ahead of the lowest point turns
  against the ball's roll; then the friction at the lowest point works
  against the slip there, exactly as a constant friction would for
  that time and never past rolling; then the spin about the upright
  wears off, never past nought. So the cloth only ever takes energy, a
  ball at rest stays at rest, and nothing depends on where the ball
  lies or which way it goes: only lengths go into the nets. A ball is
  (x, y, vx, vy, wx, wy, wz) along the last axis.

  The cloth rubs as hard as the ball is pressed on it: a ball a
  cushion presses down into the slate is rubbed that much harder, and
  one it lifts that much less ('load', the press as a multiple of the
  ball's weight). A ball the slate does not push, one in the air, it
  does not touch.
  """

  GRIP = 0.2
  DRAG = 0.01
  TWIST = 7.5
  SPAN = 4.0
  #  A choice, and narrow on purpose: what the books measure, about 0.18 to
  #  0.25, lies well inside.
  GRIP_SPAN = 1.5

  def __init__(self, width: int = 16) -> None:
    """The '__init__' method makes the three nets, 'width' wide."""
    nn.Module.__init__(self)
    self.gripNet = denseNet(1, width, 1)
    self.dragNet = denseNet(1, width, 1)
    self.twistNet = denseNet(1, width, 1)

  def gripOf(self, slip: Tensor) -> Tensor:
    """The 'gripOf' method returns the sliding friction, a share of the
    ball's weight, at a slip of 'slip' m/s."""
    return self.GRIP * timesOf(self.gripNet, slip, self.GRIP_SPAN)

  def dragOf(self, roll: Tensor) -> Tensor:
    """The 'dragOf' method returns the rolling resistance, a share of
    the radius, of a ball whose surface turns at 'roll' m/s."""
    return self.DRAG * timesOf(self.dragNet, roll, self.SPAN)

  def twistOf(self, turn: Tensor) -> Tensor:
    """The 'twistOf' method returns how fast a spin about the upright
    wears off, in rad/s a second, the ball's rim turning at 'turn'
    m/s."""
    return self.TWIST * timesOf(self.twistNet, turn, self.SPAN)

  def ranges(self, ) -> dict[str, tuple[Tensor, float, float]]:
    """The 'ranges' method returns what each net makes of its number in
    play, with the least and the most it may make of it: at slips, rolls
    and rims from a centimetre a second to 7 m/s ('wallShares')."""
    paces = pacesOf(self, 0.01, 7.0, 64)
    return {
      'grip': (self.gripOf(paces), self.GRIP / self.GRIP_SPAN,
               self.GRIP * self.GRIP_SPAN),
      'drag': (self.dragOf(paces), self.DRAG / self.SPAN,
               self.DRAG * self.SPAN),
      'twist': (self.twistOf(paces), self.TWIST / self.SPAN,
                self.TWIST * self.SPAN)}

  def rubbed(self, balls: Tensor, seconds: float | Tensor,
             load: Tensor = None) -> Tensor:
    """The 'rubbed' method returns 'balls' with speed and spin as the
    cloth leaves them 'seconds' later, their places untouched.
    'seconds' is one time for all, or a time to each ball; 'load' is
    how hard each ball is pressed on the cloth, as a multiple of its
    weight, its weight alone where none is given; one with no load
    keeps its speed and its spin to the last digit. A ball is the seven
    numbers it has on the bed; any other count raises: how high it is
    and how fast it rises are the slate's ('SlateLaw')."""
    if balls.shape[-1] != 7:
      raise ValueError('the cloth rubs balls of 7 numbers, not %d'
                       % balls.shape[-1])
    speed, spin = balls[..., 2:4], balls[..., 4:7]
    pressed = GRAVITY * seconds if load is None else GRAVITY * seconds * load
    #  The speed of the ball's surface about its middle, at its lowest
    #  point: the slip there is the ball's speed plus this.
    turned = torch.stack((-spin[..., 1], spin[..., 0]), -1) * RADIUS
    roll = lengthOf(turned)
    eased = torch.minimum(roll, 2.5 * self.dragOf(roll) * pressed)
    turned = turned - turned * (eased / roll).unsqueeze(-1)
    slip = speed + turned
    slipping = lengthOf(slip)
    cut = torch.minimum(slipping, 3.5 * self.gripOf(slipping) * pressed)
    change = -slip * (cut / slipping).unsqueeze(-1)
    speed = speed + change * (2.0 / 7.0)
    turned = turned + change * (5.0 / 7.0)
    upright = spin[..., 2]
    twist = self.twistOf(upright.abs() * RADIUS)
    gone = torch.minimum(upright.abs(), twist * pressed / GRAVITY)
    upright = upright - torch.sign(upright) * gone
    spin = torch.stack((turned[..., 1] / RADIUS, -turned[..., 0] / RADIUS,
                        upright), -1)
    rubbed = torch.cat((balls[..., 0:2], speed, spin), -1)
    if load is None:
      return rubbed
    return torch.where((load > 0.0).unsqueeze(-1), rubbed, balls)
