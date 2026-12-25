"""
The small pieces the laws are made of: a net that says nothing until
taught, vectors kept within their bounds and turned, and the share of
a friction that gives no energy.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

from typing import TYPE_CHECKING

import torch
from torch import nn

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from torch import Tensor


def denseNet(inputs: int, width: int, outputs: int) -> nn.Sequential:
  """The 'denseNet' function returns a small smooth net from 'inputs'
  numbers through two layers of 'width' to 'outputs' numbers. Its last
  layer is nought to begin with: it says nothing until taught, so a law
  built on it starts as the plain law it is written round."""
  last = nn.Linear(width, outputs)
  nn.init.zeros_(last.weight)
  nn.init.zeros_(last.bias)
  return nn.Sequential(nn.Linear(inputs, width), nn.Tanh(),
                       nn.Linear(width, width), nn.Tanh(), last)


def lengthOf(vector: Tensor) -> Tensor:
  """The 'lengthOf' function returns the length of 'vector' along its
  last axis, smooth at nought."""
  return (vector * vector).sum(-1).add(1e-18).sqrt()


def withinDisc(vector: Tensor) -> Tensor:
  """The 'withinDisc' function returns 'vector', two numbers along its
  last axis, drawn inside the unit disc: its direction kept, its length
  the hyperbolic tangent of what it was."""
  size = lengthOf(vector).unsqueeze(-1)
  return vector * torch.tanh(size) / size


def turnedBy(vector: Tensor, angle: Tensor) -> Tensor:
  """The 'turnedBy' function returns 'vector', two numbers along its
  last axis, turned by 'angle', in radians, from its first number
  towards its second."""
  cosine, sine = torch.cos(angle), torch.sin(angle)
  return torch.stack((cosine * vector[..., 0] - sine * vector[..., 1],
                      sine * vector[..., 0] + cosine * vector[..., 1]), -1)


def shareWorked(first: Tensor, second: Tensor) -> Tensor:
  """The 'shareWorked' function returns how much of a friction, from
  nought to all of it, may act without its work on its own slip passing
  nought. Along the way from none of the frictions to all of them every
  impulse and every speed changes evenly, so that work is 'first' times
  the share plus 'second' times its square, exactly; 'first' is never
  above nought, the friction being aimed against the slip it meets.
  Where 'second' is above nought the friction would at last carry its
  slip past turning round with all it had: the share stops a hair short
  of that."""
  share = torch.where(second > 0.0, (-first).clamp_min(0.0)
                      / second.clamp_min(1e-30), torch.ones_like(first))
  return (share * (1.0 - 1e-6)).clamp(0.0, 1.0)


def logit(share: float) -> float:
  """The 'logit' function returns what a sigmoid turns into 'share'."""
  return float(torch.logit(torch.tensor(float(share))))
