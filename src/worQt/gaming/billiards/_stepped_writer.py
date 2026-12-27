"""
The tool that writes the stepped table's data file from a table of the
research ('worQt.billiards_physics'), which keeps what it was taught in
'round-N.pt'. It alone needs torch and the research; the game reads the
file. Run from the repo's root whenever the research has taught a
better table:

  PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src python -m \
    worQt.gaming.billiards._stepped_writer TABLE.pt [plain] [FILE]

'TABLE.pt' is the table kept, 'previews/billiards-research/round-6.pt'
say; 'plain' as the second word puts its cloth back to the plain laws,
the cloth nets' numbers at nought; 'FILE' is where it is written, the
game's own 'stepped_table.json' if not given. The file in the package
was written with

  ... _stepped_writer previews/billiards-research/round-6.pt plain

as the cloth round 6 was taught is false: a stun ball slides three
times too far on it (2026-12-26). Once a table is taught with a cloth
that holds, leave 'plain' out.

Nothing is written that the kernels would play otherwise than the
research does ('heldTo'): where its laws have changed and '_stepped' has
not followed them, the file there was stays as it was.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import copy
import json
import math
import os
import sys
from pathlib import Path
from typing import TYPE_CHECKING

from ._carom_table import STILL, Ball, CaromTable
from ._stepped_data import FORM, LAWS, MEASURES, STEPPED_FILE
from ._stepped_data import SteppedData

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from worQt.billiards_physics import Physics

#  How near the kernels and the research must come out on the tables a
#  data file is tried on, in mm, mm/s and rad/s, and how long those are
#  played, in seconds: choices. Where the laws are the same the two come
#  out ten thousand times nearer (2026-12-26); where one was changed to
#  try it, mm apart.
_NEAR = 1e-6
_TRIED = 0.08
#  The hits they are tried on: how fast each comes, in mm/s, how far off
#  straight on, in radians, what it rolls, as a share of rolling freely,
#  and its spin about the upright, as a share of that too. Choices: soft
#  and hard, stunned, rolling, drawn and overspun, English either way.
_HITS = ((6000.0, 0.0, 0.0, 0.0), (4000.0, 0.0, 1.0, 0.0),
         (1500.0, 0.6, 1.0, 0.8), (3000.0, -0.9, -0.8, -0.6),
         (400.0, 0.3, 1.0, -1.0), (8000.0, -0.2, 1.6, 0.5))


def taughtTable(kept: str | Path, plainCloth: bool) -> Physics:
  """The 'taughtTable' function returns the research's table with the
  numbers kept in the file 'kept'; with 'plainCloth' its cloth is the
  plain laws', every number of the cloth's nets nought."""
  import torch

  from worQt.billiards_physics import Physics
  physics = Physics()
  physics.load_state_dict(torch.load(Path(kept)))
  if plainCloth:
    with torch.no_grad():
      for each in physics.cloth.parameters():
        each.zero_()
  return physics


def writtenTable(physics: Physics, made: str,
                 path: str | Path = None) -> SteppedData:
  """The 'writtenTable' function writes the research's table 'physics'
  to the data file at 'path', the game's own if not given, 'made'
  saying in words which table it is, and returns it read back. A table
  that has learned a number the kernels know nothing of, or has no
  longer one they need, raises, and so does one the kernels do not play
  as the research does ('heldTo') or whose numbers no table could have
  ('SteppedData'), the file there was left as it was: the kernels are
  then to follow the research first."""
  from worQt.billiards_physics import _measures
  path = Path(STEPPED_FILE if path is None else path)
  learned = {name: value.detach().cpu().double()
             for name, value in physics.state_dict().items()}
  held = {'form': FORM, 'made': str(made),
          'measures': {name: float(getattr(_measures, name))
                       for name in MEASURES}}
  for law, (written, taught, nets) in LAWS.items():
    owner = getattr(physics, law)
    numbers = {name: float(getattr(owner, name)) for name in written}
    for name in taught:
      numbers[name] = float(learned.pop('%s.%s' % (law, name)))
    held[law] = {'numbers': numbers,
                 'nets': {net: _layersOf(learned, '%s.%s.' % (law, net))
                          for net in nets}}
  if learned:
    raise ValueError('the table has learned numbers the kernels know '
                     'nothing of: %r' % (sorted(learned),))
  lines = ['%s: %s' % (json.dumps(name), json.dumps(value))
           for name, value in held.items()]
  #  Written beside it first, and put in its place only once looked
  #  through and tried: the game may be playing by the one there is.
  beside = path.with_name('%s.%d.new' % (path.name, os.getpid()))
  try:
    beside.write_text('{\n%s\n}\n' % ',\n'.join(lines), 'utf-8')
    heldTo(physics, SteppedData(beside))
    os.replace(beside, path)
  finally:
    beside.unlink(True)
  return SteppedData(path)


def heldTo(physics: Physics, data: SteppedData) -> None:
  """The 'heldTo' function raises unless the kernels, by the numbers of
  'data', play as the research's table 'physics' does, both in float64:
  balls through every cushion and through each other ('triedTables'), to
  '_NEAR' after '_TRIED' seconds. The names of what is learned do not
  tell a law that has changed; how the balls come out does."""
  import numpy
  import torch

  from ._stepped_tables import SteppedTables
  tables = triedTables()
  run = SteppedTables(data, tables, _TRIED, True, 0.0, 0, 0.0)
  while not run.over():
    run.run()
  scales = numpy.array([1000.0] * 4 + [1.0] * 3)
  rows = numpy.array([_rowsOf(balls) for balls in tables]) / scales
  with torch.no_grad():
    theirs = copy.deepcopy(physics).double().played(
      torch.tensor(rows), _TRIED).numpy()[:, :, :7] * scales
  mine = numpy.array([_rowsOf(run.balls(k)) for k in range(len(tables))])
  parted = numpy.abs(mine - theirs).max((1, 2))
  if not (parted < _NEAR).all():
    raise ValueError(
      'the kernels do not play this table as the research does: after '
      '%.2f s the balls are up to %.3g mm, mm/s or rad/s apart, table '
      "for table %s; have '_stepped' follow the research first"
      % (_TRIED, parted.max(), ' '.join('%.1g' % each
                                        for each in parted)))


def triedTables() -> tuple[tuple[Ball, ...], ...]:
  """The 'triedTables' function returns the tables a data file is tried
  on, three balls on each: every hit of '_HITS' at a cushion, each
  cushion in turn, and at a ball with another behind it."""
  table = CaromTable()
  radius, middle = table.radius, (0.5 * table.width, 0.5 * table.length)
  apart = 2.0 * radius + 0.05
  tables = []
  for k, hit in enumerate(_HITS):
    way = 0.5 * math.pi * (k % 4)
    dx, dy = math.cos(way), math.sin(way)
    room = radius + 5.0
    place = (middle[0] + round(dx) * (middle[0] - room),
             middle[1] + round(dy) * (middle[1] - room))
    tables.append((_sent(place, way, hit), Ball('yellow', 400.0, 900.0),
                   Ball('red', 1000.0, 1900.0)))
    tables.append((_sent(middle, way, hit), Ball(
      'yellow', middle[0] + (apart + 1.0) * dx,
      middle[1] + (apart + 1.0) * dy), Ball(
        'red', middle[0] + (2.0 * apart + 1.0) * dx - 20.0 * dy,
        middle[1] + (2.0 * apart + 1.0) * dy + 20.0 * dx)))
  return tuple(tables)


def _sent(place: tuple[float, float], way: float, hit: tuple) -> Ball:
  """Returns the ball white at 'place', sent as 'hit' of '_HITS' has it,
  'way' being straight on."""
  speed, off, roll, side = hit
  dx, dy = math.cos(way + off), math.sin(way + off)
  spin = speed / CaromTable().radius
  return Ball('white', *place, STILL, speed * dx, speed * dy,
              -roll * spin * dy, roll * spin * dx, side * spin)


def _rowsOf(balls: tuple[Ball, ...]) -> list:
  """Returns the seven numbers each of 'balls' is told by but for its
  turn, in mm, mm/s and rad/s."""
  return [[ball.x, ball.y, ball.vx, ball.vy, ball.wx, ball.wy, ball.wz]
          for ball in balls]


def _layersOf(learned: dict, stem: str) -> list:
  """Takes the net whose numbers' names begin with 'stem' out of
  'learned' and returns its layers, in order, as the data file holds
  them ('denseNet': layers of weights and biases, a tangent between)."""
  places = sorted({int(name[len(stem):].partition('.')[0])
                   for name in learned if name.startswith(stem)})
  if not places:
    raise ValueError("the table has no net '%s'" % stem.rstrip('.'))
  return [{'weights': learned.pop('%s%d.weight' % (stem, place)).tolist(),
           'biases': learned.pop('%s%d.bias' % (stem, place)).tolist()}
          for place in places]


def main(*words: str) -> int:
  """The 'main' function writes the data file as 'words' ask, said in
  the module's own words, and tells what it wrote; it returns two where
  it does not understand them, else nought."""
  left = list(words)
  if not left or left[0].startswith('-'):
    print(__doc__)
    return 2
  kept = left.pop(0)
  plain = left[:1] == ['plain']
  if plain:
    left.pop(0)
  if len(left) > 1:
    print(__doc__)
    return 2
  made = '%s%s' % (Path(kept).name,
                   ', its cloth put back to the plain laws' if plain
                   else '')
  data = writtenTable(taughtTable(kept, plain), made,
                      left[0] if left else None)
  print("'%s' written: %s, %d numbers learned" % (data.path, data.made,
                                                  data.size()))
  return 0


if __name__ == '__main__':
  sys.exit(main(*sys.argv[1:]))
