"""
TestLivery covers 'Livery', all the colours of a game: each game's as it
was made with nothing said, to the digit; a colour chosen for one thing
alone, the one it was made in even; cushions going with the cloth until
given their own; the plain white of keglebillard without a second colour;
the colours flat drawings use, no jump in them as a colour is dragged past
the one made, the marked white told from the white whatever either is; the
light a cloth throws up; a thing, and all, as made again; a livery written
as plain values and read back, and what was kept before there were liveries
taken over; the same for the same colours, also in another process; and
what is no game, no thing, no colour and no livery raising.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import json
import pickle

from worQt.gaming.billiards import GAMES, Livery
from worQt.gaming.billiards._colour_sums import farOf

from . import BilliardsTest

#  What was kept of the colours before there were liveries: the balls'
#  design, black marks made white, the white and the red ball's own
#  colours chosen; and the tables', keglebillard's cloth and
#  three-cushion's cushions.
OLDER_BALLS = ['rectangles', 6, '#f0f0f0', 26.0, 5.0, 1.0,
               ['#101010', '#f5b21b', '#1b4fc4']]
OLDER_TABLE = [{'kegler': '#224466'}, {'carom': '#7a1e1e'}]


class TestLivery(BilliardsTest):
  """
  TestLivery covers 'Livery': the colours of a game, each thing's two.
  """

  def test_as_made(self) -> None:
    """With nothing said each game has the colours it always had: its
    cloth, the cushions in the same, its light; the balls and their
    marks, keglebillard's marked white white; the pins and their
    rings."""
    self.assertEqual(GAMES, ('carom', 'kegler'))
    carom, kegler = Livery(), Livery('kegler')
    self.assertEqual(carom.game(), 'carom')
    self.assertEqual(carom.things(), ('table', 'white', 'yellow', 'red'))
    self.assertEqual(kegler.things(),
                     ('table', 'white', 'yellow', 'red', 'pins'))
    self.assertEqual([carom.primaryOf(thing) for thing in carom.things()],
                     ['#1593d2', '#f2ecd9', '#f5b21b', '#c4141b'])
    self.assertEqual([carom.secondaryOf(thing) for thing in carom.things()],
                     ['#1593d2', '#0e0e0e', '#0e0e0e', '#0e0e0e'])
    self.assertEqual([kegler.primaryOf(thing) for thing in kegler.things()],
                     ['#12b3bf', '#f2ecd9', '#f2ecd9', '#c4141b', '#dcbf92'])
    self.assertEqual([kegler.secondaryOf(thing) for thing
                      in ('table', 'yellow', 'red', 'pins')],
                     ['#12b3bf', '#0e0e0e', '#0e0e0e', '#5a3a20'])
    self.assertEqual((carom.bounce(), kegler.bounce()),
                     ('#3fb4ea', '#3fd2dc'))
    for livery in (carom, kegler):
      self.assertTrue(livery.secondaryFollows('table'))
      self.assertTrue(all(livery.isMade(thing)
                          for thing in livery.things()))

  def test_chosen(self) -> None:
    """A colour chosen colours one thing alone, the livery begun from
    unchanged; the colour a thing was made in, chosen, is chosen like
    any."""
    made = Livery()
    blue = made.withPrimary('red', '#1B4FC4')
    self.assertEqual(blue.primaryOf('red'), '#1b4fc4')
    self.assertEqual(blue.secondaryOf('red'), '#0e0e0e')
    self.assertFalse(blue.isMade('red'))
    self.assertTrue(blue.isMade('white'))
    self.assertEqual(made, Livery())
    marked = blue.withSecondary('white', '#ffffff')
    self.assertEqual([marked.secondaryOf(name) for name
                      in ('white', 'yellow', 'red')],
                     ['#ffffff', '#0e0e0e', '#0e0e0e'])
    self.assertEqual(marked.asMade('white'), blue)
    self.assertEqual(marked.withSecondary('white', None), blue)
    self.assertEqual(marked.asMade('white').asMade('red'), made)
    same = blue.withPrimary('red', '#c4141b')
    self.assertEqual(same.primaryOf('red'), made.primaryOf('red'))
    self.assertFalse(same.isMade('red'))
    self.assertNotEqual(same, made)
    self.assertEqual(Livery.fromSaved(same.saved()), same)
    self.assertEqual(same.asMade('red'), made)

  def test_cushions_follow(self) -> None:
    """Cushions go with the cloth, whatever it is made, until they are
    given a colour of their own, the cloth's own even; and with it again
    once they are to."""
    green = Livery().withPrimary('table', '#1e7a3c')
    self.assertEqual(green.secondaryOf('table'), '#1e7a3c')
    self.assertTrue(green.secondaryFollows('table'))
    own = green.withSecondary('table', '#1e7a3c')
    self.assertFalse(own.secondaryFollows('table'))
    grey = own.withPrimary('table', '#808080')
    self.assertEqual((grey.primaryOf('table'), grey.secondaryOf('table')),
                     ('#808080', '#1e7a3c'))
    self.assertEqual(grey.withSecondary('table', None).secondaryOf('table'),
                     '#808080')
    self.assertEqual(grey.asMade('table'), Livery())
    self.assertFalse(grey.secondaryFollows('red'))

  def test_plain_white(self) -> None:
    """Keglebillard's white carries no marks and has no second colour;
    all else has one."""
    kegler = Livery('kegler')
    self.assertEqual([thing for thing in kegler.things()
                      if not kegler.hasSecondary(thing)], ['white'])
    self.assertTrue(all(Livery().hasSecondary(thing)
                        for thing in Livery().things()))
    with self.assertRaises(ValueError):
      kegler.secondaryOf('white')
    with self.assertRaises(ValueError):
      kegler.withSecondary('white', '#112233')

  def test_flat(self) -> None:
    """Drawn flat a thing as made has the colour such drawings always
    had: red a brighter red, keglebillard's marked white among the others
    a pale grey, either game's cloth its own (the user: "Let the initial
    colour be cyan"). Once a
    colour is chosen it is that colour, the one made as any near it, so
    nothing jumps as a drag goes past it."""
    carom, kegler = Livery(), Livery('kegler')
    self.assertEqual([carom.tintOf(name) for name
                      in ('white', 'yellow', 'red')],
                     ['#f2ecd9', '#f5b21b', '#e0262d'])
    self.assertEqual([kegler.tintOf(name) for name
                      in ('white', 'yellow', 'red')],
                     ['#f2ecd9', '#cfcfcf', '#e0262d'])
    self.assertEqual(kegler.faceOf('yellow'), '#f2ecd9')
    self.assertEqual([livery.faceOf('table') for livery in (carom, kegler)],
                     ['#1593d2', '#12b3bf'])
    for thing, colours in (('table', ('#12b3be', '#12b3bf', '#12b3c0')),
                           ('red', ('#c4141a', '#c4141b', '#c4141c'))):
      for colour in colours:
        self.assertEqual(
          kegler.withPrimary(thing, colour).faceOf(thing), colour)
    alike = carom.withPrimary('yellow', '#f2ecd9')
    self.assertEqual(alike.tintOf('yellow'), '#f2ecd9')

  def test_glow(self) -> None:
    """The rings of the pins may glow in their colour, and nothing else
    may (the user: "Let them be optionally glowing with some colour").
    It is kept with the livery, one kept before there was a glow reads
    as ever, the colours changed leave it on, and as made it is off."""
    plain = Livery('kegler')
    self.assertFalse(plain.glows('pins'))
    self.assertEqual(len(plain.saved()), 3)
    lit = plain.withGlow('pins', True)
    self.assertTrue(lit.glows('pins'))
    self.assertFalse(lit.isMade('pins'))
    self.assertNotEqual(lit, plain)
    self.assertEqual(lit.withGlow('pins', True), lit)
    self.assertEqual(lit.withGlow('pins', False), plain)
    self.assertEqual(lit.asMade('pins'), plain)
    self.assertEqual(lit.asMade('red'), lit)
    green = lit.withSecondary('pins', '#20ff60').withPrimary('red',
                                                             '#1b4fc4')
    self.assertTrue(green.glows('pins'))
    kept = json.loads(json.dumps(green.saved()))
    self.assertEqual(Livery.fromSaved(kept), green)
    self.assertEqual(pickle.loads(pickle.dumps(green)), green)
    self.assertEqual(hash(Livery.fromSaved(kept)), hash(green))
    self.assertFalse(plain.canGlow('red'))
    for wrong in (lambda: plain.withGlow('red', True),
                  lambda: Livery().withGlow('pins', True),
                  lambda: Livery('kegler', {}, {}, ['table']),
                  lambda: Livery.fromSaved(['kegler', {}, {}, 'pins'])):
      with self.assertRaises(ValueError):
        wrong()

  def test_whites_told_apart(self) -> None:
    """Keglebillard's two whites carry nothing to tell them apart by
    where they are flat: as near as they are made, the marked one is
    drawn darker, or paler where both are dark; far enough apart, each
    is drawn as it is."""
    kegler = Livery('kegler')
    for white, marked in (('#ffffff', '#f2ecd9'), ('#f2ecd9', '#ffffff'),
                          ('#ffffff', '#ffffff'), ('#f1ebd8', '#f2ecd9'),
                          ('#17181a', '#17181a'), ('#17181a', '#101214'),
                          ('#808080', '#808080'), ('#0000ff', '#0808ff')):
      livery = kegler.withPrimary('white', white)
      if marked != '#f2ecd9':
        livery = livery.withPrimary('yellow', marked)
      self.assertEqual(livery.tintOf('white'), white)
      self.assertGreaterEqual(farOf(livery.tintOf('yellow'), white), 40.0)
      self.assertEqual(livery.faceOf('yellow'), marked)
    own = kegler.withPrimary('yellow', '#17181a')
    self.assertEqual(own.tintOf('yellow'), '#17181a')
    dark = kegler.withPrimary('white', '#17181a')
    self.assertEqual(dark.tintOf('yellow'), '#f2ecd9')

  def test_bounce(self) -> None:
    """A cloth chosen throws up a paler shade of itself; black a dark
    grey, white white."""
    def thrown(cloth: str) -> str:
      """The light 'cloth' throws up."""
      return Livery().withPrimary('table', cloth).bounce()
    self.assertEqual(thrown('#ffffff'), '#ffffff')
    self.assertEqual(thrown('#000000'), '#4c4c4c')
    self.assertEqual(thrown('#1e7a3c'), '#62a276')
    self.assertEqual(thrown('#1593d2'), Livery().bounce())

  def test_kept(self) -> None:
    """A livery comes back the same from its plain values, through a
    settings file's text and through another process, and tells how it
    would be made."""
    livery = Livery('kegler').withPrimary('pins', '#1a1817').withSecondary(
      'pins', '#c9a23a').withSecondary('table', '#101010')
    kept = json.loads(json.dumps(livery.saved()))
    self.assertEqual(kept, ['kegler', {'pins': '#1a1817'},
                            {'pins': '#c9a23a', 'table': '#101010'}])
    self.assertEqual(Livery.fromSaved(kept), livery)
    self.assertEqual(hash(Livery.fromSaved(kept)), hash(livery))
    self.assertEqual(pickle.loads(pickle.dumps(livery)), livery)
    self.assertIn("'#c9a23a'", repr(livery))
    self.assertNotEqual(livery, Livery('kegler'))
    self.assertNotEqual(Livery('carom'), Livery('kegler'))
    #  What is saved is a copy: written to, it changes no livery.
    livery.saved()[1]['pins'] = '#ffffff'
    self.assertEqual(livery.primaryOf('pins'), '#1a1817')

  def test_older(self) -> None:
    """What was chosen before there were liveries is taken over, the
    balls' and the tables' each by itself: the balls' colours by both
    games, their marks' one colour by each ball that carries any, both
    of keglebillard's whites the white's; the cloths and cushions each
    by its table. A ball left as it was made is none chosen."""
    def older(game: str) -> Livery:
      """The livery of 'game' with all that was kept."""
      return Livery(game).withOlderBalls(OLDER_BALLS).withOlderTable(
        OLDER_TABLE)
    self.assertEqual(older('carom').saved(), [
      'carom', {'white': '#101010', 'red': '#1b4fc4'},
      {'white': '#f0f0f0', 'yellow': '#f0f0f0', 'red': '#f0f0f0',
       'table': '#7a1e1e'}])
    self.assertEqual(older('kegler').saved(), [
      'kegler', {'white': '#101010', 'yellow': '#101010',
                 'red': '#1b4fc4', 'table': '#224466'},
      {'yellow': '#f0f0f0', 'red': '#f0f0f0'}])
    made = ['rectangles', 6, '#0E0E0E', 26.0, 5.0, 1.0,
            ['#f2ecd9', '#f5b21b', '#C4141B']]
    for game in GAMES:
      livery = Livery(game)
      self.assertEqual(livery.withOlderBalls(made), livery)
      self.assertEqual(livery.withOlderTable([{}, {}]), livery)
      for balls in ('xx', None, [1, 2], OLDER_BALLS[:6] + [['#101010']],
                    OLDER_BALLS[:6] + [['#101010', 'red', '#1b4fc4 ']]):
        with self.assertRaises(ValueError):
          livery.withOlderBalls(balls)
      for table in ([{}], {}, None, [{game: 'red'}, {}]):
        with self.assertRaises(ValueError):
          livery.withOlderTable(table)

  def test_none_such(self) -> None:
    """What is no game, no thing of the game's, no colour or no saved
    livery raises."""
    with self.assertRaises(ValueError):
      Livery('snooker')
    livery = Livery()
    for ask in (livery.primaryOf, livery.secondaryOf, livery.hasSecondary,
                livery.secondaryFollows, livery.isMade, livery.asMade,
                livery.tintOf):
      with self.assertRaises(ValueError):
        ask('pins')
    with self.assertRaises(ValueError):
      livery.withPrimary('pins', '#112233')
    for colour in ('green', '#12345', '#1234567', '', 7, None):
      with self.assertRaises(ValueError):
        livery.withPrimary('red', colour)
    for saved in (None, [], ['carom'], 'xxx', ['carom', {}, []],
                  ['carom', {'red': 'red'}, {}], ['snooker', {}, {}],
                  ['carom', {}, {'pins': '#112233'}],
                  ['kegler', {}, {'white': '#112233'}]):
      with self.assertRaises(ValueError):
        Livery.fromSaved(saved)
