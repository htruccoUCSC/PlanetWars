import subprocess
import os, sys
import random


def show_match(bot, opponent_bot, map_num):
    """
        Runs an instance of Planet Wars between the two given bots on the specified map. After completion, the
        game is replayed via a visual interface.
    """
    command = 'java -jar tools/PlayGame.jar maps/map' + str(map_num) + '.txt 1000 1000 log.txt ' + \
              '"python ' + bot + '" ' + \
              '"python ' + opponent_bot + '" ' + \
              '| java -jar tools/ShowGame.jar'
    print(command)
    os.system(command)


def test(bot, opponent_bot, map_num):
    """Runs one game on a specific map and returns result: 'p1', 'p2', or None."""
    bot_name, opponent_name = bot.split('/')[-1].split('.')[0], opponent_bot.split('/')[-1].split('.')[0]
    command = 'java -jar tools/PlayGame.jar maps/map' + str(map_num) + '.txt 1000 1000 log.txt ' + \
              '"python ' + bot + '" ' + \
              '"python ' + opponent_bot + '" '

    print('Running test:', bot_name, 'vs', opponent_name, 'on map', map_num)
    p = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, shell=True, text=True)

    try:
        output, _ = p.communicate(timeout=120)  # hard timeout per game
    except subprocess.TimeoutExpired:
        p.kill()
        output, _ = p.communicate()
        print('Game hard-timeout; killed process')
        return None

    result = None
    for line in output.splitlines():
        if '1 timed out' in line:
            print(bot_name, 'timed out.')
            result = None
            break
        if '2 timed out' in line:
            print(opponent_name, 'timed out.')
            result = None
            break
        if '1 crashed' in line:
            print(bot_name, 'crashed.')
            result = None
            break
        if '2 crashed' in line:
            print(opponent_name, 'crashed')
            result = None
            break
        if 'Player 1 Wins!' in line:
            print(bot_name, 'wins!')
            result = 'p1'
            break
        if 'Player 2 Wins!' in line:
            print(opponent_name, 'wins!')
            result = 'p2'
            break

    return result


def run_full_series(my_bot, opponents, map_count=100):
    """Play one game on each map (1..map_count) for every opponent, report win rates."""
    map_ids = list(range(1, map_count + 1))
    summary = {}

    for opponent in opponents:
        wins = 0
        games = 0
        for map_id in map_ids:
            result = test(my_bot, opponent, map_id)
            if result is None:
                continue  # treat timeouts/crashes as no-result
            games += 1
            if result == 'p1':
                wins += 1
        summary[opponent] = (wins, games)

    return summary


if __name__ == '__main__':
    path = os.getcwd()
    opponents = [
        'opponent_bots/easy_bot.py',
        'opponent_bots/spread_bot.py',
        'opponent_bots/aggressive_bot.py',
        'opponent_bots/defensive_bot.py',
        'opponent_bots/production_bot.py',
        'behavior_tree_bot/bt_bot.py',
        'behavior_tree_bot/bt_bot_guilleD.py'
    ]

    # maps = [71, 13, 24, 56, 7]

    # my_bot = 'behavior_tree_bot/bt_bot_guilleD.py'
    # my_bot = 'behavior_tree_bot/bt_bot.py'
    my_bot = 'behavior_tree_bot/bt_bot_sonnyT.py'
    show = len(sys.argv) >= 2 and sys.argv[1] == "show"

    if show:
        # Visualize a single match per opponent on map 1
        for opponent in opponents:
            show_match(my_bot, opponent, 1)
    else:
        results = run_full_series(my_bot, opponents, map_count=100)
        print("\nWin rates over 100 maps:")
        for opponent, (wins, games) in results.items():
            name = opponent.split('/')[-1].split('.')[0]
            winrate = (wins / games * 100) if games else 0
            print(f"vs {name}: {wins}/{games} wins ({winrate:.1f}%)")
