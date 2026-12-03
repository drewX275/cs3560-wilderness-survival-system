"""Terrain for the Wilderness Survival System.

Costs are (strength/movement, water, food) charged when entering a square.
The Player subclasses apply their own terrain discounts to these base costs.
"""


class Terrain:
    """One terrain type and the supplies needed to move onto it."""

    # Classroom-friendly costs aligned with Player's special abilities.
    # Terrain costs are a team design choice, not fixed values in the assignment.
    COSTS = {
        "plains": (1, 1, 1),
        "mountain": (3, 1, 1),
        "desert": (1, 3, 1),
        "swamp": (2, 2, 2),
        "forest": (1, 1, 3),
    }

    def __init__(self, terrainType: str) -> None:
        normalized = terrainType.strip().lower()
        if normalized not in self.COSTS:
            raise ValueError(f"Unknown terrain type: {terrainType!r}")
        self.terrainType = normalized

    def getType(self) -> str:
        """@return aType  Terrain name, such as 'forest'"""
        return self.terrainType

    def getCosts(self) -> tuple[int, int, int]:
        """@return theCosts  (movement, water, food) for entering the terrain"""
        return self.COSTS[self.terrainType]

    def __str__(self) -> str:
        return self.terrainType
