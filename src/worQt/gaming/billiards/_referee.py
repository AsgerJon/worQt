"""
Rules, Shot, Call and Referee judge three-cushion shots as the French
federation's Code sportif carambole has it (FFB, 2026-2027), or, where
a match is told to, as the Danish union's Spilleregler have it (DDBU,
2026-2027).
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

from typing import NamedTuple

from ._motion import CUSHIONS, Motion, Touch
from ._phrasebook import ENGLISH, Phrasebook

FROZEN = 0.1  # mm: balls this near, or a ball this near a cushion, touch
#  The articles a lag's call cites, unless told others: for a lag won on
#  the distance, for one level and played again, for a fault (the FFB's
#  Code sportif has all three in its article 2.1.02).
LAG_ARTICLES = ('2.1.02', '2.1.02', '2.1.02')
#  The rule books a match may be judged by (the user: "Have the French
#  rules be the default with Danish as an option"): the FFB's Code
#  sportif carambole, and DDBU's Spilleregler for 1-bande og 3-bande
#  carambole (kept at previews/rules/DDBU-Spilleregler-carambole-2026-27).
CODES = ('ffb', 'ddbu')
#  What DDBU's rules cite where the FFB's cite an article: a stroke
#  before the balls are still (§ 10, 1, 3), over the shot clock (§ 8),
#  with the opponent's ball (§ 10, 1, 10), into a ball frozen to the cue
#  ball (§ 10, 1, 7 C), a ball off the table (§ 10, 1, 2), the opening
#  (§ 3, 2), a carom that fails (§ 10, 1, 1), a carom and its cushions
#  (§ 4, 1), the lag (§ 2).
_DDBU = {'2.1.17-1': '§ 10.1.3', '2.1.17-6': '§ 8',
         '2.1.17-5': '§ 10.1.10', '2.1.12': '§ 10.1.7 C',
         '2.1.14': '§ 10.1.2', '2.2.03': '§ 3.2', '2.2.01': '§ 10.1.1',
         '2.2.05': '§ 4.1', '2.1.02': '§ 2'}


class Rules(NamedTuple):
  """
  Rules are the settings of a three-cushion match, after the FFB's Code
  sportif carambole: the 'cushions' the cue ball must touch before the
  second object ball (articles 2.2.05 and 2.2.10, three); the
  'distance', the points to win a set or the match (2.1.05); a limit of
  'innings', nought for none (2.1.10); whether the second player gets an
  'equalizing' last inning (2.1.09); 'sets' to win, nought to play a
  single distance (2.1.10); a 'shotClock' in seconds, nought for none
  (2.1.17-6); and whether the players 'lag' for the break (2.1.02).
  'code' is the rule book the referee judges and cites by, one of
  'CODES': the FFB's unless told DDBU's, the Danish union's, which
  differs in what a referee here sees in one thing, the opening shot:
  it may reach red by a cushion first (§ 3, 2), where the FFB has red
  attacked directly (2.2.03).
  """

  cushions: int = 3
  distance: int = 40
  innings: int = 0
  equalizing: bool = True
  sets: int = 0
  shotClock: float = 0.0
  lag: bool = True
  code: str = 'ffb'


class Shot(NamedTuple):
  """
  Shot is a shot as the referee sees it: the 'cue' ball struck; the
  ball the player plays, 'owner', empty when any may be struck; the
  balls 'before' and 'after'; the 'touches' between, in order; whether
  it was played from the starting position, 'opening'; the cue's push,
  'aimX' and 'aimY'; whether it was struck 'early', before every ball
  was still, or 'late', over the shot clock.
  """

  cue: str
  owner: str
  before: tuple
  touches: tuple
  after: tuple
  opening: bool
  aimX: float
  aimY: float
  early: bool
  late: bool


class Call(NamedTuple):
  """
  Call is the referee's call on a shot: a 'point', a 'foul', or
  neither, a miss; the 'article' of the Code sportif it rests on; the
  call in 'words'; and the balls to 'respot' as article 2.2.07-E has it,
  those that left the table, whatever the call.
  """

  point: bool
  foul: bool
  article: str
  words: str
  respot: tuple


class Referee(NamedTuple):
  """
  Referee judges shots on the table of 'motion' by the 'rules', as the
  FFB's Code sportif carambole has them, calling them in the language
  of its 'book' (the user: the game in several languages), the
  articles the same in every one.

  'call' judges a shot. First the fouls, any of which voids the point
  (2.2.08): struck before every ball was still (2.1.17-1); over the shot
  clock (2.1.17-6); with the opponent's ball (2.1.17-5); into a ball or
  a cushion frozen to the cue ball (2.1.12); a ball leaving the table
  (2.1.14), put back as 2.2.07-E has it, whichever foul is called; a
  break not attacking the red directly (2.2.03). Then the point: the
  cue ball caroms both object balls (2.2.01), touching the cushions
  'rules.cushions' times at least before the second (2.2.05).
  'decidedAt' says when in the shot the call is known, so it may be
  called then; 'frozenTo' says what the cue ball touches at rest;
  'lagCall' judges a lag.

  Told DDBU's rules ('rules.code'), it judges alike but for the
  opening shot, which may reach red by a cushion first, the first ball
  the cue ball meets being what counts (§ 3, 2: "direkte eller ved
  forbandestød"); and it cites DDBU's paragraphs ('cited').
  """

  rules: Rules = Rules()
  motion: Motion = Motion()
  book: Phrasebook = ENGLISH

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PUBLIC METHODS   # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def frozenTo(self, balls: tuple, cue: str) -> tuple[tuple, tuple]:
    """The 'frozenTo' method returns the balls and the cushions the ball
    'cue' touches, at rest, within 'FROZEN'."""
    named = {ball.name: ball for ball in balls}
    struck = named[cue]
    near = tuple(name for name, ball in named.items() if name != cue
                 and self.motion.pressedOf(struck, ball) > -FROZEN)
    reach = self.motion.reach()
    sides = self.motion.sidesOf(struck.x, struck.y)
    walls = tuple(CUSHIONS[k] for k, (away, _, _) in enumerate(sides)
                  if away - reach < FROZEN)
    return near, walls

  def cited(self, article: str) -> str:
    """The 'cited' method returns what the rule book judged by cites
    where the FFB's Code sportif cites 'article': the article itself,
    or DDBU's paragraph for it. A rule book not in 'CODES' raises."""
    code = self.rules.code
    if code not in CODES:
      raise ValueError('a match is judged by one of %r, not %r'
                       % (CODES, code))
    return _DDBU[article] if code == 'ddbu' else article

  def call(self, shot: Shot) -> Call:
    """The 'call' method judges 'shot': a foul, a point or a miss, in
    words, with the article it rests on."""
    foul = self._foul(shot)
    if foul is not None:
      return foul
    return self._carom(shot)

  def decidedAt(self, shot: Shot) -> int:
    """The 'decidedAt' method returns how many of the touches of 'shot'
    decide its call: nought for a foul before the cue ball moves; for a
    ball off the table, to the touch it leaves by; for a break not
    attacking the red, to the cue ball's first touch, by DDBU's rules
    its first with a ball; for a point, or too few cushions for one, to
    the touch with the second object ball; and -1 for a call that waits
    until all rest, a miss."""
    if shot.early or shot.late or (shot.owner and shot.cue != shot.owner):
      return 0
    if self._frozenInto(shot):
      return 0
    for index, touch in enumerate(shot.touches):
      if touch.kind == 'off':
        return index + 1
    if shot.opening:
      for index, touch in enumerate(shot.touches):
        if shot.cue in (touch.first, touch.second):
          if self._byCushion(touch):
            continue
          if touch.kind != 'ball' or 'red' not in (touch.first,
                                                   touch.second):
            return index + 1
          break
      else:
        return -1
    met = []
    for index, touch in enumerate(shot.touches):
      if touch.kind == 'ball' and shot.cue in (touch.first, touch.second):
        other = touch.second if touch.first == shot.cue else touch.first
        if other not in met:
          met.append(other)
          if len(met) == 2:
            return index + 1
    return -1

  def lagCall(self, touches: tuple, after: tuple,
              cited: tuple = LAG_ARTICLES) -> tuple[str, str]:
    """The 'lagCall' method judges a lag (articles 2.1.01 and 2.1.02):
    white and yellow, from the head string, each go to the far cushion,
    the foot one, touch it once and come back; a ball touching anything
    but the short cushions, the near one, the head, before the far one,
    the far one more than once, or never reaching it, loses; of the
    others, the one nearest the near cushion wins. Returns the winning
    ball's name, empty if the lag is to be played again, and the call in
    words, citing what it is told, 'cited': the article for a lag won on
    the distance, for one level and played again, and for a fault, one
    ball's or both's; the FFB's by default, keglebillard's referee
    passing DDBU's ('KegleReferee.lagCall'), and a match judged by
    DDBU's rules citing their § 2."""
    book, faults = self.book, {}
    if cited is LAG_ARTICLES:
      cited = tuple(self.cited(article) for article in cited)
    won, level, fault = cited
    for name in ('white', 'yellow'):
      mine = [touch for touch in touches if name in (touch.first,
                                                     touch.second)]
      feet = [touch for touch in mine if touch.kind == 'cushion'
              and touch.second == 'foot']
      other = [touch for touch in mine if touch.kind != 'cushion'
               or touch.second not in ('foot', 'head')]
      cushions = [touch.second for touch in mine if touch.kind == 'cushion']
      if other:
        faults[name] = book.said('lag.touched', _what(other[0], name,
                                                      book))
      elif cushions and cushions[0] != 'foot':
        faults[name] = book.said('lag.near')
      elif not feet:
        faults[name] = book.said('lag.short')
      elif len(feet) > 1:
        faults[name] = book.said('lag.far', len(feet))
    if len(faults) == 2:
      return '', book.said('lag.both', fault)
    if len(faults) == 1:
      loser = next(iter(faults))
      winner = 'yellow' if loser == 'white' else 'white'
      words = book.said('lag.fault', book.ball(winner),
                        book.theBall(loser), faults[loser], fault)
      return winner, words
    named = {ball.name: ball for ball in after}
    length = self.motion.table.length
    gaps = {name: length - named[name].y for name in ('white', 'yellow')}
    if abs(gaps['white'] - gaps['yellow']) < 0.5:
      return '', book.said('lag.tie', level)
    winner = min(gaps, key=gaps.get)
    return winner, book.said('lag.won', book.ball(winner), book.number(
      gaps[winner] - self.motion.reach(), 0), won)

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PRIVATE METHODS  # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _foul(self, shot: Shot) -> Call | None:
    """Returns the foul 'shot' is, if it is one, the first of them in
    the order 'call' has them; whichever it is, the balls that left the
    table are to be respotted."""
    book, cited = self.book, self.cited
    gone = tuple(dict.fromkeys(touch.first for touch in shot.touches
                               if touch.kind == 'off'))
    if shot.early:
      return _fouled(cited('2.1.17-1'), book.said('foul.early'), book,
                     gone)
    if shot.late:
      return _fouled(cited('2.1.17-6'), book.said('foul.late'), book,
                     gone)
    if shot.owner and shot.cue != shot.owner:
      return _fouled(cited('2.1.17-5'), book.said('foul.owner'), book,
                     gone)
    frozen = self._frozenInto(shot)
    if frozen:
      return _fouled(cited('2.1.12'), book.said('foul.frozen', frozen),
                     book, gone)
    if gone:
      words = book.joined([book.theBall(name) for name in gone])
      return Call(False, True, cited('2.1.14'),
                  book.said('call.off', words, cited('2.1.14')), gone)
    if shot.opening:
      first = next((touch for touch in shot.touches
                    if shot.cue in (touch.first, touch.second)
                    and not self._byCushion(touch)), None)
      if first is None or first.kind != 'ball' or 'red' not in (
          first.first, first.second):
        return _fouled(cited('2.2.03'), book.said('foul.break'), book,
                       gone)
    return None

  def _byCushion(self, touch: Touch) -> bool:
    """Tells whether 'touch' is one the opening shot may make before
    it reaches red: a cushion, where DDBU's rules are judged by (§ 3,
    2, red attacked "direkte eller ved forbandestød"); by the FFB's,
    nothing."""
    return self.rules.code == 'ddbu' and touch.kind == 'cushion'

  def _frozenInto(self, shot: Shot) -> str:
    """Returns what the cue ball, frozen to it, was played into, empty if
    nothing."""
    balls, walls = self.frozenTo(shot.before, shot.cue)
    named = {ball.name: ball for ball in shot.before}
    cue = named[shot.cue]
    for name in balls:
      other = named[name]
      if (other.x - cue.x) * shot.aimX + (other.y - cue.y) * shot.aimY > 0:
        return self.book.theBall(name)
    sides = dict(zip(CUSHIONS, self.motion.sidesOf(cue.x, cue.y)))
    for name in walls:
      _, ix, iy = sides[name]
      if ix * shot.aimX + iy * shot.aimY < 0.0:
        return self.book.cushion(name)
    return ''

  def _carom(self, shot: Shot) -> Call:
    """Returns the point, or the miss, 'shot' makes: both object balls,
    the cushions before the second."""
    cue, needed, book = shot.cue, self.rules.cushions, self.book
    objects = [ball.name for ball in shot.before if ball.name != cue]
    met, cushions, before = [], 0, None
    for touch in shot.touches:
      if touch.kind == 'cushion' and touch.first == cue:
        cushions += 1
      elif touch.kind == 'ball' and cue in (touch.first, touch.second):
        other = touch.second if touch.first == cue else touch.first
        if other not in met:
          met.append(other)
          if len(met) == 2:
            before = cushions
            break
    if before is None:
      missed = [name for name in objects if name not in met]
      words = book.joined([book.theBall(name) for name in missed])
      return Call(False, False, self.cited('2.2.01'),
                  book.said('call.missed', words, self.cited('2.2.01')),
                  ())
    last, carom = book.theBall(met[1]), self.cited('2.2.05')
    if before < needed:
      return Call(False, False, carom,
                  book.said('call.short', _cushions(before, book), last,
                            carom), ())
    return Call(True, False, carom,
                book.said('call.point', _cushions(before, book), last,
                          carom), ())


def _fouled(article: str, why: str, book: Phrasebook,
            gone: tuple) -> Call:
  """Returns the foul at 'article' for 'why', called in 'book's
  language, the balls 'gone' off the table to be respotted."""
  return Call(False, True, article, book.said('call.foul', why, article),
              gone)


def _cushions(count: int, book: Phrasebook) -> str:
  """Says 'count' cushions in words, in 'book's language."""
  if count <= 5:
    return book.said('cushions.%d' % count)
  return book.said('cushions.n', count)


def _what(touch: Touch, name: str, book: Phrasebook) -> str:
  """Says what the ball 'name' touched in 'touch', in 'book's
  language."""
  if touch.kind == 'cushion':
    return book.cushion(touch.second)
  if touch.kind == 'ball':
    other = touch.second if touch.first == name else touch.first
    return book.theBall(other)
  if touch.kind in ('pin', 'pocket'):
    return book.said('the.%s' % touch.kind)
  return book.said('the.floor')
