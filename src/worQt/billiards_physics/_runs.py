"""
The rounds of the research as they are run: taught, proved, told and
kept.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import sys
import time
from pathlib import Path
from typing import TYPE_CHECKING

import torch

from ._doubts import openQuestions, shotQuestions, taughtTables
from ._exams import exams
from ._inquiry import Inquiry
from ._physics import Physics
from ._predictions import predictions, setAside
from ._rules import hardRules
from ._shots import clubShots
from ._walls import wallShares

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from typing import Callable

  from ._prediction import Prediction

#  Where the rounds are kept: what each found, and the table as taught.
KEPT = Path('previews') / 'billiards-research'
#  What a step of the teaching by all the predictions takes on one core,
#  and what the search of the rules and the exams take together, in
#  seconds, as last measured: to say how long a round will be.
_STEP_TAKES = 1.8
_ROUND_TAKES = 90.0


def researchRounds(last: int = 3, steps: int = 400, first: int = 0,
                   say: Callable = print) -> Physics:
  """The 'researchRounds' function runs the rounds 'first' to 'last'
  of the research, one after the other on one table: each round takes
  in the predictions of its number ('predictions'), teaches the table
  'steps' steps by all the predictions so far, looks for a breach of
  every hard rule, and tells, through 'say', how it goes while it
  goes, what each prediction came to, what the table shows of what it is
  only looked at by ('setAside', 'exams') and how much of what each net
  says lies at a wall ('wallShares'). Begun past round nought, it goes on
  from the table the round before kept; one kept of laws of another shape
  raises. What a round found is added to 'rounds.md' in 'KEPT', and the
  table as taught is kept there too. Returns the table. It runs on one
  processor thread: its numbers are a few to a few dozen at a time, which
  a graphics card is slower at."""
  torch.set_num_threads(1)
  torch.manual_seed(20261225)
  physics = Physics()
  KEPT.mkdir(parents=True, exist_ok=True)
  if first > 0:
    physics.load_state_dict(_tableFrom(
      KEPT / ('round-%d.pt' % (first - 1))))
  say('The learned table: %d numbers. Hard rules: %d.' % (
    physics.size(), len(hardRules())))
  for number in range(first, last + 1):
    inquiry = Inquiry(physics, hardRules(), predictions(number))
    told = _round(inquiry, number, steps, say)
    with open(KEPT / 'rounds.md', 'a', encoding='utf-8') as file:
      file.write(told)
    torch.save(physics.state_dict(), KEPT / ('round-%d.pt' % number))
  return physics


def _tableFrom(path: Path) -> dict:
  """Returns the numbers of the table kept at 'path' ('state_dict'), as a
  table of today's laws reads them; raises where it was taught when the
  laws had other numbers: it must be taught anew."""
  kept = torch.load(path)
  try:
    Physics().load_state_dict(kept)
  except RuntimeError as unlike:
    raise ValueError(
      'the table kept in %s was taught when its laws had other numbers and '
      'cannot be read any more: move it away and run the rounds that make '
      'it again' % path) from unlike
  return kept


def _round(inquiry: Inquiry, number: int, steps: int,
           say: Callable) -> str:
  """Runs round 'number': teaches the table of 'inquiry' 'steps' steps,
  saying how it goes, proves the rules, and returns what the round
  found, as it is kept."""
  count = len(inquiry.predictions())
  say('ROUND %d: %d predictions, %d steps (up to %.0f min on one core)'
      % (number, count, steps, (steps * _STEP_TAKES + _ROUND_TAKES) / 60.0))
  began = time.perf_counter()
  before = inquiry.fares()

  def told(step: int, loss: float) -> None:
    """Says the step and its loss every twenty-fifth step."""
    if step % 25 == 0:
      say('  round %d step %4d of %d  loss %.5f  %.0f s' % (
        number, step, steps, loss, time.perf_counter() - began))

  first, least = inquiry.taught(steps, 0.003, told)
  after = inquiry.fares()
  proofs = inquiry.proved(number)
  lines = ['', '## Round %d (%s): %d predictions, %d steps, %.0f s' % (
    number, time.strftime('%Y-%m-%d %H:%M'), count, steps,
    time.perf_counter() - began), '',
    'Loss %.5f -> %.5f. Holding: %d of %d before, %d after.' % (
      first, least, sum(row['held'] for row in before), count,
      sum(row['held'] for row in after)), '']
  for was, row in zip(before, after):
    lines.append('- %s **%s** (%s): loss %.4g -> %.4g; now %s' % (
      'holds' if row['held'] else 'MISSES', row['name'], row['source'],
      was['loss'], row['loss'],
      _shown(row['measured'], row['low'], row['high'])))
  physics = inquiry.physics()
  lines.extend(_lookedAt('set aside, not taught', setAside(), physics))
  lines.extend(_lookedAt('an exam, never taught', exams(), physics))
  lines.append('')
  broken = [name for name, _, _, holds in proofs if not holds]
  lines.append('Hard rules: %d of %d hold%s.' % (
    len(proofs) - len(broken), len(proofs),
    '' if not broken else '; BROKEN: ' + ', '.join(broken)))
  with torch.no_grad():
    slow, fast = (float(value) for value in physics.collision.gripOf(
      torch.tensor((0.3, 3.0))))
    lines.append("The laws' own numbers: the nose's grip up and down %.3f, "
                 'along the cushion %.3f; the grip between balls %.3f at '
                 'a slip of 0.3 m/s, %.3f at 3; their spring %.2f times as '
                 'stiff as the plain one.' % (
                   float(physics.cushion.upGrip()),
                   float(physics.cushion.alongGrip()), slow, fast,
                   float(physics.collision.springTimes())))
  walls = '; '.join('%s %.0f %%' % (name, 100.0 * share)
                    for name, share in wallShares(physics).items())
  lines.append('How much of what each net is asked in play it answers '
               'within 2 per cent of a wall it may not pass: %s.' % walls)
  told = '\n'.join(lines) + '\n'
  say(told)
  return told


def _lookedAt(word: str, asked: tuple[Prediction, ...],
              physics: Physics) -> list[str]:
  """Returns a line to each of the predictions 'asked' that the table
  'physics' is only looked at by: what they are, a 'word' for it, whether
  the table shows it, the numbers, and what it is about in plain
  words."""
  lines = []
  with torch.no_grad():
    for each in asked:
      told = each.measured(physics)
      lines.append('- %s: %s **%s** (%s): %s. %s' % (
        word, 'the table shows' if each.heldOf(told)
        else 'the table DOES NOT SHOW', each.name(), each.source(),
        _shown(tuple(told.tolist()), *each.band()), each.statement()))
  return lines


def _shown(measured: tuple, low: tuple, high: tuple) -> str:
  """Returns numbers 'measured' in words, each with the band it was to lie
  in, from 'low' to 'high'; of many, how many lie outside, the least and
  the most of them all, and the bands' outermost edges."""
  if len(measured) <= 6:
    return ', '.join('%.3g (%.3g to %.3g)' % each
                     for each in zip(measured, low, high))
  inside = sum(a <= value <= b
               for value, a, b in zip(measured, low, high))
  return '%d numbers, %d outside; %.3g to %.3g (%.3g to %.3g)' % (
    len(measured), len(measured) - inside, min(measured), max(measured),
    min(low), max(high))


