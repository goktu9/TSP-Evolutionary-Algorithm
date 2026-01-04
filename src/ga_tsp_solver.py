import math
import random
import matplotlib.pyplot as plt
import numpy as np
import os

# ==========================================
# SECTION 1: DATA CLASSES AND READING
# ==========================================

# --- City Class
class City:
    def __init__(self, id, x, y):
        self.id = id
        self.x = x
        self.y = y

    def distance(self, city):
        # +++ Calculate Euclidean distance between two cities.
        x_dis = abs(self.x - city.x)
        y_dis = abs(self.y - city.y)
        distance = math.sqrt((x_dis ** 2) + (y_dis ** 2))
        return distance

    def __repr__(self):
        return str(self.id)

# --- Route (Chromosome) Class
class Route:
    def __init__(self, cities):
        self.cities = cities
        self.fitness = 0.0
        self.distance = 0.0

    def route_distance(self):
        # +++ Calculate total path distance of the route.
        if self.distance == 0:
            path_distance = 0
            for i in range(0, len(self.cities)):
                from_city = self.cities[i]
                if i + 1 < len(self.cities):
                    to_city = self.cities[i + 1]
                else:
                    to_city = self.cities[0] # +++ Return to the starting city.
                path_distance += from_city.distance(to_city)
            self.distance = path_distance
        return self.distance

    def route_fitness(self):
        # +++ Fitness is the inverse of distance (Higher is better).
        if self.fitness == 0:
            self.fitness = 1 / float(self.route_distance())
        return self.fitness

# +++ Function to read TSP file data.
def read_tsp_file(filename):
    cities = []
    with open(filename, 'r') as f:
        lines = f.readlines()
        node_coord_section = False
        for line in lines:
            if "EOF" in line:
                break
            if node_coord_section:
                parts = line.strip().split()
                if len(parts) >= 3:
                    try:
                        pid = int(parts[0])
                        px = float(parts[1])
                        py = float(parts[2])
                        cities.append(City(pid, px, py))
                    except ValueError:
                        continue
            if "NODE_COORD_SECTION" in line:
                node_coord_section = True
    return cities

# ==========================================
# SECTION 2: GENETIC OPERATORS
# ==========================================

# --- SELECTION FUNCTIONS ---

# --- Rank Based Selection
def rank_based_selection(population):
    # +++ Sort population by fitness to assign ranks.
    sorted_pop = sorted(population, key=lambda x: x.route_fitness())
    ranks = [i for i in range(1, len(sorted_pop) + 1)]
    total_rank = sum(ranks)
    probs = [r / total_rank for r in ranks]
    selection_ix = np.random.choice(len(sorted_pop), p=probs)
    return sorted_pop[selection_ix]

# --- Roulette Wheel Selection
def roulette_wheel_selection(population):
    # +++ Select individual based on fitness proportion.
    max_fitness = sum([c.route_fitness() for c in population])
    pick = random.uniform(0, max_fitness)
    current = 0
    for route in population:
        current += route.route_fitness()
        if current > pick:
            return route
    return population[-1]

# --- CROSSOVER FUNCTION ---

# --- Cycle Crossover (CX)
def cycle_crossover(parent1, parent2):
    size = len(parent1.cities)
    child_cities = [None] * size
    index = 0
    cycle_indices = []
    # +++ Identify indices that form a cycle.
    while index not in cycle_indices:
        cycle_indices.append(index)
        city_at_p1 = parent1.cities[index]
        p2_city_ids = [c.id for c in parent2.cities]
        index = p2_city_ids.index(city_at_p1.id)
    # +++ Copy cities from parent1 for the cycle indices.
    for i in cycle_indices:
        child_cities[i] = parent1.cities[i]
    # +++ Fill the remaining spots from parent2.
    for i in range(size):
        if child_cities[i] is None:
            child_cities[i] = parent2.cities[i]
    return Route(child_cities)

# --- MUTATION FUNCTIONS ---

# --- Insert Mutation
def insert_mutation(route):
    cities = route.cities[:]
    idx1, idx2 = random.sample(range(len(cities)), 2)
    city_to_move = cities.pop(idx1)
    cities.insert(idx2, city_to_move)
    return Route(cities)

# --- Random Slide Mutation
def random_slide_mutation(route):
    cities = route.cities[:]
    size = len(cities)
    start = random.randint(0, size - 2)
    end = random.randint(start + 1, size - 1)
    sub_tour = cities[start:end]
    del cities[start:end]
    insert_pos = random.randint(0, len(cities))
    for city in reversed(sub_tour):
        cities.insert(insert_pos, city)
    return Route(cities)

