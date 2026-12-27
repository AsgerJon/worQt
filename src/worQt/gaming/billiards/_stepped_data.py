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

import numpy

from ._kernel_loading import kernelsLoaded

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from collections.abc import Iterator

#  The data file the game plays by, beside this module
#  ('_stepped_writer' writes it).
STEPPED_FILE = Path(__file__).parent / 'stepped_table.json'
#  What a data file says it is, so any other is refused: these words and
#  the number of the format, one more whenever the kernels ask for other
#  numbers. 1 was the table whose balls never left the bed; 2, of
#  2026-12-27, has the slate, heights and the laws taught with them.
_STEM = 'worQt stepped table '
FORMAT = 2
FORM = _STEM + str(FORMAT)
#  The measures a file holds, by the research's names ('_measures').
MEASURES = ('RADIUS', 'MASS', 'GRAVITY', 'NOSE', 'LENGTH', 'WIDTH',
            'INERTIA', 'SINE', 'COSINE', 'TANGENT', 'REACH', 'BACK',
            'CREST', 'STEP', 'FINE', 'FINEST', 'HAIR', 'DEEPEST',
            'CLOSEST', 'SUNK')
#  Each law by the name 'Physics' has it by: the numbers it is written
#  with, those it has learned, and its nets, each with how many numbers
#  the compiled law asks it of. A file with one more or one less than
#  these is refused: the kernels would not know of it. The slate's are
#  worked out by its law as it is made, from choices of its own.
LAWS = {
  'cloth': (('GRIP', 'DRAG', 'TWIST', 'SPAN', 'GRIP_SPAN'), (),
            {'gripNet': 1, 'dragNet': 1, 'twistNet': 1}),
  'cushion': (('LASTS', 'SPAN', 'DAMPEST', 'LEAST_DAMPED', 'SOFT',
               'PACKED', 'HARD', 'TIGHTEST', 'EASE', 'DEEP'),
              ('damperRaw', 'upGripRaw', 'alongGripRaw'),
              {'springNet': 1, 'damperNet': 2}),
  'collision': (('LASTS', 'SPAN', 'SPRING_SPAN', 'DAMPEST',
                 'LEAST_DAMPED', 'SOFT', 'TIGHTEST', 'GRIP', 'SLOW_GRIP',
                 'FADES', 'EASE', 'DEEP', 'FAINT'),
                ('springRaw', 'damperRaw'), {'damperNet': 2, 'gripNet': 1}),
  'slate': (('BEAT', 'turn', 'sink', 'eased'), (), {})}
#  By which number of its law each net of one input is held, and so how many
#  times its plain number the law has at the most ('timesOf').
_SPANS = {('cloth', 'gripNet'): 'GRIP_SPAN', ('cloth', 'dragNet'): 'SPAN',
          ('cloth', 'twistNet'): 'SPAN', ('cushion', 'springNet'): 'SPAN',
          ('collision', 'gripNet'): 'SPAN'}
