###THERE NOT A SINGLE LINE OF CODE WRITTEN BY CHAT-GPT OR ANY OTHER AI MODEL###

import random
types_of_ships = [5 ,4 ,3 ,3 ,2] #Can not be of size 1

#Used for creating the ships
#It automatically creates ships with random orientation in random locations (no ship placement ability for users)
class Ship:
    def __init__(self, size):
        self.row = random.randrange(0,9)
        self.column = random.randrange(0,9)
        self.size = size
        self.orientation = random.choice(["h", "v"])
        self.index = self.compute_index()
    
    def compute_index(self):
        start_index = self.row * 10 + self.column
        if self.orientation == "h":
            return [start_index + i for i in range(self.size)]
        elif self.orientation == "v":
            return [start_index + i*10 for i in range(self.size)]

#Used for placing the ships on the table grid
class Player:
    def __init__(self):
        self.ships = [] #Location coordinates for all placed ships
        self.search = ["U" for i in range(100)] #Search grid of the specific player
        self.place(sizes = types_of_ships) #What ships you want to put on the table (numbers are the sizes(lengths))
        self.index = [cell for ship in self.ships for cell in ship.index]

    def place(self, sizes):
        for size in sizes:
            placed = False

            #Checks 4 criterions 
            # -if ship with this size and starting cell location will fit on board 
            # -if the ship will be cut and placed on different rows if it does not fit 
            # -if there is already a ship on the newly added ships cells 
            # -if there is a ship on the nearby cells to the newly added ship(not diagonal cells)
            while not placed:
                ship = Ship(size)
                possible = True
                for i in ship.index:
                    if i >=100:
                        possible = False
                        break
                
                    new_row = i//10
                    new_column = i%10
                    if new_row != ship.row and new_column != ship.column:
                        possible = False
                        break

                    for placed_ship in self.ships:
                        left_cell = [number - 1 for number in placed_ship.index]
                        right_cell = [number + 1 for number in placed_ship.index]
                        up_cell = [number - 10 for number in placed_ship.index]
                        down_cell = [number + 10 for number in placed_ship.index]
                        if i in placed_ship.index:
                            possible = False
                            break
                        elif i in right_cell or i in left_cell or i in down_cell or i in up_cell:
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
    def __init__(self):
        self.player1 = Player() #User (only placed ships no search grid for simulation scripts)
        self.player2 = Player() #AI
        self.over = False
        self.move_count = 0
        self.already_checked = []
        self.next_move = []
        self.last_move = None
        self.ship_orient = None
        self.forbidden = set()
        self.ships_left = types_of_ships.copy()
        self.current_heatmap = None
    
    def make_move(self, i):
        player = self.player2 #AI starts
        enemy = self.player1

        player.search[i] = "H" if i in enemy.index else "M"

        # Mark sunk ships
        if player.search[i] == "H":
            for ship in enemy.ships:
                if all(player.search[x] != "U" for x in ship.index):
                    if len(ship.index) in self.ships_left and i in ship.index:
                        self.ships_left.remove(len(ship.index))
                    for x in ship.index:
                        player.search[x] = "S"

        self.move_count += 1

        # Game over?
        enemy_cells = (x for s in enemy.ships for x in s.index)
        if all(player.search[x] != "U" for x in enemy_cells):
            self.over = True
#########################################################################################################################################################
####### AI THAT DOES RANDOM MOVES EACH TURN #############################################################################################################

    def random_AI(self):
        if self.over:
            return
        search = self.player2.search
        possible = [i for i, cell in enumerate(search) if cell == "U"]
        if len(possible) > 0:
            self.make_move(random.choice(possible)) #Make random possible move
    
