"""
TestSteppedKernels holds the compiled stepped table to the research's
own, in torch ('worQt.billiards_physics.Physics.played'), the
reference: balls through a cushion, into a corner and through each
other come out the same to a millionth of a mm, of a mm/s and of a
rad/s, on the table as nothing has taught it, on the one the game plays
by and on one of nonsense numbers, whose cloth's nets speak too; so do
tables played on for a while, balls everywhere on them; the user's
first break ends where the reference has it, to a thousandth of a mm;
what the writer writes is read back number for number; and a table that
has learned a number the kernels know nothing of, or lacks one they
need, or whose laws do other than theirs, or with a number that is none,
is not written, the file there was left as it was.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import functools
import math
import random
import tempfile
from pathlib import Path

import numpy
import torch
from torch import nn

from worQt.billiards_physics import Physics
from worQt.gaming.billiards import Ball, CaromTable, STILL, SteppedData
from worQt.gaming.billiards import steppedData
from worQt.gaming.billiards._stepped_tables import SteppedTables
from worQt.gaming.billiards._stepped_writer import writtenTable

from . import BilliardsTest, firstBreak

TABLE = CaromTable()
RADIUS = TABLE.radius
NAMES = ('white', 'yellow', 'red')
#  How near the two come out, in mm, mm/s and rad/s: through a hit or
#  two; and a whole shot, mm, each hit making more of what the last
#  digits differ by.
NEAR = 1e-6
WHOLE = 1e-3
#  What the numbers of a ball in the game's mm are over the research's.
SCALES = numpy.array([1000.0] * 4 + [1.0] * 3)


def tableOf(data: SteppedData) -> Physics:
  """The research's table with the numbers of 'data', in float64."""
  physics = Physics()
  held = {}
  for law, parts in data.laws.items():
    for name in physics.state_dict():
      owner, _, number = name.partition('.')
      if owner == law and number in parts['numbers']:
        held[name] = torch.tensor(parts['numbers'][number])
    for net, layers in parts['nets'].items():
      for place, layer in enumerate(layers):
        stem = '%s.%s.%d.' % (law, net, 2 * place)
        held[stem + 'weight'] = torch.tensor(layer['weights'])
        held[stem + 'bias'] = torch.tensor(layer['biases'])
  physics.load_state_dict(held)
  return physics.double()


def nonsenseTable() -> Physics:
  """A table of numbers drawn by chance, every net of it speaking."""
  physics = Physics()
  rng = random.Random(11)
  with torch.no_grad():
    for each in physics.parameters():
      drawn = [rng.gauss(0.0, 0.5) for _ in range(each.numel())]
      each.copy_(torch.tensor(drawn).reshape(each.shape))
  return physics


@functools.cache
def written(kind: str) -> SteppedData:
  """The data of the table 'kind': the 'game's own, one 'untaught', or
  one of 'nonsense' numbers, these two written and read back."""
  if kind == 'game':
    return steppedData()
  physics = Physics() if kind == 'untaught' else nonsenseTable()
  with tempfile.TemporaryDirectory() as folder:
    return writtenTable(physics, kind, Path(folder) / 'table.json')


def played(kind: str, tables: tuple, seconds: float) -> tuple:
  """The balls of 'tables' 'seconds' later as the kernel has them and
  as the reference has them, each tables by balls by seven numbers, in
  mm, mm/s and rad/s, no ball put to rest."""
  data = written(kind)
  run = SteppedTables(data, tables, seconds, True, 0.0, 0, 0.0)
  while not run.over():
    run.run()
  mine = numpy.array([[numbersOf(ball) for ball in run.balls(k)]
                      for k in range(len(tables))])
  rows = numpy.array([[numbersOf(ball) for ball in balls]
                      for balls in tables]) / SCALES
  with torch.no_grad():
    theirs = tableOf(data).played(torch.tensor(rows), seconds)
  return mine, theirs.numpy() * SCALES


def numbersOf(ball: Ball) -> list:
  """The seven numbers a ball is told by, but for its turn."""
  return [ball.x, ball.y, ball.vx, ball.vy, ball.wx, ball.wy, ball.wz]


def spun(rng: random.Random, name: str, x: float, y: float, way: float,
         speed: float) -> Ball:
  """The ball 'name' at 'x', 'y' going 'way', radians, at 'speed' mm/s,
  its spin drawn by 'rng': up to a rolling ball's any way round."""
  most = speed / RADIUS
  return Ball(name, x, y, STILL, speed * math.cos(way),
              speed * math.sin(way), *[rng.uniform(-most, most)
                                       for _ in range(3)])


