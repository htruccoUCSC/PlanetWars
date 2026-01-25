import sys
sys.path.insert(0, '../')
from planet_wars import issue_order


# ============ Simulation Utilities ============
def simulate_planet_future(state, planet_id, turns_ahead):
    """
    Simulate what will happen to a planet in the future.
    Returns projected owner and ship count.
    """
    # Cap horizon to keep per-turn cost low
    turns_ahead = min(turns_ahead, 8)
    planet = next((p for p in state.planets if p.ID == planet_id), None)
    if not planet:
        return None, 0
    
    # Collect all fleets heading to this planet
    incoming = [(f.owner, f.num_ships, f.turns_remaining) 
                for f in state.fleets if f.destination_planet == planet_id]
    
    # Sort by arrival time
    incoming.sort(key=lambda x: x[2])
    
    # Simulate turn by turn
    owner = planet.owner
    ships = planet.num_ships
    
    for turn in range(1, turns_ahead + 1):
        # Add growth if owned
        if owner != 0:
            ships += planet.growth_rate
        
        # Process arriving fleets
        for fleet_owner, fleet_ships, eta in incoming:
            if eta == turn:
                if fleet_owner == owner:
                    ships += fleet_ships
                else:
                    if fleet_ships > ships:
                        ships = fleet_ships - ships
                        owner = fleet_owner
                    else:
                        ships -= fleet_ships
    
    return owner, ships


def calculate_sniper_ships(state, target_planet, source_planet, target_owner=2):
    """
    Calculate exact ships needed to capture a planet accounting for:
    - Current ships
    - Growth during travel
    - Other fleets arriving before us
    """
    distance = state.distance(source_planet.ID, target_planet.ID)
    
    # Get all fleets arriving at target before us
    earlier_arrivals = [
        (f.owner, f.num_ships, f.turns_remaining)
        for f in state.fleets 
        if f.destination_planet == target_planet.ID and f.turns_remaining <= distance
    ]
    
    # Simulate state when we arrive
    owner = target_planet.owner
    ships = target_planet.num_ships
    
    # Process each turn until our arrival
    for turn in range(1, distance + 1):
        # Growth
        if owner != 0:
            ships += target_planet.growth_rate
        
        # Fleets arriving this turn
        for fleet_owner, fleet_ships, eta in earlier_arrivals:
            if eta == turn:
                if fleet_owner == owner:
                    ships += fleet_ships
                else:
                    if fleet_ships > ships:
                        ships = fleet_ships - ships
                        owner = fleet_owner
                    else:
                        ships -= fleet_ships
    
    # If enemy owns it when we arrive, we need to beat their ships + 1
    if owner == target_owner:
        return int(ships + 1)
    # If neutral or ours, just need to capture/reinforce
    elif owner == 0:
        return int(ships + 1)
    else:  # It's ours already
        return 0


def get_threatened_planets(state):
    """
    Return list of our planets that will be lost without reinforcement.
    Returns list of (planet, deficit) tuples.
    """
    if not state.enemy_fleets():
        return []
    threatened = []
    my_planets = {p.ID: p for p in state.my_planets()}
    
    for planet_id, planet in my_planets.items():
        # Simulate a bounded future window
        future_owner, future_ships = simulate_planet_future(state, planet_id, 8)
        
        # If we lose it
        if future_owner != 1:
            # Calculate how many ships we need
            incoming_enemy = sum(
                f.num_ships for f in state.enemy_fleets() 
                if f.destination_planet == planet_id
            )
            incoming_friendly = sum(
                f.num_ships for f in state.my_fleets() 
                if f.destination_planet == planet_id
            )
            deficit = incoming_enemy - planet.num_ships - incoming_friendly + 5
            threatened.append((planet, deficit))
    
    return threatened


# ============ Behavior Functions ============


def _targeted_ids(state):
    return {f.destination_planet for f in state.my_fleets()}


def _smart_garrison(state, planet):
    """Calculate garrison needed based on actual nearby threats."""
    enemies = state.enemy_planets()
    if not enemies:
        return 3  # Minimal if no enemies
    
    # Find closest enemy
    closest_dist = min(state.distance(planet.ID, e.ID) for e in enemies)
    
    # If enemy is far, keep less garrison
    if closest_dist > 10:
        return max(5, int(planet.num_ships * 0.1))
    elif closest_dist > 5:
        return max(8, int(planet.num_ships * 0.15))
    else:
        # Close enemy, keep more
        return max(12, int(planet.num_ships * 0.25))


def defend_eta(state):
    """Defend planets using simulation to detect real threats."""
    threatened = get_threatened_planets(state)
    if not threatened:
        return False
    
    # Sort by deficit (most threatened first)
    threatened.sort(key=lambda x: x[1], reverse=True)
    
    for planet, deficit in threatened:
        if deficit <= 0:
            continue
        
        # Find best helper - closest with enough ships
        helpers = [p for p in state.my_planets() 
                   if p.ID != planet.ID and p.num_ships > deficit + 3]
        if not helpers:
            continue
        
        helpers.sort(key=lambda p: state.distance(p.ID, planet.ID))
        helper = helpers[0]
        
        # Send exact amount needed
        return issue_order(state, helper.ID, planet.ID, int(deficit))
    
    return False


