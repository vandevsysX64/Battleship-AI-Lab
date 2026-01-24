import random
import numpy as np

types_of_ships = [5 ,4 ,3 ,3 ,2] #Can not be of size 1

#Used for creating the ships
#It automatically creates ships with random orientation in random locations (no ship placement ability for users)
class Ship:
    def __init__(self, size):
        self.size = size
        self.orientation = random.choice(["h", "v"])
        if self.orientation == "h":
            self.row = random.randrange(0, 10)
            self.column = random.randrange(0, 10 - size + 1)
        else:
            self.row = random.randrange(0, 10 - size + 1)
            self.column = random.randrange(0, 10)
        
        self.index = self.compute_index()
    
    def compute_index(self):
        if self.orientation == "h":
            return [(self.row, self.column + i) for i in range(self.size)]
        elif self.orientation == "v":
            return [(self.row + i, self.column) for i in range(self.size)]

#Used for placing the ships on the table grid
class Player:
    def __init__(self):
        self.ships = [] #Location coordinates for all placed ships
        self.search = [["U"]*10 for i in range(10)] #Search grid of the specific player
        self.place(sizes = types_of_ships) #What ships you want to put on the table (numbers are the sizes(lengths))
        self.index = [cell for ship in self.ships for cell in ship.index]
        self.ships_left = types_of_ships.copy()
        self.already_checked = set()
        self.next_move = []
        self.last_move = None
        self.forbidden = set()
        self.current_heatmap = None

    def place(self, sizes):
        for size in sizes:
            placed = False

            #Checks 2 criterions 
            # -if there is already a ship on the newly added ships cells 
            # -if there is a ship on the nearby cells to the newly added ship(not diagonal cells)
            while not placed:
                ship = Ship(size)
                possible = True
                for i in ship.index:
                    for placed_ship in self.ships:
                        left_cells = [(cell[0] - 1, cell[1]) for cell in placed_ship.index]
                        right_cells = [(cell[0] + 1, cell[1]) for cell in placed_ship.index]
                        up_cells = [(cell[0], cell[1] - 1) for cell in placed_ship.index]
                        down_cells = [(cell[0], cell[1] + 1) for cell in placed_ship.index]
                        if i in placed_ship.index:    #not on another ship
                            possible = False
                            break
                        elif i in right_cells or i in left_cells or i in down_cells or i in up_cells: #not adjacent to another ship
                            possible = False
                            break
                
                if possible:
                    self.ships.append(ship)
                    placed = True


#Puts the created Ships on the GUI
#Starts the game every time you call this class
#Has main moving logic and all AI agent methods in it
#There is no turn changing in the simulation script (you can find it in the main game)
class Game:
    def __init__(self, SEED = None):
        random.seed(SEED)
        np.random.seed(SEED)
        self.player1 = Player() #User (only placed ships no search grid for simulation scripts)
        self.player2 = Player() #AI
        self.over = False
        self.move_count = 0
        self.turn = 2 # or 1
        self.winner = None
        self.last_shot_was_hit = False

    
    def make_move(self, cell):
        if self.turn == 2:
            player = self.player2 #AI starts
            enemy = self.player1
        else:
            player = self.player1 #AI starts
            enemy = self.player2

        r, c = cell
        is_hit = cell in enemy.index
        player.search[r][c] = "H" if is_hit else "M"
        self.last_shot_was_hit = is_hit

        #Mark sunk ships
        if player.search[r][c] == "H":
            for ship in enemy.ships:
                if all(player.search[x[0]][x[1]] in ("H", "S") for x in ship.index): #all of ship hit (found sunken ship)
                    if len(ship.index) in player.ships_left and cell in ship.index: #was the one we JUST hit
                        player.ships_left.remove(len(ship.index))

                    for x in ship.index:
                        player.search[x[0]][x[1]] = "S"

        self.move_count += 1

        # Game over?
        enemy_cells = (x for s in enemy.ships for x in s.index)
        if all(player.search[x[0]][x[1]] != "U" for x in enemy_cells):
            self.over = True
            self.winner = self.turn

#########################################################################################################################################################
####### AI THAT DOES RANDOM MOVES EACH TURN #############################################################################################################

    def random_AI(self, player):
        if self.over:
            self.winner = self.turn
            return
        search = player.search
        possible = [(r, c) for r in range(10) for c in range(10) if search[r][c] == "U"]
        if possible:
            self.make_move(random.choice(possible)) #Make random possible move
    