class TestSteppedKernels(BilliardsTest):
  """Tests for the kernels of '_stepped' and '_stepped_writer'."""

  #  The kernels may have to be compiled first, and torch plays a table
  #  slower than it goes.
  __time_out__ = 420.0

  def _heldTo(self, kind: str, tables: tuple, seconds: float,
              near: float) -> None:
    """Holds the kernel to the reference on 'tables' of the table
    'kind', 'seconds' on."""
    mine, theirs = played(kind, tables, seconds)
    self.assertTrue(numpy.isfinite(theirs).all())
    self.assertLess(numpy.abs(mine - theirs).max(), near, kind)
    moved = numpy.array([[numbersOf(ball) for ball in balls]
                         for balls in tables])
    self.assertGreater(numpy.abs(theirs - moved).max(), 1.0)

  def test_through_a_cushion(self) -> None:
    """Balls at every cushion and into a corner, slow and fast, square
    and flat, spun any way, 40 ms on: through it and out again."""
    rng = random.Random(3)
    tables = []
    for k in range(16):
      speed = rng.uniform(300.0, 6000.0)
      lean = rng.uniform(-1.2, 1.2)
      side = k % 4
      x, y, way = ((40.0, 900.0, math.pi), (1380.0, 900.0, 0.0),
                   (500.0, 40.0, -0.5 * math.pi),
                   (500.0, 2800.0, 0.5 * math.pi))[side]
      tables.append((spun(rng, 'white', x, y, way + lean, speed),))
    tables.append((spun(rng, 'white', 45.0, 44.0, -0.75 * math.pi,
                        2500.0),))
    for kind in ('untaught', 'game', 'nonsense'):
      self._heldTo(kind, tuple(tables), 0.04, NEAR)

  def test_through_each_other(self) -> None:
    """Two balls meeting, thin and full, slow and fast, spun any way,
    and a third met by the second, 3 ms on: together and apart."""
    rng = random.Random(4)
    tables = []
    for _ in range(12):
      speed = rng.uniform(500.0, 6000.0)
      way = rng.uniform(-math.pi, math.pi)
      off = rng.uniform(-1.9, 1.9) * RADIUS
      back = math.sqrt(4.0 * RADIUS * RADIUS - off * off) + 0.3
      dx, dy = math.cos(way), math.sin(way)
      white = spun(rng, 'white', 700.0 - back * dx + off * dy,
                   1400.0 - back * dy - off * dx, way, speed)
      nx, ny = 700.0 - white.x, 1400.0 - white.y
      apart = (2.0 * RADIUS + 0.05) / math.hypot(nx, ny)
      tables.append((white, Ball('yellow', 700.0, 1400.0),
                     Ball('red', 700.0 + nx * apart,
                          1400.0 + ny * apart)))
    for kind in ('untaught', 'game', 'nonsense'):
      self._heldTo(kind, tuple(tables), 0.003, NEAR)

  def test_tables_played_on(self) -> None:
    """Six tables, three balls anywhere on each, all moving, half a
    second on."""
    rng = random.Random(5)
    tables = []
    for _ in range(6):
      tables.append(tuple(
        spun(rng, name, rng.uniform(80.0, 1340.0),
             300.0 + 900.0 * k + rng.uniform(-250.0, 250.0),
             rng.uniform(-math.pi, math.pi), rng.uniform(500.0, 5000.0))
        for k, name in enumerate(NAMES)))
    for kind in ('game', 'nonsense'):
      self._heldTo(kind, tuple(tables), 0.5, NEAR)

  def test_whole_shot(self) -> None:
    """The user's first break, played by the game's table till its balls
    are put to rest: the reference has them there too, by then no faster
    than a ball fades at its end."""
    run = SteppedTables(steppedData(), (firstBreak(),), 60.0, True)
    while not run.over():
      run.run()
    self.assertTrue(run.rests())
    self.assertGreater(run.clock(), 5.0)
    rows = numpy.array([[numbersOf(ball) for ball in firstBreak()]])
    with torch.no_grad():
      theirs = tableOf(steppedData()).played(
        torch.tensor(rows / SCALES), run.clock()).numpy()[0] * SCALES
    for ball, row in zip(run.balls(), theirs):
      self.assertLess(math.hypot(ball.x - row[0], ball.y - row[1]), WHOLE)
      self.assertLess(numpy.abs(row[2:4]).max(), 0.002)

  def test_written(self) -> None:
    """A table written is read back number for number, says what it was
    written from, and its size is the research's own."""
    physics = nonsenseTable()
    data = written('nonsense')
    self.assertEqual(data.made, 'nonsense')
    self.assertEqual(data.size(), physics.size())
    back = tableOf(data).state_dict()
    for name, value in physics.state_dict().items():
      self.assertTrue(torch.equal(back[name], value.double()), name)

  def test_not_written(self) -> None:
    """A table with a net or a number of a law the kernels know nothing
    of is refused, and one lacking a net they need; so is one whose laws
    have the very names and numbers the kernels know but do other with
    them, a cushion pressing no ball down, nets of another bend; and one
    with a number that is none. No file is left, and one that was there
    is as it was."""
    more, less, other = Physics(), Physics(), Physics()
    more.cushion.wrapNet = nn.Linear(1, 1)
    less.collision.gripNet = nn.Identity()
    other.cushion.loadOf = lambda forces: torch.ones_like(forces[..., 0])
    bent, none = nonsenseTable(), nonsenseTable()
    bent.collision.damperNet[1] = nn.SiLU()
    with torch.no_grad():
      none.cushion.springNet[0].bias[0] = math.nan
    with tempfile.TemporaryDirectory() as folder:
      path = Path(folder) / 'table.json'
      for kept in (None, 'the table there was'):
        if kept is not None:
          path.write_text(kept, 'utf-8')
        for physics, said in (
            (more, 'wrapNet'), (less, 'gripNet'), (none, 'not finite'),
            (other, 'do not play'), (bent, 'do not play')):
          with self.assertRaisesRegex(ValueError, said):
            writtenTable(physics, 'wrong', path)
          left = [each.read_text('utf-8') for each in Path(folder).iterdir()]
          self.assertEqual(left, [] if kept is None else [kept])
