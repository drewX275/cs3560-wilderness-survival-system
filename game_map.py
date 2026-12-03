"""Map and world generation for the Wilderness Survival System.

The map is rectangular. x is the column (west to east) and y is the row
(north to south). A grid entry is accessed with grid[y][x].
"""

import random

from items import SPECIAL_ITEM_TYPES, FoodBonus, GoldBonus, Trader, WaterBonus
from square import Square
from terrain import Terrain


class Map:
    """Builds and stores the world's terrain and resource locations."""

    # Ordered as plains, mountain, desert, swamp, forest.
    # Easy worlds are gentler; hard worlds have more costly terrain.
    TERRAIN_TYPES = ("plains", "mountain", "desert", "swamp", "forest")
    TERRAIN_WEIGHTS = {
        "easy": (55, 12, 10, 8, 15),
        "medium": (35, 18, 16, 14, 17),
        "hard": (20, 24, 22, 18, 16),
    }

    # Probability per non-starting square. Sparse placement is intentional.
    BONUS_CHANCES = {"easy": 0.17, "medium": 0.13, "hard": 0.10}
    TRADER_CHANCES = {"easy": 0.035, "medium": 0.045, "hard": 0.055}

    def __init__(self, width: int, height: int,
                 difficulty: str = "medium", seed: int | None = None) -> None:
        if not isinstance(width, int) or isinstance(width, bool) or width < 1:
            raise ValueError("Map width must be a positive integer")
        if not isinstance(height, int) or isinstance(height, bool) or height < 1:
            raise ValueError("Map height must be a positive integer")
        difficulty = difficulty.strip().lower()
        if difficulty == "normal":
            difficulty = "medium"
        if difficulty not in self.TERRAIN_WEIGHTS:
            raise ValueError("Difficulty must be easy, medium, or hard")

        self.width = width
        self.height = height
        self.difficulty = difficulty
        self.rng = random.Random(seed)
        self.grid: list[list[Square]] = []

    def getWidth(self) -> int:
        return self.width

    def getHeight(self) -> int:
        return self.height

    def getDifficulty(self) -> str:
        return self.difficulty

    def isInBounds(self, x: int, y: int) -> bool:
        """@return isValid  True when (x,y) is inside the map."""
        return 0 <= x < self.width and 0 <= y < self.height

    def getSquare(self, x: int, y: int) -> Square:
        """@return aSquare  The square at column x and row y."""
        if not self.isInBounds(x, y):
            raise IndexError(f"Square ({x}, {y}) is off the map")
        if not self.grid:
            raise RuntimeError("Call generate() before accessing map squares")
        return self.grid[y][x]

    def generateTerrain(self) -> None:
        """Fill the grid with randomly chosen terrain by difficulty."""
        weights = self.TERRAIN_WEIGHTS[self.difficulty]
        self.grid = []
        for y in range(self.height):
            row = []
            for x in range(self.width):
                terrainType = self.rng.choices(self.TERRAIN_TYPES,
                                               weights=weights, k=1)[0]
                row.append(Square(x, y, Terrain(terrainType)))
            self.grid.append(row)

        # The player's west-edge starting tile should be safe.
        startY = self.height // 2
        self.grid[startY][0] = Square(0, startY, Terrain("plains"))

    def placeItems(self) -> None:
        """Place a few bonuses and traders on non-starting squares.

        One item at most per square, so the world does not become overcrowded.
        Bonuses are usually one-time. A small portion repeat every day.
        """
        if not self.grid:
            raise RuntimeError("Call generateTerrain() before placeItems()")

        start = (0, self.height // 2)
        bonusChance = self.BONUS_CHANCES[self.difficulty]
        traderChance = self.TRADER_CHANCES[self.difficulty]
        bonusTypes = (FoodBonus, WaterBonus, GoldBonus)
        for y in range(self.height):
            for x in range(self.width):
                if (x, y) == start:
                    continue
                square = self.grid[y][x]
                roll = self.rng.random()
                if roll < traderChance:
                    square.addItem(Trader())
                elif roll < traderChance + bonusChance:
                    # Special items are rarer than regular bonuses.
                    if self.rng.random() < 0.20:
                        specialClass = self.rng.choice(SPECIAL_ITEM_TYPES)
                        square.addItem(specialClass())
                    else:
                        bonusClass = self.rng.choice(bonusTypes)
                        amount = self.rng.randint(2, 5)
                        # Food/water sometimes repeat; gold never repeats.
                        repeating = bonusClass is not GoldBonus and self.rng.random() < 0.15
                        square.addItem(bonusClass(amount, repeating=repeating))

    def generate(self) -> None:
        """Generate fresh terrain, then populate the world with sparse items."""
        self.generateTerrain()
        self.placeItems()

    def __str__(self) -> str:
        if not self.grid:
            return "Map (not generated)"
        symbols = {"plains": ".", "mountain": "M", "desert": "D",
                   "swamp": "S", "forest": "F"}
        rows = []
        for row in self.grid:
            rows.append(" ".join(symbols[square.getTerrain().getType()]
                                 for square in row))
        return "\n".join(rows)
