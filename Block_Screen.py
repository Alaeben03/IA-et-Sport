def assign_def_att_voronoi(voronoi_team1, voronoi_team2, team_poss, player_pos, teams):
    """
    Identifie les défenseurs responsables des attaquants à chaque instant en utilisant les zones de Voronoi,
    pour les équipes séparées.

    Parameters:
        voronoi_team1 (dict): Zones de Voronoi pour la première équipe, {t: {player_id: (zone_vertices, zone_area)}}.
        voronoi_team2 (dict): Zones de Voronoi pour la deuxième équipe, {t: {player_id: (zone_vertices, zone_area)}}.
        team_poss (dict): Périodes de possession par équipe, par exemple {"team1": [(t1, t2), ...], "team2": [(t2, t3), ...]}.
        player_pos (dict): Un dictionnaire contenant les positions des joueurs {time: {player_id: (x, y)}}.
        teams (dict): Un dictionnaire contenant les joueurs par équipe, par exemple {"team1": [player1, ...], "team2": [player1, ...]}.

    Returns:
        dict: Un dictionnaire avec les responsabilités des défenseurs {time: {defender_id: attacker_id}}.
    """
    responsibilities = {}  # Stocke les responsabilités à chaque instant

    # Identifier l'équipe attaquante à chaque instant
    possession_map = {}  # Dictionnaire {time: attacking_team}
    team_list = list(team_poss.keys())
    if len(team_list) != 2:
        raise ValueError("team_poss doit contenir exactement deux équipes.")

    team1, team2 = team_list

    for team, periods in team_poss.items():
        for start, end in periods:
            t = start
            while t <= end:  # On considère chaque instant dans l'intervalle avec un pas de 0.1
                possession_map[round(float(t), 1)] = team
                t += 0.1

    for time in sorted(map(float, voronoi_team1.keys())):
        time = str(time)  # Convertir en chaîne pour correspondre aux clés des dictionnaires

        # Déterminer l'équipe en possession et les équipes attaquantes/défenseurs
        attacking_team = possession_map.get(round(float(time), 1))
        if not attacking_team:
            continue  # S'il n'y a pas de possession définie pour cet instant, passer

        defending_team = team1 if attacking_team == team2 else team2

        # Obtenir les positions des joueurs à cet instant
        current_positions = player_pos.get(time, {})

        # Sélectionner les zones de Voronoi pour les attaquants et les défenseurs
        voronoi_attackers = voronoi_team1 if attacking_team == team1 else voronoi_team2
        voronoi_defenders = voronoi_team1 if defending_team == team1 else voronoi_team2

        # Séparer les joueurs en attaquants et défenseurs
        attackers = {}
        for pid, pos in current_positions.items():
            if pid in teams[attacking_team]:
                attackers[pid] = pos

        defenders = {}
        for pid, pos in current_positions.items():
            if pid in teams[defending_team]:
                defenders[pid] = pos

        if not attackers or not defenders:
            continue

        # Initialiser les responsabilités pour cet instant
        time_responsibilities = {}

        # Vérifier le chevauchement entre les zones de Voronoi des attaquants et des défenseurs
        for defender_id, defender_zone in voronoi_defenders[time].items():
            if defender_id in defenders:
                defender_vertices, _ = defender_zone
                max_overlap_area = 0
                best_attacker = None
                for attacker_id, attacker_zone in voronoi_attackers[time].items():
                    if attacker_id in attackers:
                        attacker_vertices, _ = attacker_zone

                        # Calculer l'aire de chevauchement entre les zones
                        overlap_area = compute_overlap_area(defender_vertices, attacker_vertices)
                        if overlap_area > max_overlap_area:
                            max_overlap_area = overlap_area
                            best_attacker = attacker_id

                if best_attacker:
                    time_responsibilities[defender_id] = best_attacker

        # Sauvegarder les responsabilités pour cet instant
        responsibilities[time] = time_responsibilities

    return responsibilities

def zones_overlap(vertices1, vertices2):
    """
    Vérifie si deux zones de Voronoi se chevauchent.

    Parameters:
        vertices1 (list): Sommets de la première zone [(x1, y1), (x2, y2), ...].
        vertices2 (list): Sommets de la deuxième zone [(x1, y1), (x2, y2), ...].

    Returns:
        bool: True si les zones se chevauchent, False sinon.
    """
    from shapely.geometry import Polygon
    polygon1 = Polygon(vertices1)
    polygon2 = Polygon(vertices2)
    return polygon1.intersects(polygon2)

