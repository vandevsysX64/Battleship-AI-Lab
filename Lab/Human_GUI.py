import pygame
import Model_ENGINE

#Initialize the game
pygame.init()
pygame.display.set_caption("Battleship")

#Game window and square sizes and margins (indentations)
sq_size = 40
lr_margin = sq_size*4
ud_margin = sq_size
edge_margin = sq_size/4
width = sq_size * 20 + lr_margin
height = sq_size * 20 + ud_margin

#game colors
background = (40,60,60)
grid_color = (255,255,255)
ship_color = (255,165,0)
blue = (50,150,200)
red = (250,100,50)
search_colors = {"U":background, "M":blue, "H":ship_color, "S":red} #Unknown, Miss, Hit, Sunk

#Text block initialization
font_game = pygame.font.SysFont('Arial', 22)
font_game.set_bold(True)
font_game_over = pygame.font.SysFont('Arial', 85)
font_game_over.set_bold(True)


######################## HELPER METHODS ######################################################

#Creates the grid to play on (can be purely visual for placement, or with circles for hunting)
def draw_grid(player, left=0, top=0, search=False):
    for r in range(10):
        for c in range(10):
            x = left + c * sq_size
            y = top + r * sq_size
            square = pygame.Rect(x, y, sq_size, sq_size)
            pygame.draw.rect(SCREEN, grid_color, square, width=2)

            if search:
                cx = x + sq_size // 2
                cy = y + sq_size // 2
                pygame.draw.circle(SCREEN, search_colors[player.search[r][c]], (cx, cy), sq_size / 3)


#Puts the ships created in the engine script on the grid (for visuals)
def draw_ships(player, left=0, top=0):
    for ship in player.ships:
        #akes the staring coordinates of the created ship
        x = left + ship.column * sq_size + edge_margin
        y = top + ship.row * sq_size + edge_margin

        #If orientation is horizontal it makes the ship rectangle longer in the horizontal direction by ship.size
        if ship.orientation == "h":
            w = ship.size * sq_size - 2 * edge_margin
            h = sq_size - 2 * edge_margin
        else:
            w = sq_size - 2 * edge_margin
            h = ship.size * sq_size - 2 * edge_margin

        rect = pygame.Rect(x, y, w, h)
        pygame.draw.rect(SCREEN, ship_color, rect, border_radius=20)


def mouse_to_cell(mx, my, left, top):
    if mx < left or my < top:
        return None
    if mx >= left + 10 * sq_size or my >= top + 10 * sq_size:
        return None
    c = (mx - left) // sq_size
    r = (my - top) // sq_size
    return (int(r), int(c))


