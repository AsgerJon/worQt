"""
TestSteppedKernels holds the compiled stepped table to the research's
own, in torch ('worQt.billiards_physics.Physics.played'), the
reference: balls through a cushion, into a corner and through each
other come out the same to a millionth of a mm, of a mm/s and of a
rad/s, on the table as nothing has taught it, on the one the game plays
by and on one of nonsense numbers, whose nets all speak; so do balls in
the air, dropped on the cloth, thrown at the cushions and over them, and
coming down on other balls, their heights with them; so do tables played
on for a while, balls everywhere on them, a ball handed in pressed into a
cushion, and balls lying still together, pressed; the cloth holds a ball
against all that pushes it together, as hard as the reference's cloth
does in ever shorter steps, and no harder; the user's first break ends
where the reference has it, to a hundred thousandth of a mm; the numbers
the stepping is written with are the research's; the pieces the nets of
one number are told in are the nets; what the writer writes is read back
number for number; a table that has learned a number the kernels know
nothing of, or lacks one they need, or whose laws do other than theirs,
or with a number that is none, is not written, the file there was left as
it was; and the writer's old word 'plain' is not taken for a file.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import contextlib
import functools
import io
import math
import random
import tempfile
from pathlib import Path

import numpy
import torch
from torch import nn

from worQt.billiards_physics import Physics
from worQt.billiards_physics import _heights as heights
from worQt.billiards_physics import _lookahead as lookahead
from worQt.billiards_physics import _physics as physicsSteps
from worQt.billiards_physics import _table_walls as tableWalls
from worQt.gaming.billiards import Ball, CaromTable, STILL, SteppedData
from worQt.gaming.billiards import steppedData
from worQt.gaming.billiards._carom_table import isParked
from worQt.gaming.billiards._stepped_data import _SPANS, _piecesOf
from worQt.gaming.billiards._stepped_data import _timesOf
from worQt.gaming.billiards._stepped_tables import SteppedTables
from worQt.gaming.billiards._stepped_writer import bothPlayed, main
from worQt.gaming.billiards._stepped_writer import taughtTable, writtenTable

from . import BilliardsTest, firstBreak

TABLE = CaromTable()
RADIUS = TABLE.radius
#  mm: how near a cushion's nose line a ball on the bed touches it, and how
#  much deeper than flush the research has two things touch.
REACH = 1000.0 * steppedData().measures['REACH']
HAIR = 1000.0 * steppedData().measures['HAIR']
NAMES = ('white', 'yellow', 'red')
KINDS = ('untaught', 'game', 'nonsense')
#  How near the two come out, in mm, mm/s and rad/s: they do ten thousand
#  times nearer (2026-12-27), a whole shot too. And how near, in mm, once
#  the kernels have put the balls to rest, which the reference never does:
#  a ball laid still would have rolled 7 millionths of a mm more.
NEAR = 1e-6
RESTED = 1e-5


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
  physics = taughtTable(kind) if kind == 'untaught' else nonsenseTable()
  with tempfile.TemporaryDirectory() as folder:
    return writtenTable(physics, kind, Path(folder) / 'table.json')


def spun(rng: random.Random, name: str, x: float, y: float, way: float,
         speed: float, high: float = 0.0, rising: float = 0.0) -> Ball:
  """The ball 'name' at 'x', 'y' going 'way', radians, at 'speed' mm/s,
  its spin drawn by 'rng': up to a rolling ball's any way round; 'high'
  mm over the cloth, 'rising' mm/s."""
  most = speed / RADIUS
  return Ball(name, x, y, STILL, speed * math.cos(way),
              speed * math.sin(way), *[rng.uniform(-most, most)
                                       for _ in range(3)], False, high,
              rising)


class TestSteppedKernels(BilliardsTest):
  """Tests for the kernels of '_stepped' and '_stepped_writer'."""

  #  The kernels may have to be compiled first, and torch plays a table
  #  slower than it goes.
  __time_out__ = 420.0

  def _heldTo(self, kind: str, tables: tuple, seconds: float,
              near: float) -> numpy.ndarray:
    """Holds the kernel to the reference on 'tables' of the table
    'kind', 'seconds' on, and returns the balls as it has them: tables by
    balls by where each is, its speed, its spin, its height and its speed
    up."""
    data = written(kind)
    mine, theirs = bothPlayed(tableOf(data), data, tables, seconds)
    self.assertTrue(numpy.isfinite(theirs).all())
    self.assertLess(numpy.abs(mine - theirs).max(), near, kind)
    places = numpy.array([[(ball.x, ball.y) for ball in balls]
                          for balls in tables])
    self.assertGreater(numpy.abs(theirs[:, :, :2] - places).max(), 1.0)
    return mine

  def test_through_a_cushion(self) -> None:
    """Balls at every cushion and into a corner, slow and fast, square
    and flat, spun any way, 40 ms on: through it and out again, the hard
    ones off the bed."""
    rng = random.Random(3)
    tables = []
    for k in range(16):
      speed = rng.uniform(300.0, 9000.0)
      lean = rng.uniform(-1.2, 1.2)
      side = k % 4
      x, y, way = ((40.0, 900.0, math.pi), (1380.0, 900.0, 0.0),
                   (500.0, 40.0, -0.5 * math.pi),
                   (500.0, 2800.0, 0.5 * math.pi))[side]
      tables.append((spun(rng, 'white', x, y, way + lean, speed),))
    tables.append((spun(rng, 'white', 45.0, 44.0, -0.75 * math.pi,
                        2500.0),))
    for kind in KINDS:
      self._heldTo(kind, tuple(tables), 0.04, NEAR)
    #  As a ball hops off the cushion, some of them.
    flown = self._heldTo('game', tuple(tables), 0.012, NEAR)
    self.assertGreater((flown[:, :, 7] > 0.0).sum(), 2)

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
    for kind in KINDS:
      self._heldTo(kind, tuple(tables), 0.003, NEAR)

  def test_in_the_air(self) -> None:
    """Twenty balls off the bed, 60 ms on: laid high and dropped, landing
    on their way along the table, thrown at the cushions low and high,
    three of them over one and off the table, and coming down on another
    ball, on it from straight above among them."""
    rng = random.Random(6)
    others = (Ball('yellow', 400.0, 700.0), Ball('red', 900.0, 2200.0))
    tables = []
    for high in (0.05, 2.0, 11.0, 30.0):
      tables.append((Ball('white', 700.0, 1400.0, STILL, 0.0, 0.0, 0.0, 0.0,
                          0.0, False, high), *others))
      tables.append((spun(rng, 'white', 700.0, 1400.0, rng.uniform(
        -3.0, 3.0), 4000.0, high, rng.uniform(-900.0, 300.0)), *others))
    for k, (high, rising) in enumerate((
        (1.0, 0.0), (8.0, 200.0), (20.0, -300.0), (38.0, 300.0),
        (60.0, 0.0), (45.0, 900.0))):
      x, y, way = ((60.0, 900.0, math.pi), (1360.0, 900.0, 0.0),
                   (500.0, 60.0, -0.5 * math.pi),
                   (500.0, 2780.0, 0.5 * math.pi))[k % 4]
      tables.append((spun(rng, 'white', x, y, way + rng.uniform(-0.4, 0.4),
                          rng.uniform(2500.0, 6000.0), high, rising),
                     *others))
    for k in range(6):
      high = 2.0 * RADIUS + 2.0 if k < 3 else 40.0
      way = rng.uniform(-math.pi, math.pi)
      far = 0.0 if k == 0 else 0.4 * RADIUS * k + (50.0 if k > 2 else 0.0)
      speed = 0.0 if k == 0 else 1500.0
      tables.append((spun(rng, 'white', 400.0 - far * math.cos(way),
                          700.0 - far * math.sin(way), way, speed, high,
                          -400.0), *others))
    self.assertEqual(len(tables), 20)
    for kind in KINDS:
      mine = self._heldTo(kind, tuple(tables), 0.06, NEAR)
      off = isParked(mine[:, 0, 0], mine[:, 0, 1])
      self.assertGreater(off.sum(), 1, kind)
      self.assertGreater((mine[:, :, 7] > 0.0).sum(), 5, kind)
      self.assertGreater(numpy.abs(mine[14:, 1, 2:4]).max(), 1.0, kind)

  def test_pressed_as_it_begins(self) -> None:
    """A ball handed in deep in a cushion, no height told, is taken as
    pressed into the cloth, as the reference takes one told without: they
    come out the same."""
    balls = ((Ball('white', 25.0, 900.0, STILL, -900.0, 300.0),),
             (Ball('white', 600.0, 2816.0, STILL, 0.0, 500.0, 0.0, 40.0),),
             (Ball('white', 29.0, 1500.0, STILL, 100.0, 0.0),))
    data = written('game')
    run = SteppedTables(data, balls, 0.02, True, 0.0, 0, 0.0)
    while not run.over():
      run.run()
    told = numpy.array([[(ball.x, ball.y, ball.vx, ball.vy, ball.wx,
                          ball.wy, ball.wz) for ball in each]
                        for each in balls])
    scales = numpy.array([1000.0] * 4 + [1.0] * 3)
    with torch.no_grad():
      after = tableOf(data).played(torch.tensor(told / scales), 0.02)
    for k, row in enumerate(after.numpy() * scales):
      ball, = run.balls(k)
      self.assertLess(numpy.abs(row[0] - numpy.array((
        ball.x, ball.y, ball.vx, ball.vy, ball.wx, ball.wy, ball.wz))).max(),
        NEAR)

  def test_pressed_together(self) -> None:
    """Balls lying still, one pressed a thousandth of a mm or three into a
    cushion and another touching it, pressed by nothing yet, in a row off
    the cushion or aslant, a third touching both or lying by: as the
    first comes out it pushes the others on, and with no ball held by the
    cloth the two have it alike."""
    apart, tables = 2.0 * RADIUS - HAIR, []
    for deep in (1e-3, 3e-3):
      foot = REACH - deep
      white = Ball('white', 700.0, foot)
      aside = Ball('yellow', 700.0 + math.sqrt(0.75) * apart,
                   foot + 0.5 * apart)
      ahead = Ball('red', 700.0, foot + apart)
      tables.append((white, aside, ahead))
      tables.append((white, Ball('yellow', 300.0, 900.0), ahead))
    for kind in KINDS:
      data = written(kind)
      mine, theirs = bothPlayed(tableOf(data), data, tuple(tables), 0.005)
      self.assertLess(numpy.abs(mine - theirs).max(), 1e-3 * NEAR, kind)
      self.assertTrue((theirs[:, :, 2:4] != 0.0).any((1, 2)).all(), kind)

  def test_held_by_the_cloth(self) -> None:
    """A ball in a cushion with another against it, on the untaught table,
    pushed by either as many times as hard as the cloth holds a ball as
    said: it lies still, and at no cost, as long as the two together push
    it no harder than that, however hard each does; and so with the other
    ball. Pushed harder, it goes. What the cloth holds is the reference's
    own: there a ball pushed more lightly only creeps, half as fast in
    steps half as long, two and a half times what each step gives it; one
    pushed harder gets as fast in either."""
    data = written('untaught')
    given = data.measures
    cloth, cushion, collision = (data.laws[name]['numbers'] for name in (
      'cloth', 'cushion', 'collision'))
    fast = given['GRAVITY'] * cloth['DRAG']
    holds = given['MASS'] * fast
    give = given['MASS'] * (math.pi / cushion['LASTS']) ** 2
    spring = 0.5 * given['MASS'] * (math.pi / collision['LASTS']) ** 2 / (
      math.sqrt(collision['DEEP']))
    for first, second, stays in (
        (0.9, 0.0, True), (0.0, 0.9, True), (1.5, 0.8, True),
        (1.9, 0.95, True), (1.2, 0.0, False), (0.0, 1.2, False),
        (2.5, 0.8, False), (0.5, 1.2, False)):
      foot = REACH - HAIR - 1000.0 * first * holds / give
      apart = 2.0 * RADIUS - HAIR - 1000.0 * (second * holds / spring) ** (
        2.0 / 3.0)
      balls = (Ball('white', 700.0, foot), Ball('red', 700.0, foot + apart))
      run = SteppedTables(data, (balls,), 60.0, True)
      while not run.over():
        run.run()
      self.assertEqual(run.balls() == balls, stays, (first, second))
      self.assertEqual(run.steps() == (0, 0, 0), stays, (first, second))
      self.assertLess(run.steps()[2], 10000, (first, second))
    reference = tableOf(data).cloth
    for share, slower in ((0.5, 0.5), (0.95, 0.5), (1.2, 1.0)):
      speeds = []
      for step in (1e-4, 5e-5):
        ball = torch.zeros((1, 7), dtype=torch.float64)
        for _ in range(round(0.05 / step)):
          ball[0, 2] += share * fast * step
          with torch.no_grad():
            ball = reference.rubbed(ball, step)
        speeds.append(float(ball[0, 2]))
      self.assertLess(abs(speeds[1] / speeds[0] - slower), 0.03, share)
      if share < 1.0:
        self.assertAlmostEqual(speeds[0] / (2.5 * share * fast * 1e-4), 1.0,
                               6)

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
    data = steppedData()
    run = SteppedTables(data, (firstBreak(),), 60.0, True)
    while not run.over():
      run.run()
    self.assertTrue(run.rests())
    self.assertGreater(run.clock(), 5.0)
    _, theirs = bothPlayed(tableOf(data), data, (firstBreak(),),
                           run.clock())
    for ball, row in zip(run.balls(), theirs[0]):
      self.assertLess(math.hypot(ball.x - row[0], ball.y - row[1]), RESTED)
      self.assertLess(numpy.abs(row[2:4]).max(), 0.002)
      self.assertEqual((ball.z, ball.vz), (0.0, 0.0))

  def test_same_numbers(self) -> None:
    """The small numbers the stepping is written with are the research's,
    and how steeply a ball presses on a cushion's top follows from the
    measures as it does there."""
    from worQt.gaming.billiards._stepped import _lookahead, _physics
    from worQt.gaming.billiards._stepped import _play, _table_walls
    for mine, theirs in (
        (_lookahead.SOONEST, lookahead._SOONEST),
        (_physics.AT_HAND, physicsSteps._AT_HAND),
        (_physics.SLIPS, physicsSteps._SLIPS),
        (_play.DONE, physicsSteps._DONE),
        (_table_walls.PASSES, tableWalls._PASSES),
        (_table_walls.AMISS, tableWalls._AMISS)):
      self.assertEqual(mine, theirs)
    physics, _, _ = steppedData().compiled()
    self.assertAlmostEqual(physics.given.STEEPEST, heights.STEEPEST, 15)

  def test_pieces(self) -> None:
    """The pieces a net of one number is told in are the net, to a few of
    the last digits, everywhere the kernels ask them; one too uneven for
    them has none, and is worked out."""
    from worQt.gaming.billiards._stepped._parts import ASKED, PIECE
    asked = numpy.random.default_rng(2).uniform(0.0, ASKED, 4000)
    for kind in ('game', 'nonsense'):
      data = written(kind)
      for (law, net), name in _SPANS.items():
        parts = data.laws[law]
        layers, span = parts['nets'][net], parts['numbers'][name]
        pieces = _piecesOf(layers, span)
        place = asked * len(pieces) / ASKED
        ways = 2.0 * (place - numpy.floor(place)) - 1.0
        told = (pieces[place.astype(int)] * numpy.vander(
          ways, PIECE, True)).sum(1)
        wanted = _timesOf(layers, span, asked)
        self.assertLess(numpy.abs(told / wanted - 1.0).max(), 1e-13)
        with torch.no_grad():
          theirs = getattr(getattr(tableOf(data), law), net)(
            torch.tensor(asked)[:, None])[:, 0]
          theirs = torch.exp(math.log(span) * torch.tanh(theirs)).numpy()
        self.assertLess(numpy.abs(theirs / wanted - 1.0).max(), 1e-13)
    jagged = [{'weights': [[4000.0]], 'biases': [-9000.0]},
              {'weights': [[1.0]], 'biases': [0.0]}]
    self.assertIsNone(_piecesOf(jagged, 4.0))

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
    with a number that is none, or whose slate's numbers do not follow
    from each other. No file is left, and one that was there is as it
    was."""
    more, less, other = Physics(), Physics(), Physics()
    more.cushion.wrapNet = nn.Linear(1, 1)
    less.collision.gripNet = nn.Identity()
    other.cushion.loadOf = lambda forces, height=None: torch.ones_like(
      forces[..., 0])
    bent, none, flat = nonsenseTable(), nonsenseTable(), Physics()
    bent.collision.damperNet[1] = nn.SiLU()
    flat.slate.turn = 0.5 * flat.slate.turn
    with torch.no_grad():
      none.cushion.springNet[0].bias[0] = math.nan
    with tempfile.TemporaryDirectory() as folder:
      path = Path(folder) / 'table.json'
      for kept in (None, 'the table there was'):
        if kept is not None:
          path.write_text(kept, 'utf-8')
        for physics, said in (
            (more, 'wrapNet'), (less, 'gripNet'), (none, 'not finite'),
            (other, 'do not play'), (bent, 'do not play'),
            (flat, 'slate.numbers.sink')):
          with self.assertRaisesRegex(ValueError, said):
            writtenTable(physics, 'wrong', path)
          left = [each.read_text('utf-8') for each in Path(folder).iterdir()]
          self.assertEqual(left, [] if kept is None else [kept])

  def test_no_file(self) -> None:
    """What stands in the file's place and is no '.json' file, the old word
    'plain' or another, is refused in words, and nothing is written."""
    for word in ('plain', 'table.txt'):
      with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / word
        with contextlib.redirect_stdout(io.StringIO()) as said:
          self.assertEqual(main('untaught', str(path)), 2)
        self.assertIn("%s' is no '.json' file" % word, said.getvalue())
        self.assertEqual(list(Path(folder).iterdir()), [])
