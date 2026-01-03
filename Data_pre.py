import json
import numpy as np
import pitch as p

def open_file(file_name):
    with open(file_name) as f:
        data = json.load(f)
    return data

def compute_direction(position1, position2):
    delta_x = position2[0] - position1[0]
    delta_y = position2[1] - position1[1]
    theta = np.arctan2(delta_y, delta_x)
    return theta

def compute_speed(position1, position2, time_delta):
    delta_x = position2[0] - position1[0]
    delta_y = position2[1] - position1[1]
    distance = np.sqrt(delta_x**2 + delta_y**2)
    return distance / time_delta

def compute_acceleration(speed1, speed2, time_delta):
    return (speed2 - speed1) / time_delta

def detect_turning_points(dynamics, time_deltas, threshold, player_id):
    directions = []
    timestamps = sorted(dynamics.keys())

    for t in timestamps:
        if player_id in dynamics[t]:
            directions.append(dynamics[t][player_id][2]) 

    turning_times = []
    for i in range(1, len(directions)):
        delta_theta = abs(directions[i] - directions[i - 1])
        rate_of_change = delta_theta / time_deltas[i - 1]
        if rate_of_change > threshold:
            turning_times.append(timestamps[i])

    return turning_times

def process_data(data):
    ball_positions = {}
    first = data['first_half']
    second = data['second_half']
    tmax_1 = data['resume']['first_half']['max_ts']
    players_mouv = {**first, **{float(key) + tmax_1: value for key, value in second.items()}}

    positions = {}
    dynamics = {}

    timestamps = sorted(players_mouv.keys(), key=lambda x: float(x))
    for i, t in enumerate(timestamps):
        positions[t] = {}
        dynamics[t] = {}
        current_positions = players_mouv[t]

        if i > 0:
            prev_t = timestamps[i - 1]
            time_delta = float(t) - float(prev_t)
            prev_positions = players_mouv[prev_t]

            for player, pos in current_positions.items():
                current_pos = (pos['x'] / 100, pos['y'] / 100)

                if player == 'ball':
                    ball_positions[t] = current_pos
                elif player in prev_positions:
                    # Compute speed, direction, acceleration, and zone
                    prev_pos = (prev_positions[player]['x'] / 100, prev_positions[player]['y'] / 100)

                    speed = compute_speed(prev_pos, current_pos, time_delta)
                    direction = compute_direction(prev_pos, current_pos)

                    if player in dynamics[prev_t]:
                        prev_speed = dynamics[prev_t][player][0]  
                        acceleration = compute_acceleration(prev_speed, speed, time_delta)
                    else:
                        acceleration = 0

                    zone = p.get_player_zone(current_pos) 

                    positions[t][player] = current_pos
                    dynamics[t][player] = (speed, acceleration, direction, zone)
        else:
            for player, pos in current_positions.items():
                current_pos = (pos['x'] / 100, pos['y'] / 100)
                if player == 'ball':
                    ball_positions[t] = current_pos
                else:
                    positions[t][player] = current_pos
                    dynamics[t][player] = (0, 0, 0, p.get_player_zone(current_pos))  # Initial values

    return positions, dynamics, ball_positions
    
def get_subs_excl(data):
    # Extract the subtitution during the match 
    first =  data['events']['first_half'] 
    second = data['events']['second_half'] 
    excl = {}
    tmax_1 = data['resume']['first_half']['max_ts']
    
    for half, t_offset in [(first, 0), (second, tmax_1)]:
        for t in half : 
            time = float(t) + t_offset
            if half[t]['Event'] == "2 Minute Exclusion":
                excl[time] = half[t]['Player1'].replace(" ", "_")
    
    return excl

def get_teams(data):
    team1 = data['resume']['team1']
    team2 = data['resume']['team2']
    teams = {team1:[],team2:[]}
    for p in data['resume']['players']:
        if data['resume']['players'][p]['team'] == team1:
            teams[team1].append(p)
        else:
            teams[team2].append(p)
    
    return teams