#########################################################################################################################################################
####### HELPER FUNCTIONS ################################################################################################################################

    def mark_forbidden_around_sunk(self, cell, player):
        r, c = cell
        S = player.search
        F = player.forbidden
        
        neighbors = [
        (r, c-1),  # left
        (r, c+1),  # right
        (r-1, c),  # up
        (r+1, c)   # down
    ]

        for nr, nc in neighbors:
            if 0 <= nr < 10 and 0 <= nc < 10:
                if (nr, nc) not in F and S[nr][nc] == "U":
                    F.add((nr, nc))
            
#---------------------------------------------------------------------------------------------------------------------------------Probabilistic
    def score_cell(self, cell, ship_length, player):
        r, c = cell
        points = 0
        S = player.search
        F = player.forbidden

        #Vertical up
        ok = True
        for i in range(ship_length):
            nr = r - i
            nc = c
            if not (0 <= nr < 10):
                ok = False
                break
            if S[nr][nc] != "U" or (nr, nc) in F:
                ok = False
                break
        if ok:
            points += 1

        #Vertical down
        ok = True
        for i in range(ship_length):
            nr = r + i
            nc = c
            if not (0 <= nr < 10):
                ok = False
                break
            if S[nr][nc] != "U" or (nr, nc) in F:
                ok = False
                break
        if ok:
            points += 1

        #Horizontal left
        ok = True
        for i in range(ship_length):
            nr = r
            nc = c - i
            if not (0 <= nc < 10):
                ok = False
                break
            if S[nr][nc] != "U" or (nr, nc) in F:
                ok = False
                break
        if ok:
            points += 1

        #Horizontal right
        ok = True
        for i in range(ship_length):
            nr = r
            nc = c + i
            if not (0 <= nc < 10):
                ok = False
                break
            if S[nr][nc] != "U" or (nr, nc) in F:
                ok = False
                break
        if ok:
            points += 1
        
        return points

    def generate_heatmap(self, possible_ships, possible_cells, player):
        heatmap = [[0 for _ in range(10)] for _ in range(10)]
        
        for cell in possible_cells:
            points = 0
            for ship_length in sorted(possible_ships, reverse=True):
                points += self.score_cell(cell, ship_length, player)
            
            r, c = cell
            heatmap[r][c] = points
        return heatmap
    