# ==========================================
# SECTION 3: LOCAL SEARCH (2-OPT)
# ==========================================

def two_opt(route):
    best_route = route
    cities = route.cities[:]
    current_best_distance = route.route_distance()
    # +++ Try reversing segments to find distance improvements.
    for i in range(1, len(cities) - 2):
        for j in range(i + 1, len(cities)):
            if j - i == 1: continue
            new_cities = cities[:]
            new_cities[i:j] = cities[j-1:i-1:-1]
            new_route = Route(new_cities)
            if new_route.route_distance() < current_best_distance:
                return new_route # +++ Return the first improvement found.
    return best_route

# ==========================================
# SECTION 4: MAIN GENETIC ALGORITHM LOOP
# ==========================================

def solve_tsp(filename, pop_size=100, max_generations=100, apply_local_search=True):
    # +++ Load city data from file.
    try:
        city_list = read_tsp_file(filename)
    except FileNotFoundError:
        print(f"Error: File {filename} not found.")
        return None

    print(f"Total Number of Cities: {len(city_list)}")

    # --- STEP 1: INITIALIZATION (Random Population)
    population = []
    for _ in range(pop_size):
        shuffled_cities = random.sample(city_list, len(city_list))
        population.append(Route(shuffled_cities))

    print(f"Initial population created ({pop_size} individuals).")
    
    best_route = min(population, key=lambda x: x.route_distance())
    print(f"Initial Best Distance: {best_route.route_distance():.2f}")

    progress = []
    unchanged_count = 0
    last_best_distance = best_route.route_distance()

    # --- STEP 2: GENERATION LOOP
    for i in range(max_generations):
        current_best = min(population, key=lambda x: x.route_distance())

        # +++ CHECK TERMINATION: Stop if best distance is unchanged for 5 generations.
        if abs(current_best.route_distance() - last_best_distance) < 0.001:
            unchanged_count += 1
        else:
            unchanged_count = 0
            last_best_distance = current_best.route_distance()

        if unchanged_count >= 5:
            print(f"\nTermination Criteria Met: Best solution unchanged for 5 generations.")
            break

        next_generation = []

        # --- STEP 2.1: ELITISM (Transfer and optimize the best solution)
        if apply_local_search:
            # +++ Bonus: Optimize the best individual using 2-opt.
            optimized_best = two_opt(current_best)
            next_generation.append(optimized_best)
        else:
            next_generation.append(current_best)

        # --- STEP 2.2: BREEDING (Selection, Crossover, Mutation)
        while len(next_generation) < pop_size:
            # +++ Selection: 50% chance for Rank-Based or Roulette Wheel.
            if random.random() < 0.5:
                parent1 = rank_based_selection(population)
            else:
                parent1 = roulette_wheel_selection(population)

            if random.random() < 0.5:
                parent2 = rank_based_selection(population)
            else:
                parent2 = roulette_wheel_selection(population)

            # +++ Crossover: Combine parents using Cycle Crossover.
            child = cycle_crossover(parent1, parent2)

            # +++ Mutation: 10% rate with choice of Insert or Slide.
            if random.random() < 0.1:
                if random.random() < 0.5:
                    child = insert_mutation(child)
                else:
                    child = random_slide_mutation(child)

            next_generation.append(child)

        population = next_generation
        best_in_gen = min(population, key=lambda x: x.route_distance()).route_distance()
        progress.append(best_in_gen)
        print(f"Gen {i+1}: Best Distance = {best_in_gen:.2f}")

    # --- FINAL VISUALIZATION
    plt.figure(figsize=(10, 5))
    plt.plot(progress)
    plt.title(f'GA Progress - {os.path.basename(filename)}')
    plt.ylabel('Distance')
    plt.xlabel('Generation')
    
    # +++ Save the plot if the results folder exists.
    if os.path.exists("results"):
        plt.savefig(f"results/progress_{os.path.basename(filename)}.png")
    
    plt.show()
    return min(population, key=lambda x: x.route_distance())

# ==========================================
# SECTION 5: EXECUTION
# ==========================================

if __name__ == "__main__":
    # +++ Update filename to the location in the data folder.
    filename_to_run = os.path.join("data", "berlin52.tsp")

    best_solution = solve_tsp(
        filename_to_run,
        pop_size=100,
        max_generations=100,
        apply_local_search=True
    )

    if best_solution:
        print("------------------------------------------------")
        print(f"Final Best Distance: {best_solution.route_distance():.2f}")
        print("Route (City IDs):", [c.id for c in best_solution.cities])