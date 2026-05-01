import sys
import heapq

class Node():
    def __init__(self, state, parent, action):
        self.state = state
        self.parent = parent
        self.action = action


class StackFrontier():
    def __init__(self):
        self.frontier = []

    def add(self, node):
        self.frontier.append(node)

    def contains_state(self, state):
        return any(node.state == state for node in self.frontier)

    def empty(self):
        return len(self.frontier) == 0

    def remove(self):
        if self.empty():
            raise Exception("empty frontier")
        else:
            node = self.frontier[-1]
            self.frontier = self.frontier[:-1]
            return node


class QueueFrontier(StackFrontier):
    def remove(self):
        if self.empty():
            raise Exception("empty frontier")
        else:
            node = self.frontier[0]
            self.frontier = self.frontier[1:]
            return node



class PriorityFrontier():
    def __init__(self):
        self.frontier = []
        self.count = 0

    def add(self, node, priority):
        heapq.heappush(self.frontier, (priority, self.count, node))
        self.count += 1

    def empty(self):
        return len(self.frontier) == 0

    def remove(self):
        if self.empty():
            raise Exception("empty frontier")
        else:
            return heapq.heappop(self.frontier)[2]

    def contains_state(self, state):
        return any(node.state == state for _, _, node in self.frontier)

class Maze():

    def __init__(self, filename):

        with open(filename) as f:
            contents = f.read()

        if contents.count("A") != 1:
            raise Exception("Debe haber un único punto inicial (A)")
        if contents.count("B") != 1:
            raise Exception("Debe haber un único punto final (B)")

        contents = contents.splitlines()
        self.height = len(contents)
        self.width = max(len(line) for line in contents)

        self.walls = []
        for i in range(self.height):
            row = []
            for j in range(self.width):
                try:
                    if contents[i][j] == "A":
                        self.start = (i, j)
                        row.append(False)
                    elif contents[i][j] == "B":
                        self.goal = (i, j)
                        row.append(False)
                    elif contents[i][j] == " ":
                        row.append(False)
                    else:
                        row.append(True)
                except IndexError:
                    row.append(False)
            self.walls.append(row)

        self.solution = None


    def print(self):
        solution = self.solution[1] if self.solution else None
        print()
        for i, row in enumerate(self.walls):
            for j, col in enumerate(row):
                if col:
                    print("█", end="")
                elif (i, j) == self.start:
                    print("A", end="")
                elif (i, j) == self.goal:
                    print("B", end="")
                elif solution and (i, j) in solution:
                    print("*", end="")
                else:
                    print(" ", end="")
            print()
        print()


    def neighbors(self, state):
        row, col = state
        candidates = [
            ("up", (row - 1, col)),
            ("down", (row + 1, col)),
            ("left", (row, col - 1)),
            ("right", (row, col + 1))
        ]

        result = []
        for action, (r, c) in candidates:
            if 0 <= r < self.height and 0 <= c < self.width and not self.walls[r][c]:
                result.append((action, (r, c)))
        return result


    def solve(self, method="bfs"):

        self.solution = None
        self.num_explored = 0
        self.explored = set()

        start = Node(self.start, None, None)

        if method == "dfs":
            frontier = StackFrontier()
            frontier.add(start)

        elif method == "bfs":
            frontier = QueueFrontier()
            frontier.add(start)

        else:
            frontier = PriorityFrontier()
            frontier.add(start, 0)
        self.cost_so_far = {self.start: 0}
        cost_so_far = self.cost_so_far
        while True:

            if frontier.empty():
                raise Exception("No hay solución")

            node = frontier.remove()
            self.num_explored += 1

            if node.state == self.goal:
                actions = []
                cells = []

                while node.parent:
                    actions.append(node.action)
                    cells.append(node.state)
                    node = node.parent

                actions.reverse()
                cells.reverse()
                self.solution = (actions, cells)
                return

            self.explored.add(node.state)

            for action, state in self.neighbors(node.state):

                new_cost = cost_so_far[node.state] + 1

                if state not in cost_so_far or new_cost < cost_so_far[state]:

                    cost_so_far[state] = new_cost

                    child = Node(state, node, action)

                    if method == "greedy":
                        priority = self.heuristic(state)

                    elif method == "astar":
                        priority = new_cost + self.heuristic(state)

                    else:
                        if not frontier.contains_state(state) and state not in self.explored:
                            frontier.add(child)
                            continue

                    frontier.add(child, priority)


    def output_image(self, filename, method=None, show_solution=True, show_explored=False):
        from PIL import Image, ImageDraw, ImageFont

        cell_size = 50
        cell_border = 2

        img = Image.new("RGBA",
                        (self.width * cell_size, self.height * cell_size),
                        "black")
        draw = ImageDraw.Draw(img)

        # Fuente (puede fallar si no está, pero no es crítico)
        try:
            font = ImageFont.truetype("arial.ttf", 16)
        except:
            font = ImageFont.load_default()

        solution = self.solution[1] if self.solution else None

        for i, row in enumerate(self.walls):
            for j, col in enumerate(row):

                # COLOR BASE
                if col:
                    fill = (40, 40, 40)
                elif (i, j) == self.start:
                    fill = (255, 0, 0)
                elif (i, j) == self.goal:
                    fill = (0, 171, 28)
                elif solution and show_solution and (i, j) in solution:
                    fill = (220, 235, 113)
                elif solution and show_explored and (i, j) in self.explored:
                    fill = (212, 97, 85)
                else:
                    fill = (237, 240, 252)

                # DIBUJAR CELDA
                x1 = j * cell_size + cell_border
                y1 = i * cell_size + cell_border
                x2 = (j + 1) * cell_size - cell_border
                y2 = (i + 1) * cell_size - cell_border

                draw.rectangle([(x1, y1), (x2, y2)], fill=fill)

                # 🔥 TEXTO (mostrar en TODAS las celdas libres)
                text = None

                if not col:  # solo si no es pared

                    # GREEDY → h(n)
                    if method == "greedy":
                        h = self.heuristic((i, j))
                        text = str(h)

                    # A* → g(n) + h(n)
                    elif method == "astar":

                        g = self.cost_so_far.get(
                            (i, j),
                            abs(i - self.start[0]) + abs(j - self.start[1])
                        )

                        h = self.heuristic((i, j))

                        text = f"{g}+{h}"

                # DIBUJAR TEXTO
                if text:
                    text_x = x1 + cell_size // 4
                    text_y = y1 + cell_size // 4
                    draw.text((text_x, text_y), text, fill=(0, 0, 0), font=font)

        img.save(filename)

    def heuristic(self, state):
        return abs(state[0] - self.goal[0]) + abs(state[1] - self.goal[1])



# FUNCIÓN TESTER

def run_maze(filename):

    print(f"\n===== {filename} =====")

    methods = ["bfs", "dfs", "greedy", "astar"]

    for method in methods:

        m = Maze(filename)

        print(f"\n--- {method.upper()} ---")
        m.solve(method)

        print("Estados explorados:", m.num_explored)
        print("Longitud solución:", len(m.solution[1]))

        m.print()
        m.output_image(f"{filename}_{method}.png", method=method, show_explored=True)



if __name__ == "__main__":

    mazes = [
        "maze1.txt",
        "maze2.txt",
        "maze3.txt",
        "maze4.txt",
        "maze5.txt",
        "maze6.txt"
    ]

    for maze in mazes:
        try:
            run_maze(maze)
        except Exception as e:
            print(f"Error en {maze}:", e)