def compute_overlap_area(vertices1, vertices2):
    """
    Calcule l'aire de chevauchement entre deux zones de Voronoi.

    Parameters:
        vertices1 (list): Sommets de la première zone [(x1, y1), (x2, y2), ...].
        vertices2 (list): Sommets de la deuxième zone [(x1, y1), (x2, y2), ...].

    Returns:
        float: Aire de chevauchement entre les deux zones.
    """
    from shapely.geometry import Polygon
    polygon1 = Polygon(vertices1)
    polygon2 = Polygon(vertices2)
    if polygon1.intersects(polygon2):
        intersection = polygon1.intersection(polygon2)
        return intersection.area
    return 0


def detect_blocks(player_positions, dynamics, teams, ball_possessions, responsibilities):
    """
    Détecte les blocs internes et externes basés sur les mouvements des joueurs, leurs positions relatives
    et les responsabilités des défenseurs.

    Parameters:
        player_positions (dict): Positions des joueurs {time: {player_id: (x, y)}}.
        dynamics (dict): Données dynamiques des joueurs {time: {player_id: (speed, acceleration, direction, zone)}}.
        teams (dict): Un dictionnaire contenant les joueurs par équipe {"team1": [player1, ...], "team2": [player1, ...]}.
        ball_possessions (dict): Données de possession du ballon {(start_time, end_time): {"player": player_id, "action": event_type}}.
        responsibilities (dict): Résultats de la fonction assign_def_att_voronoi {time: {defender_id: attacker_id}}.

    Returns:
        list: Liste des blocs détectés avec leurs caractéristiques [(start_time, end_time, blocker_id, defender_id, block_type)].
    """
    blocks = []

    for time, positions in player_positions.items():
        # Identifier le joueur en possession du ballon pour l'instant donné
        ball_holder = None
        for (start_time, end_time), possession_info in ball_possessions.items():
            if start_time <= float(time) <= end_time:
                ball_holder = possession_info["player"]
                break

        if not ball_holder or time not in responsibilities:
            continue

        # Identifier les équipes attaquante et défensive
        attacking_team = next((team for team, players in teams.items() if ball_holder in players), None)
        defending_team = next((team for team in teams if team != attacking_team), None)

        if not attacking_team or not defending_team:
            continue

        # Obtenir les responsabilités pour cet instant
        defender_to_attacker = responsibilities[time]

        # Identifier les positions des défenseurs et des bloqueurs potentiels
        defenders = {pid: positions[pid] for pid in positions if pid in teams[defending_team]}
        potential_blockers = {pid: positions[pid] for pid in positions if pid in teams[attacking_team] and pid != ball_holder}

        for blocker_id, blocker_pos in potential_blockers.items():
            for defender_id, defender_pos in defenders.items():
                # Vérifier si le défenseur est responsable d'un attaquant différent du bloqueur
                if defender_id in defender_to_attacker and defender_to_attacker[defender_id] != blocker_id:
                    # Vérifier si le bloqueur gêne le déplacement latéral ou arrière du défenseur
                    if is_blocking(defender_pos, blocker_pos, dynamics.get(time, {}).get(defender_id, None)):
                        block_type = classify_block(defender_pos, blocker_pos)

                        # Vérifier si un bloc précédent existe et peut être fusionné
                        if blocks and blocks[-1][2] == blocker_id and blocks[-1][3] == defender_id and blocks[-1][4] == block_type:
                            blocks[-1] = (blocks[-1][0], float(time) + 0.1, blocker_id, defender_id, block_type)
                        else:
                            blocks.append((time, float(time) + 0.1, blocker_id, defender_id, block_type))

    # Filtrer les blocs pour conserver uniquement ceux d'une durée >= 0.5
    filtered_blocks = []
    for block in blocks:
        start_time, end_time, blocker_id, defender_id, block_type = block
        if end_time - float(start_time) >= 0.5:
            filtered_blocks.append(block)

    return filtered_blocks

