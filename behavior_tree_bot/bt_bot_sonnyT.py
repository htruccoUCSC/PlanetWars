#!/usr/bin/env python
#

"""
New behavior tree bot that aims to outperform both bt_bot and bt_bot_guilleD.
"""
import logging, traceback, sys, os, inspect
logging.basicConfig(filename=__file__[:-3] +'.log', filemode='w', level=logging.DEBUG)
currentdir = os.path.dirname(os.path.abspath(inspect.getfile(inspect.currentframe())))
parentdir = os.path.dirname(currentdir)
sys.path.append(parentdir)

from behavior_tree_bot.behaviors_sonnyT import *
from behavior_tree_bot.checks_sonnyT import *
from behavior_tree_bot.bt_nodes import Selector, Sequence, Action, Check

from planet_wars import PlanetWars, finish_turn


# Build behavior tree focused on fast expansion, ETA-based defense, and sustained pressure

def setup_behavior_tree():

    root = Selector(name='Root Strategy')

    # Priority 1: Spread First
    expand_sequence = Sequence(name='Expand Fast')
    expand_sequence.child_nodes = [
        Check(if_neutral_planet_available),
        Check(not_too_many_fleets),
        Action(capture_high_value_neutral)
    ]

    # Priority 2: Defend if under attack
    defense_sequence = Sequence(name='Emergency Defense')
    defense_sequence.child_nodes = [
        Check(if_under_attack),
        Action(defend_eta)
    ]

    # Priority 3: Attack enemies (multiple strategies)
    attack_selector = Selector(name='Attack Selector')
    attack_selector.child_nodes = [
        Action(attack_valuable_target),
        Action(opportunistic_attack),
        Action(raid_weak_enemy)  # Harassment raids
    ]

    attack_sequence = Sequence(name='Attack Phase')
    attack_sequence.child_nodes = [
        Check(if_enemy_planets_available),
        attack_selector
    ]

    # Priority 4: Shore up frontline
    frontline_sequence = Sequence(name='Frontline Support')
    frontline_sequence.child_nodes = [
        Check(frontline_needs_help),
        Action(reinforce_frontline)
    ]

    # Priority 5: Fallback actions
    fallback_selector = Selector(name='Fallback Actions')
    fallback_selector.child_nodes = [
        Action(cleanup_spread),
        Action(push_forward)
    ]

    root.child_nodes = [
        expand_sequence,
        defense_sequence,
        attack_sequence,
        frontline_sequence,
        fallback_selector
    ]

    logging.info('\n' + root.tree_to_string())
    return root

# You don't need to change this function
def do_turn(state):
    behavior_tree.execute(planet_wars)

if __name__ == '__main__':
    logging.basicConfig(filename=__file__[:-3] + '.log', filemode='w', level=logging.DEBUG)

    behavior_tree = setup_behavior_tree()
    try:
        map_data = ''
        while True:
            current_line = input()
            if len(current_line) >= 2 and current_line.startswith("go"):
                planet_wars = PlanetWars(map_data)
                do_turn(planet_wars)
                finish_turn()
                map_data = ''
            else:
                map_data += current_line + '\n'

    except KeyboardInterrupt:
        print('ctrl-c, leaving ...')
    except Exception:
        traceback.print_exc(file=sys.stdout)
        logging.exception("Error in bot.")
