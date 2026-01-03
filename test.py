def plot_delaunay(players, teams, ax=None):
    """
    Plot the Delaunay triangulation for handball players with team-based colors.
    
    Parameters:
    - players (dict): A dictionary where keys are player IDs, and values are player positions (x, y).
    - teams (dict): A dictionary where keys are team names ('teamA', 'teamB') and values are lists of player IDs in that team.
    - ax (matplotlib.axes.Axes, optional): The axes to plot on. If None, a new figure is created.
    """
    # Create a new figure and axes if ax is None
    if ax is None:
        fig, ax = plt.subplots()

    # Collect all player positions and their corresponding team mappings
    all_positions = []
    player_ids = []
    player_to_team = {}

    for team_name, team_players in teams.items():
        for player_id in team_players:
            if player_id in players:  # Only include active players
                all_positions.append(players[player_id])
                player_ids.append(player_id)
                player_to_team[player_id] = team_name

    all_positions = np.array(all_positions)

    # Perform Delaunay triangulation
    tri = calculate_delaunay(all_positions)

    # Plot the Delaunay triangles with team-based edge coloring
    for simplex in tri.simplices:
        points = all_positions[simplex]
        team_colors = []

        for i in range(3):
            # Get the player IDs for the vertices of the edge
            player1_id = player_ids[simplex[i]]
            player2_id = player_ids[simplex[(i + 1) % 3]]

            # Determine the color based on the team
            if player_to_team[player1_id] == player_to_team[player2_id]:
                team_colors.append('blue')  # Same team
            else:
                team_colors.append('red')  # Different teams

        # Draw each edge with the appropriate color
        ax.plot([points[0][0], points[1][0]], [points[0][1], points[1][1]], color=team_colors[0], lw=1.5)
        ax.plot([points[1][0], points[2][0]], [points[1][1], points[2][1]], color=team_colors[1], lw=1.5)
        ax.plot([points[2][0], points[0][0]], [points[2][1], points[0][1]], color=team_colors[2], lw=1.5)
    team1 = next(iter(teams))
    # Plot the player positions
    for player_id, position in players.items():
        team_name = player_to_team.get(player_id)
        color = 'black' if team_name == team1 else 'yellow'
        ax.scatter(position[0], position[1], c=color, s=200, label=team_name,zorder=3)

    # Add labels and title
    ax.set_xlim((-22,22))
    ax.set_ylim((-12,12))

    # Avoid duplicate legend entries
    handles, labels = ax.get_legend_handles_labels()
    by_label = dict(zip(labels, handles))
    ax.legend(by_label.values(), by_label.keys())