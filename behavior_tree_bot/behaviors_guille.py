import sys
sys.path.insert(0, '../')
from planet_wars import issue_order


def attack_weakest_enemy_planet(state):
    """Send fleets from multiple planets to attack weakest enemy planets."""
    #attack planet's that are Not already being targeted
    my_planets = sorted(state.my_planets(), key=lambda p: p.num_ships, reverse=True)
    
    if not my_planets:
        return False
    
    #avoid targeting planets already being attacked
    targeted = {f.destination_planet for f in state.my_fleets()}
    enemies = [p for p in state.enemy_planets() if p.ID not in targeted]
    if not enemies:
        return False

    enemies.sort(key=lambda p: p.num_ships)  # weakest first

    # Try top 5 sources to keep it fast
    for src in my_planets[:5]:
        for dst in enemies[:10]:
            d = state.distance(src.ID, dst.ID)
            required = dst.num_ships + dst.growth_rate * d + 1
            # keep some ships at home
            if src.num_ships > required + 8:
                return issue_order(state, src.ID, dst.ID, int(required))
    return False



def spread_to_weakest_neutral_planet(state):
    """Spread to neutral planets from multiple sources."""
    my_planets = sorted(state.my_planets(), key=lambda p: p.num_ships, reverse=True)
     
    if not my_planets:
        return False
    
    targeted = {f.destination_planet for f in state.my_fleets()}
    neutral_planets = [p for p in state.neutral_planets() if p.ID not in targeted]
    if not neutral_planets:
        return False

    neutral_planets.sort(key=lambda p: p.num_ships)

    for my_planet in my_planets[:5]:
        for neutral_planet in neutral_planets[:10]:
            required = neutral_planet.num_ships + 1
            if my_planet.num_ships > required + 1: #change 1
                return issue_order(state, my_planet.ID, neutral_planet.ID, required)

    return False


def defend_planet(state):
    """Defend planets under attack by sending precise reinforcements."""
    #What I changed/added onto:
    """ETA based defense/awareness:
    1. Look at the earliest arriving enemy fleet
    2. Project the future ships/fleets (growth + friendly(ours) - enemy)
    3. If projected ships <0, calculate deficit and send reinforcements from nearest planet
    """
    my_planet_ids = {p.ID: p for p in state.my_planets()}

    # Calculate net strength for each planet (considering incoming fleets)
    under_threat = {}
    for fleet in state.enemy_fleets():
        if fleet.destination_planet in my_planet_ids:
            under_threat.setdefault(fleet.destination_planet, []).append(fleet)

    if not under_threat:
        return False
    
    # Also add our incoming support
    friendly_incoming = {}
    for fleet in state.my_fleets():
        if fleet.destination_planet in my_planet_ids:
            friendly_incoming.setdefault(fleet.destination_planet, []).append(fleet)
    
    made_order = False
    
    for planet_id, enemy_fleets in under_threat.items():
        planet = my_planet_ids[planet_id]

        #addind this, to account for earliest enemy arrival
        eta = min(fleet.turns_remaining for fleet in enemy_fleets)
        
        # Ships arriving by the time
        enemy_eta = sum(fleet.num_ships for fleet in enemy_fleets if fleet.turns_remaining <= eta)
        friendly_eta = sum(fleet.num_ships for fleet in friendly_incoming.get(planet_id, [])
                           if fleet.turns_remaining <= eta)
        
        #projected ships on arrival
        projected_ships = planet.num_ships + friendly_eta - enemy_eta + planet.growth_rate * eta

        # If we would lose the planet
        if projected_ships < 0:
            deficit = int(-projected_ships) + 5  # Buffer

            # Find nearest helper planet
            helpers = [p for p in state.my_planets() 
                      if p.ID != planet_id and p.num_ships > deficit + 1]
            
            if helpers:
                helpers.sort(key=lambda p: state.distance(p.ID, planet_id))
                helper = helpers[0]
                return issue_order(state, helper.ID, planet_id, deficit)

    return False


