import pygame
import Model_ENGINE
import Statistics_OUTPUT
from dataclasses import dataclass
from typing import Any, Optional, Callable

############# CHANGE THIS ONLY #############
SIM_NUM = 1000 #Number of simulations you want to do !!!! Change this to a bigger number for better statistics.
SIM_TYPE = "reproducible" #("reproducible") each batch of the simulated games are reproducible, ("academic") all of your simulations have the same world seed, ("None") pure randomness
AI_TYPE = "all" #The type (complexity) of the AI that knows how to play the game. Can be (None (random moves), 0, 1, 2, 3, 4, 4.1, 5, 5.1, 6 or "all" to simulate all of them).
AI_MOVE_SPEED = 0 #How slow you want the AI to perform the moves (in miliseconds). Put 0 for simulations and 250 for normal speed game
STAT_REPORT = True #If True will generate a statistical report based on the AI type performance
COMPET_SELFPLAY = False #If True two specified AI types will battle each other "SIM_NUM" number of times
AI_TYPE_1 = 3
AI_TYPE_2 = 5.1
START_SEED = 42
########################################################################################
########################################################################################


@dataclass(frozen=True)
class GameConfig:
    sim_num: int = SIM_NUM
    sim_type: Optional[str] = SIM_TYPE
    ai_type: Any = AI_TYPE
    ai_move_speed: int = AI_MOVE_SPEED
    stat_report: bool = STAT_REPORT
    compet_selfplay: bool = COMPET_SELFPLAY
    ai_type_1: Any = AI_TYPE_1
    ai_type_2: Any = AI_TYPE_2
    start_seed: int = START_SEED
    report_base_dir: str = "reports"
    on_log: Optional[Callable[[str], None]] = None
    on_header: Optional[Callable[[Optional[str], Optional[str], Optional[str]], None]] = None
    on_done: Optional[Callable[[], None]] = None
    on_error: Optional[Callable[[], None]] = None