#---------------------------------------------------------------------------------------------------------------------------------Bayesian
    def build_domains(self, player):                                #domains: dict like {
        search = player.search                                      #"5":  [ [cells...], [cells...], ... ],
        # M = set(i for i, c in enumerate(search) if c == "M")      #"4":  [ ... ],
        # S = set(i for i, c in enumerate(search) if c == "S")      #"3a": [ ... ],
        BLOCKED = set()                                             #"3b": [ ... ],
                                                                    #"2":  [ ... ],
        possible = []
        
        for r in range(10):
            for c in range(10):
                if search[r][c] in ("M", "S") or (r, c) in player.forbidden:
                    BLOCKED.add((r, c))
                if search[r][c] in ("U", "H"):
                    possible.append((r, c))

        #Prepare domain dictionary
        domains = {}
        three_seen = 0
        for size in player.ships_left:
            if size == 3:
                three_seen += 1
                key = "3a" if three_seen == 1 else "3b"
            else:
                key = str(size)
            domains[key] = []

        #Helpers to build placements
        def place_h(r, c, L):
            if c + (L - 1) > 9:
                return None
            cells = [(r, c + k) for k in range(L)]
            for cell in cells:
                if cell in BLOCKED:
                    return None
            return cells

        def place_v(r, c, L):
            if r + (L - 1) > 9:
                return None
            cells = [(r + k, c) for k in range(L)]
            for cell in cells:
                if cell in BLOCKED:
                    return None
            return cells

        #Build domains: iterate possible cells, try each remaining ship RIGHT & DOWN
        three_used = 0
        for size in player.ships_left:
            if size == 3:
                three_used += 1
                key = "3a" if three_used == 1 else "3b"
            else:
                key = str(size)

            dom = domains[key]
            for r, c in possible:
                h_cells = place_h(r, c, size)
                if h_cells is not None:
                    dom.append(h_cells)
                v_cells = place_v(r, c, size)
                if v_cells is not None:
                    dom.append(v_cells)
        return domains

    def all_valid_placements(self, domains, player, enforce_no_touch=True, max_solutions=None):  
        def n4(cell):
            r, c = cell
            res = []
            if c > 0:
                res.append((r, c - 1))
            if c < 9:
                res.append((r, c + 1))
            if r > 0:
                res.append((r - 1, c))
            if r < 9:
                res.append((r + 1, c))
            return res

        def touch_set(cells):
            t = set()
            for cell in cells:
                for j in n4(cell):
                    t.add(j)
            return t

        #Hits must be covered exactly once
        search = player.search
        hits = set((r, c) for r in range(10) for c in range(10) if search[r][c] == "H")

        #Order variables by MRV (smallest domain first)
        var_order = sorted(domains.keys(), key=lambda k: len(domains[k]))

        #For speed, pre-convert each placement to set
        domain_sets = {k: [set(p) for p in domains[k]] for k in var_order}
        solutions = []

        #Quick forward feasibility: check each hit is present in at least one placement across all ships
        for h in hits:
            can_cover = any(h in p for k in var_order for p in domain_sets[k])
            if not can_cover:
                return []  #Impossible immediately

        #Check if hit h can still be covered by some remaining ship (from idx onward)
        def still_coverable(h, idx, occupied, n4occ):
            for vi in range(idx, len(var_order)):
                key = var_order[vi]
                for p in domain_sets[key]:
                    if h in p and not (p & occupied) and (not enforce_no_touch or not (p & n4occ)):
                        return True
            return False
        
        #Basic forward checking: ensure every remaining ship still has at least one placement
        def future_has_any_option(idx, occupied, n4occ):
            for vi in range(idx, len(var_order)):
                key = var_order[vi]
                ok = False
                for p in domain_sets[key]:
                    if not (p & occupied) and (not enforce_no_touch or not (p & n4occ)):
                        ok = True
                        break
                if not ok: # even 1 ship no option = > false
                    return False
            return True

        def backtrack(idx, occupied, n4occ):
            #Stop if we found enough
            if max_solutions is not None and len(solutions) >= max_solutions:
                return

            #All ships assigned -> check hits covered
            if idx == len(var_order):
                if hits.issubset(occupied):
                    sol = sorted(list(occupied))
                    solutions.append(sol)
                return
            key = var_order[idx]

            #Simple value ordering: try placements that cover more uncovered hits first
            uncovered_hits = hits - occupied
            candidates = domain_sets[key]

            #Re-order candidates
            scored = []
            for p in candidates:
                if (p & occupied):  #Overlap -> skip later anyway
                    score = -1
                else:
                    cover = len(p & uncovered_hits)
                    score = cover
                scored.append((score, p))
            scored.sort(reverse=True, key=lambda x: x[0])  #High score first

            for _, p in scored:
                #Overlap check
                if p & occupied:
                    continue
                #No-touch with already placed ships
                if enforce_no_touch and (p & n4occ):
                    continue

                new_occupied = occupied | p
                new_n4 = n4occ | touch_set(p) if enforce_no_touch else n4occ

                #Fast hit feasibility: every remaining hit must remain coverable
                for h in hits:
                    if h in new_occupied:
                        continue
                    if not still_coverable(h, idx + 1, new_occupied, new_n4):
                        break
                else:
                    #Forward check: each remaining ship must have at least one valid placement
                    if not future_has_any_option(idx + 1, new_occupied, new_n4):
                        continue
                    backtrack(idx + 1, new_occupied, new_n4)

        backtrack(0, set(), set())
        return solutions

    def bayesian_inference(self, hit_cells, miss_cells, player, heuristics = False):
        samples = self.all_valid_placements(self.build_domains(player), player, enforce_no_touch=True, max_solutions=2000)
        inference = [[0 for _ in range(10)] for _ in range(10)]
        for sample in samples:
            for cell in sample:
                r, c = cell
                if cell not in hit_cells:
                    points = 1  
                    if heuristics:
                        r, c = cell
                        if any(x in hit_cells and 0<=x[1]<10 for x in ((r, c-1), (r, c+1))):
                            points += 120
                        
                        #Vertical neighbors (Distance 1) (+120)
                        if any(x in hit_cells and 0<=x[0]<10 for x in ((r-1, c), (r+1, c))):
                            points += 120

                        #Horizontal neighbors (Distance 2) (+30)
                        if any(x in hit_cells and 0<=x[1]<10 for x in ((r, c-2), (r, c+2))):
                            points += 30
                        
                        #Vertical neighbors (Distance 2) (+30)
                        if any(x in hit_cells and 0<=x[0]<10 for x in ((r-2, c), (r+2, c))):
                            points += 30
                        
                        #Miss Horizontal (Distance 1) (-30)
                        if any(x in miss_cells and 0<=x[1]<10 for x in ((r, c-1), (r, c+1))):
                            points -= 30
                        
                        #Miss Vertical (Distance 1) (-30)
                        if any(x in miss_cells and 0<=x[0]<10 for x in ((r-1, c), (r+1, c))):
                            points -= 30
                    inference[r][c] += points

            
        if not samples:
            candidates = [(r, c) for r in range(10) for c in range(10) if player.search[r][c] == "U"]
            return random.choice(candidates) if candidates else None

        player.current_heatmap = inference
        #Choose only among cells that are still UNKNOWN and that got some score
        candidate_cells = [
            (r, c)
            for r in range(10)
            for c in range(10)
            if player.search[r][c] == "U" and inference[r][c] != 0
        ]

        if not candidate_cells:
            candidate_cells = [
                (r, c)
                for r in range(10)
                for c in range(10)
                if player.search[r][c] == "U"
            ]

        max_cell = max(candidate_cells, key=lambda rc: inference[rc[0]][rc[1]])
        return max_cell

    def add_if_valid(self, r, c, player): # for basic_constrained_AI method
        if 0 <= r < 10 and 0 <= c < 10:
            if player.search[r][c] == "U":
                player.next_move.append((r, c))
    
