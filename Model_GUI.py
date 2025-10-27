###THERE NOT A SINGLE LINE OF CODE WRITTEN BY CHAT-GPT OR ANY OTHER AI MODEL###

import pygame
import Model_ENGINE

############# CHANGE THIS ONLY #############
SIM_NUM = 100 # Number of simulations you want to do !!!! Change this to a bigger number for better real statistics.
AI_TYPE = 5.1   # The type (complexity) of the AI that knows how to play the game. Can be (None (random moves), 0, 1, 2, 3).
AI_MOVE_SPEED = 0 # How slow you want the AI to perform the moves (in miliseconds). Put 0 for simulations and 250 for normal speed game
############################################
########################################################################################
####################### HELPER FUNCTIONS ###############################################
def draw_heatmap_panel(game, left=0, top=0):
    cell_w = sq_size
    surface = pygame.Surface((cell_w * 10, cell_w * 10))
    surface.fill(background)
 
    heatmap = game.current_heatmap or {}
    if not heatmap:
        SCREEN.blit(surface, (left, top))
        return

    vmax = max(heatmap.values())
    vmin = min(heatmap.values())
    next_move = [key for key, value in heatmap.items() if value == max(heatmap.values())]

    # Simple Viridis-like gradient
    def viridis_color(t):
        # Clamp 0–1
        t = max(0.0, min(1.0, t))
        # Approximate Viridis RGB (0–255)
        if t < 0.25:
            # dark purple → blue
            r = int(68 + (59 - 68) * (t / 0.25))
            g = int(1 + (82 - 1) * (t / 0.25))
            b = int(84 + (139 - 84) * (t / 0.25))
        elif t < 0.5:
            # blue → cyan
            t2 = (t - 0.25) / 0.25
            r = int(59 + (33 - 59) * t2)
            g = int(82 + (145 - 82) * t2)
            b = int(139 + (140 - 139) * t2)
        elif t < 0.75:
            # cyan → green
            t2 = (t - 0.5) / 0.25
            r = int(33 + (94 - 33) * t2)
            g = int(145 + (201 - 145) * t2)
            b = int(140 + (98 - 140) * t2)
        else:
            # green → yellow
            t2 = (t - 0.75) / 0.25
            r = int(94 + (253 - 94) * t2)
            g = int(201 + (231 - 201) * t2)
            b = int(98 + (36 - 98) * t2)
        return (r, g, b)

    for i in range(100):
        x = i % 10
        y = i // 10
        rect = pygame.Rect(x * cell_w, y * cell_w, cell_w, cell_w)
        pygame.draw.rect(surface, grid_color, rect, width=2)

        if i not in heatmap:
            continue

        # Color selection
        if i in next_move:
            color = (0, 255, 0)  # bright green for next moves
        else:
            t = (heatmap[i] - vmin) / (vmax - vmin) if vmax > vmin else 0.0
            color = viridis_color(t)

        inner = rect.inflate(-8, -8)
        pygame.draw.rect(surface, color, inner)

    SCREEN.blit(surface, (left, top))

########################################################################################

#Initialize the game
pygame.init()
pygame.display.set_caption("Battleship Model Simulations")

#Game window and square sizes and margins (indentations)
# Existing sizes
sq_size = 40
lr_margin = sq_size
ud_margin = sq_size
edge_margin = sq_size/4

# Base size for one grid above, one grid below
base_width  = sq_size * 10 + lr_margin/2
base_height = sq_size * 20 + ud_margin

# Side heatmap included:
if AI_TYPE in {3, 4, 4.1, 5, 5.1}:
    width  = base_width  + sq_size*11  # add room for a 10x10 heatmap + margin
    height = base_height
else:
    width  = base_width
    height = base_height

SCREEN = pygame.display.set_mode((width, height))


#game colors
background = (40,60,60)
grid_color = (255,255,255)
ship_color = (255,165,0)
blue = (50,150,200)
red = (250,100,50)
search_colors = {"U":background, "M":blue, "H":ship_color, "S":red} #Unknown, Miss, Hit, Sunk

font_game = pygame.font.SysFont('Arial', 22)
font_game.set_bold(True)

#Creates the grid to play on (can be purely visual for placement, or with circles for hunting)
def draw_grid(player, left = 0, top = 0, search = False):
    for i in range(100):
        x = left + i % 10 * sq_size
        y = top + i // 10 * sq_size
        square = pygame.Rect(x , y, sq_size, sq_size)
        pygame.draw.rect(SCREEN, grid_color, square, width = 2)
        if search:
            x += sq_size//2
            y += sq_size//2
            pygame.draw.circle(SCREEN, search_colors[player.search[i]], (x,y), sq_size/3)

