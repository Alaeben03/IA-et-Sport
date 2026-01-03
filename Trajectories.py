import Data_pre as DP
import pitch as p
import matplotlib.pyplot as plt

def detect_course(dynamics, player_id, speed_threshold=2.0, deceleration_factor=0.5):
    """
    Detects "Course" trajectories as movements where the player moves fast, crosses zones, and potentially returns to the start zone.

    Args:
        dynamics (dict): Dynamics data for players, structured as {t: {player_id: (speed, acceleration, direction, zone)}}.
        player_id (str): The ID of the player to analyze.
        speed_threshold (float): Minimum speed (in field units per second) to classify as starting movement.
        deceleration_factor (float): Factor to determine significant speed decrease.

    Returns:
        list of tuple: List of (start_time, end_time, start_zone, end_zone) 
        tuples representing detected "Course" trajectories.
    """
    timestamps = sorted(map(float, dynamics.keys()))
    course_segments = []

    start_time = None
    start_zone = None
    visited_zones = []

    for i in range(1, len(timestamps)):
        t_prev = timestamps[i - 1]
        t_current = timestamps[i]

        t_prev_key = str(t_prev)
        t_current_key = str(t_current)

        if player_id not in dynamics.get(t_prev_key, {}) or player_id not in dynamics.get(t_current_key, {}):
            continue

        prev_speed = dynamics[t_prev_key][player_id][0]
        current_speed = dynamics[t_current_key][player_id][0]
        current_zone = dynamics[t_current_key][player_id][3]
        prev_zone = dynamics[t_prev_key][player_id][3]

        if start_time is None and prev_speed >= speed_threshold:
            start_time = t_prev
            start_zone = prev_zone
            visited_zones = [start_zone]

        if start_time is not None:
            if current_zone != visited_zones[-1]:
                visited_zones.append(current_zone)

            if current_speed < prev_speed * deceleration_factor or (len(visited_zones) > 1 and current_zone == start_zone):
                added_segments = set()
                for j in range(len(visited_zones) - 1):
                    if visited_zones[j] != visited_zones[j + 1]:
                        segment = (start_time, t_current, visited_zones[j], visited_zones[j + 1])
                        reverse_segment = (start_time, t_current, visited_zones[j + 1], visited_zones[j])
                        if segment not in added_segments and reverse_segment not in added_segments:
                            course_segments.append(segment)
                            added_segments.add(segment)
                start_time = None
                start_zone = None

    return course_segments

def filter_course_by_attack(course_segments, attacking_team, team_possessions):
    """
    Filters the detected "Course" segments to only include times when the player's team is attacking.

    Args:
        course_segments (list of tuple): List of detected "Course" segments as (start_time, end_time, start_zone, end_zone).
        attacking_team (str): The team of the player.
        team_possessions (dict): Team possession periods structured as {"teamA": [(t1, t2), ...], "teamB": [(t1, t2), ...]}.

    Returns:
        list of tuple: Filtered "Course" segments where the player's team is attacking.
    """
    filtered_segments = []

    for start_time, end_time, start_zone, end_zone in course_segments:
        for possession_start, possession_end in team_possessions.get(attacking_team, []):
            # Check if the "Course" segment overlaps with the attacking team's possession period
            if possession_start <= start_time and end_time <= possession_end:
                filtered_segments.append((start_time, end_time, start_zone, end_zone))
                break

    return filtered_segments

def detect_appel_de_balle_from_course(course_segments):
    """
    Detects "Appel de Balle" trajectories by filtering courses starting in a 9m zone and ending in a central zone (m_*).

    Args:
        course_segments (list of tuple): List of (start_time, end_time, start_zone, end_zone) 
        tuples representing detected "Course" trajectories.

    Returns:
        list of tuple: List of (start_time, end_time, start_zone, end_zone) 
        tuples representing detected "Appel de Balle" trajectories.
    """
    appel_segments = []
    nine_meter_zones = {"9m_c_l", "9m_c_r", "9m_l_l", "9m_l_r", "9m_r_l", "9m_r_r"}
    central_zones = {"m_c_l", "m_c_r", "m_l_l", "m_l_r", "m_r_l", "m_r_r"}

    for start_time, end_time, start_zone, end_zone in course_segments:
        if start_zone in nine_meter_zones and end_zone in central_zones:
            appel_segments.append((start_time, end_time, start_zone, end_zone))

    return appel_segments

