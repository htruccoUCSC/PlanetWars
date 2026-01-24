import sys
sys.path.insert(0, '../')
from planet_wars import issue_order


def attack_weakest_enemy_planet(state):
    """Send fleets from multiple planets to attack weakest enemy planets."""
    my_planets = sorted(state.my_planets(), key=lambda p: p.num_ships, reverse=True)
    enemy_planets = [
        p for p in state.enemy_planets()
        if not any(f.destination_planet == p.ID for f in state.my_fleets())
    ]

    if not my_planets or not enemy_planets:
        return False

    enemy_planets.sort(key=lambda p: p.num_ships)
    made_order = False

    for my_planet in my_planets:
        for enemy_planet in enemy_planets:
            distance = state.distance(my_planet.ID, enemy_planet.ID)
            # Account for growth during travel
            required = enemy_planet.num_ships + distance * enemy_planet.growth_rate + 1

            if my_planet.num_ships > required + 10:  # Keep some for defense
                issue_order(state, my_planet.ID, enemy_planet.ID, int(required))
                my_planet = my_planet._replace(
                    num_ships=my_planet.num_ships - required
                )
                made_order = True
                break

    return made_order


def spread_to_weakest_neutral_planet(state):
    """Spread to neutral planets from multiple sources."""
    my_planets = sorted(state.my_planets(), key=lambda p: p.num_ships, reverse=True)
    neutral_planets = [
        p for p in state.neutral_planets()
        if not any(f.destination_planet == p.ID for f in state.my_fleets())
    ]

    if not my_planets or not neutral_planets:
        return False

    neutral_planets.sort(key=lambda p: p.num_ships)
    made_order = False

    for my_planet in my_planets:
        for neutral_planet in neutral_planets:
            required = neutral_planet.num_ships + 1

            if my_planet.num_ships > required + 5:
                issue_order(state, my_planet.ID, neutral_planet.ID, required)
                my_planet = my_planet._replace(
                    num_ships=my_planet.num_ships - required
                )
                made_order = True
                break

    return made_order


def defend_planet(state):
    """Defend planets under attack by sending precise reinforcements."""
    my_planet_ids = {p.ID: p for p in state.my_planets()}

    # Calculate net strength for each planet (considering incoming fleets)
    under_threat = {}
    for fleet in state.enemy_fleets():
        if fleet.destination_planet in my_planet_ids:
            if fleet.destination_planet not in under_threat:
                under_threat[fleet.destination_planet] = 0
            under_threat[fleet.destination_planet] += fleet.num_ships

    # Also add our incoming support
    for fleet in state.my_fleets():
        if fleet.destination_planet in my_planet_ids:
            if fleet.destination_planet not in under_threat:
                under_threat[fleet.destination_planet] = 0
            under_threat[fleet.destination_planet] -= fleet.num_ships

    if not under_threat:
        return False

    made_order = False
    for planet_id, enemy_incoming in under_threat.items():
        planet = my_planet_ids[planet_id]
        deficit = enemy_incoming - planet.num_ships

        if deficit > 0:
            helpers = [
                p for p in state.my_planets()
                if p.ID != planet_id and p.num_ships > deficit + 10
            ]
            if helpers:
                helpers.sort(key=lambda p: state.distance(p.ID, planet_id))
                helper = helpers[0]
                issue_order(state, helper.ID, planet_id, int(deficit + 5))
                made_order = True

    return made_order


def attack_strategic_planet(state):
    """Attack valuable enemy planets (high growth, reachable)."""
    my_planets = [p for p in state.my_planets() if p.num_ships > 20]
    enemy_planets = [
        p for p in state.enemy_planets()
        if not any(f.destination_planet == p.ID for f in state.my_fleets())
    ]

    if not my_planets or not enemy_planets:
        return False

    made_order = False
    for my_planet in my_planets:
        best_target = None
        best_score = 0

        for enemy in enemy_planets:
            distance = state.distance(my_planet.ID, enemy.ID)
            score = enemy.growth_rate / (enemy.num_ships + distance + 1)
            if score > best_score:
                best_score = score
                best_target = enemy

        if best_target:
            distance = state.distance(my_planet.ID, best_target.ID)
            required = (
                best_target.num_ships
                + distance * best_target.growth_rate
                + 1
            )

            if my_planet.num_ships > required + 10:
                issue_order(
                    state, my_planet.ID, best_target.ID, int(required)
                )
                made_order = True
                break

    return made_order


def spread_strategically(state):
    """Capture high-value neutral planets."""
    my_planets = sorted(state.my_planets(), key=lambda p: p.num_ships, reverse=True)
    neutral_planets = [
        p for p in state.neutral_planets()
        if not any(f.destination_planet == p.ID for f in state.my_fleets())
    ]

    if not my_planets or not neutral_planets:
        return False

    neutral_planets.sort(
        key=lambda p: p.growth_rate / (p.num_ships + 1), reverse=True
    )
    made_order = False

    for my_planet in my_planets:
        for neutral in neutral_planets:
            required = neutral.num_ships + 1

            if my_planet.num_ships > required + 10:
                issue_order(state, my_planet.ID, neutral.ID, required)
                my_planet = my_planet._replace(
                    num_ships=my_planet.num_ships - required
                )
                made_order = True
                break
        if made_order:
            break

    return made_order


def reinforce_weak_planet(state):
    """Balance ship distribution across planets."""
    my_planets = state.my_planets()
    if len(my_planets) < 2:
        return False

    def strength(p):
        return (
            p.num_ships
            + sum(
                f.num_ships for f in state.my_fleets()
                if f.destination_planet == p.ID
            )
            - sum(
                f.num_ships for f in state.enemy_fleets()
                if f.destination_planet == p.ID
            )
        )

    avg = sum(strength(p) for p in my_planets) / len(my_planets)
    weak = [p for p in my_planets if strength(p) < avg]
    strong = [p for p in my_planets if strength(p) > avg + 10]

    if not weak or not strong:
        return False

    weak.sort(key=strength)
    strong.sort(key=strength, reverse=True)

    made_order = False
    for weak_planet in weak:
        for strong_planet in strong:
            needed = int(avg - strength(weak_planet))
            available = int(strength(strong_planet) - avg)

            if needed > 0 and available > needed:
                issue_order(
                    state,
                    strong_planet.ID,
                    weak_planet.ID,
                    needed,
                )
                made_order = True
                break
        if made_order:
            break

    return made_order


def aggressive_attack(state):
    """Aggressively attack ALL enemy planets from ALL our planets."""
    my_planets = [p for p in state.my_planets() if p.num_ships > 10]
    enemy_planets = state.enemy_planets()

    if not my_planets or not enemy_planets:
        return False

    enemy_planets.sort(key=lambda p: p.num_ships)
    made_order = False

    for my_planet in my_planets:
        for enemy in enemy_planets:
            distance = state.distance(my_planet.ID, enemy.ID)
            required = enemy.num_ships + distance * enemy.growth_rate + 1

            if my_planet.num_ships > required + 5:
                issue_order(
                    state, my_planet.ID, enemy.ID, int(required)
                )
                my_planet = my_planet._replace(
                    num_ships=my_planet.num_ships - required
                )
                made_order = True
                break

    return made_order
