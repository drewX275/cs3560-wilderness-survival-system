"""Short sequence of moves, plus what it costs to make them"""

from collections.abc import Sequence

from direction import Direction


class Path:
    """Short sequence of moves and the total movement, water and food cost of making all of them; never changes after it is created. An empty Path means "nothing found"."""

    def __init__(self, moves: Sequence[Direction] = (), movementCost: int = 0, waterCost: int = 0, foodCost: int = 0, destination: tuple[int, int] | None = None) -> None:
        """Constructs Path"""
        assert movementCost >= 0, "Movement cost too small"
        assert waterCost >= 0, "Water cost too small"
        assert foodCost >= 0, "Food cost too small"
        assert (len(moves) == 0) == (destination is None), "A Path has a destination exactly when it has moves"
        self.moves = list(moves)
        self.movementCost = movementCost
        self.waterCost = waterCost
        self.foodCost = foodCost
        self.destination = destination

    @staticmethod
    def empty() -> "Path":
        """@return aPath    A Path with no moves"""
        return Path()

    def getMoves(self) -> list[Direction]:
        """@return theMoves The moves to make"""
        return list(self.moves)

    def getFirstMove(self) -> Direction | None:
        """@return aDirection   The first move, or None if the Path is empty"""
        return self.moves[0] if self.moves else None

    def length(self) -> int:
        """@return theLength    The number of moves"""
        return len(self.moves)

    def isEmpty(self) -> bool:
        """@return isEmpty  True if the Path has no moves"""
        return not self.moves

    def getMovementCost(self) -> int:
        """@return theMovementCost  The total movement cost"""
        return self.movementCost

    def getWaterCost(self) -> int:
        """@return theWaterCost The total water cost"""
        return self.waterCost

    def getFoodCost(self) -> int:
        """@return theFoodCost  The total food cost"""
        return self.foodCost

    def getDestination(self) -> tuple[int, int] | None:
        """@return theDestination   The (x, y) square, or None if the Path is empty"""
        return self.destination

    def formatPath(self) -> str:
        """@return aString  The moves, their total costs and the destination"""
        if self.isEmpty(): return "empty path"
        steps = ", ".join(move.name for move in self.moves)
        return (f"{steps} (movement {self.movementCost}, water {self.waterCost}, food {self.foodCost}) to {self.destination}")

    def __str__(self) -> str: return self.formatPath()