#Puts the ships created in the engine script on the grid (for visuals)
def draw_ships(player, left = 0, top = 0):
    for ship in player.ships:
        #takes the staring coordinates of the created ship
        x = left + ship.column * sq_size + edge_margin
        y = top + ship.row * sq_size + edge_margin

        #If orientation is horizontal it makes the ship rectangle longer in the horizontal direction by ship.size. In other case it does the same in vertical scale
        if ship.orientation == "h":
            width = ship.size * sq_size - 2*edge_margin
            height = sq_size - 2*edge_margin
        else:
            width = sq_size - 2*edge_margin
            height = ship.size * sq_size - 2*edge_margin

        rect = pygame.Rect(x , y, width, height)
        pygame.draw.rect(SCREEN, ship_color, rect, border_radius = 20)

#Set game window
SCREEN = pygame.display.set_mode((width, height))
game = Model_ENGINE.Game()
animating = True
pausing = False

#Simulation count and initialization
num_simulation = SIM_NUM 
sim_output = []
iter_num = 0

#Main game loop
while animating:
    #Check for different play actions (button pushes and mouse clicks)
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            animating = False
        
        #Checks the mouse click location and does a move for a specific player whose tables grid cell was clicked
        if event.type == pygame.MOUSEBUTTONDOWN:
            x,y = pygame.mouse.get_pos()
            #For AI search grid
            if  x < sq_size*10 + edge_margin and y < sq_size*10 + edge_margin:
                row = (y-edge_margin)//sq_size
                column = (x-edge_margin)//sq_size
                index = row*10 + column
                if game.player2.search[int(index)] == "U":
                    game.make_move(int(index))

        #ESC button exits, SPACE pauses
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                animating = False
        
            elif event.key == pygame.K_SPACE:
                    pausing = not pausing


    if not pausing:
        pygame.time.wait(AI_MOVE_SPEED)
        SCREEN.fill(background)

        #AI moves
        if AI_TYPE == None:
            game.random_AI()
        else:
            game.basic_constrainted_AI(AI_TYPE) 

        #Move counter
        AI_move_count_surface = font_game.render("MOVE COUNT = {}".format(game.move_count), True, (255, 255, 255))

        #Placing boards
        draw_grid(game.player1, left = edge_margin, top = (10*sq_size + ud_margin - edge_margin))

        #Guessing boards
        draw_grid(game.player2, left = edge_margin, top = edge_margin, search = True)

        #Visualize the ships
        draw_ships(game.player1, left = edge_margin, top = (10*sq_size + ud_margin - edge_margin))

        # If AI_TYPE=3, show live heatmap to the right
        if AI_TYPE in {3, 4, 4.1, 5, 5.1}:
            title = font_game.render("SHIP PROBABILITY HEATMAP", True, (255, 255, 255))
            hm_left = int(edge_margin + sq_size*10 + lr_margin/2)  # right of the AI grid
            hm_top  = int(edge_margin)
            SCREEN.blit(title, (hm_left + 1.8*sq_size, hm_top + 10*sq_size))
            draw_heatmap_panel(game, left=hm_left, top=hm_top)

        SCREEN.blit(AI_move_count_surface, (sq_size*3+edge_margin, sq_size*10+edge_margin/1.4))

        #Check game over status 
        if game.over == True:
            sim_output.append(game.move_count)
            iter_num += 1
            print("Simulation {} ended with move count {}".format(iter_num, game.move_count))
            game = Model_ENGINE.Game()

        pygame.display.flip()
    if iter_num >= num_simulation:
        animating = False



import statistics as stat
import scipy.stats as stats
import matplotlib.pyplot as plt
from collections import Counter

print(sim_output)
print("Mean number of moves in the simulated games is {}".format(stat.mean(sim_output)))
print("Median of moves in the simulated games is {}".format(stat.median(sim_output)))
print("Standard deviation of moves in the simulated games is {}".format(stat.stdev(sim_output)))
print("Variance of moves in the simulated games is {}".format(stat.stdev(sim_output)**2))
print("Min and Max number of moves in the simulated games is {} and {}".format(min(sim_output), max(sim_output)))
print("Total range of moves in the simulated games is {}".format(max(sim_output)-(min(sim_output))))
print("95% CI is {}".format(stats.t.interval(0.95, len(sim_output)-1, loc = stat.mean(sim_output), scale = stats.sem(sim_output))))

freq = Counter(sim_output)
# Sort by move count
counts = sorted(freq.items())
x = [item[0] for item in counts]  # move counts
y = [item[1] for item in counts]  # frequencies

plt.figure(figsize=(10, 5))
plt.bar(x, y, color='skyblue', edgecolor='black')
plt.xlabel("Move Count")
plt.ylabel("Number of Simulations")
plt.grid(axis='y', linestyle='--', alpha=0.7)
plt.xticks(rotation=45)
plt.tight_layout()
plt.show()
