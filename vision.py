"""
Vision: what a player can see.
    1. Collects visible squares, leaving out any that fall off the map.
    2. Keeps squares that match what we are looking for.
    3. Finds best routes to each one, stepping only on squares the Vision can see.
    4. Sort the routes: fewest moves, then lowest movement cost, then furthest east.
    5. Returns the first route (closest...) or the second (secondClosest...), or an empty Path.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Callable

from direction import Direction
from path import Path

Position = tuple[int, int]
Offset = tuple[int, int]    # squares east and squares south of Player


class Vision(ABC):
    """Looks at the squares around a player and reports Paths to the things the player is looking for."""

    def __init__(self) -> None:
        """Constructs Vision that does not belong to a player yet."""
        self.player = None

    def setPlayer(self, player) -> None:
        """Tells the Vision whose eyes it is."""
        assert self.player is None, "This Vision already belongs to a player"
        self.player = player

    @abstractmethod
    def getTypeName(self) -> str: """@return aName    The name"""

    @abstractmethod
    def getVisibleOffsets(self) -> list[Offset]:
        """@return theOffsets   (dx, dy) pairs: dx squares east and dy squares south of the player"""

    def getStatCost(self) -> int:
        """@return theCost  0 unless a subclass says otherwise"""
        return 0

    def closestFood(self) -> Path:
        """@return aPath    The Path to it, or an empty Path if no visible square has food"""
        return self.pickPath(lambda square: square.hasFood(), 0)

    def closestWater(self) -> Path:
        """@return aPath    The Path to it, or an empty Path if no visible square has water"""
        return self.pickPath(lambda square: square.hasWater(), 0)

    def closestGold(self) -> Path:
        """@return aPath    The Path to it, or an empty Path if no visible square has gold"""
        return self.pickPath(lambda square: square.hasGold(), 0)

    def closestTrader(self) -> Path:
        """@return aPath    The Path to it, or an empty Path if no visible square has a trader"""
        return self.pickPath(lambda square: square.hasTrader(), 0)

    def secondClosestFood(self) -> Path:
        """@return aPath    The Path to it, or an empty Path if fewer than two squares have food"""
        return self.pickPath(lambda square: square.hasFood(), 1)

    def secondClosestWater(self) -> Path:
        """@return aPath    The Path to it, or an empty Path if fewer than two squares have water"""
        return self.pickPath(lambda square: square.hasWater(), 1)

    def secondClosestGold(self) -> Path:
        """@return aPath    The Path to it, or an empty Path if fewer than two squares have gold"""
        return self.pickPath(lambda square: square.hasGold(), 1)

    def secondClosestTrader(self) -> Path:
        """@return aPath    The Path to it, or an empty Path if fewer than two squares have a trader"""
        return self.pickPath(lambda square: square.hasTrader(), 1)

    def easiestPath(self) -> Path:
        """Finds the visible square that takes the least movement cost to reach. It does not look at what is on the squares."""
        gameMap = self.requirePlayer().getMap()
        ranked = self.rank(gameMap, lambda square: True, self.cheapestOrder)
        return ranked[0] if ranked else Path.empty()

    def lowestPath(self) -> Path:
        """For easiestPath() so brains calling lowestPath() work across all Vision types."""
        return self.easiestPath()

    def rankedPaths(self, gameMap, condition: Callable) -> list[Path]:
        """Finds a Path to every visible square that matches a condition, best first (closest: fewest moves, then lowest movement cost, then furthest east)"""
        return self.rank(gameMap, condition, self.closestOrder)

    # The Search

    def requirePlayer(self):
        """@return aPlayer  The Player passed to setPlayer"""
        assert self.player is not None, "This Vision does not belong to a player yet"
        return self.player

    def pickPath(self, condition: Callable, index: int) -> Path:
        """Takes the Path at one place in the closest-first ranking."""
        gameMap = self.requirePlayer().getMap()
        ranked = self.rankedPaths(gameMap, condition)
        return ranked[index] if index < len(ranked) else Path.empty()

    def rank(self, gameMap, condition: Callable, order: Callable) -> list[Path]:
        """Look, Keep Matches, Find a route to each, and Sort."""
        start = self.requirePlayer().getPosition()
        visible = self.lookAround(gameMap, start)
        paths = []
        for target, square in visible.items():
            if condition(square):
                path = self.bestPathTo(start, target, visible)
                if path is not None: paths.append(path)
        return sorted(paths, key=order)

    def lookAround(self, gameMap, start: Position) -> dict[Position, object]:
        """Collects the squares this Vision can see."""
        x, y = start
        visible = {}
        for dx, dy in self.getVisibleOffsets():
            assert (dx, dy) != (0, 0), "A Vision cannot list the player's own square"
            if gameMap.isInBounds(x + dx, y + dy): visible[(x + dx, y + dy)] = gameMap.getSquare(x + dx, y + dy)
        return visible

    def bestPathTo(self, start: Position, target: Position, visible: dict[Position, object]) -> Path | None:
        """Finds the best route to one square, with the fewest possible moves considered."""
        routes = self.shortestRoutes(start, target, visible)
        paths = [self.makePath(start, route, visible) for route in routes]
        return min(paths, key=self.routeOrder) if paths else None

    def shortestRoutes(self, current: Position, target: Position, visible: dict[Position, object]) -> list[list[Position]]:
        """Finds every route with the fewest moves that steps only on visible squares."""
        if current == target: return [[]]
        stepsLeft = self.stepsBetween(current, target)
        routes = []
        for direction in Direction:
            step = (current[0] + direction.getDx(), current[1] + direction.getDy())
            if step in visible and self.stepsBetween(step, target) == stepsLeft - 1:
                for restOfRoute in self.shortestRoutes(step, target, visible): routes.append([step] + restOfRoute)
        return routes

    def makePath(self, start: Position, route: list[Position], visible: dict[Position, object]) -> Path:
        """Turns a route (a list of squares) into a Path with its moves and total costs."""
        player = self.requirePlayer()
        moves = []
        movement = water = food = 0
        x, y = start
        for nextX, nextY in route:
            moves.append(Direction.fromOffset(nextX - x, nextY - y))
            stepMovement, stepWater, stepFood = player.getCostToEnter(visible[(nextX, nextY)])
            movement += stepMovement
            water += stepWater
            food += stepFood
            x, y = nextX, nextY
        return Path(moves, movement, water, food, route[-1])

    @staticmethod
    def stepsBetween(a: Position, b: Position) -> int:
        """Counts the moves between two squares; diagonal move counts as one."""
        return max(abs(a[0] - b[0]), abs(a[1] - b[1]))

    # Sort Orders

    @staticmethod
    def routeOrder(path: Path) -> tuple:
        """Gives the sort key for choosing between routes to the same square: cheapest movement, then least water plus food, then straight moves before diagonal ones."""
        return (path.getMovementCost(), path.getWaterCost() + path.getFoodCost(), [move.getRank() for move in path.getMoves()])

    @staticmethod
    def closestOrder(path: Path) -> tuple:
        """Gives the sort key for 'closest'"""
        x, y = path.getDestination()
        return (path.length(), path.getMovementCost(), -x, path.getWaterCost() + path.getFoodCost(), y)

    @staticmethod
    def cheapestOrder(path: Path) -> tuple:
        """Gives the sort key for 'easiest'"""
        x, y = path.getDestination()
        return (path.getMovementCost(), path.length(), -x, path.getWaterCost() + path.getFoodCost(), y)


# Visible squares for each Vision, as (dx, dy) with dx going east and dy going south.
FOCUSED_OFFSETS = [(1, -1), (1, 0), (1, 1)]
CAUTIOUS_OFFSETS = [(0, -1), (1, 0), (0, 1)]
KEEN_EYED_OFFSETS = [(0, -1), (1, -1), (1, 0), (2, 0), (0, 1), (1, 1)]
FAR_SIGHT_OFFSETS = [(0, -2), (1, -2), (0, -1), (1, -1), (2, -1), (1, 0), (2, 0), (0, 1), (1, 1), (2, 1), (0, 2), (1, 2)]


class Focused(Vision):
    """Looks straight ahead: the squares to the north-east, east and south-east; costs the player nothing."""

    def getTypeName(self) -> str:
        """@return aName    'Focused'"""
        return "Focused"

    def getVisibleOffsets(self) -> list[Offset]:
        """@return theOffsets   The 3 squares ahead"""
        return list(FOCUSED_OFFSETS)


class Cautious(Vision):
    """Looks to the north, east and south; costs the player nothing."""

    def getTypeName(self) -> str:
        """@return aName    'Cautious'"""
        return "Cautious"

    def getVisibleOffsets(self) -> list[Offset]:
        """@return theOffsets   North, East & South"""
        return list(CAUTIOUS_OFFSETS)


class KeenEyed(Vision):
    """north, north-east, east, south-east, south, and the square two to the east. It takes 1 off each of the player's maximum strength, water and food."""

    def getTypeName(self) -> str:
        """@return aName   'Keen-Eyed'"""
        return "Keen-Eyed"

    def getVisibleOffsets(self) -> list[Offset]:
        """@return theOffsets   The 6 squares it sees"""
        return list(KEEN_EYED_OFFSETS)

    def getStatCost(self) -> int:
        """@return theCost  1"""
        return 1


class FarSight(Vision):
    """Sees 12 squares, up to two away. It takes 2 off each of the player's maximum strength, water and food."""

    def getTypeName(self) -> str:
        """@return aName   'Far-Sight'"""
        return "Far-Sight"

    def getVisibleOffsets(self) -> list[Offset]:
        """@return theOffsets   The 12 squares it sees (the two far corners are left out)"""
        return list(FAR_SIGHT_OFFSETS)

    def getStatCost(self) -> int:
        """@return theCost  2"""
        return 2


# The list of Vision types, for the startup menu and for runs that compare the types
VISION_TYPES = (Focused, Cautious, KeenEyed, FarSight)