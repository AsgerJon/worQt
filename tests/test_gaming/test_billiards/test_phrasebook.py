"""
TestPhrasebook covers 'Phrasebook', the words the billiards speak (the
user: "Besides the English version of the game add a Danish language
option and if possible a Korean and French and whatever weird af
language they speak in Belgium"): every language holds every phrase
English has and no other, each with the same blanks, so no phrase is
ever missing or loses a fact; a phrase there is not, or a language
there is not, raises; in keglebillard the yellow is the marked white;
counting is the language's own, and a number is written with the
language's decimal mark; each language walks and aims by the keys in
W A S D's places on its keyboards, Z Q S D on the AZERTY ones of France
and Belgium, and says so; a system's languages, as its user ranks them,
pick its language, the menus' not the region's; the club board's 5 by 7
glyphs draw every letter the board's line may say in the languages they
draw, Korean drawn from a font instead; every key the package's sources
say is a phrase of the catalog and every phrase of the catalog is said
by them, worQt's menu titles and the scene's own words among them, a
key built any way the tests do not follow refused, a file's name taken
for no key, each form judged beside the package's sources without
reading them again; no method of the book is left without a call of its
name; Danish holds its federation's terms where the federation's texts
on disk give them, and is free in all else, a phrase free to stand
staying so once the catalog has it; the referees call in every
language, the articles and paragraphs the same in each, every blank
filled, every way a lag is lost, level or won said; the matches say how
they stand at every stage; and the statuses at a lag, with red in hand
and at the right to a new layout read as sentences.

What the key tests cannot see, said here so that no one takes them for
more: whether a key the sources say is ever reached; what goes into a
built key beyond what 'built' is told by hand (a new kind of touch
worded 'the.' and its kind would need adding there); that a key kept in
a tuple or a dict is ever said, any string reading as a key counting as
said; and a key put together, before it is handed to 'said' by a name,
from parts none of which names its family.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import ast
import re
from functools import lru_cache
from pathlib import Path

from worQt.gaming.billiards import CUSHIONS, ENGLISH, Ball, Call
from worQt.gaming.billiards import KegleCall, KegleMatch, KegleReferee
from worQt.gaming.billiards import KegleShot, Match, Motion, Phrasebook
from worQt.gaming.billiards import Referee, Rules, Streak, Touch
from worQt.gaming.billiards._phrases import PHRASES

from . import BilliardsTest
from .test_referee import OPENING, TABLE, cushion, meets, shot

#  The phrases that may reach the club board's dot-matrix line: the
#  calls, how a match stands, the lag, the board's own.
BOARD = ('ball.', 'the.', 'join.', 'player', 'cushion.', 'cushions.',
         'count.', 'call.', 'foul.', 'lag.', 'kegle.', 'match.',
         'kmatch.', 'board.', 'status.', 'skip.', 'fling.')
PACKAGE = (Path(__file__).parents[3] / 'src' / 'worQt' / 'gaming' /
           'billiards')
MENUS = PACKAGE.parents[1] / 'windows' / 'menus'
QML = PACKAGE / 'gui' / 'ClubBoard.qml'
#  A string that reads as a phrase's key: dotted, its first part small
#  letters, as each of the catalog's families is named.
KEY = re.compile(r'[a-z]+(\.[A-Za-z0-9 ]+)+')
#  The balls by name, and what a lagging ball may touch besides a
#  cushion or a ball, each worded 'the.' and its kind
#  ('_referee._what'): what goes into the keys the sources build.
BALLS = tuple(ball.name for ball in OPENING)
TOUCHED = ('pin', 'pocket')
#  A string that reads as the pattern a key is built from with '%':
#  dotted as a key, a blank in at least one of its parts.
PATTERN = re.compile(r'[a-z]+(\.([A-Za-z0-9]|%[sd])+)+')
#  What a dotted string ends in that names a file, not a phrase: the
#  scene's, the shaders', the pictures' and the sounds' files.
FILES = ('.qml', '.frag', '.vert', '.png', '.jpg', '.svg', '.hdr',
         '.wav', '.py', '.json', '.txt', '.log')
#  The pattern 'Phrasebook.counted' builds its keys with, from a stem,
#  and the source it may stand in, the book's own, by its path.
COUNTED = '%s.%s'
BOOK = '_phrasebook.py'
#  The catalog's keys no source says, each an honest exception with its
#  reason beside it: none today. A key here that a source does say, or
#  that the catalog has not, fails 'test_keys_used'.
UNSAID = ()
#  Ways of coming by a key that the key tests do not follow, each the
#  body of a function of 'book' and 'name': every one must be refused.
REFUSED = ("return book.said('tool.' + name)",
           "return book.said(f'tool.{name}')",
           "return book.said('{}.{}'.format('tool', name))",
           "return book.said('.'.join(('tool', name)))",
           "return book.said('%s.%s' % ('tool', name))",
           "key = 'nokey.%s' % name\n  return book.said(key)",
           "key = 'tool.' + name\n  return book.said(key)",
           "key = f'tool.{name}'\n  return book.said(key)",
           "key = 'tool.{}'.format(name)\n  return book.said(key)",
           "return book.said('status.seting', 1, 2)",
           "return book.said('nokey.a' if name else 'nokey.b')",
           "return book.counted(name, 2)",
           "return book.said('count.cushion')",
           "return book.counted('count.pin', 2) + book.said('count.pin')")
#  Ways the key tests do follow, and strings that are no keys: nothing
#  of these is refused.
TAKEN = ("return book.said('choose.break' if name else 'choose.pass')",
         "return book.said(name)",
         "return book.said({'a': 'choose.break'}[name])",
         "return book.counted('count.cushion', 2)",
         "return book.said('choose.break'), 'ball.frag', 'table.png'")
#  Danish as Den Danske Billard Union writes it, held where its texts on
#  disk give the word (previews/rules/DDBU-*.txt: the keglebillard
#  rules, the carambole rules, the Materialereglement) and nowhere
#  else. 'LAYS': who begins 'lægger ud', the 'udlæg', in any form of the
#  verb, whatever few words the sentence puts between its two parts
#  ('lægger selv ballerne ud'). 'AGAIN': a lag played again 'stødes
#  om', in any form of that verb too ('stød om', 'stødes der om'), or
#  is an 'omstød'. Then, for each phrase concerned: the term it must
#  hold, and the word it held in the term's place before 2026-12-24,
#  if any, which it must not hold again; both as patterns of the
#  phrase in small letters. Three-cushion's spots are 'kryds',
#  keglebillard's 'pletter'; a ball off the table is 'sprængt'; the
#  inning that evens the innings is 'efterstød'.
LAYS = r'\bl[æa]g\w*( \w+){0,3} ud\b|udlæg'
AGAIN = r'\bstød\w*( \w+){0,2} om\b|omstød'
DANISH = (('match.lag', 'udlæg', 'åbn'),
          ('foul.break', 'udlæg', 'åbn'),
          ('match.choose', LAYS, 'åbn'),
          ('match.break', LAYS, 'åbn'),
          ('skip.carom', LAYS, 'åbn'),
          ('skip.kegler', LAYS, None),
          ('choose.break', LAYS, 'åbn'),
          ('choose.pass', LAYS, 'åbn'),
          ('choose.layout', LAYS, None),
          ('choose.give', LAYS, None),
          ('match.equalizing', 'efterstød', 'udligning'),
          ('panel.left', 'kryds', 'plet'),
          ('panel.right', 'kryds', 'plet'),
          ('panel.respot', 'kryds', 'plet'),
          ('status.waiting', 'plet', None),
          ('kegle.off', 'spræng', 'sprang'),
          ('call.off', 'spræng', 'sprang'),
          ('lag.both', AGAIN, 'tril om'),
          ('lag.tie', AGAIN, 'tril om'))
#  Danish phrases that keep to the federation's terms, its own
#  sentences among them, each with the key it is a phrase of: each is
#  free to stand in its key's place, and stays so should the catalog
#  take it for its own.
DANISH_FREE = (
  ('panel.respot', 'Læg på krydsene'),
  ('match.equalizing', '{0} har efterstød, fra udlæg'),
  ('match.choose', '{0} vælger: selv lægge ud, eller modspilleren?'),
  ('match.break', '{0} lægger selv ballerne ud med {1}'),
  ('choose.pass', 'Lad modspilleren lægge ud'),
  ('lag.tie', 'Lige langt fra nederste bande: skal der stødes om ({0})'),
  ('lag.tie', 'Lige. Stød om ({0})'),
  ('lag.both', 'Begge har fejl: ellers stødes der om ({0})'),
  ('lag.both', 'Begge har fejl: omstød ({0})'),
  ('kegle.off', 'en eller flere baller sprænges'),
  ('status.waiting', '{0}. Hvid lægges på udlægspletten ({1}).'),
  ('room.click', 'Klik for at se dig om. E åbner inventaret.'))
#  Danish phrases that leave the federation's terms, as the catalog once
#  had them or might, each with the key it is a phrase of: each is
#  refused in its key's place, the last two for the word they take
#  back alone, the term being there beside it.
DANISH_LEFT = (
  ('match.lag', 'Trilning om åbningsstødet: begge støder samtidig'),
  ('match.break', '{0} åbner med {1}'),
  ('match.equalizing', '{0} spiller udligningsindgangen, fra start'),
  ('panel.respot', 'Læg på plet'),
  ('status.waiting', '{0}. Hvid lægges på krydset ({1}).'),
  ('call.off', 'Fejl: {0} sprang af bordet ({1})'),
  ('kegle.off', 'en bal sprang af bordet'),
  ('lag.tie', 'Trilningen er lige: tril om ({0})'),
  ('choose.break', 'Begynd selv'),
  ('match.break', '{0} åbner og lægger ud med {1}'),
  ('lag.tie', 'Trilningen er lige: der stødes om, tril om ({0})'))


def blanks(phrase: str) -> list[str]:
  """The numbered blanks in 'phrase', each once, in order."""
  return sorted(set(re.findall(r'\{(\d+)\}', phrase)))


def glyphs() -> set[str]:
  """The characters the club board's 5 by 7 glyph table draws."""
  text = QML.read_text('utf-8')
  return set(re.findall(r'^\s*"(.)": \["', text, re.MULTILINE))


