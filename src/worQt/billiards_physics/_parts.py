"""
The small pieces the laws are made of: a net that says nothing until
taught, a length smooth at nought, and what a sigmoid turns into a
share.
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


def logit(share: float) -> float:
  """The 'logit' function returns what a sigmoid turns into 'share'."""
  return float(torch.logit(torch.tensor(float(share))))
