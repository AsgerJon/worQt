"""
The tool that writes the stepped table's data file from a table of the
research ('worQt.billiards_physics'), which keeps what it was taught in a
file of its own. It alone needs torch and the research; the game reads the
data file. Run from the repo's root whenever the research has taught a
better table:

  PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src python -m \
    worQt.gaming.billiards._stepped_writer TABLE [FILE]

'TABLE' is the file the table is kept in, 'round-6.pt' say, or 'untaught'
for the table as nothing has taught it; 'FILE' is where the data is
written, a '.json' file, the game's own 'stepped_table.json' if not given.

A table kept before its laws were changed does not load: it has to be
taught anew. And nothing is written that the kernels would play otherwise
than the research does ('heldTo'): where its laws have changed and
'_stepped' has not followed them, the file there was stays as it was.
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

from ._carom_table import STILL, Ball, CaromTable, isParked
from ._recorder import _rowsOf
from ._stepped_data import FORM, LAWS, MEASURES, STEPPED_FILE
from ._stepped_data import SteppedData

if TYPE_CHECKING:  # pragma: no cover, no mutate
  import numpy

  from worQt.billiards_physics import Physics

#  How near the kernels and the research must come out on the tables a
#  data file is tried on, in mm, mm/s and rad/s, and how long those are
#  played, in seconds: choices. Where the laws are the same the two come
#  out a thousand times nearer (2026-12-27); where one was changed to try
#  it, mm apart.
_NEAR = 1e-6
_TRIED = 0.08
#  The word for a table as nothing has taught it, in a file's place.
UNTAUGHT = 'untaught'
#  The hits they are tried on: how fast each comes, in mm/s, how far off
#  straight on, in radians, what it rolls, as a share of rolling freely,
#  and its spin about the upright, as a share of that too. Choices: soft
#  and hard, stunned, rolling, drawn and overspun, English either way.
_HITS = ((6000.0, 0.0, 0.0, 0.0), (4000.0, 0.0, 1.0, 0.0),
         (1500.0, 0.6, 1.0, 0.8), (3000.0, -0.9, -0.8, -0.6),
         (400.0, 0.3, 1.0, -1.0), (8000.0, -0.2, 1.6, 0.5))
#  The heights they are tried at besides, in mm, and how fast the ball
#  rises there, in mm/s: one that lands before it is at the cushion or the
#  ball, one that meets it in the air, one that comes down on it, one that
#  goes over the cushion. Choices.
_FLIGHTS = ((0.3, -600.0), (6.0, 100.0), (45.0, -900.0), (40.0, 900.0))


def taughtTable(kept: str | Path) -> Physics:
  """The 'taughtTable' function returns the research's table with the
  numbers kept in the file 'kept', or, for 'UNTAUGHT', as nothing has
  taught it."""
  import torch

  from worQt.billiards_physics import Physics
  physics = Physics()
  if str(kept) != UNTAUGHT:
    physics.load_state_dict(torch.load(Path(kept)))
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
  balls through every cushion and through each other, on the bed
  ('triedTables') and in the air ('triedFlights'), to '_NEAR' after
  '_TRIED' seconds. The names of what is learned do not tell a law that
  has changed; how the balls come out does."""
  parted = []
  for tables in (triedTables(), triedFlights()):
    mine, theirs = bothPlayed(physics, data, tables, _TRIED)
    parted.extend(abs(mine - theirs).max((1, 2)).tolist())
  if not all(each < _NEAR for each in parted):
    raise ValueError(
      'the kernels do not play this table as the research does: after '
      '%.2f s the balls are up to %.3g mm, mm/s or rad/s apart, table '
      "for table %s; have '_stepped' follow the research first"
      % (_TRIED, max(parted), ' '.join('%.1g' % each for each in parted)))


def bothPlayed(physics: Physics, data: SteppedData, tables: tuple,
               seconds: float) -> tuple[numpy.ndarray, numpy.ndarray]:
  """The 'bothPlayed' function returns the balls of 'tables' 'seconds'
  later as the kernels have them by the numbers of 'data', no ball put to
  rest, and as the research's table 'physics' does in float64: each tables
  by balls by nine numbers, where it is, its speed, its spin, its height
  and its speed up, in mm, mm/s and rad/s. A ball off the table is told
  where it lies aside by both."""
  import numpy
  import torch

  from worQt.billiards_physics import offOf

  from ._stepped_tables import _SCALES, _TOLD, SteppedTables
  run = SteppedTables(data, tables, seconds, True, 0.0, 0, 0.0)
  while not run.over():
    run.run()
  mine = numpy.array([_rowsOf(run.balls(k)) for k in range(len(tables))])
  rows = numpy.array([_rowsOf(balls) for balls in tables])[:, :, _TOLD]
  #  What the research makes of plain numbers alone, a ball's reach where
  #  another is off the table, is of torch's own kind, and half as fine.
  kind = torch.get_default_dtype()
  torch.set_default_dtype(torch.float64)
  try:
    with torch.no_grad():
      after = copy.deepcopy(physics).double().played(
        torch.tensor(rows / _SCALES), seconds)
  finally:
    torch.set_default_dtype(kind)
  theirs, mine = after.numpy() * _SCALES, mine[:, :, _TOLD]
  gone = offOf(after).numpy() & isParked(mine[:, :, 0], mine[:, :, 1])
  theirs[gone, 0:2] = mine[gone, 0:2]
  return mine, theirs


def triedFlights() -> tuple[tuple[Ball, ...], ...]:
  """The 'triedFlights' function returns the tables of 'triedTables' with
  the ball sent off the bed, each at a height of '_FLIGHTS' in turn, and
  one more: a ball dropped beside two lying still."""
  tables = []
  for k, (white, *others) in enumerate(triedTables()):
    high, rising = _FLIGHTS[(k // 2) % len(_FLIGHTS)]
    tables.append((Ball(
      white.name, white.x, white.y, white.turn, white.vx, white.vy, white.wx,
      white.wy, white.wz, False, high, rising), *others))
  dropped = Ball('white', 700.0, 1400.0, STILL, 0.0, 0.0, 0.0, 0.0, 0.0,
                 False, 5.0)
  return (*tables, (dropped, *tables[0][1:]))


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
  if len(left) > 1:
    print(__doc__)
    return 2
  if left and Path(left[0]).suffix != '.json':
    #  The word 'plain' stood in this place once (2026-12-26): taken for a
    #  file, it would be written, and the game's own table stay as it was.
    print("'%s' is no '.json' file to write the data to\n%s"
          % (left[0], __doc__))
    return 2
  data = writtenTable(taughtTable(kept), Path(kept).name,
                      left[0] if left else None)
  print("'%s' written: %s, %d numbers learned" % (data.path, data.made,
                                                  data.size()))
  return 0


if __name__ == '__main__':
  sys.exit(main(*sys.argv[1:]))
