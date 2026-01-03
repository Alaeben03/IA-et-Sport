import Data_pre as DP
import Vor_Del as VD
import Trajectories as T
import Block_Screen as BS
import pickle
import os 

def get_data_from_file(fichier):
# Load data
    data = DP.open_file(fichier)
    positions, dynamics, ball = DP.process_data(data)
    excl = DP.get_subs_excl(data)
    teams = DP.get_teams(data)
    tmax_1 = data['resume']['first_half']['max_ts']

    # Get Voronoi and delaunay for all the players 
    zones_v = VD.get_voronoi(positions)
    graph_d = VD.get_delaunay(positions)

    # Get the player that has the ball and the action and the team that has th possession
    poss = DP.extract_player_ball_possession(data["events"],tmax_1)
    team_poss = DP.detect_team_possession(poss,teams)

    # Get all trajectories 
    traject = T.get_all_traj(positions,dynamics,teams,team_poss,poss)

    # get blocks and screen 
    teamA,teamB=DP.get_team_positions(positions,teams)
    vor_A = VD.get_voronoi(teamA)
    vor_B = VD.get_voronoi(teamB)
    def_att = BS.assign_def_att_voronoi(vor_A,vor_B,team_poss,positions,teams)
    blocks = BS.detect_blocks(positions,dynamics,teams,poss,def_att)
    screens = BS.detect_screens(positions,dynamics,teams,poss)
    
    # Combine all data into a single dictionary
    all_data = {
        'zones_v': zones_v,
        'graph_d': graph_d,
        'positions': positions,
        'dynamics': dynamics,
        'ball': ball,
        'excl': excl,
        'teams': teams,
        'team_poss' : team_poss,
        'player_poss': poss,
        'trajectories' : traject,
        'block' : blocks,
        'screen' : screens
    }

    # Extract part of the file name to create the new file name
    match = os.path.basename(fichier).split('.')[0][3:]
    data_name = f'Data/{match}.pkl'

    # Save all data to a single file
    with open(data_name, 'wb') as f:
        pickle.dump(all_data, f)

def get_data(fichier):
    with open(fichier, 'rb') as f:
        loaded_data = pickle.load(f)

    # Access different parts of the data
    zones_v = loaded_data['zones_v']
    graph_d = loaded_data['graph_d']
    positions = loaded_data['positions']
    dynamics = loaded_data['dynamics']
    ball = loaded_data['ball']
    excl = loaded_data['excl']
    teams = loaded_data['teams']
    team_poss = loaded_data['team_poss']
    player_poss = loaded_data['player_poss']
    trajectories = loaded_data['trajectories']
    blocks = loaded_data['block']
    screens = loaded_data['screen']
    
    return zones_v,graph_d,positions,dynamics,ball,excl,teams,trajectories,blocks,screens