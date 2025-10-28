###THERE NOT A SINGLE LINE OF CODE WRITTEN BY CHAT-GPT OR ANY OTHER AI MODEL###

import pygame
import Model_ENGINE
import Statistics_OUTPUT
start_seed = 42

############# CHANGE THIS ONLY #############
SIM_NUM = 5 # Number of simulations you want to do !!!! Change this to a bigger number for better statistics.
SIM_TYPE = "reproducible" # ("reproducible") each batch of the simulated games are reproducible, ("academic") all of your simulations have the same world seed, ("None") pure randomness
AI_TYPE = "all" # The type (complexity) of the AI that knows how to play the game. Can be (None (random moves), 0, 1, 2, 3, 4, 4.1, 5, 5.1).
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

    #Viridis-like gradient
    def viridis_color(t):
        #Clamp 0–1
        t = max(0.0, min(1.0, t))
        #Approximate Viridis RGB (0–255)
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

        #Color selection
        if i in next_move:
            # bright green for next moves
            color = (0, 255, 0)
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

#Base size for one grid above, one grid below
base_width  = sq_size * 10 + lr_margin/2
base_height = sq_size * 20 + ud_margin

#Game colors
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

#Seeding of the game (initialization)
if SIM_TYPE == "academic":
    game = Model_ENGINE.Game(start_seed)
elif SIM_TYPE == "reproducible":
    game = Model_ENGINE.Game(start_seed)
    start_seed += 1
else:
    game = Model_ENGINE.Game()

#Simulation initialization and AI types
animating = True
simulation_batch = {}
if AI_TYPE == "all":
    ai_types = [None, 0, 1, 2, 3, 4, 4.1, 5, 5.1]
else:
    ai_types = [AI_TYPE]

#Run the simulations with all specified AIs and specified seeding parameters
for AI_TYPE in ai_types:
    print("-------------- Simulating AI type {} --------------".format(AI_TYPE))
    #Per agent reset
    sim_output = []
    iter_num = 0
    current_seed = start_seed
    pausing = False

    #Side heatmap included:
    if AI_TYPE in {3, 4, 4.1, 5, 5.1}:
        width  = base_width  + sq_size*11  # add room for a 10x10 heatmap + margin
        height = base_height
    else:
        width  = base_width
        height = base_height
    #Set game window
    SCREEN = pygame.display.set_mode((width, height))
    SCREEN = pygame.display.set_mode((width, height))

    #(Re)create a game for this agent
    if SIM_TYPE in ("academic", "reproducible"):
        game = Model_ENGINE.Game(current_seed)
        if SIM_TYPE == "reproducible":
            current_seed += 1
    else:
        game = Model_ENGINE.Game()

    #Main game loop
    while animating:
        #Check for different play actions (button pushes and mouse clicks)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                animating = False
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

            #If AI_TYPE needs heatmap, show live heatmap to the right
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
                if SIM_TYPE == "academic":
                    game = Model_ENGINE.Game(current_seed)
                elif SIM_TYPE == "reproducible":
                    game = Model_ENGINE.Game(current_seed)
                    current_seed += 1
                else:
                    game = Model_ENGINE.Game()

            pygame.display.flip()

        #Stop or change AI type
        if iter_num >= SIM_NUM and len(ai_types) > 0:
            simulation_batch["Type {} AI data".format(AI_TYPE)] = sim_output
            break

print(simulation_batch)

path1, path2 = Statistics_OUTPUT.create_report_folders()
Statistics_OUTPUT.write_ai_stats_to_pdf(simulation_batch, output_dir=path1)