@lru_cache(None)
def trees(folder: Path) -> dict[str, ast.Module]:
  """The Python sources under 'folder', parsed, by their paths from
  it; the phrases' own catalogs left out."""
  out = {}
  for path in sorted(folder.rglob('*.py')):
    if '_phrases' not in path.parts:
      text = path.read_text('utf-8')
      out[path.relative_to(folder).as_posix()] = ast.parse(text)
  return out


def strings(tree: ast.AST) -> list[ast.Constant]:
  """The strings written in 'tree', each where it is written, but
  those standing alone as a statement: the docstrings."""
  alone = set(id(node.value) for node in ast.walk(tree)
              if isinstance(node, ast.Expr))
  return [node for node in ast.walk(tree)
          if isinstance(node, ast.Constant) and id(node) not in alone
          and isinstance(node.value, str)]


def calls(tree: ast.AST) -> list[ast.Call]:
  """The calls in 'tree' of a method, as 'book.said' is one."""
  return [node for node in ast.walk(tree) if isinstance(node, ast.Call)
          and isinstance(node.func, ast.Attribute)]


def menuTitles() -> tuple[str, ...]:
  """The English titles of worQt's menus and their actions, as their
  classes declare them ('__menu_title__', '__action_title__'), read
  from the sources: no menu is built."""
  titles = set()
  for tree in trees(MENUS).values():
    for node in ast.walk(tree):
      if isinstance(node, (ast.Assign, ast.AnnAssign)):
        target = node.target if isinstance(
          node, ast.AnnAssign) else node.targets[0]
        if (isinstance(target, ast.Name) and target.id in (
            '__menu_title__', '__action_title__')
            and isinstance(node.value, ast.Constant)
            and isinstance(node.value.value, str)):
          titles.add(node.value.value)
  return tuple(sorted(titles))


