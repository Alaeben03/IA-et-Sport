from scipy.spatial import Voronoi, Delaunay 
import numpy as np
import matplotlib.pyplot as plt
import sys
from matplotlib.animation import FuncAnimation
import pitch as p

def calculate_voronoi(players_positions_at_t, bounding_box=[-20, 20, -10, 10]):
    """
    Calculate Voronoi zones for players at a specific timestamp.

    Args:
        players_positions_at_t (dict): Player positions structured as {player_id: (x, y)} for one timestamp.
        bounding_box (list): The bounding box for the Voronoi diagram [x_min, x_max, y_min, y_max].

    Returns:
        dict: Voronoi zones structured as {player_id: (zone_vertices, zone_area)}.
    """
    player_ids = list(players_positions_at_t.keys())
    player_coords = np.array([players_positions_at_t[player_id] for player_id in player_ids])

    if len(player_coords) <= 2:  # Voronoi requires at least 3 points
        return {player_id: ([], 0) for player_id in player_ids}

    # Generate mirrored points to avoid infinite regions
    points_left = np.copy(player_coords)
    points_left[:, 0] = bounding_box[0] - (points_left[:, 0] - bounding_box[0])  # Mirror left
    points_right = np.copy(player_coords)
    points_right[:, 0] = bounding_box[1] + (bounding_box[1] - points_right[:, 0])  # Mirror right
    points_down = np.copy(player_coords)
    points_down[:, 1] = bounding_box[2] - (points_down[:, 1] - bounding_box[2])  # Mirror down
    points_up = np.copy(player_coords)
    points_up[:, 1] = bounding_box[3] + (bounding_box[3] - points_up[:, 1])  # Mirror up

    # Combine all points
    all_points = np.append(player_coords, np.append(np.append(points_left, points_right, axis=0),
                                                    np.append(points_down, points_up, axis=0), axis=0), axis=0)

    # Compute the Voronoi diagram
    vor = Voronoi(all_points)

    # Calculate Voronoi regions and areas
    zones = {}
    for i, region_index in enumerate(vor.point_region[:len(player_coords)]):
        region = vor.regions[region_index]
        if -1 in region or not region:  # Skip infinite or empty regions
            zones[player_ids[i]] = ([], 0)
            continue

        # Extract vertices and calculate area
        polygon = vor.vertices[region]
        area = 0.5 * np.abs(
            np.dot(polygon[:, 0], np.roll(polygon[:, 1], 1)) -
            np.dot(polygon[:, 1], np.roll(polygon[:, 0], 1))
        )
        zones[player_ids[i]] = (polygon, area)

    return zones

def get_voronoi(players):
    zones = {}
    for t in players:
        zones[t] = calculate_voronoi(players[t])
    return zones

def plot_voronoi(voronoi_zones, teams,ax=None):
    """
    Plot Voronoi zones for players at a specific timestamp with team-specific colors.

    Args:
        voronoi_zones_at_t (dict): Voronoi zones structured as {player_id: (zone_vertices, zone_area)} for one timestamp.
        teams (dict): Dictionary of teams structured as {team_name: {player_id1, player_id2, ...}}.
        ax (matplotlib.axes.Axes, optional): Matplotlib Axes object to plot on. If None, a new figure and axes are created.

    Returns:
        None
    """    
    # Define colors for teams
    team_colors = {list(teams.keys())[0]: "blue", list(teams.keys())[1]: "green"}

    # Plot Voronoi regions
    for player_id, (vertices, _) in voronoi_zones.items():
        if len(vertices) > 0:
            team = next(team_name for team_name, members in teams.items() if player_id in members)
            color = team_colors[team]
            ax.fill(*zip(*vertices), alpha=0.4, color=color)
    

def calculate_delaunay(players_pos):
    pos = []
    for p in players_pos:
        pos.append(players_pos[p])
    if len(pos) > 2:
            return Delaunay(pos)
    return None

def plot_delaunay(delaunay_graph, teams,player_positions, ax=None):
    # Extract points from the Delaunay graph
    points = delaunay_graph.points

    # Extract simplices for triangulation
    simplices = delaunay_graph.simplices

    # Assign each player to their respective team based on positions
    player_to_team = {}
    for player_id, position in player_positions.items():
        for team_name, team_members in teams.items():
            if player_id in team_members:
                for idx, point in enumerate(points):
                    if (abs(point[0] - position[0]) < 1e-6 and abs(point[1] - position[1]) < 1e-6):
                        player_to_team[idx] = team_name
                        break

    # Plot the Delaunay triangles with team-based edge coloring
    for simplex in simplices:
        points_indices = simplex
        triangle = points[simplex]

        # Determine edge colors based on teams
        for i in range(3):
            player1_idx = points_indices[i]
            player2_idx = points_indices[(i + 1) % 3]

            team1 = player_to_team.get(player1_idx)
            team2 = player_to_team.get(player2_idx)

            if team1 and team2:
                color = "blue" if team1 == team2 else "red"
            else:
                color = "gray"  # Fallback color if teams are not assigned

            # Draw edge with appropriate color
            ax.plot([triangle[i, 0], triangle[(i + 1) % 3, 0]],
                    [triangle[i, 1], triangle[(i + 1) % 3, 1]],
                    color=color, lw=1.5)