def verify_pass_in_zone(appel_segments, possession_data, player_id):
    """
    Verifies if the player receives a pass within 5 seconds after an "Appel de Balle" while in a central zone (m_*).

    Args:
        appel_segments (list of tuple): List of (start_time, end_time, start_zone, end_zone) 
        tuples representing detected "Appel de Balle" trajectories.
        possession_data (dict): Data structured as {(start_time, end_time): {'player': player_id, 'action': action_name}}.
        player_id (str): The ID of the player to analyze.

    Returns:
        list of tuple: List of (start_time, pass_time, start_zone, end_zone) 
        tuples where the player receives a pass in a central zone.
    """
    verified_passes = []
    for start_time, end_time, start_zone, end_zone in appel_segments:
        for (pos_start, pos_end), possession_info in possession_data.items():
            if possession_info['player'] == player_id and possession_info['action'] == 'Pass':
                if start_time < pos_start <= end_time + 5.0:  # Pass occurs within 5 seconds after "Appel de Balle"
                    verified_passes.append((start_time, pos_start, start_zone, end_zone))
                    break

    return verified_passes

def detect_fixation(course_segments, possession_data, dynamics, player_id):
    """
    Detects "Fixation" movements where the player with the ball enters the 9m zone and makes a pass.

    Args:
        course_segments (list of tuple): List of (start_time, end_time, start_zone, end_zone) 
        tuples representing detected "Course" trajectories.
        possession_data (dict): Data structured as {(start_time, end_time): {'player': player_id, 'action': action_name}}.
        dynamics (dict): Dynamics data for all players, structured as {t: {player_id: (speed, acceleration, direction, zone)}}.
        player_id (str): The ID of the player to analyze.

    Returns:
        list of tuple: List of (start_time, end_time, start_zone, end_zone, pass_time) 
        tuples representing detected "Fixation" events.
    """
    fixation_segments = []
    nine_meter_zones = {"9m_c_l", "9m_c_r", "9m_l_l", "9m_l_r", "9m_r_l", "9m_r_r"}

    # Step 1: Extract all passes made by the specified player
    player_passes = []
    for (pos_start, pos_end), possession_info in possession_data.items():
        if possession_info['action'] == 'Pass' and possession_info['player'] == player_id:
            player_passes.append((pos_start, pos_end))

    # Step 2: Check if any pass occurred after entering the 9m zone
    for start_time, end_time, start_zone, end_zone in course_segments:
        if end_zone in nine_meter_zones:

            # Verify if the player entered the 9m zone during the course
            player_in_zone = False
            for t in dynamics:
                if start_time <= float(t) <= end_time:
                    for dynamic_player_id, (_, _, _, zone) in dynamics[t].items():
                        if dynamic_player_id == player_id:
                            if zone == end_zone:
                                player_in_zone = True
                                break
                    if player_in_zone:
                        break

            # Check if a pass was made after entering the 9m zone
            if player_in_zone:
                for pass_start, pass_end in player_passes:
                    if pass_start >= end_time:
                        fixation_segments.append((start_time, end_time, start_zone, end_zone, pass_start))
                        break

    return fixation_segments