#########################################################################################################################################################
####### HELPER FUNCTIONS ################################################################################################################################

    def mark_forbidden_around_sunk(self, h):
        if 0<=h-1<100 and (h//10 == (h-1)//10) and h-1 not in self.forbidden and self.player2.search[h-1] == "U":
            self.forbidden.add(h - 1)
        if 0<=h+1<100 and (h//10 == (h+1)//10)and h+1 not in self.forbidden and self.player2.search[h+1] == "U":
            self.forbidden.add(h + 1)
        if 0<=h-10<100 and h-10 not in self.forbidden and self.player2.search[h-10] == "U":
            self.forbidden.add(h - 10)
        if 0<=h+10<100 and h+10 not in self.forbidden and self.player2.search[h+10] == "U":
            self.forbidden.add(h + 10)
            
#---------------------------------------------------------------------------------------------------------------------------------Probabilistic
    def score_cell(self, cell, ship_length):
        points = 0
        S = self.player2.search
        F = self.forbidden

        # Vertical up (step -10)
        if all(0 <= x < 100 and S[x] == "U" and x not in F
            for x in range(cell, cell - 10 * ship_length, -10)):
            points += 1

        # Vertical down (step +10)
        if all(0 <= x < 100 and S[x] == "U" and x not in F
            for x in range(cell, cell + 10 * ship_length, 10)):
            points += 1

        # Horizontal left (step -1)
        if all(0 <= x < 100 and S[x] == "U" and x not in F and x // 10 == cell // 10
            for x in range(cell, cell - ship_length, -1)):
            points += 1

        # Horizontal right (step +1)
        if all(0 <= x < 100 and S[x] == "U" and x not in F and x // 10 == cell // 10
            for x in range(cell, cell + ship_length, 1)):
            points += 1

        return points

    def generate_heatmap(self, possible_ships, possible_cells):
        heatmap = {}
        for cell in possible_cells:
            points = 0
            for ship in sorted(possible_ships, reverse=True):
                points = points + self.score_cell(cell, ship)
            heatmap[cell] = points
        return heatmap
    
#---------------------------------------------------------------------------------------------------------------------------------Bayesian
    def build_domains(self):                                        #domains: dict like {
        search = self.player2.search                                #"5":  [ [cells...], [cells...], ... ],
        M = set(i for i, c in enumerate(search) if c == "M")        #"4":  [ ... ],
        S = set(i for i, c in enumerate(search) if c == "S")        #"3a": [ ... ],
        BLOCKED = M | S | self.forbidden                            #"3b": [ ... ],
                                                                    #"2":  [ ... ],
        possible = [i for i, c in enumerate(search) if c in ("U", "H")]

        #Prepare domain dictionary
        domains = {}
        three_seen = 0
        for size in self.ships_left:
            if size == 3:
                three_seen += 1
                key = "3a" if three_seen == 1 else "3b"
            else:
                key = str(size)
            domains[key] = []

        #Helpers to build placements
        def place_h(c, L):
            #No row wrapping
            if (c % 10) + (L - 1) > 9:
                return None
            cells = [c + k for k in range(L)]
            for x in cells:
                if x // 10 != c // 10 or x in BLOCKED:
                    return None
            return cells

        def place_v(c, L):
            if (c // 10) + (L - 1) > 9:
                return None
            cells = [c + 10 * k for k in range(L)]
            for x in cells:
                if x < 0 or x >= 100 or x in BLOCKED:
                    return None
            return cells

        #Build domains: iterate possible cells, try each remaining ship RIGHT & DOWN
        three_used = 0
        for size in self.ships_left:
            if size == 3:
                three_used += 1
                key = "3a" if three_used == 1 else "3b"
            else:
                key = str(size)

            dom = domains[key]
            for c in possible:
                h_cells = place_h(c, size)
                if h_cells is not None:
                    dom.append(h_cells)
                v_cells = place_v(c, size)
                if v_cells is not None:
                    dom.append(v_cells)
        return domains



    def all_valid_placements(self, domains, enforce_no_touch=True, max_solutions=None):  
        # --- helpers ---
        def n4(cell):
            res = []
            # left/right with row check to avoid wrap
            if cell % 10 != 0:
                res.append(cell - 1)
            if cell % 10 != 9:
                res.append(cell + 1)
            # up/down
            if cell - 10 >= 0:
                res.append(cell - 10)
            if cell + 10 < 100:
                res.append(cell + 10)
            return res

        def touch_set(cells):
            # 4-neighbors of a set of cells
            t = set()
            for i in cells:
                for j in n4(i):
                    t.add(j)
            return t

        # hits must be covered exactly once (no-overlap implies "once")
        search = self.player2.search
        hits = set(i for i, c in enumerate(search) if c == "H")

        # order variables by MRV (smallest domain first)
        var_order = sorted(domains.keys(), key=lambda k: len(domains[k]))

        # for speed, pre-convert each placement to set (we will still return lists in the final solutions)
        domain_sets = {k: [set(p) for p in domains[k]] for k in var_order}

        solutions = []

        # quick forward feasibility: check each hit is present in at least one placement across all ships
        for h in hits:
            can_cover = any(h in p for k in var_order for p in domain_sets[k])
            if not can_cover:
                return []  # impossible immediately

        def still_coverable(h, idx, occupied, n4occ):
            """Check if hit h can still be covered by some remaining ship (from idx onward)."""
            for vi in range(idx, len(var_order)):
                key = var_order[vi]
                for p in domain_sets[key]:
                    if h in p and not (p & occupied) and (not enforce_no_touch or not (p & n4occ)):
                        return True
            return False

        def future_has_any_option(idx, occupied, n4occ):
            """Basic forward checking: ensure every remaining ship still has at least one placement."""
            for vi in range(idx, len(var_order)):
                key = var_order[vi]
                ok = False
                for p in domain_sets[key]:
                    if not (p & occupied) and (not enforce_no_touch or not (p & n4occ)):
                        ok = True
                        break
                if not ok:
                    return False
            return True

        def backtrack(idx, occupied, n4occ):
            # stop if we found enough
            if max_solutions is not None and len(solutions) >= max_solutions:
                return

            # all ships assigned → check hits covered
            if idx == len(var_order):
                if hits.issubset(occupied):
                    sol = sorted(list(occupied))
                    solutions.append(sol)
                return

            key = var_order[idx]

            # simple value ordering: try placements that cover more uncovered hits first
            uncovered_hits = hits - occupied
            candidates = domain_sets[key]

            # re-order candidates (not required, but helps)
            scored = []
            for p in candidates:
                if (p & occupied):  # overlap -> skip later anyway
                    score = -1
                else:
                    cover = len(p & uncovered_hits)
                    score = cover
                scored.append((score, p))
            scored.sort(reverse=True, key=lambda x: x[0])  # high score first

            for _, p in scored:
                # overlap check
                if p & occupied:
                    continue

                # no-touch with already placed ships
                if enforce_no_touch and (p & n4occ):
                    continue

                new_occupied = occupied | p
                new_n4 = n4occ | touch_set(p) if enforce_no_touch else n4occ

                # fast hit feasibility: every remaining hit must remain coverable
                for h in hits:
                    if h in new_occupied:
                        continue
                    if not still_coverable(h, idx + 1, new_occupied, new_n4):
                        break
                else:
                    # forward check: each remaining ship must have at least one valid placement
                    if not future_has_any_option(idx + 1, new_occupied, new_n4):
                        continue

                    backtrack(idx + 1, new_occupied, new_n4)

        backtrack(0, set(), set())
        return solutions

    def bayesian_inference(self, hit_cells, miss_cells, heuristics = False):
        samples = self.all_valid_placements(self.build_domains(), enforce_no_touch=True, max_solutions=500)
        inference = {}
        for sample in samples:
            for cell in sample:
                if cell not in hit_cells:
                    points = 0
                    points += 1
                    if heuristics:
                        if any(x in hit_cells and x//10 == cell//10 and 100>cell>=0 for x in (cell+1, cell-1)):
                            points += 120
                        if any(x in hit_cells and 100>x>=0 for x in (cell+10, cell-10)):
                            points += 120
                        
                        if any(x in hit_cells and x//10 == cell//10 and 100>cell>=0 for x in (cell+2, cell-2)):
                            points += 30
                        if any(x in hit_cells and 100>x>=0 for x in (cell+20, cell-20)):
                            points += 30

                        if any(x in miss_cells and x//10 == cell//10 and 100>cell>=0 for x in (cell+1, cell-1)):
                            points -= 30
                        if any(x in miss_cells and 100>x>=0 for x in (cell+10, cell-10)):
                            points -= 30
                    inference[cell] = points
            
        if not samples:
            candidates = [i for i, v in enumerate(self.player2.search) if v == "U"]
            return random.choice(candidates) if candidates else None

        self.current_heatmap = inference
        print(max(self.current_heatmap, key = self.current_heatmap.get))
        return max(self.current_heatmap, key = self.current_heatmap.get)

#########################################################################################################################################################
####### A BIT MORE COMPLEX AI WITH MULTIPLE VARIATIONS ##################################################################################################

    # No "AI_type" - AI that understands neighboring cell logic (if you got a hit next cell is going to be next to it) and feels when the ship was sunk.
    # "AI_type = 1" - Same as no type + knows that there can`t be a ship next to a sunken ship.
    # "AI_type = 2" - Same as type 1 + knows that there is no ship of size 1.
    # "AI_type = 3" - Knows everything mentioned above + how many ships of each size are left. Creates a separate "HEATMAP" of where a possible ship might be located.
    # "AI_type = 4" - Knows every rule of this game and works buy creating 500 belief states based on the current table state, and then gives cells probabilities based on those belief states. (Bayesian method)
    # "AI_type = 4.1" - Same as type 4 but is given more heuistical information (cells next to hit cells have higher probability, cells neighboring 2 Miss cells have lower probability). (Bayesian + heuristics)
    # "AI_type = 5" - A hybrid model which starts the game with type 3 until it finds it`s first hit, then changes to type 4. (Bayesian + probabilistic)
    # "AI_type = 5.1" - Same as type 5, but instead of type 4 it changes to type 4.1. (Bayesian + probabilistic + heuristics)
    # "AI_type = 6" - 
    # "AI_type = 7" -

    def basic_constrainted_AI(self, AI_type = None):
        search = self.player2.search
        hits = [i for i, cell in enumerate(search) if cell == "H" and i not in self.already_checked]
        sunken = [i for i, cell in enumerate(search) if cell == "S"]
        possible = None
        move = None
        
        if AI_type == 0:
            possible = [i for i, cell in enumerate(search) if cell == "U"]
            
        elif AI_type == 1:
            for h in sunken:
                self.mark_forbidden_around_sunk(h)
            possible = [i for i, cell in enumerate(search) if cell == "U" and i not in self.forbidden]

        elif AI_type == 2:
            for h in sunken:
                self.mark_forbidden_around_sunk(h)
            possible = [i for i, cell in enumerate(search) if cell == "U" and i not in self.forbidden and (i//10)%2 == i%2]

        elif AI_type == 3 and not self.next_move:
            for h in sunken:
                self.mark_forbidden_around_sunk(h)
            possible_unmarked = [i for i, cell in enumerate(search) if cell == "U"]
            heatmap = self.generate_heatmap(self.ships_left, possible_unmarked)
            self.current_heatmap = heatmap

        elif AI_type == 4 or AI_type == 4.1:
            for h in sunken:
                self.mark_forbidden_around_sunk(h)
            hits = [i for i, cell in enumerate(search) if cell == "H"]
            misses = [i for i, cell in enumerate(search) if cell == "M"]

            if AI_type == 4:
                move = self.bayesian_inference(hits, misses)
            elif AI_type == 4.1:
                move = self.bayesian_inference(hits, misses, heuristics=True)
            if move is not None:
                self.make_move(move)
            else:
                self.random_AI()

        elif AI_type == 5 or AI_type == 5.1:
            for h in sunken:
                self.mark_forbidden_around_sunk(h)
            possible = [i for i, cell in enumerate(search) if cell == "U"]
            hits = [i for i, cell in enumerate(search) if cell == "H"]
            misses = [i for i, cell in enumerate(search) if cell == "M"]

            if not hits and len(possible)>70:
                heatmap = self.generate_heatmap(self.ships_left, possible)
                self.current_heatmap = heatmap
                self.make_move(max(heatmap, key = heatmap.get))
            else:
                if AI_type == 5:
                    move = self.bayesian_inference(hits, misses)
                elif AI_type == 5.1:
                    move = self.bayesian_inference(hits, misses, heuristics=True)
                if move is not None:
                    self.make_move(move)
                else:
                    self.random_AI()

        if AI_type not in {4, 4.1, 5, 5.1}:
            #Checking if there was a hit and adding all neighboring cells to the list
            if hits:
                hit = hits.pop()
                if hit not in self.already_checked:
                    self.already_checked.append(hit)
                    
                    if self.last_move == None:
                        for x in [hit-10, hit+10]:
                            if 0<=x<100 and search[x] == "U":
                                self.next_move.append(x)
                                
                        for x in [hit-1, hit+1]:
                            if (hit//10 == x//10) and 0<=x<100 and search[x] == "U":
                                self.next_move.append(x)
                        self.last_move = hit

                    elif self.last_move - hit >= 10:
                        for x in [self.last_move+10,hit-10]: 
                            if 0<=x<100 and search[x] == "U":
                                self.next_move.append(x)
                        self.last_move = hit
                        
                    elif self.last_move - hit <= -10:
                        for x in [self.last_move-10,hit+10]:
                            if 0<=x<100 and search[x] == "U":
                                self.next_move.append(x)
                        self.last_move = hit

                    elif 6 >= self.last_move - hit >= 1:
                        x = self.last_move + 1
                        if (self.last_move//10 == x//10) and 0<=x<100 and search[x] == "U":
                                self.next_move.append(x)
                        x = hit - 1
                        if (hit//10 == x//10) and 0<=x<100 and search[x] == "U":
                                self.next_move.append(x)
                        self.last_move = hit

                    elif -6 <= self.last_move - hit <= -1:
                        x = self.last_move - 1
                        if (self.last_move//10 == x//10) and 0<=x<100 and search[x] == "U":
                                self.next_move.append(x)
                        x = hit + 1
                        if (hit//10 == x//10) and 0<=x<100 and search[x] == "U":
                                self.next_move.append(x)
                        self.last_move = hit
                        
            if self.last_move and self.player2.search[self.last_move] == "S":
                self.last_move = None
                self.next_move = []

            elif self.next_move:
                move = self.next_move.pop()
                self.make_move(move)
            
            elif not self.next_move and AI_type == 3:
                self.make_move(max(heatmap, key = heatmap.get))

            else:
                if not self.over:
                    if not possible:
                        possible = [i for i, cell in enumerate(search) if cell == "U"]
                    if possible:
                        self.make_move(random.choice(possible))

#########################################################################################################################################################