def researchQuestions(count: int = 5, steps: int = 400, last: int = 3,
                      say: Callable = print) -> tuple:
  """The 'researchQuestions' function finds what the predictions up
  to round 'last' leave open: 'count' tables are taught 'steps' steps
  each from different starts ('taughtTables'): the table kept after
  that round, 'round-N.pt' in 'KEPT', nudged by chance, or the plain
  laws where none is kept. The balls at a cushion those that learned
  everything disagree most about are told through 'say', widest
  first, and added to 'rounds.md' in 'KEPT': the next things to ask
  the user, or to measure. A table kept of other laws than today's
  raises. The tables that learned everything are
  kept there too, 'doubt-N-K.pt' for the Kth of round N, so that what
  would tell them apart can be looked for without teaching them
  again. Returns the questions."""
  torch.set_num_threads(1)
  began = time.perf_counter()
  kept = KEPT / ('round-%d.pt' % last)
  start = _tableFrom(kept) if kept.exists() else None
  say('Teaching %d tables from different starts, %d steps each (up to '
      '%.0f min on one core)' % (count, steps,
                                 count * steps * _STEP_TAKES / 60.0))
  tables = taughtTables(count, steps, last, lambda words: say(
    '%s  %.0f s' % (words, time.perf_counter() - began)), start)
  lines = ['', '## Open questions after round %d (%s): %d tables that '
           'show every prediction, or all but by hairs' % (
             last, time.strftime('%Y-%m-%d %H:%M'), len(tables)), '',
           'Where tables taught the same things disagree, nothing said '
           'so far decides. Widest first, a ball coming at a cushion:',
           '']
  questions = openQuestions(tables) if len(tables) > 1 else ()
  for question in questions:
    lines.append('- **%s**: out at %s degrees off square (%.0f apart); '
                 'speed out over speed in %s (%.2f apart)' % (
                   question['words'],
                   ', '.join('%.0f' % way for way in question['ways']),
                   question['wide'],
                   ', '.join('%.2f' % pace for pace in question['paces']),
                   question['paceWide']))
  told = '\n'.join(lines) + '\n'
  say(told)
  KEPT.mkdir(parents=True, exist_ok=True)
  with open(KEPT / 'rounds.md', 'a', encoding='utf-8') as file:
    file.write(told)
  for member, table in enumerate(tables):
    torch.save(table.state_dict(), KEPT / ('doubt-%d-%d.pt' % (
      last, member)))
  return questions