def get_delaunay(players):
    graphs = {}
    for t in players:
        graphs[t] = calculate_delaunay(players[t])

    return graphs

def plot_player_positions(player_positions,teams, ax=None):
    # Define team colors dynamically
    team_colors = {team: color for team, color in zip(teams.keys(), ["blue", "green", "red", "purple", "orange"])}

    # Extract player positions and plot
    for player_id, position in player_positions.items():
        # Extract player number and determine team
        player_number = player_id.split("_")[0]  # Characters before '_'
        team = next((team for team, members in teams.items() if player_id in members), None)
        color = team_colors.get(team, "gray")  # Default to gray if team is not found

        # Plot the player position with a white border
        ax.scatter(position[0], position[1], color=color, s=300, edgecolors="white", linewidth=2, zorder=3)

        # Add player number in the middle
        ax.text(position[0], position[1], player_number, color="white", ha="center", va="center", fontsize=10, zorder=4)


def animate_match(pos_over_time, vor_zones, del_graphs, teams, ball, trajectories, screens, blocks, interval=100):
    """
    Animate player positions, Voronoi zones, and Delaunay triangulations over time.

    Parameters:
    - pos_over_time (dict): Dictionary where keys are timestamps and values are dictionaries
      of player positions (e.g., {t1: {player_id: (x, y)}, t2: {player_id: (x, y)}, ...}).
    - vor_zones (dict): Dictionary where keys are timestamps and values are dictionaries
      of Voronoi zones for players at each timestamp.
    - del_graphs (dict): Dictionary where keys are timestamps and values are precomputed
      Delaunay triangulation graphs for each timestamp.
    - teams (dict): Dictionary where keys are team names and values are lists of player IDs.
    - ball (dict): Dictionary where keys are timestamps and values are ball positions.
    - trajectories (dict): Dictionary structured as {trajectory_type: {player_id: [trajectory_data]}}.
    - screens (list): List of screens detected as [(start_time, end_time, screener_id, defender_id)].
    - blocks (list): List of blocks detected as [(start_time, end_time, blocker_id, defender_id, block_type)].
    - interval (int): Time interval between frames in milliseconds.
    """
    fig, ax = plt.subplots()

    def update(frame):
        ax.clear()
        # Convert frame to string for dictionary keys
        frame_str = f"{frame:.1f}"

        # Get player positions, Voronoi zones, and Delaunay graph for the current frame
        player_positions = pos_over_time.get(frame_str, {})
        voronoi_zones = vor_zones.get(frame_str, {})
        delaunay_graph = del_graphs.get(frame_str, {})
        ball_position = ball.get(frame_str, None)

        # Plot the pitch
        p.build_pitch(ax)

        # Plot Delaunay triangulation
        plot_delaunay(delaunay_graph, teams,player_positions, ax=ax)
        plot_voronoi(voronoi_zones,teams,ax)
        # Plot player positions
        for player_id, position in player_positions.items():
            player_number = player_id.split("_")[0]
            team = next((team for team, members in teams.items() if player_id in members), None)
            color = "blue" if team == list(teams.keys())[0] else "green"

            ax.scatter(position[0], position[1], color=color, s=300, edgecolors="white", linewidth=1.5, zorder=3)
            ax.text(position[0], position[1], player_number, color="white", ha="center", va="center", fontsize=10, zorder=4)

        # Plot the ball
        if ball_position:
            ax.scatter(ball_position[0], ball_position[1], color="orange", s=100, edgecolors="black", linewidth=1, zorder=4, label="Ball")

        # Check for trajectory events
        for traj_type, traj_data in trajectories.items():
            for player_id, traj_list in traj_data.items():
                for start_time, end_time, *details in traj_list:
                    if start_time <= frame <= end_time:
                        if traj_type != 'Course':
                            print(f"Trajectory '{traj_type}' detected for Player {player_id} at time {frame}: {details}")



        # Check for block events
        for start_time, end_time, blocker_id, defender_id, block_type in blocks:
            if start_time <= frame <= end_time:
                print(f"Block detected: Blocker {blocker_id}, Defender {defender_id}, Type {block_type}, Time {frame}")

        # Customize plot
        ax.set_xlim((-22, 22))
        ax.set_ylim((-12, 12))
        ax.set_aspect('equal', adjustable='box')
        ax.set_title(f"Time {frame}")
        ax.axis('off')

    # Create animation
    ani = FuncAnimation(fig, update, frames=sorted(map(float, pos_over_time.keys())), interval=interval, repeat=True)

    plt.show()
