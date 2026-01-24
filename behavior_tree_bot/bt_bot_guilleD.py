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

from behavior_tree_bot.behaviors_guille import *
from behavior_tree_bot.checks_guilleD import *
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
    #defend most threatened planet
    #most of this is similar to the previous version, just organized differently
    #uses the new ETA based defense from behaviors_guille.py
    defense_sequence.child_nodes = [
        Check(if_under_attack),
        Action(defend_planet)
    ]
    
    # Priority 2: Expand and spread to neutrals (strategic first, then we fallback to weakest neutral)
    spread_sequence = Sequence(name='Spread to Neutrals')
    spread_action = Selector(name='Spread Action Selector')
    spread_action.child_nodes = [
        Action(spread_strategically),
        Action(spread_to_weakest_neutral_planet) 
    ]
    #spread sequence
    spread_sequence.child_nodes = [
        Check(if_neutral_planet_available),
        Check(not_too_many_fleets_sent), # added this check to avoid overcommitting
        spread_action
    ]
    
    # Priority 3: Attack enemies when strong enough, plus strategic targets
    attack_sequence = Sequence(name='Attack Enemies')
    attack_action = Selector(name='Attack Action Selector')
    attack_action.child_nodes = [
        Action(attack_strategic_planet),
        Action(attack_weakest_enemy_planet)
    ]
    attack_sequence.child_nodes = [
        Check(if_enemy_planets_available), # only attack if there are enemies
        #Check(have_enough_ships_to_attack), commented out, let the behavior decide
        attack_action #let behavior decide if safe to attack
    ]
    
    # Priority 4: Balance our forces
    balance_sequence = Sequence(name='Balance Forces')
    balance_sequence.child_nodes = [
        Check(have_weak_planets), 
        Action(reinforce_weak_planet)]
    
    # Priority 5: Fallback actions when nothing else to do
    #basically, we move fleets forward so we don't ever waste a turn
    fallback_sequence = Sequence(name='Fallback Actions')
    fallback_sequence.child_nodes = [
        Action(redistribute_ships), #NEW
    ]
    
    # Assemble tree - simpler is better, focus on essentials
    root.child_nodes = [
        spread_sequence, #put it into here.
        defense_sequence,
        #spread_sequence, im going to swap this with defense to prioritize spreading more
        attack_sequence,
        balance_sequence,
        fallback_sequence,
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
