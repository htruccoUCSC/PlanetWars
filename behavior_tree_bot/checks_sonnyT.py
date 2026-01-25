def if_neutral_planet_available(state):
    """Check if there are neutral planets to capture."""
    return bool(state.neutral_planets())


def if_enemy_planets_available(state):
    """Check if enemy planets exist."""
    return bool(state.enemy_planets())


def if_under_attack(state):
    """Detect if any of our planets are being targeted by enemy fleets."""
    my_ids = {p.ID for p in state.my_planets()}
    return any(fleet.destination_planet in my_ids for fleet in state.enemy_fleets())


def have_attack_window(state):
    """Check if we have modest overall advantage to launch pressure."""
    my_total = sum(p.num_ships for p in state.my_planets()) + sum(f.num_ships for f in state.my_fleets())
    enemy_total = sum(p.num_ships for p in state.enemy_planets()) + sum(f.num_ships for f in state.enemy_fleets())
    return my_total > enemy_total * 0.95  # More aggressive threshold


def frontline_needs_help(state):
    """Check if any planet is significantly weaker than our average strength."""
    planets = state.my_planets()
    if not planets:
        return False

    incoming_friend = {}
    for f in state.my_fleets():
        incoming_friend[f.destination_planet] = incoming_friend.get(f.destination_planet, 0) + f.num_ships

    incoming_enemy = {}
    for f in state.enemy_fleets():
        incoming_enemy[f.destination_planet] = incoming_enemy.get(f.destination_planet, 0) + f.num_ships

    strengths = []
    for p in planets:
        strength = p.num_ships + incoming_friend.get(p.ID, 0) - incoming_enemy.get(p.ID, 0)
        strengths.append(strength)

    avg = sum(strengths) / len(strengths)
    threshold = avg * 0.6
    return any(s < threshold for s in strengths)


def not_too_many_fleets(state, limit=6):
    """Avoid over-spamming fleets."""
    return len(state.my_fleets()) < limit


def safe_to_send_fleet(state, source_planet, num_ships):
    """
    Check if sending ships from a planet would leave it vulnerable.
    Returns True if safe, False if risky.
    """
    # Check if there are nearby enemy planets
    enemies = state.enemy_planets()
    if not enemies:
        return True  # No enemies, safe
    
    # Find closest enemy
    min_dist = min(state.distance(source_planet.ID, e.ID) for e in enemies)
    
    # If enemy is close (within 5 turns) and we'd be left weak, it's risky
    remaining_ships = source_planet.num_ships - num_ships
    if min_dist <= 5 and remaining_ships < 15:
        return False
    
    return True


def have_economic_advantage(state):
    """Check if we have more production capacity than enemy."""
    my_production = sum(p.growth_rate for p in state.my_planets())
    enemy_production = sum(p.growth_rate for p in state.enemy_planets())
    return my_production > enemy_production * 1.2