#########################################################################################################################################################
####### AI WITH MULTIPLE VARIATIONS #####################################################################################################################

    # No "AI_type" - AI that understands neighboring cell logic (if you got a hit next cell is going to be next to it) and feels when the ship was sunk.
    # "AI_type = 1" - Same as no type + knows that there can`t be a ship next to a sunken ship.
    # "AI_type = 2" - Same as type 1 + knows that there is no ship of size 1.
    # "AI_type = 3" - Knows everything mentioned above + how many ships of each size are left. Creates a separate "HEATMAP" of where a possible ship might be located.
    # "AI_type = 4" - Knows every rule of this game and works buy creating 500 belief states based on the current table state, and then gives cells probabilities based on those belief states. (Bayesian method)
    # "AI_type = 4.1" - Same as type 4 but is given more heuistical information (cells next to hit cells have higher probability, cells neighboring 2 Miss cells have lower probability). (Bayesian + heuristics)
    # "AI_type = 5" - A hybrid model which starts the game with type 3 until it finds it`s first hit, then changes to type 4. (Bayesian + probabilistic)
    # "AI_type = 5.1" - Same as type 5, but instead of type 4 it changes to type 4.1. (Bayesian + probabilistic + heuristics)

    def basic_constrainted_AI(self, player, AI_type = None):
        search = player.search
        hits = [(r, c) for r in range(10) for c in range(10) if search[r][c] == "H" and (r, c) not in player.already_checked]
        sunken = [(r, c) for r in range(10) for c in range(10) if search[r][c] == "S"]
        possible = None
        move = None
        
        if AI_type == 0:
            possible = [(r, c) for r in range(10) for c in range(10) if search[r][c] == "U"]
            
        if AI_type == 1:
            for h in sunken:
                self.mark_forbidden_around_sunk(h, player)
            possible = [(r, c) for r in range(10) for c in range(10) if search[r][c] == "U" and (r, c) not in player.forbidden]

        elif AI_type == 2:
            for h in sunken:
                self.mark_forbidden_around_sunk(h, player)
            possible = [(r, c) for r in range(10) for c in range(10) if search[r][c] == "U" and (r, c) not in player.forbidden and (r % 2) == (c % 2)]

        if AI_type == 3:
            for h in sunken:
                self.mark_forbidden_around_sunk(h, player)
            possible_unmarked = [(r, c) for r in range(10) for c in range(10) if search[r][c] == "U"]
            heatmap = self.generate_heatmap(player.ships_left, possible_unmarked, player)
            player.current_heatmap = heatmap

        elif AI_type == 4 or AI_type == 4.1:
            for h in sunken:
                self.mark_forbidden_around_sunk(h, player)
            hits = [(r,c) for r in range(10) for c in range(10) if search[r][c] == "H"]
            misses = [(r,c) for r in range(10) for c in range(10) if search[r][c] == "M"]

            if AI_type == 4:
                move = self.bayesian_inference(hits, misses, player)
            elif AI_type == 4.1:
                move = self.bayesian_inference(hits, misses, player, heuristics=True)
            if move is not None:
                self.make_move(move)
            else:
                self.random_AI(player)

        elif AI_type == 5 or AI_type == 5.1:
            for h in sunken:
                self.mark_forbidden_around_sunk(h, player)
            possible = [(r,c) for r in range(10) for c in range(10) if search[r][c] == "U"]
            hits = [(r,c) for r in range(10) for c in range(10) if search[r][c] == "H"]
            misses = [(r,c) for r in range(10) for c in range(10) if search[r][c] == "M"]

            if not hits and len(possible)>70:
                heatmap = self.generate_heatmap(player.ships_left, possible, player)
                player.current_heatmap = heatmap
                max_val = -1
                max_cell = None
                for r in range(10):
                    for c in range(10):
                        if heatmap[r][c] > max_val:
                            max_val = heatmap[r][c]
                            max_cell = (r, c)
                if max_cell:
                    self.make_move(max_cell)
            else:
                if AI_type == 5:
                    move = self.bayesian_inference(hits, misses, player)
                elif AI_type == 5.1:
                    move = self.bayesian_inference(hits, misses, player, heuristics=True)
                if move is not None:
                    self.make_move(move)
                else:
                    self.random_AI(player)


        if AI_type not in {4, 4.1, 5, 5.1}:
            #Checking if there was a hit and adding all neighboring cells to the list
            if hits:
            
                hit = hits.pop()
                hr, hc = hit
                if player.last_move:
                    lr, lc = player.last_move
                
                if hit not in player.already_checked:
                    player.already_checked.add(hit) #processing a hit 
                    
                    if player.last_move == None:   #first hit on a ship
                        #vertical neighbors
                        self.add_if_valid(hr-1, hc, player)
                        self.add_if_valid(hr+1, hc, player)
                        #horizontal neighbors
                        self.add_if_valid(hr, hc-1, player)
                        self.add_if_valid(hr, hc+1, player)

                        player.last_move = hit
                    
                    elif hc == lc: #going vertically
                        if hr < lr:      #new hit is above old hit
                            self.add_if_valid(hr-1, hc, player)
                            self.add_if_valid(lr+1, lc, player)
                        elif hr > lr:    #new hit is below old hit
                            self.add_if_valid(hr+1, hc, player)
                            self.add_if_valid(lr-1, lc, player)

                        player.last_move = hit

                    elif hr == lr: #going horizontally
                        if hc < lc:      #new hit is left to old hit
                            self.add_if_valid(hr, hc-1, player)
                            self.add_if_valid(lr, lc+1, player)
                        elif hc > lc:    #new hit is right to old hit
                            self.add_if_valid(hr, hc+1, player)
                            self.add_if_valid(lr, lc-1, player)

                        player.last_move = hit
                        
            if player.last_move: 
                lr, lc = player.last_move
                if player.search[lr][lc] == "S": #last move sunk the ship
                    player.last_move = None
                    player.next_move = []

            if player.next_move: #there are still moves to do
                move = player.next_move.pop()
                self.make_move(move)
            
            elif not player.next_move and AI_type == 3:
                max_val = -1
                max_cell = None
                for r in range(10):
                    for c in range(10):
                        if heatmap[r][c] > max_val:
                            max_val = heatmap[r][c]
                            max_cell = (r, c)
                if max_cell:
                    self.make_move(max_cell)

            else:
                if not self.over:
                    if not possible:
                        #ultimate fallback: any UNKNOWN at all
                        possible = [(r, c) for r in range(10) for c in range(10) if search[r][c] == "U"]
                    if possible:
                        self.make_move(random.choice(possible))
#########################################################################################################################################################