#  In how many pieces such a net is told, and how far a piece may be from
#  the net itself, as a share: choices. The nets taught until 2026-12-27
#  are told to 1e-15; one too uneven for it is worked out instead, which
#  only takes longer.
_PIECES = 2048
_TELLS = 1e-13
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
  'cushion', the 'collision' and the 'slate' the numbers they are written
  with and those they have learned, and their nets, each its layers in
  order, each layer its 'weights', row by row, and its 'biases'. How many
  layers a net has and how wide they are is the file's to say.

  A file that is not there raises 'FileNotFoundError'; one that is not
  such a file, that is of another 'FORMAT', that lacks a number the laws
  need or holds one they know nothing of, whose nets do not fit together,
  or whose numbers no table could have, 'ValueError', which says what is
  wrong. Nothing is ever put in a missing number's place. What no table
  could have: a measure, or a number a law is written with, not above
  nought; steps of time not each as short as the one before it; a
  cushion's top no higher at its back than at its nose; a slate that
  stops a ball dead, or gives back more than it took; and a number
  another than those it follows from make it, the moment of inertia of
  the ball's mass and radius, the lean at the nose of its height, how far
  a ball lying still presses the slate in of how fast the slate answers.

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
    self._sameForm(held)
    self._sameNames('the file', held, ('form', 'made', 'measures', *LAWS))
    self.made = held['made']
    self.measures = self._numbersOf('measures', held['measures'], MEASURES)
    self._aboveNought('measures', self.measures, MEASURES)
    self._measuresAgree()
    self.laws = {name: self._lawOf(name, held[name]) for name in LAWS}
    self._slateAgrees()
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
    numbers in one array, the pieces of those of one input after them
    ('timesOf'), and how wide the widest is laid out."""
    if self.__warp_side__ is None:
      self.__warp_side__ = self._compiled()
    return self.__warp_side__

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PRIVATE METHODS  # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _compiled(self, ) -> tuple:
    """Returns the numbers laid out for the kernels ('compiled')."""
    #  The kernels' module is imported before Warp is started: it tells
    #  Warp to say nothing, else a worker's first shot writes Warp's
    #  banner into the game's output.
    from ._stepped import _play
    import warp as wp

    from ._stepped._parts import PIECE
    from ._stepped._physics import Physics
    kernelsLoaded(_play)
    physics = Physics()
    given = self.measures
    for name in MEASURES:
      setattr(physics.given, name, given[name])
    physics.given.STEEPEST = given['BACK'] / math.hypot(
      given['BACK'], given['CREST'] - given['NOSE'])
    flat, pieces, widest = [], [], 1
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
      if shape.says and shape.inputs == 1:
        told = _piecesOf(layers, self.laws[name]['numbers'][
          _SPANS[name, net]])
        shape.pieces = 0 if told is None else _PIECES
        #  Counted from the first of all the pieces, until it is known where
        #  those begin.
        shape.table = PIECE * _PIECES * len(pieces)
        pieces.extend([] if told is None else [told])
    for name, net, _ in self._nets():
      getattr(getattr(physics, name), net).table += len(flat)
    flat = numpy.concatenate((flat, *(each.ravel() for each in pieces)))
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

  def _sameForm(self, held: object) -> None:
    """Raises unless 'held', what a file holds, says it is a stepped
    table of the very 'FORMAT' the kernels play by."""
    form = held.get('form') if isinstance(held, dict) else None
    if form == FORM:
      return
    if isinstance(form, str) and form.startswith(_STEM):
      raise self._refused(
        'it is of format %s, and the game now plays by format %d: write '
        "it anew from a table of the research with '_stepped_writer'"
        % (form[len(_STEM):], FORMAT))
    raise self._refused("it does not say it is a '%s'" % FORM)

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
    if not given['CREST'] > given['NOSE']:
      raise self._refused('measures.CREST is %r, not above the nose at %r'
                          % (given['CREST'], given['NOSE']))
    cosine = math.sqrt(1.0 - sine * sine)
    self._follow('measures', given, {
      'INERTIA': 0.4 * given['MASS'] * radius * radius, 'SINE': sine,
      'COSINE': cosine, 'TANGENT': sine / cosine, 'REACH': radius * cosine})

  def _slateAgrees(self, ) -> None:
    """Raises unless the slate's damper is one a ball comes back from,
    slower than it came, and a ball lying still presses the slate in as
    far as its weight does."""
    slate, gravity = self.laws['slate']['numbers'], self.measures['GRAVITY']
    share = 0.5 * slate['eased'] * gravity / slate['turn']
    if not share < 1.0:
      raise self._refused('slate.numbers.eased is %r, a damper that stops '
                          'a ball dead' % slate['eased'])
    self._follow('slate.numbers', slate,
                 {'sink': gravity / slate['turn'] ** 2})

  def _follow(self, where: str, numbers: dict, follows: dict) -> None:
    """Raises unless the 'numbers' of 'where' in the file are what
    'follows' from others has them be."""
    for name, value in follows.items():
      if abs(numbers[name] - value) > _ALIKE * value:
        raise self._refused('%s.%s is %r, and not the %r the others make it'
                            % (where, name, numbers[name], value))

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


def _timesOf(layers: list, span: float, asked: numpy.ndarray
             ) -> numpy.ndarray:
  """Returns how many times its plain number a law has where its net of one
  input, 'layers', is 'asked', from one 'span'th to 'span' times
  ('timesOf')."""
  told = asked[:, None]
  for layer in layers[:-1]:
    told = numpy.tanh(told @ numpy.array(layer['weights']).T
                      + numpy.array(layer['biases']))
  told = told @ numpy.array(layers[-1]['weights']).T + numpy.array(
    layers[-1]['biases'])
  return numpy.exp(math.log(span) * numpy.tanh(told[:, 0]))


def _piecesOf(layers: list, span: float) -> numpy.ndarray | None:
  """Returns what '_timesOf' makes of a net from nought to 'ASKED' as
  '_PIECES' polynomials end to end, a row of 'PIECE' numbers each, by the
  powers of the way through the piece from minus one to one: each goes
  through the net's own answers at Chebyshev's places in its piece. 'None'
  where one is further from the net between those than '_TELLS'."""
  from ._stepped._parts import ASKED, PIECE
  wide = ASKED / _PIECES
  middles = (numpy.arange(_PIECES) + 0.5)[:, None] * wide

  def at(ways: numpy.ndarray) -> numpy.ndarray:
    """What the net has every piece be at 'ways', pieces by ways."""
    asked = middles + 0.5 * wide * ways
    return _timesOf(layers, span, asked.ravel()).reshape(asked.shape)

  ways = numpy.cos(math.pi * (numpy.arange(PIECE) + 0.5) / PIECE)
  told = numpy.linalg.solve(numpy.vander(ways, PIECE, True), at(ways).T).T
  tried = numpy.cos(math.pi * numpy.arange(PIECE + 1) / PIECE)
  wanted = at(tried)
  off = told @ numpy.vander(tried, PIECE, True).T - wanted
  return told if (abs(off) < _TELLS * wanted).all() else None
