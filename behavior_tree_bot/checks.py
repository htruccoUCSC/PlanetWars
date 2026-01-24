def if_neutral_planet_available(state):
    """Check if there are neutral planets to spread to."""
    return any(state.neutral_planets())


def have_largest_fleet(state):
    """Check if we have the largest fleet compared to the enemy (Refactored for readability)."""
    my_strength = sum(planet.num_ships for planet in state.my_planets()) + \
                  sum(fleet.num_ships for fleet in state.my_fleets())
    enemy_strength = sum(planet.num_ships for planet in state.enemy_planets()) + \
                     sum(fleet.num_ships for fleet in state.enemy_fleets())
    return my_strength > enemy_strength


def if_under_attack(state):
    """Check if any of our planets are being targeted by enemy fleets."""
    my_planet_ids = [planet.ID for planet in state.my_planets()]
    enemy_targets = [fleet.destination_planet for fleet in state.enemy_fleets()]
    return any(planet_id in enemy_targets for planet_id in my_planet_ids)


def have_enough_ships_to_attack(state):
    """Check if we have enought shipt to try and attack."""
    my_total = sum(planet.num_ships for planet in state.my_planets())
    enemy_total = sum(planet.num_ships for planet in state.enemy_planets())
    return my_total > enemy_total * 1.05#changed from 1.5 to 1.05 to be more aggressive/balanced


def if_winning(state):
    """Check if we're winning on the basis of having more planets and ships."""
    my_planets_count = len(state.my_planets())
    enemy_planets_count = len(state.enemy_planets())

    my_total_ships = sum(planet.num_ships for planet in state.my_planets()) + \
                     sum(fleet.num_ships for fleet in state.my_fleets())
    enemy_total_ships = sum(planet.num_ships for planet in state.enemy_planets()) + \
                        sum(fleet.num_ships for fleet in state.enemy_fleets())

    return my_planets_count > enemy_planets_count and my_total_ships > enemy_total_ships


def if_can_defend(state):
    """Check if we have resources to defend."""
    return len(state.my_planets()) > 0 and any(p.num_ships > 10 for p in state.my_planets())


def have_weak_planets(state):
    """Check if we have planets with low ship counts that need reinforcement."""
    if not state.my_planets():
        return False
    avg_ships = sum(p.num_ships for p in state.my_planets()) / len(state.my_planets())
    return any(p.num_ships < avg_ships * 0.5 for p in state.my_planets())


def if_enemy_planets_available(state):
    """Check if there are enemy planets to attack."""
    return any(state.enemy_planets())

def not_too_many_fleets_sent(state, limit=8): #imma change to 8. Used to be 3
    """Avoid spamming, and sending too many fleets."""
    return len(state.my_fleets()) < limit