def built() -> dict[str, tuple]:
  """What goes into each key the sources build, by the pattern they
  build it with: the balls, what a lag touches, the buttons, the
  cushions, how many cushions are said in words, worQt's menu titles. A
  pattern the sources build with that is not here fails
  'test_keys_exist': say here what goes into it."""
  return {'ball.%s': BALLS, 'the.%s': BALLS + TOUCHED,
          'button.%s': BALLS + ('marked',), 'cushion.%s': CUSHIONS,
          'cushions.%d': tuple(range(6)), 'menu.%s': menuTitles()}


def isKey(text: str, families: set[str]) -> bool:
  """Tells whether the string 'text' reads as a phrase's key: dotted as
  'KEY', of one of 'families', and no file's name ('FILES'), unless the
  catalog has it as a phrase all the same."""
  if not KEY.fullmatch(text) or text.partition('.')[0] not in families:
    return False
  return text in PHRASES['en'] or not text.endswith(FILES)


def worded(first: ast.expr) -> tuple[list[str], list[str]]:
  """The keys and the patterns the first word 'first' of a 'said'
  gives: a string, its key; a string with '%', its pattern; a name, an
  attribute or a subscript, none, the strings behind it being kept
  elsewhere; a choice between two, what both give; and a word of any
  other make its own source as a pattern no one knows."""
  if isinstance(first, ast.Constant) and isinstance(first.value, str):
    return [first.value], []
  if (isinstance(first, ast.BinOp) and isinstance(first.op, ast.Mod)
      and isinstance(first.left, ast.Constant)
      and isinstance(first.left.value, str)):
    return [], [first.left.value]
  if isinstance(first, (ast.Name, ast.Attribute, ast.Subscript)):
    return [], []
  if isinstance(first, ast.IfExp):
    one, other = worded(first.body), worded(first.orelse)
    return one[0] + other[0], one[1] + other[1]
  return [], ['said(%s)' % ast.unparse(first)]


def headOf(node: ast.AST) -> ast.AST | None:
  """What a string put together by 'node' begins with: of an f-string
  its first piece, of a sum its left, of a 'format' what it is called
  on; nothing of any other node."""
  if isinstance(node, ast.JoinedStr) and node.values:
    return node.values[0]
  if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
    return node.left
  if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
      and node.func.attr == 'format'):
    return node.func.value
  return None


def joined(tree: ast.AST, families: set[str]) -> list[str]:
  """The sources of the keys 'tree' puts together from the name of one
  of 'families' and a dot in the ways the tests do not follow, wherever
  they stand: with '+', in an f-string, with 'format' ('headOf')."""
  out = []
  for node in ast.walk(tree):
    head = headOf(node)
    if (isinstance(head, ast.Constant) and isinstance(head.value, str)
        and '.' in head.value
        and head.value.partition('.')[0] in families):
      out.append(ast.unparse(node))
  return out


@lru_cache(None)
def saidIn(name: str, tree: ast.Module) -> tuple[frozenset[str], ...]:
  """What the one source 'tree' says, 'name' its path from the package:
  its keys, the patterns it builds keys with and the stems it counts
  from, as 'spoken' tells them of all the sources together. A stem is
  no key where it is handed to a 'counted', and is one wherever else it
  is written. Kept once read: the package's sources are read once,
  however often they are asked of, and a source judged beside them
  costs its own reading alone."""
  families = set(key.partition('.')[0] for key in PHRASES['en']
                 if '.' in key)
  keys, patterns, stems, counts = set(), set(), set(), set()
  for call in calls(tree):
    if call.func.attr not in ('said', 'counted') or not call.args:
      continue
    first = call.args[0]
    if call.func.attr == 'counted':
      if isinstance(first, ast.Constant):
        stems.add(first.value)
        counts.add(id(first))
      else:
        patterns.add('counted(%s)' % ast.unparse(first))
      continue
    said, made = worded(first)
    keys.update(said)
    for pattern in made:
      strange = pattern == COUNTED and name != BOOK
      patterns.add('%s in %s' % (pattern, name) if strange else pattern)
  for node in strings(tree):
    if PATTERN.fullmatch(node.value) and '%' in node.value:
      patterns.add(node.value)
    elif id(node) not in counts and isKey(node.value, families):
      keys.add(node.value)
  patterns.update(joined(tree, families))
  return frozenset(keys), frozenset(patterns), frozenset(stems)