def extract_player_ball_possession(events, tmax1):
    possession = {}
    current_possession = {}

    # Process each half
    for half, t_offset in [("first_half", 0), ("second_half", tmax1)]:
        half_events = events[half]
        for timestamp, event in sorted(half_events.items(), key=lambda x: float(x[0])):
            time = float(timestamp) + t_offset  # Adjust time for second half
            event_type = event.get("Event", "")
            player = event.get("Player1", "")

            if isinstance(player, str):  # Ensure Player1 is a valid string
                player = player.replace(" ", "_")

                if event_type == "Player Catch":
                    # Start possession for the player
                    if player not in current_possession:
                        current_possession[player] = time
                elif event_type in {"Pass", "Shot", "Goalkeeper Save", "Goalkeeper Pick-up"}:
                    # End possession for the player
                    if player in current_possession:
                        start_time = current_possession.pop(player)
                        possession[(start_time, time)] = {
                            "player": player,
                            "action": event_type,
                        }

    return possession

def detect_team_possession(possession_data, teams):
    """
    Detects periods of ball possession for each team.

    Args:
        possession_data (dict): Output of `extract_player_ball_possession` structured as {(start_time, end_time): {'player': player_id, 'action': action_name}}.
        teams (dict): Dictionary of teams structured as {"teamA": [player1, player2, ...], "teamB": [player3, player4, ...]}.

    Returns:
        dict: Team possession periods structured as {"teamA": [(t1, t2), ...], "teamB": [(t1, t2), ...]}.
    """
    team_possessions = {team: [] for team in teams.keys()}

    current_team = None
    start_time = None

    for (start_time_interval, end_time_interval), possession_info in sorted(possession_data.items()):
        player_id = possession_info['player']

        # Determine which team the player belongs to
        player_team = None
        for team, players in teams.items():
            if player_id in players:
                player_team = team
                break

        # If the player belongs to a different team than the current possession
        if player_team != current_team:
            if current_team is not None and start_time is not None:
                # End the previous team's possession
                team_possessions[current_team].append((start_time, start_time_interval))

            # Start new possession
            current_team = player_team
            start_time = start_time_interval

    # Handle the final possession
    if current_team is not None and start_time is not None:
        team_possessions[current_team].append((start_time, end_time_interval))

    return team_possessions

def get_player_team(player_id, teams):
    """
    Determines the team of a given player.

    Args:
        player_id (str): The ID of the player.
        teams (dict): Dictionary of teams structured as {"teamA": [player1, player2, ...], "teamB": [player3, player4, ...]}.

    Returns:
        str: The name of the team the player belongs to, or None if the player is not found.
    """
    for team, players in teams.items():
        if player_id in players:
            return team
    return None

def get_team_positions(positions, teams):
    """
    Extracts the positions of players for two teams and always returns them as teamA and teamB.

    Args:
        positions (dict): Player positions structured as {t: {player_id: (x, y)}}.
        teams (dict): Dictionary of teams structured as {team_name: [player1, ...]}.

    Returns:
        tuple: Two dictionaries representing the positions of teamA and teamB.
               Each dictionary is structured as {t: {player_id: (x, y)}}.
    """
    team_names = list(teams.keys())
    if len(team_names) < 2:
        raise ValueError("There must be at least two teams in the input dictionary.")

    teamA_name = team_names[0]  # First team in the dictionary
    teamB_name = team_names[1]  # Second team in the dictionary

    teamA_positions = {}
    teamB_positions = {}

    for t, players in positions.items():
        teamA_positions[t] = {player_id: pos for player_id, pos in players.items() if player_id in teams[teamA_name]}
        teamB_positions[t] = {player_id: pos for player_id, pos in players.items() if player_id in teams[teamB_name]}

    return teamA_positions, teamB_positions