def detect_croise(dynamics, player_positions, team_assignments):
    """
    Detects "Croisé" movements where two players from the same team cross paths on the field.

    Args:
        dynamics (dict): Dynamics data for all players, structured as {t: {player_id: (speed, acceleration, direction, zone)}}.
        player_positions (dict): Positional data of players, structured as {t: {player_id: (x, y)}}.
        team_assignments (dict): Team assignment of players, structured as {team_id: [player_ids]}.

    Returns:
        list of tuple: List of (start_time_adjusted, end_time_adjusted, player1_id, player2_id) tuples representing detected "Croisé" events.
    """
    croise_events = []
    seen_events = set()  # To store unique events

    # Sort the timestamps to ensure sequential processing
    timestamps = sorted(map(float, dynamics.keys()))

    current_event = None
    skip_until = None  # To track the timestamp until which we skip processing

    for t in timestamps:
        if skip_until and t < skip_until:
            continue

        t_key = str(t)

        if t_key not in player_positions or t_key not in dynamics:
            continue

        players_positions_at_t = player_positions[t_key]
        players_dynamics_at_t = dynamics[t_key]

        # Step 1: Loop through teams and find pairs of players with the same y-coordinate
        for team_id, team_players in team_assignments.items():
            potential_pairs = []
            for player1_id in team_players:
                for player2_id in team_players:
                    if player1_id != player2_id and player1_id in players_positions_at_t and player2_id in players_positions_at_t:
                        x1, y1 = players_positions_at_t[player1_id]
                        x2, y2 = players_positions_at_t[player2_id]

                        if abs(y1 - y2) < 0.5:  # Same y-coordinate
                            potential_pairs.append((player1_id, player2_id, x1, y1, x2, y2))

            # Step 2: Filter pairs based on proximity and opposing directions
            for player1_id, player2_id, x1, y1, x2, y2 in potential_pairs:
                direction1 = players_dynamics_at_t[player1_id][2]  # Direction of player 1
                direction2 = players_dynamics_at_t[player2_id][2]  # Direction of player 2

                if abs(x1 - x2) < 1.0:  # Proximity in x
                    if abs(direction1 - direction2) > 0.5:  # Opposing directions (in radians)
                        event = tuple(sorted((player1_id, player2_id)))  # Ensure uniqueness by sorting players

                        if current_event and current_event[1] == t and current_event[2] == event:
                            # Extend the current event
                            current_event = (current_event[0], t, event)
                        else:
                            # Finalize the current event
                            if current_event:
                                start_time_adjusted = max(0, current_event[0] - 2)
                                end_time_adjusted = current_event[1] + 2
                                croise_events.append(
                                    (start_time_adjusted, end_time_adjusted, current_event[2][0], current_event[2][1])
                                )
                            current_event = (t, t, event)
                            skip_until = t + 1  # Skip processing for the next 1 second to avoid repetitive detection

    # Append the last event
    if current_event:
        start_time_adjusted = max(0, current_event[0] - 2)
        end_time_adjusted = current_event[1] + 2
        croise_events.append(
            (start_time_adjusted, end_time_adjusted, current_event[2][0], current_event[2][1])
        )

    return croise_events

