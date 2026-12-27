"""
SteppedData is the numbers the stepped table is played by, read from a
data file: the measures it takes as given and what its laws have
learned, their nets with the shapes they have.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import functools
import json
import math
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from collections.abc import Iterator

#  The data file the game plays by, beside this module
#  ('_stepped_writer' writes it).
STEPPED_FILE = Path(__file__).parent / 'stepped_table.json'
#  What a data file says it is, so any other is refused.
FORM = 'worQt stepped table 1'
#  The measures a file holds, by the research's names ('_measures').
MEASURES = ('RADIUS', 'MASS', 'GRAVITY', 'NOSE', 'LENGTH', 'WIDTH',
            'INERTIA', 'SINE', 'COSINE', 'TANGENT', 'REACH', 'STEP',
            'FINE', 'FINEST', 'DEEPEST', 'CLOSEST')
#  Each law by the name 'Physics' has it by: the numbers it is written
#  with, those it has learned, and its nets, each with how many numbers
#  the compiled law asks it of. A file with one more or one less than
#  these is refused: the kernels would not know of it.
LAWS = {
  'cloth': (('GRIP', 'DRAG', 'TWIST', 'SPAN'), (),
            {'gripNet': 2, 'dragNet': 1, 'twistNet': 2}),
  'cushion': (('LASTS', 'SPAN', 'DAMPEST', 'LEAST_DAMPED', 'TIGHTEST',
               'EASE', 'DEEP'),
              ('damperRaw', 'upGripRaw', 'alongGripRaw'),
              {'springNet': 1, 'damperNet': 2}),
  'collision': (('LASTS', 'SPAN', 'DAMPEST', 'LEAST_DAMPED', 'TIGHTEST',
                 'GRIP', 'EASE', 'DEEP'), ('damperRaw',),
                {'springNet': 1, 'damperNet': 2, 'gripNet': 1})}
#  How near a measure that follows from others must be to what they make
#  it, as a share of it: a rounding's worth, a choice.
_ALIKE = 1e-12


class SteppedData:
  """
  SteppedData is the numbers the stepped table is played by: the data
  file at 'path', read and looked through as it is made. 'made' says
  which table of the research it was written from, and how; 'measures'
  are the table's and the balls' own, by the research's names, in
  metres, kilograms and seconds; 'laws' holds for the 'cloth', the
  'cushion' and the 'collision' the numbers they are written with and
  those they have learned, and their nets, each its layers in order,
  each layer its 'weights', row by row, and its 'biases'. How many
  layers a net has and how wide they are is the file's to say.

  A file that is not there raises 'FileNotFoundError'; one that is not
  such a file, that lacks a number the laws need or holds one they know
  nothing of, whose nets do not fit together, or whose numbers no table
  could have, 'ValueError', which says what is wrong. Nothing is ever
  put in a missing number's place. What no table could have: a measure,
  or a number a law is written with, not above nought; steps of time
  not each as short as the one before it; and a measure another than
  those it follows from make it, the moment of inertia of the ball's
  mass and radius, the lean at the nose of its height.

  'compiled' hands the numbers to Warp, once. 'steppedData' reads a
  file once, however often it is asked for.
  """

  __slots__ = ('path', 'made', 'measures', 'laws', '__warp_side__')

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  CONSTRUCTORS   # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def __init__(self, path: str | Path) -> None:
    """The '__init__' method reads the data file at 'path' and looks it
    through."""
    self.path = str(path)
    text = Path(path).read_text('utf-8')
    try:
      held = json.loads(text)
    except ValueError as error:
      raise self._refused('it is no JSON: %s' % error) from error
    if not isinstance(held, dict) or held.get('form') != FORM:
      raise self._refused("it does not say it is a '%s'" % FORM)
    self._sameNames('the file', held, ('form', 'made', 'measures', *LAWS))
    self.made = held['made']
    self.measures = self._numbersOf('measures', held['measures'], MEASURES)
    self._aboveNought('measures', self.measures, MEASURES)
    self._measuresAgree()
    self.laws = {name: self._lawOf(name, held[name]) for name in LAWS}
    self.__warp_side__ = None

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PUBLIC METHODS   # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def size(self, ) -> int:
    """The 'size' method returns how many numbers are learned."""
    count = sum(len(LAWS[name][1]) for name in LAWS)
    return count + sum(len(_flatOf(layers, 0))
                       for _, _, layers in self._nets())

  def compiled(self, ) -> tuple:
    """The 'compiled' method returns what the kernel 'played' is handed
    of the numbers: the 'Physics' of '_stepped._physics', every net's
    numbers in one array, and how wide the widest is laid out. A push on a
    ball lying still that the cloth holds it against ('holds') is the
    least a taught cloth can brake a roll with."""
    if self.__warp_side__ is None:
      self.__warp_side__ = self._compiled()
    return self.__warp_side__

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PRIVATE METHODS  # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _compiled(self, ) -> tuple:
    """Returns the numbers laid out for the kernels ('compiled')."""
    #  The kernels' module is loaded before Warp is started, though
    #  nothing of it is used here: it tells Warp to say nothing, else a
    #  worker's first shot writes Warp's banner into the game's output.
    from ._stepped import _play  # noqa: F401
    import warp as wp

    from ._stepped._physics import Physics
    wp.init()
    physics = Physics()
    given = self.measures
    for name in MEASURES:
      if name != 'NOSE':
        setattr(physics.given, name, given[name])
    flat, widest = [], 1
    for name in LAWS:
      for number, value in self.laws[name]['numbers'].items():
        setattr(getattr(physics, name), number, value)
    for name, net, layers in self._nets():
      shape = getattr(getattr(physics, name), net)
      shape.first = len(flat)
      shape.inputs = len(layers[0]['weights'][0])
      shape.width = len(layers[0]['weights'])
      shape.wide = shape.width + -shape.width % 4
      shape.layers = len(layers) - 1
      shape.says = 1 if any(_flatOf(layers[-1:], 0)) else 0
      flat.extend(_flatOf(layers[:1], 0))
      flat.extend(_flatOf(layers[1:], shape.wide - shape.width))
      widest = max(widest, shape.wide)
    cloth = self.laws['cloth']['numbers']
    physics.holds = given['MASS'] * given['GRAVITY'] * (
      5.0 / 7.0 * cloth['DRAG'] / cloth['SPAN'])
    numbers = wp.array(flat, wp.float64, None, None, None, None, 'cpu')
    return physics, numbers, widest

  def _nets(self, ) -> Iterator[tuple]:
    """Yields every net: its law's name, its own, and its layers."""
    for name in LAWS:
      for net, layers in self.laws[name]['nets'].items():
        yield name, net, layers

  def _refused(self, reason: str) -> ValueError:
    """Returns the error a file that will not do is refused with."""
    return ValueError("'%s' is no data file the stepped table can be "
                      'played by: %s' % (self.path, reason))

  def _sameNames(self, where: str, held: object, names: tuple) -> None:
    """Raises unless 'held', of 'where' in the file, holds a value for
    each of 'names' and for no other."""
    if not isinstance(held, dict):
      raise self._refused("'%s' is no table of names" % where)
    missing = [name for name in names if name not in held]
    strange = [name for name in held if name not in names]
    if missing or strange:
      raise self._refused('%s lacks %r, and holds %r, which the kernels '
                          'know nothing of' % (where, missing, strange))

  def _numbersOf(self, where: str, held: dict, names: tuple) -> dict:
    """Returns the numbers 'names' of 'held', each looked at."""
    self._sameNames(where, held, names)
    return {name: self._numberOf('%s.%s' % (where, name), held[name])
            for name in names}

  def _aboveNought(self, where: str, numbers: dict, names: tuple) -> None:
    """Raises unless each of 'names' of 'numbers', of 'where' in the
    file, is above nought."""
    for name in names:
      if not numbers[name] > 0.0:
        raise self._refused('%s.%s is %r, not above nought'
                            % (where, name, numbers[name]))

  def _measuresAgree(self, ) -> None:
    """Raises unless the steps of time are each as short as the one
    before it, and the measures that follow from others are what those
    make them."""
    given = self.measures
    if not given['FINEST'] <= given['FINE'] <= given['STEP']:
      raise self._refused(
        'measures.STEP, FINE and FINEST are %r, %r and %r, not each as '
        'short as the one before it'
        % (given['STEP'], given['FINE'], given['FINEST']))
    radius = given['RADIUS']
    sine = (given['NOSE'] - radius) / radius
    if not 0.0 < sine < 1.0:
      raise self._refused('measures.NOSE is %r, not between the middle '
                          'and the top of a ball of radius %r'
                          % (given['NOSE'], radius))
    cosine = math.sqrt(1.0 - sine * sine)
    follows = {'INERTIA': 0.4 * given['MASS'] * radius * radius,
               'SINE': sine, 'COSINE': cosine, 'TANGENT': sine / cosine,
               'REACH': radius * cosine}
    for name, value in follows.items():
      if abs(given[name] - value) > _ALIKE * value:
        raise self._refused('measures.%s is %r, and not the %r the others '
                            'make it' % (name, given[name], value))

  def _numberOf(self, where: str, value: object) -> float:
    """Returns 'value', of 'where' in the file, a finite number."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
      raise self._refused('%s is %r, no number' % (where, value))
    if not math.isfinite(value):
      raise self._refused('%s is %r, not finite' % (where, value))
    return float(value)

  def _lawOf(self, name: str, held: dict) -> dict:
    """Returns the law 'name' of the file, looked through."""
    written, learned, nets = LAWS[name]
    self._sameNames(name, held, ('numbers', 'nets'))
    numbers = self._numbersOf('%s.numbers' % name, held['numbers'],
                              (*written, *learned))
    self._aboveNought('%s.numbers' % name, numbers, written)
    self._sameNames('%s.nets' % name, held['nets'], tuple(nets))
    return {'numbers': numbers,
            'nets': {net: self._netOf('%s.%s' % (name, net),
                                      held['nets'][net], inputs)
                     for net, inputs in nets.items()}}

  def _netOf(self, where: str, held: object, inputs: int) -> list:
    """Returns the net 'where' of the file, asked of 'inputs' numbers,
    looked through: at least two layers, all but the last as wide as
    the first, each taking what the one before it gives, the last
    telling one number."""
    if not isinstance(held, list) or len(held) < 2:
      raise self._refused('%s is no net of two layers or more' % where)
    layers, takes, width = [], inputs, None
    for number, layer in enumerate(held):
      place = '%s layer %d' % (where, number)
      self._sameNames(place, layer, ('weights', 'biases'))
      rows, biases = layer['weights'], layer['biases']
      if not all(isinstance(each, list) for each in (rows, biases)) or (
          not all(isinstance(row, list) for row in rows)):
        raise self._refused('%s should be rows of weights and a row of '
                            'biases, each a list' % place)
      if width is None:
        width = len(rows)
      gives = 1 if number == len(held) - 1 else width
      if not gives or [len(row) for row in rows] != [takes] * gives or (
          len(biases) != gives):
        raise self._refused('%s should be %d rows of %d weights and %d '
                            'biases' % (place, gives, takes, gives))
      layers.append({
        'weights': [[self._numberOf(place, value) for value in row]
                    for row in rows],
        'biases': [self._numberOf(place, value) for value in biases]})
      takes = gives
    return layers


def steppedData(path: str | Path = None) -> SteppedData:
  """The 'steppedData' function returns the data of the file at 'path',
  the game's own if not given: read once, and again only if the file
  has been written anew since."""
  file = Path(STEPPED_FILE if path is None else path).resolve()
  stat = file.stat()
  return _readOnce(str(file), stat.st_mtime_ns, stat.st_size)


@functools.lru_cache(maxsize=8)
def _readOnce(path: str, stamp: int, size: int) -> SteppedData:
  """Returns the data of the file at 'path' as it was written at
  'stamp', 'size' bytes long."""
  return SteppedData(path)


def _flatOf(layers: list, spare: int) -> list:
  """Returns the numbers of a net's 'layers' in the order the kernels
  read them: layer after layer, the weights row by row, each with
  'spare' noughts after it, then the biases."""
  out = []
  for layer in layers:
    for row in layer['weights']:
      out.extend((*row, *[0.0] * spare))
    out.extend(layer['biases'])
  return out
