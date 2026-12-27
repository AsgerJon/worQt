"""
The small pieces the laws are made of: a net that says nothing until
taught, what such a net may make of a plain number, a length smooth at
nought, what a sigmoid turns into a share, speeds evenly spread, and what a
ball is left with once it rolls.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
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


def timesOf(net: nn.Module, asked: Tensor, span: float) -> Tensor:
  """The 'timesOf' function returns how many times its plain number a law
  has where its 'net' of one input is 'asked': from one 'span'th to 'span'
  times, whatever the net says, and once where it says nothing."""
  told = net(asked.unsqueeze(-1)).squeeze(-1)
  return torch.exp(math.log(span) * torch.tanh(told))


def lengthOf(vector: Tensor) -> Tensor:
  """The 'lengthOf' function returns the length of 'vector' along its
  last axis, smooth at nought."""
  return (vector * vector).sum(-1).add(1e-18).sqrt()


def logit(share: float) -> float:
  """The 'logit' function returns what a sigmoid turns into 'share'."""
  return float(torch.logit(torch.tensor(float(share))))


def pacesOf(law: nn.Module, least: float, most: float, count: int) -> Tensor:
  """The 'pacesOf' function returns 'count' speeds from 'least' to 'most'
  m/s, each as many times the one before it, where 'law' is kept."""
  return torch.logspace(math.log10(least), math.log10(most), count).to(
    next(law.parameters()))


def rolledOf(speed: Tensor, turned: Tensor) -> Tensor:
  """The 'rolledOf' function returns how fast a ball goes along a line once
  the cloth has rubbed it to rolling: 'speed' is how fast it goes along it
  now and 'turned' how fast its spin would roll it there. Two sevenths of
  the slip go to the speed whatever the grip, so it ends with five sevenths
  of the one and two sevenths of the other."""
  return (5.0 * speed + 2.0 * turned) / 7.0