def is_blocking(defender_pos, blocker_pos, defender_dynamics):
    """
    Vérifie si un bloqueur gêne le déplacement latéral ou arrière d'un défenseur.

    Parameters:
        defender_pos (tuple): Position du défenseur (x, y).
        blocker_pos (tuple): Position du bloqueur (x, y).
        defender_dynamics (tuple): Dynamique du défenseur (speed, acceleration, direction, zone).

    Returns:
        bool: True si le bloqueur gêne le défenseur, False sinon.
    """
    if not defender_dynamics:
        return False

    from math import cos, sin, pi, sqrt

    # Calculer la direction du mouvement latéral et arrière
    direction = defender_dynamics[2]  # Angle en radians
    lateral_vector = (-sin(direction), cos(direction))
    backward_vector = (-cos(direction), -sin(direction))

    # Calculer le vecteur entre le bloqueur et le défenseur
    dx = blocker_pos[0] - defender_pos[0]
    dy = blocker_pos[1] - defender_pos[1]

    # Calculer la distance entre le bloqueur et le défenseur
    distance = sqrt(dx**2 + dy**2)

    # Projeter le vecteur sur les directions latérale et arrière
    lateral_projection = dx * lateral_vector[0] + dy * lateral_vector[1]
    backward_projection = dx * backward_vector[0] + dy * backward_vector[1]

    # Vérifier si le bloqueur est suffisamment proche et gêne le chemin latéral ou arrière
    return distance < 1 and abs(lateral_projection) < 1.5 and backward_projection > 0

def classify_block(defender_pos, blocker_pos):
    """
    Classifie le type de bloc (interne ou externe).

    Parameters:
        defender_pos (tuple): Position du défenseur (x, y).
        blocker_pos (tuple): Position du bloqueur (x, y).

    Returns:
        str: Type de bloc ('interne' ou 'externe').
    """
    if abs(blocker_pos[0]) < abs(defender_pos[0]):
        return "interne"
    return "externe"


def detect_screens(player_positions, dynamics, teams, ball_possessions):
    """
    Détecte les écrans basés sur les positions des joueurs et leurs dynamiques.

    Parameters:
        player_positions (dict): Positions des joueurs {time: {player_id: (x, y)}}.
        dynamics (dict): Données dynamiques des joueurs {time: {player_id: (speed, acceleration, direction, zone)}}.
        teams (dict): Un dictionnaire contenant les joueurs par équipe {"team1": [player1, ...], "team2": [player1, ...]}.
        ball_possessions (dict): Données de possession du ballon {(start_time, end_time): {"player": player_id, "action": event_type}}.

    Returns:
        list: Liste des écrans détectés avec leurs caractéristiques [(start_time, end_time, screener_id, defender_id)].
    """
    screens = []

    for time, positions in player_positions.items():
        # Convert time to float for consistency
        time = float(time)

        # Identifier le joueur en possession du ballon pour l'instant donné
        ball_holder = None
        for (start_time, end_time), possession_info in ball_possessions.items():
            if start_time <= time <= end_time:
                ball_holder = possession_info["player"]
                break

        if not ball_holder:
            continue

        # Identifier les équipes attaquante et défensive
        attacking_team = next((team for team, players in teams.items() if ball_holder in players), None)
        defending_team = next((team for team in teams if team != attacking_team), None)

        if not attacking_team or not defending_team:
            continue

        # Identifier les positions des défenseurs et des screeners potentiels
        defenders = {pid: positions[pid] for pid in positions if pid in teams[defending_team]}
        potential_screeners = {pid: positions[pid] for pid in positions if pid in teams[attacking_team] and pid != ball_holder}

        for screener_id, screener_pos in potential_screeners.items():
            for defender_id, defender_pos in defenders.items():
                # Vérifier si le screener est devant le défenseur
                if is_screening(defender_pos, screener_pos):
                    # Vérifier si un écran précédent existe et peut être fusionné
                    if screens and screens[-1][2] == screener_id and screens[-1][3] == defender_id:
                        screens[-1] = (screens[-1][0], "{:.1f}".format(time + 0.1), screener_id, defender_id)
                    else:
                        screens.append(("{:.1f}".format(time), "{:.1f}".format(time + 0.1), screener_id, defender_id))

    # Filtrer les écrans pour conserver uniquement ceux d'une durée >= 0.5
    filtered_screens = []
    for screen in screens:
        start_time, end_time, screener_id, defender_id = screen
        if float(end_time) - float(start_time) >= 0.5:
            filtered_screens.append(screen)

    return filtered_screens

def is_screening(defender_pos, screener_pos):
    """
    Vérifie si un screener est devant un défenseur.

    Parameters:
        defender_pos (tuple): Position du défenseur (x, y).
        screener_pos (tuple): Position du screener (x, y).

    Returns:
        bool: True si le screener est devant le défenseur, False sinon.
    """
    # Un screener est devant un défenseur si sa position en y est plus grande (plus proche du but adverse)
    return screener_pos[1] > defender_pos[1]