def researchShots(last: int = 5, most: int = 8,
                  say: Callable = print) -> tuple:
  """The 'researchShots' function finds the shots most worth laying
  out at a table after round 'last': the tables the open questions of
  that round kept ('doubt-N-K.pt' in 'KEPT') each play every shot of
  'clubShots', and the 'most' shots that tell them apart best
  ('shotQuestions') are told through 'say', the worthiest first, and
  added to 'rounds.md'. Returns them. Without tables kept for that
  round it raises, 'researchQuestions' teaches and keeps them; and so do
  tables kept of other laws than today's."""
  torch.set_num_threads(1)
  tables = []
  for path in sorted(KEPT.glob('doubt-%d-*.pt' % last)):
    physics = Physics()
    physics.load_state_dict(_tableFrom(path))
    tables.append(physics)
  if len(tables) < 2:
    raise FileNotFoundError('no two tables kept for round %d in %s'
                            % (last, KEPT))
  shots = clubShots()
  began = time.perf_counter()
  say('%d tables each play %d shots, as told and a little off (a few '
      'minutes on one core)' % (len(tables), len(shots)))
  questions = shotQuestions(tuple(tables), shots, most)
  lines = ['', '## Shots to lay out after round %d (%s): %d tables, %d '
           'shots, %.0f s' % (last, time.strftime('%Y-%m-%d %H:%M'),
                              len(tables), len(shots),
                              time.perf_counter() - began), '',
           'Places are in diamonds counted from one corner: across from '
           'the long cushion there, along from the short one. The '
           'worthiest first: the tables furthest apart beside what a '
           'stroke a little off does.', '']
  for question in questions:
    moves = ', '.join('%s %+.2f' % (word, value)
                      for word, value in question['moves'].items())
    lines.append('- **%s** (worth %.1f). %s The tables land it at %s '
                 '(%.2f apart). A stroke a little off moves it %.2f '
                 '(%s).' % (
                   question['name'], question['worth'], question['words'],
                   ', '.join('%.2f' % place
                             for place in question['places']),
                   question['gap'], question['scatter'], moves))
  told = '\n'.join(lines) + '\n'
  say(told)
  with open(KEPT / 'rounds.md', 'a', encoding='utf-8') as file:
    file.write(told)
  return questions


def mainResearch() -> int:
  """The 'mainResearch' function runs the research as the command
  line asks: the last round, the steps a round, the first round, each
  if given; or, its first word 'questions', the open questions, with
  how many tables, how many steps each and the last round whose
  predictions they are taught, each if given; or, its first word
  'shots', the shots to lay out, with the round whose kept tables
  play them and how many are told, each if given; nought once done."""
  if sys.argv[1:2] == ['questions']:
    researchQuestions(*[int(word) for word in sys.argv[2:5]])
    return 0
  if sys.argv[1:2] == ['shots']:
    researchShots(*[int(word) for word in sys.argv[2:4]])
    return 0
  researchRounds(*[int(word) for word in sys.argv[1:4]])
  return 0
