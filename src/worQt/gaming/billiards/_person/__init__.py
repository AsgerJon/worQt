"""
The opponent as a person, needing no Qt: how he stands, walks and strokes
at the table ('TableTurn', one turn as a function of the moment), how he
goes to his chair and sits in it between turns ('Intermission'), the one
after the other ('Adversary'), the balls he follows ('BallFootage'), what
he is dressed in ('Manikin'); and from where in the room the player looks
on ('Vantage', 'Onlooker').
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

from ._table_geometry import TableGeometry
from ._body_plan import BodyPlan
from ._shot_decision import ShotDecision
from ._situation import Situation
from ._table_turn import TableTurn
from ._intermission import Intermission
from ._carryover import Carryover
from ._adversary import Adversary
from ._ball_footage import BallFootage
from ._vantage import EYE, SITTING, STANDING, Vantage
from ._onlooker import HURRY, Onlooker
from ._manikin import Manikin, openSide

__all__ = ['TableGeometry', 'BodyPlan', 'ShotDecision', 'Situation',
           'TableTurn', 'Intermission', 'Carryover', 'Adversary',
           'BallFootage', 'EYE', 'SITTING', 'STANDING', 'Vantage', 'HURRY',
           'Onlooker', 'Manikin', 'openSide']
