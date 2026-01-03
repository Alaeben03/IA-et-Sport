import matplotlib.pyplot as plt
import numpy as np
import matplotlib.patches as patches

def build_pitch(ax):    
    # Parameters for the first quarter-circle (6m zone)
    x_center = -20
    y_center = 1.5
    radius = 6

    # Angles for the first quarter-circle
    angles = np.linspace(np.pi/2, 0, 100)
    angles2 = np.linspace(-np.pi/2, 0, 100)

    # Coordinates for the first quarter-circle (original and symmetric parts)
    x = x_center + radius * np.cos(angles)
    y = y_center + radius * np.sin(angles)
    ax.plot(x, y, color="white",zorder = 2)
    ax.plot(-x, -y, color="white",zorder = 2)
    x = np.append(x, x_center)
    y = np.append(y, y_center)
        
    x2 = x_center + radius * np.cos(angles2)
    y2 = -y_center + radius * np.sin(angles2)
    ax.plot(x2, y2, color="white",zorder = 2)
    ax.plot(-x2, -y2, color="white",zorder = 2)
    x2 = np.append(x2, x_center)
    y2 = np.append(y2, y_center)
        
    # Coordinates for the 9m zone
    radius2 = 9
    angles_9m = np.linspace(np.pi/3 + np.pi/16, 0, 100)
    angles2_9m = np.linspace(-(np.pi/3 + np.pi/16), 0, 100)
    x1_9m = x_center + radius2 * np.cos(angles_9m)
    y1_9m = y_center + radius2 * np.sin(angles_9m)
    x2_9m = x_center + radius2 * np.cos(angles2_9m)
    y2_9m = -y_center + radius2 * np.sin(angles2_9m)

        # Symmetry about the y-axis (mirror all x-coordinates)
    x_sym = -x
    x2_sym = -x2
    x1_9m_sym = -x1_9m
    x2_9m_sym = -x2_9m

    # Plot the original 6m zone
    ax.fill(x, y, color="orange",alpha = 1,zorder = 1)
    ax.fill(x2, y2, color="orange",alpha = 1,zorder = 1)

    # Plot for 6m center
    ax.plot([-14.01, -14.01], [-1.5, 1.5], color="white")
    rect = patches.Rectangle((-20, -1.5), 6,3, color='orange', alpha=1)
    rect.set_zorder(1) 
    ax.add_patch(rect)
    
    # Plot the original 9m zone
    ax.plot(x1_9m, y1_9m, color="white", linestyle="--")
    ax.plot(x2_9m, y2_9m, color="white", linestyle="--")

    # Plot the vertical line for the 9m zone
    ax.plot([-11.01, -11.01], [-1.5, 1.5], color="white", linestyle="--")

    # Plot the mirrored 6m zone
    ax.fill(x_sym, y, color="orange", alpha=1,zorder = 1)
    ax.fill(x2_sym, y2, color="orange", alpha=1,zorder = 1)

    # Plot the vertical line for the mirrored 6m zone
    ax.plot([13.99, 13.99], [-1.5, 1.5], color="white")
    rect2 = patches.Rectangle((14, -1.5), 6,3, color='orange', alpha=1)
    rect.set_zorder(1) 
    ax.add_patch(rect2)
    
    # Plot the mirrored 9m zone
    ax.plot(x1_9m_sym, y1_9m, color="white", linestyle="--")
    ax.plot(x2_9m_sym, y2_9m, color="white", linestyle="--")

    # Plot the vertical line for the mirrored 9m zone
    ax.plot([10.98, 10.98], [-1.5, 1.5], color="white", linestyle="--")

    # Add the bounding box
    ax.plot([0, 0], [-10, 10], color="white")
    box_x = [-22, 22, 22, -22, -22]
    box_y = [-12, -12, 12, 12, -12]
    pitch_x = [-20, 20, 20, -20, -20]
    pitch_y = [-10, -10, 10, 10, -10]
    ax.plot(pitch_x, pitch_y, color="white",alpha=1,zorder = 1)
    ax.fill(box_x, box_y, color="dodgerblue",alpha=1,zorder = 0)
    
    # Add goals 
    g = patches.Rectangle((20, -1.5), 1, 3, edgecolor="white", facecolor="none")
    g.set_zorder(1) 
    ax.add_patch(g)
    g1 = patches.Rectangle((-21, -1.5), 1, 3, edgecolor="white", facecolor="none")
    g1.set_zorder(1)
    ax.add_patch(g1) 

    # Add pitch center
    circle = plt.Circle((0, 0), 2, color='Orange', fill=True ,zorder = 2)
    ax.add_artist(circle)
    circle = plt.Circle((0, 0), 2, color='white', fill=False ,zorder = 1,lw=3.5)
    ax.add_artist(circle)
    
    # Customize the plot
    ax.set_aspect('equal', adjustable='box')
    
def get_player_zone(player):
    x, y = player
    
    if -20 <= x <= -14 and -1.5 <= y <= 1.5 :
        return "6m_c_l"
    elif 14 <= x <= 20 and -1.5 <= y <= 1.5 :
        return "6m_c_r"
    elif -14 <= x <= -11 and -1.5 <= y <= 1.5 :
        return "9m_c_l"
    elif 11 <= x <= 14 and -1.5 <= y <= 1.5 :
        return "9m_c_r"
    
    elif (x + 20)**2 + (y - 1.5)**2 <= 6**2 and x >= -20 and y >= 1.5:
        return  "6m_l_l"
    elif (x + 20)**2 + (y + 1.5)**2 <= 6**2 and x >= -20 and y <= -1.5:
        return  "6m_r_l"
    elif (x - 20)**2 + (y - 1.5)**2 <= 6**2 and x <= 20 and y >= 1.5:
        return  "6m_r_r"
    elif (x - 20)**2 + (y + 1.5)**2 <= 6**2 and x <= 20 and y <= -1.5:
        return  "6m_l_r"
    
    elif (x + 20)**2 + (y - 1.5)**2 <= 9**2 and x >= -20 and y > 1.5:
        return  "9m_l_l"
    elif (x + 20)**2 + (y + 1.5)**2 <= 9**2 and x >= -20 and y < -1.5:
        return  "9m_r_l"
    elif (x - 20)**2 + (y - 1.5)**2 <= 9**2 and x <= 20 and y > 1.5:
        return  "9m_r_r"
    elif (x - 20)**2 + (y + 1.5)**2 <= 9**2 and x <= 20 and y < -1.5:
        return  "9m_l_r"
    
    elif -20 <= x <= 0 and -1.5 <= y <= 1.5 :
        return "m_c_l"
    elif -20 <= x <= 0 and 1.5 <= y <= 10 :
        return "m_l_l"
    elif -20 <= x <= 0 and -10 <= y <= -1.5 :
        return "m_r_l"
    
    elif 0 <= x <= 20 and -1.5 <= y <= 1.5 :
        return "m_c_r"
    elif 0 <= x <= 20 and 1.5 <= y <= 10 :
        return "m_r_r"
    elif 0 <= x <= 20 and -10 <= y <= -1.5 :
        return "m_l_r"
    