def detect_feinte(dynamics, team_pos, teams, possession_data, speed_threshold=1.5):
    """
    Detects "Feinte" movements where a player changes direction suddenly after moving in a consistent direction
    with a certain minimum speed, filtering only for players on the attacking team who have possession of the ball.

    Args:
        dynamics (dict): Dynamics data for all players, structured as {t: {player_id: (speed, acceleration, direction, zone)}}.
        team_pos (dict): Team possession periods structured as {team_id: [(start_time, end_time), ...]}.
        teams (dict): Dictionary of teams structured as {team_id: [player_ids]}.
        possession_data (dict): Possession data structured as {(start_time, end_time): {'player': player_id, 'action': action_name}}.
        speed_threshold (float): Minimum speed the player must have to qualify for a "Feinte".

    Returns:
        list of tuple: List of (start_time, end_time, player_id) tuples representing detected "Feinte" events.
    """
    feinte_events = []

    # Sort the timestamps to ensure sequential processing
    timestamps = sorted(map(float, dynamics.keys()))

    for t_prev, t_curr in zip(timestamps[:-1], timestamps[1:]):
        t_prev_key = str(t_prev)
        t_curr_key = str(t_curr)

        if t_prev_key not in dynamics or t_curr_key not in dynamics:
            continue

        players_dynamics_prev = dynamics[t_prev_key]
        players_dynamics_curr = dynamics[t_curr_key]

        # Determine which team is attacking at the current time
        attacking_team = None
        for team_id, periods in team_pos.items():
            for start_time, end_time in periods:
                if start_time <= t_curr <= end_time:
                    attacking_team = team_id
                    break
            if attacking_team:
                break

        if not attacking_team:
            continue

        # Identify the player in possession of the ball
        player_with_ball = None
        for (start_time, end_time), possession_info in possession_data.items():
            if start_time <= t_curr <= end_time:
                player_with_ball = possession_info['player']
                break

        # Process only players from the attacking team who have possession of the ball
        if player_with_ball in teams.get(attacking_team, []):
            if player_with_ball in players_dynamics_prev and player_with_ball in players_dynamics_curr:
                speed_prev = players_dynamics_prev[player_with_ball][0]  # Previous speed
                direction_prev = players_dynamics_prev[player_with_ball][2]  # Previous direction

                speed_curr = players_dynamics_curr[player_with_ball][0]  # Current speed
                direction_curr = players_dynamics_curr[player_with_ball][2]  # Current direction

                # Detect sudden change in direction and ensure player is above speed threshold
                if speed_prev >= speed_threshold and speed_curr >= speed_threshold:
                    if abs(direction_curr - direction_prev) > 1.0:
                        start_time = max(0, t_curr - 2)  # Ensure start time is non-negative
                        end_time = t_curr + 2
                        feinte_events.append((start_time, end_time, player_with_ball))

    return feinte_events

def get_all_traj(positions, dynamics, teams, team_poss,possession_data):
    """
    Analyzes player trajectories and categorizes them into movement types.

    Args:
        positions (dict): Player positions over time, structured as {t: {player_id: (x, y)}}.
        dynamics (dict): Player dynamics over time, structured as {t: {player_id: (speed, accel, direction, zone)}}.
        teams (dict): Team assignments, structured as {team_id: [player_ids]}.
        team_poss (dict): Team possession periods, structured as {team_id: [(start_time, end_time), ...]}.

    Returns:
        dict: Dictionary structured as {trajectory_type: {player_id: [trajectory_data]}}.
    """
    all_trajectories = {
        "Course": {},
        "Course de Démarquage": {},
        "Appel de Balle": {},
        "Feinte": {},
        "Croisé": {},
        "Fixation": {}
    }

    for team_id, player_ids in teams.items():
        for player_id in player_ids:
            # Step 1: Detect "Course" movements
            courses = detect_course(dynamics, player_id)
            all_trajectories["Course"][player_id] = courses

            # Step 2: Filter courses by attacking phase
            attacking_team = team_id
            attacking_courses = filter_course_by_attack(courses, attacking_team, team_poss)
            all_trajectories["Course de Démarquage"][player_id] = attacking_courses

            # Step 3: Detect "Appel de Balle" movements
            appels = detect_appel_de_balle_from_course(attacking_courses)
            all_trajectories["Appel de Balle"][player_id] = appels

            # Step 4: Detect passes in "Appel de Balle"
            passes_in_appel = verify_pass_in_zone(appels, possession_data, player_id)
            if passes_in_appel:
                all_trajectories["Appel de Balle"][player_id] = passes_in_appel

            # Step 5: Detect "Fixation" movements
            fixations = detect_fixation(attacking_courses, possession_data, dynamics, player_id)
            all_trajectories["Fixation"][player_id] = fixations

            # Step 6: Detect "Croisé" movements
            croises = detect_croise(dynamics, positions, teams)
            if croises:
                for event in croises:
                    player1, player2 = event[2], event[3]
                    all_trajectories["Croisé"].setdefault(player1, []).append(event)
                    all_trajectories["Croisé"].setdefault(player2, []).append(event)

            # Step 7: Detect "Feinte" movements
            feintes = detect_feinte(dynamics, team_poss, teams, possession_data)
            all_trajectories["Feinte"][player_id] = feintes

    return all_trajectories
