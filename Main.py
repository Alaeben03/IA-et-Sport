import get_data as GD
import Vor_Del as VD
import os 

data_folder = 'Data'
fichier_match = 'data_handball/15_01_16_France_Mens_Handball_v_Czech-Republic_Mens_Handball.json'
match = os.path.basename(fichier_match).split('.')[0][3:]
data_name = f'{match}.pkl'
data_file_path = os.path.join('Data', data_name)
if os.path.exists(data_file_path):
    print(f"File '{data_name}' already exists in the '{data_folder}' folder.")
else:
    GD.get_data_from_file(fichier_match)

zones_v,graph_d,positions,dynamics,ball,excl,teams,trajectories,screens,blocks = GD.get_data(data_file_path)

# plot the match with voronoi and delaunay 
VD.animate_match(positions,zones_v,graph_d,teams,ball,trajectories,screens,blocks)