class GameGUI:
    def __init__(self, config: GameConfig):
        self.config = config

        #Initialize pygame once per GUI instance
        pygame.init()
        pygame.display.set_caption("Battleship Model Simulations")

        #Game window and square sizes and margins (indentations)
        self.sq_size = 40
        self.lr_margin = self.sq_size
        self.ud_margin = self.sq_size
        self.edge_margin = self.sq_size / 4

        #Game colors
        self.background = (40, 60, 60)
        self.grid_color = (255, 255, 255)
        self.ship_color = (255, 165, 0)
        blue = (50, 150, 200)
        red = (250, 100, 50)
        self.search_colors = {"U": self.background, "M": blue, "H": self.ship_color, "S": red}  # Unknown, Miss, Hit, Sunk

        self.font_game = pygame.font.SysFont('Arial', 22)
        self.font_game.set_bold(True)

        # Internal mutable state (no globals)
        self.start_seed = config.start_seed
        self.SCREEN = None

    ####################### HELPER METHODS ###############################################
    #Creates a visual heatmap for AI types that support it
    def draw_heatmap_panel(self, game, left=0, top=0, player=None):
        cell_w = self.sq_size
        surface = pygame.Surface((cell_w * 10, cell_w * 10))
        surface.fill(self.background)

        heatmap = (player.current_heatmap if player else game.player2.current_heatmap)
        if not heatmap:
            self.SCREEN.blit(surface, (left, top))
            return

        flat_values = [val for row in heatmap for val in row]
        valid_values = [v for v in flat_values if v != -float('inf') and v != 0]

        if not valid_values:
            self.SCREEN.blit(surface, (left, top))
            return

        vmin = min(valid_values)
        vmax = max(valid_values)

        real_max = max(valid_values)
        next_move = [(r, c) for r in range(10) for c in range(10)
                     if heatmap[r][c] == real_max and heatmap[r][c] != -float('inf')]

        def viridis_color(t):
            t = max(0.0, min(1.0, t))
            if t < 0.25:
                r = int(68 + (59 - 68) * (t / 0.25))
                g = int(1 + (82 - 1) * (t / 0.25))
                b = int(84 + (139 - 84) * (t / 0.25))
            elif t < 0.5:
                t2 = (t - 0.25) / 0.25
                r = int(59 + (33 - 59) * t2)
                g = int(82 + (145 - 82) * t2)
                b = int(139 + (140 - 139) * t2)
            elif t < 0.75:
                t2 = (t - 0.5) / 0.25
                r = int(33 + (94 - 33) * t2)
                g = int(145 + (201 - 145) * t2)
                b = int(140 + (98 - 140) * t2)
            else:
                t2 = (t - 0.75) / 0.25
                r = int(94 + (253 - 94) * t2)
                g = int(201 + (231 - 201) * t2)
                b = int(98 + (36 - 98) * t2)
            return (r, g, b)

        for r in range(10):
            for c in range(10):
                rect = pygame.Rect(c * cell_w, r * cell_w, cell_w, cell_w)
                pygame.draw.rect(surface, self.grid_color, rect, width=2)

                val = heatmap[r][c]

                if val == 0 or val == -float('inf'):
                    continue

                if (r, c) in next_move:
                    color = (0, 255, 0)
                else:
                    if vmax > vmin:
                        t = (val - vmin) / (vmax - vmin)
                    else:
                        t = 0.5
                    color = viridis_color(t)

                inner = rect.inflate(-8, -8)
                pygame.draw.rect(surface, color, inner)

        self.SCREEN.blit(surface, (left, top))

    #Creates the grid to play on (can be purely visual for placement, or with circles for hunting)
    def draw_grid(self, player, left=0, top=0, search=False):
        for r in range(10):
            for c in range(10):
                x = left + c * self.sq_size
                y = top + r * self.sq_size
                square = pygame.Rect(x, y, self.sq_size, self.sq_size)
                pygame.draw.rect(self.SCREEN, self.grid_color, square, width=2)

                if search:
                    x += self.sq_size // 2
                    y += self.sq_size // 2
                    pygame.draw.circle(self.SCREEN, self.search_colors[player.search[r][c]], (x, y), self.sq_size / 3)

    #Puts the ships created in the engine script on the grid (for visuals)
    def draw_ships(self, player, left=0, top=0):
        for ship in player.ships:
            # takes the staring coordinates of the created ship
            x = left + ship.column * self.sq_size + self.edge_margin
            y = top + ship.row * self.sq_size + self.edge_margin

            #If orientation is horizontal it makes the ship rectangle longer in the horizontal direction by ship.size. In other case it does the same in vertical scale
            if ship.orientation == "h":
                width = ship.size * self.sq_size - 2 * self.edge_margin
                height = self.sq_size - 2 * self.edge_margin
            else:
                width = self.sq_size - 2 * self.edge_margin
                height = ship.size * self.sq_size - 2 * self.edge_margin

            rect = pygame.Rect(x, y, width, height)
            pygame.draw.rect(self.SCREEN, self.ship_color, rect, border_radius=20)

    def draw_selfplay_separators_and_labels(
        self,
        x_sep: int,
        y_top_end: int,
        y_bottom_start: int,
        height: int,
        p1_center_x: int,
        p2_center_x: int,
        line_color=(255, 255, 255),
        line_width=6):

        y1a = int(self.edge_margin)
        y1b = int(y_top_end - 2)
        y2a = int(y_bottom_start + 2)
        y2b = int(height - self.edge_margin)

        #Top segment
        pygame.draw.line(self.SCREEN, line_color, (x_sep, y1a), (x_sep, y1b), width=line_width)
        #Bottom segment
        pygame.draw.line(self.SCREEN, line_color, (x_sep, y2a), (x_sep, y2b), width=line_width)

        #Labels (P1 / P2)
        gap_mid_y = int((y_top_end + y_bottom_start) / 2)

        def draw_pill_label(text: str, cx: int, cy: int):
            surf = self.font_game.render(text, True, (255, 255, 255))
            rect = surf.get_rect(center=(cx, cy))

            # semi-transparent dark "pill" behind text for readability
            pad_x, pad_y = 16, 10
            pill = pygame.Surface((rect.width + pad_x, rect.height + pad_y), pygame.SRCALPHA)
            pill.fill((0, 0, 0, 0))  # alpha
            pill_rect = pill.get_rect(center=(cx, cy))

            self.SCREEN.blit(pill, pill_rect)
            self.SCREEN.blit(surf, rect)

        draw_pill_label("P1", p1_center_x, gap_mid_y)
        draw_pill_label("P2", p2_center_x, gap_mid_y)


    def _log(self, msg: str):
        if self.config.on_log:
            self.config.on_log(msg)

    def _header(self, mode=None, ai=None, sim=None):
        if self.config.on_header:
            self.config.on_header(mode, ai, sim)

    def _ai_name(self, ai_type):
        names = {
            None: "Random Move AI",
            0: "Constraint-Aware AI",
            1: "No-Adjacency Rule AI",
            2: "No-Singleton Ships AI",
            3: "Probabilistic Sampling AI",
            4: "Bayesian Belief Sampling AI",
            4.1: "Heuristic Bayesian Sampling AI",
            5: "Probabilistic-Bayesian Hybrid AI",
            5.1: "Probabilistic-Heuristic Bayesian Hybrid AI",
        }
        return names.get(ai_type, str(ai_type))
    ########################################################################################

    def run(self):
        SIM_NUM = self.config.sim_num
        SIM_TYPE = self.config.sim_type
        AI_TYPE = self.config.ai_type
        AI_MOVE_SPEED = self.config.ai_move_speed
        STAT_REPORT = self.config.stat_report
        COMPET_SELFPLAY = self.config.compet_selfplay
        AI_TYPE_1 = self.config.ai_type_1
        AI_TYPE_2 = self.config.ai_type_2

        #Base size for one grid above, one grid below
        if COMPET_SELFPLAY:
            base_width = self.sq_size * 20 + self.lr_margin / 2
        else:
            base_width = self.sq_size * 10 + self.lr_margin / 2
        base_height = self.sq_size * 20 + self.ud_margin


        #Simulation initialization and AI types
        animating = True
        simulation_batch = {}
        player1_wins = 0
        player2_wins = 0
        selfplay_records = []


        if AI_TYPE == "all":
            ai_types = [None, 0, 1, 2, 3, 4, 4.1, 5, 5.1]
        else:
            ai_types = [AI_TYPE]

        #BOARD LAYOUT POSITIONS
        if COMPET_SELFPLAY:
            P1_SEARCH_LEFT = self.edge_margin
            P1_SEARCH_TOP = self.edge_margin

            P2_SEARCH_LEFT = self.sq_size * 10 + self.lr_margin + self.edge_margin
            P2_SEARCH_TOP = self.edge_margin

            P1_SHIPS_LEFT = self.edge_margin
            P1_SHIPS_TOP = 10 * self.sq_size + self.ud_margin

            P2_SHIPS_LEFT = self.sq_size * 10 + self.lr_margin + self.edge_margin
            P2_SHIPS_TOP = 10 * self.sq_size + self.ud_margin

        #Run the simulations with all specified AIs and specified seeding parameters
        for AI_TYPE in ai_types:
            if not COMPET_SELFPLAY:
                print("-------------- Simulating AI type {} --------------".format(AI_TYPE))
                self._log("==============================")
                self._log("{}".format(self._ai_name(AI_TYPE)))
                self._log("=======vvvvvvvvvvvvvvvvvv=======")
                self._header(mode="Batch Simulation", ai=self._ai_name(AI_TYPE), sim="0/{}".format(SIM_NUM))

            # Per agent reset
            sim_output = []
            iter_num = 0
            current_seed = self.start_seed
            pausing = False

            #Side heatmap included:
            if AI_TYPE in {3, 4, 4.1, 5, 5.1}:
                if COMPET_SELFPLAY:
                    P1_SHIPS_LEFT = self.edge_margin
                    P1_SHIPS_TOP = self.edge_margin

                    P1_SEARCH_LEFT = P1_SHIPS_LEFT + self.sq_size * 10 + self.lr_margin
                    P1_SEARCH_TOP = P1_SHIPS_TOP

                    P1_HEATMAP_LEFT = P1_SEARCH_LEFT + self.sq_size * 10 + self.lr_margin
                    P1_HEATMAP_TOP = P1_SHIPS_TOP

                    P2_SHIPS_LEFT = self.edge_margin
                    P2_SHIPS_TOP = P1_SHIPS_TOP + self.sq_size * 10 + self.ud_margin

                    P2_SEARCH_LEFT = P2_SHIPS_LEFT + self.sq_size * 10 + self.lr_margin
                    P2_SEARCH_TOP = P2_SHIPS_TOP

                    P2_HEATMAP_LEFT = P2_SEARCH_LEFT + self.sq_size * 10 + self.lr_margin
                    P2_HEATMAP_TOP = P2_SHIPS_TOP

                    width = self.sq_size * 10 * 3 + self.lr_margin * 4 + self.edge_margin * 2
                    height = self.sq_size * 10 * 2 + self.ud_margin * 3
                else:
                    width = base_width + self.sq_size * 11  #Add room for a 10x10 heatmap + margin
                    height = base_height
            else:
                if COMPET_SELFPLAY:
                    width = base_width + self.sq_size
                else:
                    width = base_width
                height = base_height

            #Set game window
            self.SCREEN = pygame.display.set_mode((width, height))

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
                    self.SCREEN.fill(self.background)

                    #AI moves
                    if COMPET_SELFPLAY:
                        #In competitive self-play, choose AI type per player
                        current_player = game.player1 if game.turn == 1 else game.player2
                        current_ai_type = AI_TYPE_1 if game.turn == 1 else AI_TYPE_2

                        if current_ai_type is None:
                            game.random_AI(current_player)
                        else:
                            game.basic_constrainted_AI(current_player, current_ai_type)
                    else:
                        #Normal (single-AI) mode
                        current_player = game.player1 if game.turn == 1 else game.player2
                        if AI_TYPE is None:
                            game.random_AI(current_player)
                        else:
                            game.basic_constrainted_AI(current_player, AI_TYPE)

                    #In self-play: change turn ONLY if the last shot was a miss and the game is not over
                    if COMPET_SELFPLAY and not game.over and not game.last_shot_was_hit:
                        game.turn = 3 - game.turn

                    #Move counter
                    if COMPET_SELFPLAY:
                        AI_move_count_surface = self.font_game.render("MOVE COUNT = {}".format((game.move_count + 1) // 2), True, (255, 255, 255))
                    else:
                        AI_move_count_surface = self.font_game.render("MOVE COUNT = {}".format(game.move_count), True, (255, 255, 255))

                    #Placing boards
                    if COMPET_SELFPLAY:
                        self.draw_grid(game.player1, left=P1_SEARCH_LEFT, top=P1_SEARCH_TOP, search=True)
                        self.draw_grid(game.player2, left=P2_SEARCH_LEFT, top=P2_SEARCH_TOP, search=True)

                        self.draw_ships(game.player1, left=P1_SHIPS_LEFT, top=P1_SHIPS_TOP)
                        self.draw_grid(game.player1, left=P1_SHIPS_LEFT, top=P1_SHIPS_TOP)

                        self.draw_ships(game.player2, left=P2_SHIPS_LEFT, top=P2_SHIPS_TOP)
                        self.draw_grid(game.player2, left=P2_SHIPS_LEFT, top=P2_SHIPS_TOP)

                        #Column separator X
                        x_sep = int(P1_SEARCH_LEFT + 10 * self.sq_size + self.lr_margin / 2)
                        y_top_end = int(P1_SEARCH_TOP + 10 * self.sq_size)   #Bottom of top search boards
                        y_bottom_start = int(P1_SHIPS_TOP)                   #Top of bottom ship boards

                        #Centers for labels in each column
                        p1_center_x = int(P1_SEARCH_LEFT + 5 * self.sq_size)
                        p2_center_x = int(P2_SEARCH_LEFT + 5 * self.sq_size)

                        self.draw_selfplay_separators_and_labels(
                            x_sep=x_sep,
                            y_top_end=y_top_end,
                            y_bottom_start=y_bottom_start,
                            height=height,
                            p1_center_x=p1_center_x,
                            p2_center_x=p2_center_x)

                    else:
                        self.draw_grid(game.player1, left=self.edge_margin, top=(10 * self.sq_size + self.ud_margin - self.edge_margin))
                        self.draw_grid(game.player2, left=self.edge_margin, top=self.edge_margin, search=True)
                        self.draw_ships(game.player1, left=self.edge_margin, top=(10 * self.sq_size + self.ud_margin - self.edge_margin))

                    #If AI_TYPE needs heatmap, show live heatmap to the right
                    if AI_TYPE in {3, 4, 4.1, 5, 5.1}:
                        if not COMPET_SELFPLAY:

                            title = self.font_game.render("SHIP PROBABILITY HEATMAP", True, (255, 255, 255))
                            hm_left = int(self.edge_margin + self.sq_size * 10 + self.lr_margin / 2)  # right of the AI grid
                            hm_top = int(self.edge_margin)
                            self.SCREEN.blit(title, (hm_left + 1.8 * self.sq_size, hm_top + 10 * self.sq_size))
                            self.draw_heatmap_panel(game, left=hm_left, top=hm_top)

                    if COMPET_SELFPLAY:
                        self.SCREEN.blit(AI_move_count_surface, (self.sq_size * 8 + self.edge_margin, self.sq_size * 10 + self.edge_margin))
                    else:
                        self.SCREEN.blit(AI_move_count_surface, (self.sq_size * 3 + self.edge_margin, self.sq_size * 10 + self.edge_margin / 1.4))

                    #Check game over status
                    if game.over is True:
                        if COMPET_SELFPLAY:
                            if game.turn == 1:
                                player1_wins += 1
                                self._log("Winner: Player 1")
                            else:
                                player2_wins += 1
                                self._log("Winner: Player 2")
                        total_moves = game.move_count
                        if COMPET_SELFPLAY:
                            winner = game.winner if hasattr(game, "winner") else game.turn

                            p1_shots = sum(1 for row in game.player1.search for cell in row if cell != "U")
                            p2_shots = sum(1 for row in game.player2.search for cell in row if cell != "U")

                            p1_hits = sum(1 for row in game.player1.search for cell in row if cell in ("H", "S"))
                            p2_hits = sum(1 for row in game.player2.search for cell in row if cell in ("H", "S"))

                            p1_misses = p1_shots - p1_hits
                            p2_misses = p2_shots - p2_hits

                            p1_acc = (p1_hits / p1_shots) if p1_shots > 0 else 0.0
                            p2_acc = (p2_hits / p2_shots) if p2_shots > 0 else 0.0

                            selfplay_records.append({
                                "moves": int(total_moves),
                                "winner": int(winner),
                                "p1_shots": int(p1_shots),
                                "p2_shots": int(p2_shots),
                                "p1_hits": int(p1_hits),
                                "p2_hits": int(p2_hits),
                                "p1_misses": int(p1_misses),
                                "p2_misses": int(p2_misses),
                                "p1_accuracy": float(p1_acc),
                                "p2_accuracy": float(p2_acc),
                            })

                        sim_output.append(total_moves)
                        iter_num += 1
                        if COMPET_SELFPLAY:
                            self._header(mode="AI vs AI Simulation", ai="{} vs {}".format(self._ai_name(AI_TYPE_1), self._ai_name(AI_TYPE_2)), sim="{}/{} | Score {}-{}".format(iter_num, SIM_NUM, player1_wins, player2_wins))

                        else:
                            self._header(sim="{}/{}".format(iter_num, SIM_NUM))

                        self._log("Simulation {} ended in {} moves".format(iter_num, total_moves))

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

        if STAT_REPORT and COMPET_SELFPLAY:
            self._log("[Saving] Statistical Reports")

            ai1_name = self._ai_name(AI_TYPE_1)
            ai2_name = self._ai_name(AI_TYPE_2)

            out_dir, plots_dir = Statistics_OUTPUT.create_ai_vs_ai_report_folders(base_dir=self.config.report_base_dir)

            Statistics_OUTPUT.write_ai_vs_ai_summary_pdf(
                selfplay_records=selfplay_records,
                output_dir=out_dir,
                plots_dir=plots_dir,
                ai1_name=ai1_name,
                ai2_name=ai2_name,
                sim_type=SIM_TYPE,
                start_seed=START_SEED,
            )

            Statistics_OUTPUT.plot_selfplay_move_distribution(
                selfplay_records=selfplay_records,
                output_dir=plots_dir,
                ai1_name=ai1_name,
                ai2_name=ai2_name,
            )

            Statistics_OUTPUT.plot_selfplay_shot_split_by_moves(
                selfplay_records=selfplay_records,
                output_dir=plots_dir,
                ai1_name=ai1_name,
                ai2_name=ai2_name,
            )

            Statistics_OUTPUT.plot_selfplay_accuracy_comparison(
                selfplay_records=selfplay_records,
                output_dir=plots_dir,
                ai1_name=ai1_name,
                ai2_name=ai2_name,
            )

            self._log("[Saved] Statistical Reports")
        if STAT_REPORT and not COMPET_SELFPLAY:
            self._log("[Saving] Statistical Reports")
            path1, path2 = Statistics_OUTPUT.create_report_folders(base_dir=self.config.report_base_dir)
            Statistics_OUTPUT.write_ai_stats_to_pdf(simulation_batch, output_dir=path1)
            Statistics_OUTPUT.plot_ai_move_distributions(simulation_batch, output_dir=path1)
            Statistics_OUTPUT.write_ai_comparison_report(simulation_batch, output_dir=path2)
            Statistics_OUTPUT.plot_ai_mean_moves(simulation_batch, output_dir=path2)
            Statistics_OUTPUT.plot_ai_boxplots(simulation_batch, output_dir=path2)
            self._log("[Saved] Statistical Reports")
        pygame.quit()


def run_game(config: GameConfig):
    try:
        GameGUI(config).run()
        if config.on_done:
            config.on_done()
    except Exception:
        if config.on_error:
            config.on_error()
        raise



#Backwards-compatible entrypoint
def start_game(SIM_NUM, SIM_TYPE, AI_TYPE, AI_MOVE_SPEED, STAT_REPORT, COMPET_SELFPLAY, AI_TYPE_1, AI_TYPE_2):
    run_game(GameConfig(
        sim_num=SIM_NUM,
        sim_type=SIM_TYPE,
        ai_type=AI_TYPE,
        ai_move_speed=AI_MOVE_SPEED,
        stat_report=STAT_REPORT,
        compet_selfplay=COMPET_SELFPLAY,
        ai_type_1=AI_TYPE_1,
        ai_type_2=AI_TYPE_2,
        start_seed=START_SEED
    ))