def attack_strategic_planet(state):
    """Attack valuable enemy planets (high growth, reachable)."""
    my_planets = [p for p in state.my_planets() if p.num_ships > 20]
    enemy_planets = [p for p in state.enemy_planets()
                     if not any(f.destination_planet == p.ID for f in state.my_fleets())]
    
    if not my_planets or not enemy_planets:
        return False
    
    # Score targets by growth_rate / (ships + distance)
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
            required = best_target.num_ships + distance * best_target.growth_rate + 1
            
            if my_planet.num_ships > required + 10:
                issue_order(state, my_planet.ID, best_target.ID, int(required))
                made_order = True
                break
    
    return made_order


def spread_strategically(state):
    """Capture high-value neutral planets."""
    my_planets = sorted(state.my_planets(), key=lambda p: p.num_ships, reverse=True)
    neutral_planets = [p for p in state.neutral_planets()
                       if not any(f.destination_planet == p.ID for f in state.my_fleets())]
    
    if not my_planets or not neutral_planets:
        return False
    
    # Prioritize by growth_rate / (num_ships + 1)
    neutral_planets.sort(key=lambda p: p.growth_rate / (p.num_ships + 1), reverse=True)
    
    made_order = False
    for my_planet in my_planets:
        for neutral in neutral_planets:
            required = neutral.num_ships + 1
            
            if my_planet.num_ships > required + 1: #change 1 
                issue_order(state, my_planet.ID, neutral.ID, required)
                my_planet = my_planet._replace(num_ships=my_planet.num_ships - required)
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
    
    #this dictionary will hold incoming ships to my planets
    inc_my_planets = {}
    for fleet in state.my_fleets():
        inc_my_planets[fleet.destination_planet] = inc_my_planets.get(fleet.destination_planet, 0) + fleet.num_ships
    
    #this dictionary will hold incoming enemy ships to my planets
    inc_enemy = {}
    for fleet in state.enemy_fleets():
        inc_enemy[fleet.destination_planet] = inc_enemy.get(fleet.destination_planet, 0) + fleet.num_ships
    
    def strength(p):
        return p.num_ships + inc_my_planets.get(p.ID, 0) - inc_enemy.get(p.ID, 0)
    
    strengths = [(p, strength(p)) for p in my_planets]
    avg = sum(s for (_, s) in strengths) / len(strengths)
    
    weak = [(p, s) for (p, s) in strengths if s < avg]
    strong = [(p, s) for (p, s) in strengths if s > avg + 15]

    if not weak or not strong:
        return False

    weak.sort(key=lambda x: x[1])          # weakest first
    strong.sort(key=lambda x: x[1], reverse=True)  # strongest first

    # One transfer per turn
    weak_p, weak_s = weak[0]
    strong_p, strong_s = strong[0]

    needed = int(avg - weak_s) + 1
    available = int(strong_s - avg)

    # keep a garrison on the strong planet too
    available = min(available, max(0, strong_p.num_ships - 20))

    if needed > 0 and available > 0:
        send = min(needed, available)
        return issue_order(state, strong_p.ID, weak_p.ID, int(send))

    return False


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
                issue_order(state, my_planet.ID, enemy.ID, int(required))
                my_planet = my_planet._replace(num_ships=my_planet.num_ships - required)
                made_order = True
                break
    
    return made_order

#what I mainly added
def redistribute_ships(state):
    """Redistribute ships from strong planets to weak planets."""
    #this prevents idle turns.
    my_planets = state.my_planets()
    enemy_planets = state.enemy_planets()

    # if less than 2 planets, nothing to redistribute
    if len(my_planets) < 2 or not enemy_planets:
        return False
    
    def dist_to_enemy(p):
        return min(state.distance(p.ID, e.ID) for e in enemy_planets)
    
    # planets closer to enemies
    frontline = min(my_planets, key=dist_to_enemy)

    # planets farther from enemies
    rearline = sorted(my_planets, key=dist_to_enemy, reverse=True)

    for rear in rearline[:3]:  # consider top 3 rearline planets
        if rear.ID == frontline.ID:
            continue
        #keep some ships for defense
        if rear.num_ships > 20:
            send_ships = max(1, (rear.num_ships - 20) //2)
            issue_order(state, rear.ID, frontline.ID, send_ships)
            return True  # one redistribution per turn
    return False

