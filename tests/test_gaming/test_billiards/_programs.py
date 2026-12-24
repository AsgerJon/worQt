"""
What the tests share that try whole programs, the room's entries and
the Mac pack: 'ROOT' the repository, 'PACK' the pack's entry script,
'WORKFLOWS' the two that build it; 'ranFor' runs a program of its own,
how it ended and all it wrote coming back, one running over its time
killed with everything it started, none outliving whoever runs it and
none dumping core; 'alive' and 'outlasting' tell which processes are
there still; 'packEntry' loads the pack's entry script as a module, not
run; 'stepOf' reads a step's script out of a workflow, and 'gated' runs
such a script as GitHub does, the app it tries a stand-in saying what
it is told to.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import importlib.util
import os
import resource
import signal
import tempfile
import time
from pathlib import Path
from subprocess import DEVNULL, PIPE, STDOUT, Popen, TimeoutExpired
from typing import TYPE_CHECKING

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from types import ModuleType

ROOT = Path(__file__).parents[3]
PACK = ROOT / 'packaging' / 'keglebillard' / 'keglebillard.py'
WORKFLOWS = (ROOT / '.github' / 'workflows' / 'keglebillard-mac.yml',
             ROOT / '.github' / 'workflows' / 'keglebillard-mac-intel.yml')
#  Where a workflow's step finds the app it built, from its folder.
APP = 'dist/Keglebillard.app/Contents/MacOS/Keglebillard'
#  The exit status told of a program killed for running over its time.
OVERRUN = -999
#  The guard of a program 'ranFor' runs: a shell in a session of its
#  own reading a pipe that only the runner holds open. As the pipe
#  closes, the runner through with the program or dead, it kills the
#  program's process group, '%d', whatever is left of it. And how long
#  the runner waits for its guard to have done so, in seconds.
GUARD = 'read line; kill -s KILL -- -%d'
GUARD_PATIENCE = 5.0


def ranFor(argv: list[str], folder: str, env: dict[str, str],
           seconds: float) -> tuple[int, str]:
  """The 'ranFor' function runs the program 'argv' in 'folder' with the
  environment 'env', reading nothing, 'seconds' at most, and returns its
  exit status and all it wrote, errors among the rest. It runs in a
  session of its own: one still running after 'seconds' is killed with
  every process it started, and 'OVERRUN' is the status told. Nothing
  of it outlives the run, however the run ends, were it by the runner
  being killed itself, as the harness kills a class running over its
  deadline ('guarded'); and neither it nor what it starts dumps core
  ('coreless')."""
  coreless()
  process = Popen(argv, -1, None, DEVNULL, PIPE, STDOUT, None, True,
                  False, folder, env, True, None, 0, True, True)
  lifeline, guard = guarded(process.pid)
  try:
    said, _ = process.communicate(None, seconds)
  except TimeoutExpired:
    os.killpg(process.pid, signal.SIGKILL)
    said, _ = process.communicate()
    return OVERRUN, said
  finally:
    os.close(lifeline)
    try:
      guard.wait(GUARD_PATIENCE)
    except TimeoutExpired:
      guard.kill()
      guard.wait()
  return process.returncode, said


def guarded(pid: int) -> tuple[int, Popen]:
  """The 'guarded' function starts the guard ('GUARD') of the program
  'pid', the leader of a session of its own, and returns the end of the
  pipe that keeps the guard waiting, with the guard. Closing that end
  has the guard kill the program's process group and end; the runner
  killed, the system closes it. The guard is in a session of its own
  too: a kill of the runner's process group passes it by. Should no
  guard start, the program is killed and what was raised is raised
  on."""
  held, lifeline = os.pipe()
  try:
    guard = Popen(['/bin/sh', '-c', GUARD % pid], -1, None, held,
                  DEVNULL, DEVNULL, None, True, False, None, None, None,
                  None, 0, True, True)
  except BaseException:
    os.close(lifeline)
    os.killpg(pid, signal.SIGKILL)
    raise
  finally:
    os.close(held)
  return lifeline, guard


def coreless() -> None:
  """The 'coreless' function sets this process's soft limit on core
  files to one byte, which every program it starts from then on takes
  over, and those they start in turn, however they are started: none
  dumps core whatever happens to it, so no crash notice comes up on a
  desktop. One byte, not nought: where cores are piped to a handler
  (Linux with systemd) the handler is told of a crash at any limit but
  exactly one. The hard limit stays as it is; one of nought leaves
  nothing to set."""
  soft, hard = resource.getrlimit(resource.RLIMIT_CORE)
  if soft != 1 and hard != 0:
    resource.setrlimit(resource.RLIMIT_CORE, (1, hard))


def alive(pid: int) -> bool:
  """The 'alive' function tells whether the process 'pid' is there
  still: one that has ended and only waits to be reaped (a zombie,
  where the system tells one, in '/proc') is not."""
  try:
    os.kill(pid, 0)
  except ProcessLookupError:
    return False
  except PermissionError:
    return True
  try:
    stat = Path('/proc/%d/stat' % pid).read_text('ascii', 'replace')
  except OSError:
    return True
  return stat.rpartition(')')[2].split()[0] != 'Z'


def outlasting(pids: list[int], seconds: float) -> list[int]:
  """The 'outlasting' function waits until none of the processes 'pids'
  is there ('alive'), 'seconds' at most, and returns those that are
  there still: none, if all ended in time."""
  deadline = time.monotonic() + seconds
  left = [pid for pid in pids if alive(pid)]
  while left and time.monotonic() < deadline:
    time.sleep(0.02)
    left = [pid for pid in left if alive(pid)]
  return left


def packEntry() -> ModuleType:
  """The 'packEntry' function returns the Mac pack's entry script,
  loaded as a module, not run."""
  spec = importlib.util.spec_from_file_location('keglebillardEntry', PACK)
  module = importlib.util.module_from_spec(spec)
  spec.loader.exec_module(module)
  return module


def stepOf(workflow: Path, name: str) -> str:
  """The 'stepOf' function returns the script of the step 'name' of
  'workflow': the lines of its 'run: |', their indent taken off."""
  lines = workflow.read_text('utf-8').splitlines()
  start = lines.index('      - name: %s' % name)
  if lines[start + 1] != '        run: |':
    raise ValueError("the step '%s' of %s runs no script" % (
      name, workflow.name))
  script = []
  for line in lines[start + 2:]:
    if line.strip() and not line.startswith(' ' * 10):
      break
    script.append(line[10:])
  return '\n'.join(script).rstrip() + '\n'


def gated(script: str, said: list[str], ending: str) -> tuple[int, str]:
  """The 'gated' function runs a workflow step's 'script' as GitHub
  does where no shell is named ('bash -e'), in a folder of its own, the
  app it tries a stand-in: a shell script that says how it was asked
  ('asked', the smoke run's seconds and its picture's file), then the
  lines 'said', then does 'ending', a line of shell ('exit 0'). Returns
  the step's exit status and all it wrote."""
  with tempfile.TemporaryDirectory() as folder:
    app = Path(folder) / APP
    app.parent.mkdir(0o755, True)
    lines = ['#!/bin/sh',
             'echo "asked $KEGLEBILLARD_SMOKE $KEGLEBILLARD_SHOT"',
             "cat <<'SAID'", *said, 'SAID', ending]
    app.write_text('\n'.join(lines) + '\n', 'utf-8')
    app.chmod(0o755)
    step = Path(folder) / 'step.sh'
    step.write_text(script, 'utf-8')
    return ranFor(['bash', '-e', str(step)], folder, dict(os.environ),
                  60.0)