def spoken(sources: dict[str, ast.Module]) -> tuple[set[str], set[str]]:
  """The keys 'sources' say, the package's sources by their paths, and
  the patterns they build keys with, each source read once ('saidIn').
  Said are: every string outside a docstring that reads as a key of one
  of the catalog's families ('isKey'), wherever it is kept till it is
  said; the first word handed to a 'said'; each stem handed to a
  'counted', for one and for many, the stem itself being no key there
  and one anywhere else, said outright too; and each built key, with
  all that goes into it ('built'). A pattern is a string a key is built
  from with '%', wherever it stands ('PATTERN'), or handed so to a
  'said'; 'COUNTED' is one in the book's own source alone. A key come
  by any other way is told as a pattern no one knows, by its source, so
  that 'test_keys_exist' fails until it is written a way followed here:
  a 'said' or a 'counted' whose first word is of another make
  ('worded'), and a key put together from a family's name with '+', an
  f-string or 'format' ('joined')."""
  keys, patterns, stems = set(), set(), set()
  for name, tree in sources.items():
    said, made, counted = saidIn(name, tree)
    keys.update(said)
    patterns.update(made)
    stems.update(counted)
  for stem in stems:
    keys.update((COUNTED % (stem, 'one'), COUNTED % (stem, 'many')))
  for pattern, parts in built().items():
    if pattern in patterns:
      keys.update(pattern % part for part in parts)
  return keys, patterns


def strangers(sources: dict[str, ast.Module]) -> tuple[set[str], set[str]]:
  """What 'test_keys_exist' refuses of 'sources': the patterns they
  build keys with that 'built' does not know, and the keys they say
  that are no phrases of the catalog."""
  keys, patterns = spoken(sources)
  return patterns - set(built()) - {COUNTED}, keys - set(PHRASES['en'])


def withSource(body: str) -> dict[str, ast.Module]:
  """The package's sources and one more beside the window's: a function
  of 'book' and 'name' doing 'body'. The package's are the ones 'trees'
  keeps, so none of them is read again for it ('saidIn')."""
  code = 'def oneMore(book, name):\n  %s\n' % body
  return {**trees(PACKAGE), 'gui/_one_more.py': ast.parse(code)}


def danishFaults(phrases: dict[str, str]) -> list[str]:
  """Where the Danish 'phrases' leave the federation's terms ('DANISH'):
  each phrase concerned that holds its term no longer, or holds again
  the word it held in its place."""
  faults = []
  for key, term, retired in DANISH:
    phrase = phrases[key].lower()
    if not re.search(term, phrase):
      faults.append('%s holds no %s: %s' % (key, term, phrases[key]))
    if retired and re.search(retired, phrase):
      faults.append('%s holds %s again: %s' % (key, retired, phrases[key]))
  return faults


def misjudged(catalog: dict[str, str]) -> list[str]:
  """Where 'danishFaults' judges a rewording of the Danish 'catalog'
  wrongly: a phrase free to stand ('DANISH_FREE') refused in its key's
  place, be it the catalog's own there or not; a phrase that leaves
  the terms ('DANISH_LEFT') let stand in its key's place; or a fault
  found of it that is another key's."""
  wrong = []
  for key, phrase in DANISH_FREE:
    faults = danishFaults({**catalog, key: phrase})
    wrong.extend('free, yet %s' % fault for fault in faults)
  for key, phrase in DANISH_LEFT:
    faults = danishFaults({**catalog, key: phrase})
    if not faults:
      wrong.append('%s may not say: %s' % (key, phrase))
    wrong.extend('not of %s: %s' % (key, fault) for fault in faults
                 if not fault.startswith('%s ' % key))
  return wrong


def sceneWords() -> tuple[set[str], set[str]]:
  """The phrases the 3D scene is handed, 'QML_WORDS' as the view's
  source has them, and the phrases the scene's QML asks for, each a
  key into its 'words'."""
  handed = set()
  for node in trees(PACKAGE)['gui/_table_view.py'].body:
    if isinstance(node, ast.Assign) and isinstance(
        node.targets[0], ast.Name) and node.targets[0].id == 'QML_WORDS':
      handed = set(item.value for item in node.value.elts)
  asked = set()
  for path in sorted((PACKAGE / 'gui').glob('*.qml')):
    asked.update(re.findall(r'\bwords\["([^"]+)"\]',
                            path.read_text('utf-8')))
  return handed, asked