def draw_cover(left, top, text="HIDDEN"):
    w = int(9.9 * sq_size)
    h = int(9.9 * sq_size)
    cover = pygame.Surface((w, h), pygame.SRCALPHA)
    cover.fill((36, 54, 54, 255))
    SCREEN.blit(cover, (left, top))
    label = font_game.render(text, True, (255, 255, 255))
    SCREEN.blit(label, (left + w//2 - label.get_width()//2, top + h//2 - label.get_height()//2))


def draw_divider_and_labels():
    #A vertical separator and P1/P2 labels in the gap
    x_sep = int(edge_margin + 10 * sq_size + lr_margin / 2)
    y_top_end = int(edge_margin + 10 * sq_size)
    y_bottom_start = int(10 * sq_size + ud_margin - edge_margin)

    pygame.draw.line(SCREEN, (255, 255, 255), (x_sep - 8, int(edge_margin)), (x_sep - 8, int(y_top_end - 2)), width=6)
    pygame.draw.line(SCREEN, (255, 255, 255), (x_sep - 8, int(y_bottom_start + 2)), (x_sep - 8, int(height - edge_margin)), width=6)

    gap_mid_y = int((y_top_end + y_bottom_start) / 2)

    def draw_pill(text, cx):
        surf = font_game.render(text, True, (255, 255, 255))
        rect = surf.get_rect(center=(cx, gap_mid_y))

        pad_x, pad_y = 22, 14
        pill = pygame.Surface((rect.width + pad_x, rect.height + pad_y), pygame.SRCALPHA)
        pill.fill((0, 0, 0, 0))
        pill_rect = pill.get_rect(center=(cx, gap_mid_y))

        SCREEN.blit(pill, pill_rect)
        SCREEN.blit(surf, rect)

    p1_center_x = int(edge_margin + 5 * sq_size)
    p2_center_x = int(10 * sq_size + lr_margin - edge_margin + 5 * sq_size)
    draw_pill("P1", p1_center_x)
    draw_pill("P2", p2_center_x)


##############################################################################################################
# CALLABLE ENTRY (so App_GUI can import without auto-running)

def start_human_game(
    AI_enabled=True,
    AI_type=5.1,
    AI_delay_ms=300,
    show_ship_covers=True,
    start_turn=2,      # 2 = AI starts, 1 = human starts
    SEED=None
):
    global SCREEN
    if not pygame.get_init():
        pygame.init()
    if not pygame.font.get_init():
        pygame.font.init()
    global font_game, font_game_over
    font_game = pygame.font.SysFont('Arial', 22); font_game.set_bold(True)
    font_game_over = pygame.font.SysFont('Arial', 85); font_game_over.set_bold(True)

    #Set game window
    SCREEN = pygame.display.set_mode((width, height))

    #Create game
    game = Model_ENGINE.Game(SEED)
    game.turn = start_turn  # ensure correct starter

    animating = True
    pausing = False

    #Smooth AI scheduling (NO pygame.time.wait spam)
    AI_LEGACY = AI_enabled
    AI = False
    AI_next_move_at = pygame.time.get_ticks() + AI_delay_ms

    try:
        #Main game loop
        while animating:
            #Check for different play actions (button pushes and mouse clicks)
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    animating = False
                    break  # exit event loop immediately

                #Human click (Player 1 shoots at Player 2) -> TOP-LEFT search grid
                if event.type == pygame.MOUSEBUTTONDOWN and not game.over:
                    mx, my = pygame.mouse.get_pos()

                    if game.turn == 1:
                        cell = mouse_to_cell(mx, my, left=edge_margin, top=edge_margin)
                        if cell is not None:
                            r, c = cell
                            if game.player1.search[r][c] == "U":
                                game.make_move((r, c))
                                #If miss → turn changes. If hit → keep shooting.
                                if not game.over and (not game.last_shot_was_hit):
                                    game.turn = 2
                                    AI_next_move_at = pygame.time.get_ticks() + AI_delay_ms

                #ESC button exits, SPACE pauses, ENTER restarts
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        animating = False
                        break

                    elif event.key == pygame.K_SPACE:
                        pausing = not pausing

                    elif event.key == pygame.K_RETURN:
                        game = Model_ENGINE.Game(SEED)
                        game.turn = start_turn
                        AI_next_move_at = pygame.time.get_ticks() + AI_delay_ms

            if not animating:
                break

            #Turn text
            if game.turn == 1:
                player_turn_surface = font_game.render("PLAYER 1 TURN", True, (255, 255, 255))
            else:
                player_turn_surface = font_game.render("PLAYER 2 TURN", True, (255, 255, 255))

            if not pausing:
                SCREEN.fill(background)

                #Layout positions
                #TOP-LEFT: P1 search (shooting board)
                P1_SEARCH_LEFT = edge_margin
                P1_SEARCH_TOP  = edge_margin

                #TOP-RIGHT: P2 ships (enemy fleet placement)
                P2_SHIPS_LEFT = 10 * sq_size + lr_margin - edge_margin
                P2_SHIPS_TOP  = edge_margin

                #BOTTOM-LEFT: P1 ships (your fleet placement)
                P1_SHIPS_LEFT = edge_margin
                P1_SHIPS_TOP  = 10 * sq_size + ud_margin - edge_margin

                #BOTTOM-RIGHT: P2 search (AI shooting board)
                P2_SEARCH_LEFT = 10 * sq_size + lr_margin - edge_margin
                P2_SEARCH_TOP  = 10 * sq_size + ud_margin - edge_margin

                #Placing boards (ships)
                draw_grid(game.player2, left=P2_SHIPS_LEFT, top=P2_SHIPS_TOP)
                draw_grid(game.player1, left=P1_SHIPS_LEFT, top=P1_SHIPS_TOP)

                #Guessing boards (search)
                draw_grid(game.player1, left=P1_SEARCH_LEFT, top=P1_SEARCH_TOP, search=True)
                draw_grid(game.player2, left=P2_SEARCH_LEFT, top=P2_SEARCH_TOP, search=True)

                #Visualize ships
                draw_ships(game.player2, left=P2_SHIPS_LEFT, top=P2_SHIPS_TOP)
                draw_ships(game.player1, left=P1_SHIPS_LEFT, top=P1_SHIPS_TOP)

                #Divider + P1/P2 labels
                draw_divider_and_labels()

                #Covers during game
                if show_ship_covers and (not game.over):
                    draw_cover(left=P2_SHIPS_LEFT + 2, top=P2_SHIPS_TOP + 2, text="Enemy Fleet")

                #Turn label in center gap
                SCREEN.blit(player_turn_surface, (sq_size*10 + edge_margin, sq_size*10 + edge_margin/2))

                if AI_LEGACY and (not game.over) and (not pausing) and game.turn == 2:
                    now = pygame.time.get_ticks()
                    if now >= AI_next_move_at:
                        game.basic_constrainted_AI(game.player2, AI_type=AI_type)
                        if not game.over and (not game.last_shot_was_hit):
                            game.turn = 1
                        else:
                            game.turn = 2

                        AI_next_move_at = pygame.time.get_ticks() + AI_delay_ms

                #Check game over status
                if game.over:
                    if game.winner == 1:
                        game_over_surface = font_game_over.render("PLAYER 1 WON", True, (255, 255, 255), ship_color)
                    else:
                        game_over_surface = font_game_over.render("PLAYER 2 WON", True, (255, 255, 255), ship_color)
                    SCREEN.blit(game_over_surface, (sq_size*5.25 + edge_margin, sq_size*9 + edge_margin))

                #Refresh screen
                pygame.display.flip()

    finally:
        try:
            pygame.display.quit()
        except Exception:
            pass
        try:
            pygame.quit()
        except Exception:
            pass

    