def capture_high_value_neutral(state):
    """Capture neutrals with best strategic value. Send multiple orders."""
    my_planets = sorted(state.my_planets(), key=lambda p: p.num_ships, reverse=True)
    neutrals = [p for p in state.neutral_planets() if p.ID not in _targeted_ids(state)]
    if not my_planets or not neutrals:
        return False

    # Pre-sort neutrals to cap search space
    neutrals = sorted(neutrals, key=lambda p: p.growth_rate / (p.num_ships + 1), reverse=True)[:15]

    def strategic_value(neutral, source):
        dist = state.distance(source.ID, neutral.ID)
        return neutral.growth_rate / (neutral.num_ships + dist + 1)
    
    made_order = False
    targeted = _targeted_ids(state)
    
    for src in my_planets[:6]:
        best = None
        best_score = -1
        
        for n in neutrals:
            if n.ID in targeted:
                continue
            score = strategic_value(n, src)
            required = n.num_ships + 1
            if score > best_score and src.num_ships > required + 1:
                best_score = score
                best = (n, required)
        
        if best:
            n, required = best
            issue_order(state, src.ID, n.ID, required)
            targeted.add(n.ID)  # Mark as targeted
            src = src._replace(num_ships=src.num_ships - required)
            made_order = True
    
    return made_order


def opportunistic_attack(state):
    """Attack weak enemy planets using sniper calculation. Send multiple if possible."""
    my_planets = sorted(state.my_planets(), key=lambda p: p.num_ships, reverse=True)
    enemies = [p for p in state.enemy_planets() if p.ID not in _targeted_ids(state)]
    if not my_planets or not enemies:
        return False

    enemies = sorted(enemies, key=lambda p: p.num_ships)[:12]
    made_order = False
    
    for src in my_planets[:6]:
        garrison = _smart_garrison(state, src)
        for dst in enemies[:10]:
            # Use sniper calculation
            required = calculate_sniper_ships(state, dst, src, target_owner=2)
            if required > 0 and src.num_ships > required + 2 and src.num_ships - required >= garrison:
                issue_order(state, src.ID, dst.ID, required)
                # Update source ships for next iteration
                src = src._replace(num_ships=src.num_ships - required)
                made_order = True
                break  # Move to next source
    
    return made_order


def attack_valuable_target(state):
    """Attack high-value enemy planets with simulation."""
    my_planets = [p for p in state.my_planets() if p.num_ships > 15]
    enemies = [p for p in state.enemy_planets() if p.ID not in _targeted_ids(state)]
    if not my_planets or not enemies:
        return False

    # Score enemies by strategic value
    def target_value(enemy, source):
        dist = state.distance(source.ID, enemy.ID)
        return enemy.growth_rate / (dist + 1)
    
    best = None
    best_score = -1
    
    enemies = enemies[:12]

    for src in my_planets[:5]:
        garrison = _smart_garrison(state, src)
        for e in enemies:
            score = target_value(e, src)
            if score > best_score:
                required = calculate_sniper_ships(state, e, src, target_owner=2)
                if required > 0 and src.num_ships > required + 5 and src.num_ships - required >= garrison:
                    best_score = score
                    best = (src, e, required)
    
    if best:
        src, dst, required = best
        return issue_order(state, src.ID, dst.ID, required)
    return False


def reinforce_frontline(state):
    """Move ships from rear planets toward the closest-to-enemy planet."""
    my_planets = state.my_planets()
    enemies = state.enemy_planets()
    if len(my_planets) < 2 or not enemies:
        return False

    def dist_to_enemy(p):
        return min(state.distance(p.ID, e.ID) for e in enemies)

    frontline = min(my_planets, key=dist_to_enemy)
    rear = sorted(my_planets, key=dist_to_enemy, reverse=True)

    for src in rear[:3]:
        if src.ID == frontline.ID:
            continue
        spare = src.num_ships - 20
        if spare > 6:
            send = spare // 2
            return issue_order(state, src.ID, frontline.ID, send)
    return False


def cleanup_spread(state):
    """Fallback: capture weakest neutral if idle."""
    my_planets = sorted(state.my_planets(), key=lambda p: p.num_ships, reverse=True)
    neutrals = [p for p in state.neutral_planets() if p.ID not in _targeted_ids(state)]
    if not my_planets or not neutrals:
        return False
    neutrals.sort(key=lambda p: p.num_ships)
    for src in my_planets[:3]:
        for dst in neutrals[:5]:
            required = dst.num_ships + 1
            if src.num_ships > required + 1:
                return issue_order(state, src.ID, dst.ID, required)
    return False


def raid_weak_enemy(state):
    """Send small harassment raids to disrupt enemy production."""
    my_planets = [p for p in state.my_planets() if p.num_ships > 25]
    if not my_planets:
        return False
    
    # Find weak enemy planets (low ships, high growth)
    enemies = state.enemy_planets()
    if not enemies:
        return False
    
    weak_enemies = [e for e in enemies if e.num_ships < 20]
    if not weak_enemies:
        return False
    
    # Sort by growth rate
    weak_enemies.sort(key=lambda e: e.growth_rate, reverse=True)
    
    for src in my_planets[:3]:
        for target in weak_enemies[:3]:
            dist = state.distance(src.ID, target.ID)
            # Small raid: just enough to temporarily disrupt
            raid_size = min(15, src.num_ships - 15)
            if raid_size >= 8 and dist <= 8:
                return issue_order(state, src.ID, target.ID, raid_size)
    
    return False


def push_forward(state):
    """Move ships from rear to frontline to avoid idle turns."""
    my_planets = state.my_planets()
    enemies = state.enemy_planets()
    if len(my_planets) < 2 or not enemies:
        return False
    
    def enemy_dist(p):
        return min(state.distance(p.ID, e.ID) for e in enemies)
    
    frontline = min(my_planets, key=enemy_dist)
    rear = [p for p in my_planets if p.ID != frontline.ID and enemy_dist(p) > enemy_dist(frontline) + 3]
    
    for src in rear[:2]:
        if src.num_ships > 15:
            send = (src.num_ships - 10) // 2
            if send > 0:
                return issue_order(state, src.ID, frontline.ID, send)
    return False