class TestPhrasebook(BilliardsTest):
  """Tests for 'Phrasebook'."""

  def test_complete(self) -> None:
    """Every language holds every English phrase and no other, with the
    same blanks, each a phrase its facts go into with nothing left over,
    and names itself."""
    english = PHRASES['en']
    self.assertEqual(Phrasebook.languages(),
                     ('en', 'da', 'fr', 'ko', 'nl-BE'))
    for language in Phrasebook.languages():
      words = PHRASES[language]
      self.assertEqual(set(words), set(english), language)
      for key, phrase in english.items():
        self.assertEqual(blanks(words[key]), blanks(phrase),
                         (language, key))
        filled = Phrasebook(language).said(key, *'0' * 5)
        self.assertNotIn('{', filled, (language, key))
        self.assertNotIn('}', filled, (language, key))
        if not key.startswith('join.'):
          self.assertEqual(filled, filled.strip(), (language, key))
      self.assertTrue(Phrasebook(language).name())

  def test_loud(self) -> None:
    """A language there is not, or a phrase there is not, raises."""
    with self.assertRaises(ValueError):
      Phrasebook('de')
    with self.assertRaises(KeyError):
      ENGLISH.said('no.such.phrase')

  def test_said(self) -> None:
    """A phrase is said with its facts put in, in the order the
    language puts them; lists are joined as the language joins them."""
    self.assertEqual(ENGLISH.said('call.point', 'one cushion',
                                  'the red', '2.2.05'),
                     'Point: one cushion before the red (2.2.05)')
    korean = Phrasebook('ko')
    self.assertEqual(korean.said('call.point', '쿠션 3개', '노란 공',
                                 '2.2.05'),
                     '득점: 노란 공 전에 쿠션 3개 (2.2.05)')
    self.assertEqual(ENGLISH.joined(['a', 'b', 'c']), 'a, b and c')
    self.assertEqual(Phrasebook('da').joined(['a', 'b']), 'a og b')
    self.assertEqual(korean.joined(['노란 공', '빨간 공']),
                     '노란 공과 빨간 공')

  def test_marked(self) -> None:
    """In keglebillard the yellow is the marked white; three-cushion's
    yellow stays yellow."""
    for language in Phrasebook.languages():
      book = Phrasebook(language)
      kegler = book.kegler()
      self.assertTrue(kegler.isMarked())
      self.assertFalse(book.isMarked())
      self.assertEqual(kegler.theBall('yellow'), book.said('the.marked'))
      self.assertEqual(kegler.ball('yellow'), book.said('ball.marked'))
      self.assertEqual(book.theBall('yellow'), book.said('the.yellow'))
      self.assertNotEqual(book.theBall('yellow'),
                          kegler.theBall('yellow'))
      self.assertEqual(kegler.theBall('red'), book.theBall('red'))

  def test_counted(self) -> None:
    """Counting is the language's own: one, or many; French counts
    nought as one."""
    self.assertEqual(ENGLISH.counted('count.cushion', 1), '1 cushion')
    self.assertEqual(ENGLISH.counted('count.cushion', 0), '0 cushions')
    french = Phrasebook('fr')
    self.assertEqual(french.counted('count.cushion', 0), '0 bande')
    self.assertEqual(french.counted('count.pin', 3), '3 quilles')

  def test_numbers(self) -> None:
    """A number is written as the language writes one: a point before
    its decimals in English and Korean, a comma in Danish, French and
    Flemish; rounded to the decimals asked; with none asked, no mark;
    the same of keglebillard's book."""
    marks = {'en': '.', 'da': ',', 'fr': ',', 'ko': '.', 'nl-BE': ','}
    self.assertEqual(set(marks), set(Phrasebook.languages()))
    for language, mark in marks.items():
      book = Phrasebook(language)
      self.assertEqual(book.said('decimal'), mark)
      self.assertEqual(book.number(0.25, 2), '0%s25' % mark)
      self.assertEqual(book.number(0.26, 1), '0%s3' % mark)
      self.assertEqual(book.number(-1.5, 1), '-1%s5' % mark)
      self.assertEqual(book.number(12.4, 0), '12')
      self.assertEqual(book.kegler().number(0.5, 2), '0%s50' % mark)

  def test_controls(self) -> None:
    """Each language walks and aims by the keys in W A S D's places on
    its keyboards: French and Flemish by Z Q S D (AZERTY, France and
    Belgium), the others W A S D; the phrases naming them name those."""
    for language in Phrasebook.languages():
      book = Phrasebook(language)
      azerty = language in ('fr', 'nl-BE')
      keys = ('Z', 'Q', 'S', 'D') if azerty else ('W', 'A', 'S', 'D')
      self.assertEqual(book.controls(), keys, language)
      for key in ('room.look', 'aim.stroke'):
        words = book.said(key, *book.controls())
        self.assertIn(' '.join(keys), words, (language, key))
        self.assertEqual(azerty, 'W A S D' not in words)

  def test_among(self) -> None:
    """Among a system's languages, as its user ranks them, the first
    spoken here is spoken: the menus' language, not the region (the
    user's own machine, 'en_DK', English with Danish dates, is English);
    a German with Danish second gets Danish; none spoken, English. A
    locale is read by its language however it is written: Danish,
    French (Belgian French too), Korean, Flemish for any Dutch."""
    picks = ((['en-Latn-DK', 'en-DK', 'en-Latn', 'en'], 'en'),
             (['da-DK', 'en-DK'], 'da'),
             (['de-DE', 'da-DK', 'en'], 'da'),
             (['nl-BE', 'fr-BE'], 'nl-BE'),
             (['fr-BE', 'nl-BE'], 'fr'),
             (['ko-Kore-KR'], 'ko'),
             (['zh-Hans-CN', 'ja-JP'], 'en'),
             ([], 'en'))
    for locales, language in picks:
      self.assertEqual(Phrasebook.languageAmong(locales), language,
                       locales)
    alone = {'da_DK': 'da', 'fr_FR': 'fr', 'fr_BE': 'fr', 'ko_KR': 'ko',
             'nl_BE': 'nl-BE', 'nl-NL': 'nl-BE', 'en_GB': 'en',
             'de_DE': 'en', 'C': 'en', 'da_DK.UTF-8': 'da', 'DA': 'da'}
    for locale, language in alone.items():
      self.assertEqual(Phrasebook.languageAmong((locale,)), language,
                       locale)

  def test_board_glyphs(self) -> None:
    """The club board's 5 by 7 glyphs draw every letter, in capitals,
    of every phrase that may reach its line, in every language drawn in
    them; Korean's line is drawn from a font ('dotted')."""
    drawn = glyphs()
    self.assertIn('Ø', drawn)
    for language in Phrasebook.languages():
      book = Phrasebook(language)
      if book.dotted():
        self.assertEqual(language, 'ko')
        continue
      for key, phrase in PHRASES[language].items():
        if not key.startswith(BOARD):
          continue
        missing = set(phrase.format(*'0' * 5).upper()) - drawn
        self.assertEqual(missing, set(), (language, key))

  def test_keys_exist(self) -> None:
    """Every key the package's sources say is a phrase of the catalog:
    the keys written out, wherever they are kept till they are said,
    those counted, and those built, of a ball, a cushion, a button, a
    menu's title, each pattern the sources build with known here with
    all that goes into it."""
    keys, patterns = spoken(trees(PACKAGE))
    self.assertEqual(patterns, set(built()) | {COUNTED})
    self.assertGreater(len(keys), 200)
    self.assertEqual(sorted(keys - set(PHRASES['en'])), [])
    self.assertEqual(strangers(trees(PACKAGE)), (set(), set()))

  def test_key_forms(self) -> None:
    """A key come by in a way the key tests do not follow is refused,
    as a pattern no one knows or a key that is no phrase, so that it
    cannot pass unseen: put together with '+', in an f-string, with
    'format' or 'join', in the call or before it; built with '%' from a
    pattern 'built' is not told of, or from the book's own pattern
    outside the book; counted from a stem not written out; or simply
    no phrase, said outright or as one of a choice, were it a stem
    other sources count from, which alone is no phrase. The ways
    followed are refused nothing: a choice between keys, a name, a
    subscript, a stem written out; nor is a file's name that begins as
    a family's does taken for a key."""
    for body in REFUSED:
      unknown, missing = strangers(withSource(body))
      self.assertTrue(unknown or missing, body)
    for body in TAKEN:
      self.assertEqual(strangers(withSource(body)), (set(), set()), body)

  def test_forms_cheap(self) -> None:
    """A form is judged beside all the package's sources, and only its
    own source is read for it: the package's are read once, however
    many forms are judged, so the forms cost the class's deadline next
    to nothing (the package read anew for each of them took half of
    it)."""
    package = trees(PACKAGE)
    strangers(package)
    before = saidIn.cache_info().misses
    forms = REFUSED + TAKEN
    for body in forms:
      sources = withSource(body)
      self.assertEqual(len(sources), len(package) + 1, body)
      for name, tree in package.items():
        self.assertIs(sources[name], tree, name)
      strangers(sources)
    self.assertEqual(saidIn.cache_info().misses - before, len(forms))

  def test_keys_used(self) -> None:
    """No phrase of the catalog goes unsaid by the package's sources,
    but the honest exceptions named here ('UNSAID'), each of which is
    a phrase and is not said."""
    keys, _ = spoken(trees(PACKAGE))
    english = set(PHRASES['en'])
    self.assertEqual(sorted(english - keys - set(UNSAID)), [])
    self.assertEqual(sorted(set(UNSAID) - english), [])
    self.assertEqual(sorted(set(UNSAID) & keys), [])

  def test_menu_titles(self) -> None:
    """Every menu and action of worQt's menu bar, by its English title,
    has its phrase, 'menu.' and the title: the window words them all as
    it is built, and a title without a phrase would raise there."""
    titles = menuTitles()
    for title in ('File', 'Edit', 'View', 'Help', 'Exit', 'About Qt'):
      self.assertIn(title, titles)
    for title in titles:
      for language in Phrasebook.languages():
        self.assertTrue(Phrasebook(language).said('menu.%s' % title),
                        (language, title))

  def test_scene_words(self) -> None:
    """The 3D scene is handed every phrase its QML asks for and no
    other: one it asked for and was not handed would show as nothing."""
    handed, asked = sceneWords()
    self.assertTrue(handed)
    self.assertEqual(sorted(handed), sorted(asked))
    self.assertEqual(sorted(handed - set(PHRASES['en'])), [])

  def test_methods_called(self) -> None:
    """Every method of 'Phrasebook' has a call of its name somewhere in
    the package's sources: one only its test calls is dead, as
    'languageOf' was once 'languageAmong' came. By the name alone, on
    whatever object the call is made: 'window.language()' keeps
    'Phrasebook.language' so, and a method whose name others share
    ('name', 'ball', 'number', 'cushion') is never found dead by this.
    A method added before anything calls it fails here until something
    does."""
    called = set()
    for tree in trees(PACKAGE).values():
      called.update(call.func.attr for call in calls(tree))
    methods = [name for name in vars(Phrasebook)
               if not name.startswith('_')]
    self.assertIn('languageAmong', methods)
    self.assertEqual([name for name in methods if name not in called],
                     [])

  def test_danish_words(self) -> None:
    """Danish holds its federation's terms, as Den Danske Billard
    Union's rules write them ('DANISH'): who begins 'lægger ud', the
    'udlæg', in three-cushion as in keglebillard, and never opens; the
    inning that evens the innings is 'efterstød'; three-cushion's spots
    are 'kryds', keglebillard's 'pletter'; a ball off the table is
    'sprængt'; a lag played again 'stødes om'."""
    self.assertEqual(danishFaults(PHRASES['da']), [])

  def test_danish_terms(self) -> None:
    """The federation's terms are held, not the catalog's sentences: a
    phrase worded anew that keeps its term stands, as the federation's
    own texts word it among them ('på krydsene', 'skal der stødes om',
    'ellers stødes der om', 'baller sprænges'), in whatever form of
    its verb and with a few words between the verb's two parts
    ('lægger selv ballerne ud', 'stød om'), and a phrase with no term
    to keep may say what it likes, 'åbner' too; a phrase that drops its
    term, or takes back the word that stood in its place, the term
    beside it or not, does not stand. And so it stays should the
    catalog take any of the free phrases for its own: that is no fault
    of the catalog, and every rewording is judged beside it as
    before."""
    self.assertEqual(misjudged(PHRASES['da']), [])
    for key, phrase in DANISH_FREE:
      adopted = {**PHRASES['da'], key: phrase}
      self.assertEqual(misjudged(adopted), [], (key, phrase))

  def test_referee(self) -> None:
    """The referee calls a point, a miss, a foul and the lag in every
    language: the article the same, every blank filled, and in other
    languages than English other words."""
    point = (meets('white', 'red'), cushion('white', 'foot'),
             cushion('white', 'left'), cushion('white', 'head'),
             meets('white', 'yellow'))
    missed = (cushion('white', 'foot'),)
    after = OPENING
    lag = (cushion('white', 'foot'), cushion('white', 'head'),
           meets('yellow', 'red'))
    english = Referee()
    for language in Phrasebook.languages():
      referee = Referee(Rules(), Motion(), Phrasebook(language))
      for touches in (point, missed):
        call = referee.call(shot(touches, False))
        same = english.call(shot(touches, False))
        self.assertEqual(call[:3], same[:3], language)
        self.assertIn('(%s)' % call.article, call.words)
        self.assertNotIn('{', call.words)
        if language != 'en':
          self.assertNotEqual(call.words, same.words, language)
      winner, words = referee.lagCall(lag, after)
      self.assertEqual(winner, 'white', language)
      self.assertIn('(2.1.02)', words)
      self.assertNotIn('{', words)

  def test_lag_faults(self) -> None:
    """Every way a lag is lost, level or won is said in every language,
    every blank filled, the winner, the loser and what it did named: it
    touched a long cushion, a ball, a pin, a pocket or the floor; went
    to the near cushion first; touched the far one twice; never reached
    it; both at fault; level; won on the distance."""
    lie = TABLE.lagPosition()
    after = (Ball('white', 1220.0, TABLE.length - 100.0),
             Ball('yellow', 200.0, TABLE.length - 300.0), lie[2])
    level = (after[0], Ball('yellow', 200.0, TABLE.length - 100.0),
             lie[2])
    fair = cushion('yellow', 'foot')
    foot = cushion('white', 'foot')
    for language in Phrasebook.languages():
      book = Phrasebook(language)
      referee = Referee(Rules(), Motion(), book)
      touched = ((cushion('white', 'left'), book.cushion('left')),
                 (meets('red', 'white'), book.theBall('red')),
                 (Touch('pin', 'white', '0'), book.said('the.pin')),
                 (Touch('pocket', 'white', 'foot left'),
                  book.said('the.pocket')),
                 (Touch('off', 'white', ''), book.said('the.floor')))
      faults = [((touch,), book.said('lag.touched', what))
                for touch, what in touched]
      faults.append(((cushion('white', 'head'), foot),
                     book.said('lag.near')))
      faults.append(((foot, foot), book.said('lag.far', 2)))
      faults.append(((), book.said('lag.short')))
      said = set()
      for touches, fault in faults:
        winner, words = referee.lagCall(touches + (fair,), after)
        self.assertEqual(winner, 'yellow', (language, fault))
        self.assertEqual(words, book.said(
          'lag.fault', book.ball('yellow'), book.theBall('white'), fault,
          '2.1.02'), language)
        self.assertNotIn('{', words, language)
        said.add(words)
      self.assertEqual(len(said), len(faults), language)
      both = (cushion('white', 'left'), cushion('yellow', 'right'))
      self.assertEqual(referee.lagCall(both, after),
                       ('', book.said('lag.both', '2.1.02')))
      self.assertEqual(referee.lagCall((foot, fair), level),
                       ('', book.said('lag.tie', '2.1.02')))
      winner, words = referee.lagCall((foot, fair), after)
      gap = '%.0f' % (100.0 - Motion().reach())
      self.assertEqual((winner, words), ('white', book.said(
        'lag.won', book.ball('white'), gap, '2.1.02')))

  def test_kegler(self) -> None:
    """Keglebillard's referee calls in every language, the paragraph the
    same; its lag speaks of the marked white and cites DDBU's own
    paragraph, never the FFB's article."""
    pins = KegleShot((), ((0, 'white'), (1, 'white')))
    foul = KegleShot((Touch('off', 'red', ''),), ())
    lag = (cushion('white', 'foot'), cushion('white', 'head'),
           meets('yellow', 'red'))
    for language in Phrasebook.languages():
      book = Phrasebook(language)
      referee = KegleReferee(KegleReferee().table, book)
      call = referee.call(pins, Streak())
      self.assertEqual((call.points, call.rule), (4, '3.4'))
      self.assertIn(book.counted('count.pin', 2), call.words)
      self.assertIn('(11)', referee.call(foul, Streak()).words)
      self.assertIn(book.said('kegle.off'),
                    referee.call(foul, Streak()).words)
      winner, words = referee.lagCall(lag, OPENING)
      self.assertEqual(winner, 'white')
      self.assertIn(book.said('the.marked'), words)
      self.assertNotIn('2.1.02', words, language)
      self.assertIn('(2.4)', words, language)

  def test_matches(self) -> None:
    """The matches say how they stand at every stage in every language,
    the players named as the language names them, each stage by its own
    phrase with its facts: three-cushion at its lag, the choice, the
    break, in play, in the equalizing inning, in a last inning without
    one, won and drawn; keglebillard at its lag, the choice, in play,
    in the last series, won and drawn, the score and the distance in
    each."""
    point = Call(True, False, '2.2.05', '', ())
    miss = Call(False, False, '2.2.01', '', ())
    for language in Phrasebook.languages():
      book = Phrasebook(language)
      first, second = names = book.players()
      white, yellow = book.theBall('white'), book.theBall('yellow')
      match = Match(Rules(3, 2, 0, True, 0, 0.0, True), names).begun()
      choose = match.lagged('white')
      broke = choose.chosen(True)
      play = broke.judged(point)
      equalizing = play.judged(point)
      limited = Match(Rules(3, 40, 1, False, 0, 0.0, False), names)
      stages = ((match, 'lag', 'match.lag', ()),
                (choose, 'choose', 'match.choose', (first,)),
                (broke, 'break', 'match.break', (first, white)),
                (play, 'play', 'match.play', (first, white)),
                (equalizing, 'equalizing', 'match.equalizing', (second,)),
                (limited.begun().judged(miss), 'play', 'match.last',
                 (second, yellow)),
                (equalizing.judged(miss), 'over', 'match.won', (first,)),
                (equalizing.judged(point).judged(point), 'over',
                 'match.draw', ()))
      said = set()
      for stage, phase, key, facts in stages:
        words = stage.said(book)
        self.assertEqual(stage.phase, phase, key)
        self.assertEqual(words, book.said(key, *facts), (language, key))
        self.assertNotIn('{', words, (language, key))
        for fact in facts:
          self.assertIn(fact, words, (language, key))
        said.add(words)
      self.assertEqual(len(said), len(stages), language)
      marked = book.kegler()
      kegle = KegleMatch(names, 200).begun()
      self.assertEqual(kegle.named(('A', 'B')).names, ('A', 'B'))
      chose = kegle.lagged('white')
      play = chose.chosen(True)
      some = play.judged(KegleCall(8, False, '3.4', '', False, 4, Streak()))
      last = some.judged(KegleCall(192, False, '3.4', '', False, 96,
                                   Streak()))
      won = last.judged(KegleCall(0, False, '7.1', '', False, 0, Streak()))
      draw = last.judged(KegleCall(200, False, '3.4', '', False, 100,
                                   Streak()))
      stages = ((kegle, 'lag', 'kmatch.lag', (), (0, 0)),
                (chose, 'choose', 'kmatch.choose', (first,), (0, 0)),
                (play, 'play', 'kmatch.play', (first, 0), (0, 0)),
                (some, 'play', 'kmatch.play', (first, 8), (8, 0)),
                (last, 'play', 'kmatch.last', (second, 0), (200, 0)),
                (won, 'over', 'kmatch.won', (first,), (200, 0)),
                (draw, 'over', 'kmatch.draw', (), (200, 200)))
      said = set()
      for stage, phase, key, facts, points in stages:
        words = stage.said(marked)
        score = marked.said('kmatch.score', first, points[0], second,
                            points[1], 200)
        self.assertEqual(stage.phase, phase, key)
        self.assertEqual(words, marked.said(key, *facts, score),
                         (language, key))
        self.assertNotIn('{', words, (language, key))
        for fact in (first, second, '200') + facts:
          self.assertIn(str(fact), words, (language, key))
        said.add(words)
      self.assertEqual(len(said), len(stages), language)

  def test_status(self) -> None:
    """The status at a lag and with red in hand reads as sentences in
    every language: how the match stands, a full stop, then who sets
    the lag's shot, or how red is put down, no colon tacked on behind
    the match's own words."""
    for language in Phrasebook.languages():
      book = Phrasebook(language)
      marked = book.kegler()
      carom = Match(Rules(), book.players()).begun().said(book)
      kegle = KegleMatch(book.players()).begun()
      for stands, setter in ((carom, book.ball('white')),
                             (kegle.said(marked), marked.ball('yellow'))):
        status = book.said('status.setting', stands, setter)
        self.assertEqual(status[:len(stands) + 2], '%s. ' % stands)
        rest = status[len(stands) + 2:]
        self.assertIn(setter, rest, language)
        self.assertNotIn(':', rest, language)
        self.assertTrue(rest.endswith('.'), language)
      hand = kegle.lagged('white').chosen(True)
      self.assertTrue(hand.inHand)
      stands = hand.said(marked)
      status = marked.said('status.placing', stands)
      self.assertEqual(status[:len(stands) + 2], '%s. ' % stands)
      self.assertTrue(status.endswith('.'), language)

  def test_layout_right(self) -> None:
    """The status telling the player at the table of a keglebillard
    game of his right to a new layout reads as sentences in every
    language: how the match stands, a full stop, why he has the right,
    the paragraph cited, and the two buttons, each named as it is
    worded ('choose.anew', 'choose.lie')."""
    match = KegleMatch().begun().lagged('white').chosen(True)
    for language in Phrasebook.languages():
      book = Phrasebook(language).kegler()
      stands = match.said(book)
      anew, lie = book.said('choose.anew'), book.said('choose.lie')
      self.assertNotEqual(anew, lie, language)
      for key, rule in (('status.frozen', '7.3'),
                        ('status.waiting', '9.1')):
        status = book.said(key, stands, rule)
        self.assertTrue(status.startswith('%s. ' % stands),
                        (language, key, status))
        rest = status[len(stands) + 2:]
        self.assertIn('(%s)' % rule, rest, (language, key))
        self.assertIn(anew, rest, (language, key))
        self.assertIn(lie, rest, (language, key))
        self.assertTrue(rest.endswith('.'), (language, key, status))
        self.assertNotIn('{', status)
