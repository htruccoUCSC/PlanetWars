#!/usr/bin/env python
#

"""
// There is already a basic strategy in place here. You can use it as a
// starting point, or you can throw it out entirely and replace it with your
// own.
"""
import logging, traceback, sys, os, inspect
logging.basicConfig(filename=__file__[:-3] +'.log', filemode='w', level=logging.DEBUG)
currentdir = os.path.dirname(os.path.abspath(inspect.getfile(inspect.currentframe())))
parentdir = os.path.dirname(currentdir)
sys.path.append(parentdir)

from behavior_tree_bot.behaviors import *
from behavior_tree_bot.checks import *
from behavior_tree_bot.bt_nodes import Selector, Sequence, Action, Check

from planet_wars import PlanetWars, finish_turn


# You have to improve this tree or create an entire new one that is capable
# of winning against all the 5 opponent bots
def setup_behavior_tree():

    # Top-down construction of behavior tree
    # Root Node is a selector and tries to defend first.
    root = Selector(name='Root Strategy')
    
    # Priority 1: Defend if under attack
    defense_sequence = Sequence(name='Active Defense')
    under_attack_check = Check(if_under_attack)
    defend_action = Action(defend_planet)
    defense_sequence.child_nodes = [under_attack_check, defend_action]
    
    # Priority 2: Spread to neutrals (most important for early game)
    spread_sequence = Sequence(name='Spread to Neutrals')
    neutral_check = Check(if_neutral_planet_available)
    spread_action = Action(spread_to_weakest_neutral_planet)
    spread_sequence.child_nodes = [neutral_check, spread_action]
    
    # Priority 3: Attack enemies when strong enough
    attack_sequence = Sequence(name='Attack Enemies')
    enemy_check = Check(if_enemy_planets_available)
    attack_action = Action(attack_weakest_enemy_planet)
    attack_sequence.child_nodes = [enemy_check, attack_action]
    
    # Priority 4: Balance our forces
    balance_sequence = Sequence(name='Balance Forces')
    weak_check = Check(have_weak_planets)
    reinforce_action = Action(reinforce_weak_planet)
    balance_sequence.child_nodes = [weak_check, reinforce_action]
    
    # Assemble tree - simpler is better, focus on essentials
    root.child_nodes = [
        defense_sequence,
        spread_sequence,
        attack_sequence,
        balance_sequence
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
