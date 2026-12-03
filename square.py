"""Square: a position on the map with one terrain and zero or more items."""

from __future__ import annotations

from items import Trader
from terrain import Terrain


class Square:
    """One map square. x increases eastward and y increases southward."""

    def __init__(self, x: int, y: int, terrain: Terrain, items=None) -> None:
        self.x = x
        self.y = y
        self.terrain = terrain
        self.items = list(items) if items is not None else []

    def getTerrain(self) -> Terrain:
        """@return aTerrain  The terrain on this square"""
        return self.terrain

    def getItems(self) -> list:
        """@return theItems  Items placed on the square"""
        return list(self.items)

    def addItem(self, item) -> None:
        """Put an Item or Trader on the square."""
        self.items.append(item)

    def getPosition(self) -> tuple[int, int]:
        return (self.x, self.y)

    def _hasAvailableBonus(self, flag: str) -> bool:
        """Does this square have an available item with the given effect?"""
        return any(getattr(item, flag, False) and item.isAvailable()
                   for item in self.items)

    def hasFood(self) -> bool:
        return self._hasAvailableBonus("givesFood")

    def hasWater(self) -> bool:
        return self._hasAvailableBonus("givesWater")

    def hasGold(self) -> bool:
        return self._hasAvailableBonus("givesGold")

    def hasTrader(self) -> bool:
        return any(isinstance(item, Trader) and item.isAvailable()
                   for item in self.items)

    def __str__(self) -> str:
        return f"Square({self.x}, {self.y}, {self.terrain.getType()})"
