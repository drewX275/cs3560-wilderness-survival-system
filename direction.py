"""The eight ways a player can step from one square to a neighbouring square."""

from enum import Enum


class Direction(Enum):
    """Names the eight single steps a player can take. Each member's value is its (dx, dy) offset."""

    NORTH = (0, -1)
    SOUTH = (0, 1)
    EAST = (1, 0)
    WEST = (-1, 0)
    NORTH_EAST = (1, -1)
    NORTH_WEST = (-1, -1)
    SOUTH_EAST = (1, 1)
    SOUTH_WEST = (-1, 1)

    def getDx(self) -> int:
        """@return theDx    The change in x (east is positive)"""
        return self.value[0]

    def getDy(self) -> int:
        """@return theDy    The change in y (south is positive)"""
        return self.value[1]

    def getRank(self) -> int:
        """@return theRank  0 for NORTH up to 7 for SOUTH_WEST"""
        return list(Direction).index(self)

    @staticmethod
    def fromOffset(dx: int, dy: int) -> "Direction":
        """Finds the Direction for a one-square step"""
        assert (dx, dy) in [each.value for each in Direction], "Not a single step to a neighbouring square"
        return Direction((dx, dy))