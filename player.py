"""Player and its five types (Climber, DesertStrider, Hunter, Camper, Merchant)."""

from __future__ import annotations

import math
from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

from direction import Direction

if TYPE_CHECKING: 
    from vision import Vision

# Terrain names (what Terrain.getType() returns)
MOUNTAIN = "mountain"
DESERT = "desert"
FOREST = "forest"

# Stats of type specials
NORMAL_REST_RECOVERY = 2           # strength regained by resting
CAMPER_REST_RECOVERY = 3
MERCHANT_NEGOTIATION_BONUS = 0.10  # 10 percent better deals
MERCHANT_GOLD_MULTIPLIER = 1.5     # 50 percent more gold from gold bonuses


class Player(ABC):
    """
    The Player tries to cross the map from west to east:
        - Has strength, water and food (each with a maximum and a current amount)
        - Carries gold
        - Stands on a square of the map
        - Has a Vision and a Brain.
    The player types (Climber, DesertStrider, Hunter, Camper and Merchant) have specific starting stats and, if they have a special, override one of these methods:
        - getCostToEnter returns three whole numbers (movement, water, food), none below 0.
        - getRestRecovery returns a whole number, 0 or more.
        - getNegotiationBonus returns a number, 0 or more.
        - getGoldMultiplier returns a number, 1 or more.
    Expectations:
        - Strength, water and food are never below 0 or above their maximums.
        - Gold is never below 0 and has no maximum.
        - A player must be placed on a map (placeOn) before it can look, move or rest.
    """

    def __init__(self, baseStrength: int, baseWater: int, baseFood: int, vision: Vision, brain=None) -> None:
        """Creates Player with max strength, water and food, with no gold."""
        statCost = vision.getStatCost()
        assert statCost >= 0, "Vision stat cost too small"
        assert baseStrength - statCost >= 1, "Strength too small after the Vision's cost"
        assert baseWater - statCost >= 1, "Water too small after the Vision's cost"
        assert baseFood - statCost >= 1, "Food too small after the Vision's cost"

        self.maxStrength = baseStrength - statCost
        self.maxWater = baseWater - statCost
        self.maxFood = baseFood - statCost
        self.currentStrength = self.maxStrength
        self.currentWater = self.maxWater
        self.currentFood = self.maxFood
        self.gold = 0
        self.map = None
        self.position = (0, 0)
        self.vision = vision
        vision.setPlayer(self)
        self.brain = brain

    @abstractmethod
    def getTypeName(self) -> str: """@return aName    Player type"""

    def placeOn(self, gameMap, x: int, y: int) -> None:
        """Puts player on map."""
        assert gameMap.isInBounds(x, y), "Start square is off the map"
        self.map = gameMap
        self.position = (x, y)

    def getMap(self):
        """@return theMap   The Map for placeOn"""
        assert self.map is not None, "Player is not on a map yet; call placeOn first"
        return self.map

    def getPosition(self) -> tuple[int, int]:
        """@return aPosition    The player's (x, y) square"""
        self.getMap()
        return self.position

    def getCurrentSquare(self):
        """@return aSquare  The Square at the player's position"""
        x, y = self.getPosition()
        return self.squareAt(x, y)

    # Player supplies, gold, Vision and Brain

    def getMaxStrength(self) -> int:
        """@return theMaximum   Maximum strength (after Vision cost)"""
        return self.maxStrength

    def getMaxWater(self) -> int:
        """@return theMaximum   Maximum water (after Vision cost)"""
        return self.maxWater

    def getMaxFood(self) -> int:
        """@return theMaximum   Maximum food (after Vision cost)"""
        return self.maxFood

    def getCurrentStrength(self) -> int:
        """@return theStrength  Current strength"""
        return self.currentStrength

    def getCurrentWater(self) -> int:
        """@return theWater Current water"""
        return self.currentWater

    def getCurrentFood(self) -> int:
        """@return theFood  Current food"""
        return self.currentFood

    def getGold(self) -> int:
        """@return theGold  Current gold"""
        return self.gold

    def getVision(self) -> Vision:
        """@return aVision   Vision given"""
        return self.vision

    def getBrain(self):
        """@return aBrain   The Brain, or None if it has not been given"""
        return self.brain

    def setBrain(self, brain) -> None:
        """Gives Player its Brain, usually made after the player; Brain points back to Player."""
        self.brain = brain

    # Methods player types override

    def getCostToEnter(self, square) -> tuple[int, int, int]:
        """Works out what Player pays to enter a square"""
        movement, water, food = square.getTerrain().getCosts()
        return (movement, water, food)

    def getRestRecovery(self) -> int:
        """@return theRecovery  The strength regained (2, unless a type says otherwise)"""
        return NORMAL_REST_RECOVERY

    def getNegotiationBonus(self) -> float:
        """@return theBonus A fraction: 0.10 means 10 percent better"""
        return 0.0

    def getGoldMultiplier(self) -> float:
        """@return theMultiplier    1.0 means exactly what the bonus says"""
        return 1.0

    # Moving & Resting

    def canEnter(self, square) -> bool:
        """Player has enough strength, water AND food to enter a square."""
        movement, water, food = self.getCostToEnter(square)
        assert min(movement, water, food) >= 0, "Cost too small"
        return (self.currentStrength >= movement and self.currentWater >= water and self.currentFood >= food)

    def canMove(self, direction: Direction) -> bool:
        """Step in a direction is possible: square must be on map and player must afford it."""
        square = self.squareToward(direction)
        return square is not None and self.canEnter(square)

    def move(self, direction: Direction) -> bool:
        """Steps one square in a direction and pays the cost to enter. If step leaves map or player cannot afford, nothing changes."""
        square = self.squareToward(direction)
        if square is None or not self.canEnter(square): return False
        movement, water, food = self.getCostToEnter(square)
        self.currentStrength -= movement
        self.currentWater -= water
        self.currentFood -= food
        x, y = self.getPosition()
        self.position = (x + direction.getDx(), y + direction.getDy())
        self.checkSupplies()
        return True

    def getRestCost(self) -> tuple[int, int]:
        """@return theCosts   The (water, food) a rest costs"""
        _, water, food = self.getCostToEnter(self.getCurrentSquare())
        return (self.halveRoundingUp(water), self.halveRoundingUp(food))

    def canRest(self) -> bool:
        """@return canRest  True if rest() would succeed"""
        water, food = self.getRestCost()
        return self.currentWater >= water and self.currentFood >= food

    def rest(self) -> bool:
        """@return didRest  True if the player rested, False if it could not"""
        if not self.canRest(): return False
        water, food = self.getRestCost()
        self.currentWater -= water
        self.currentFood -= food
        self.addStrength(self.getRestRecovery())  # also checks the supplies are still in range
        return True

    # Gaining & Spending supplies

    def addStrength(self, amount: int) -> None:
        """Gives Player strength, never past maximum."""
        assert amount >= 0, "Amount too small"
        self.currentStrength = min(self.maxStrength, self.currentStrength + amount)
        self.checkSupplies()

    def addWater(self, amount: int) -> None:
        """Gives Player water, never past maximum."""
        assert amount >= 0, "Amount too small"
        self.currentWater = min(self.maxWater, self.currentWater + amount)
        self.checkSupplies()

    def addFood(self, amount: int) -> None:
        """Gives Player food, never past maximum."""
        assert amount >= 0, "Amount too small"
        self.currentFood = min(self.maxFood, self.currentFood + amount)
        self.checkSupplies()

    def addGold(self, amount: int) -> None:
        """Gives Player exact amount of gold"""
        assert amount >= 0, "Amount too small"
        self.gold += amount

    def collectGold(self, amount: int) -> None:
        """Picks up gold from a gold bonus and applies this player's gold multiplier."""
        assert amount >= 0, "Amount too small"
        self.addGold(math.floor(amount * self.getGoldMultiplier() + 0.5))

    def spendWater(self, amount: int) -> bool:
        """Spends water"""
        assert amount >= 0, "Amount too small"
        if amount > self.currentWater: return False
        self.currentWater -= amount
        self.checkSupplies()
        return True

    def spendFood(self, amount: int) -> bool:
        """Spends food"""
        assert amount >= 0, "Amount too small"
        if amount > self.currentFood: return False
        self.currentFood -= amount
        self.checkSupplies()
        return True

    def spendGold(self, amount: int) -> bool:
        """Spends gold"""
        assert amount >= 0, "Amount too small"
        if amount > self.gold: return False
        self.gold -= amount
        return True



    def hasEscaped(self) -> bool:
        """Player has reached east"""
        x, y = self.getPosition()
        return not self.getMap().isInBounds(x + 1, y)

    def isExhausted(self) -> bool:
        """Player is stuck: cannot step in any direction and afford to rest."""
        return not self.canRest() and not any(self.canMove(each) for each in Direction)

    def formatStatus(self) -> str:
        """Formats Player for display and reports."""
        place = "is not on a map" if self._map is None else f"at {self._position}"
        return (f"{self.getTypeName()} {place}: strength {self.currentStrength}/{self.maxStrength}, water {self.currentWater}/{self.maxWater}, food {self.currentFood}/{self.maxFood}, gold {self.gold}")

    def __str__(self) -> str: return self.formatStatus()

    @staticmethod
    def terrainType(square) -> str:
        """Names terrain of a square, in lower case."""
        return square.getTerrain().getType().lower()

    @staticmethod
    def halveRoundingUp(value: int) -> int:
        """Halves cost and rounds up, so a discount never makes anything free."""
        assert value >= 0, "Cost too small"
        return (value + 1) // 2

    def squareAt(self, x: int, y: int):
        """Finds Square at spot on map."""
        gameMap = self.getMap()
        if not gameMap.isInBounds(x, y): return None
        return gameMap.getSquare(x, y)

    def squareToward(self, direction: Direction):
        """Finds Square one step away."""
        x, y = self.getPosition()
        return self.squareAt(x + direction.getDx(), y + direction.getDy())

    def checkSupplies(self) -> None:
        """Asserts expectations about strength, water and food"""
        assert 0 <= self.currentStrength <= self.maxStrength, "Strength out of range"
        assert 0 <= self.currentWater <= self.maxWater, "Water out of range"
        assert 0 <= self.currentFood <= self.maxFood, "Food out of range"


class Climber(Player):
    """Player with high strength. Mountains cost it half the movement."""

    def __init__(self, vision: Vision, brain=None) -> None:
        """Constructs Climber, with 30 strength, 15 water and 15 food before Vision cost."""
        super().__init__(30, 15, 15, vision, brain)

    def getTypeName(self) -> str:
        """@return aName    'Climber'"""
        return "Climber"

    def getCostToEnter(self, square) -> tuple[int, int, int]:
        """Gets normal costs, then halves the movement cost (rounded up) if the square is a mountain."""
        movement, water, food = super().getCostToEnter(square)
        if self.terrainType(square) == MOUNTAIN: movement = self._halveRoundingUp(movement)
        return (movement, water, food)


class DesertStrider(Player):
    """Player with a lot of water. Deserts cost it half the water."""

    def __init__(self, vision: Vision, brain=None) -> None:
        """Constructs DesertStrider, with 15 strength, 30 water and 15 food before Vision cost."""
        super().__init__(15, 30, 15, vision, brain)

    def getTypeName(self) -> str:
        """@return aName    'Desert Strider'"""
        return "Desert Strider"

    def getCostToEnter(self, square) -> tuple[int, int, int]:
        """Gets normal costs, then halves the water cost (rounded up) if the square is a desert."""
        movement, water, food = super().getCostToEnter(square)
        if self.terrainType(square) == DESERT: water = self.halveRoundingUp(water)
        return (movement, water, food)


class Hunter(Player):
    """Player with a lot of food. Forests cost it half the food."""

    def __init__(self, vision: Vision, brain=None) -> None:
        """Constructs Hunter, with 15 strength, 15 water and 30 food before Vision cost."""
        super().__init__(15, 15, 30, vision, brain)

    def getTypeName(self) -> str:
        """@return aName    'Hunter'"""
        return "Hunter"

    def getCostToEnter(self, square) -> tuple[int, int, int]:
        """Gets normal costs, then halves the food cost (rounded up) if the square is a forest."""
        movement, water, food = super().getCostToEnter(square)
        if self.terrainType(square) == FOREST: food = self.halveRoundingUp(food)
        return (movement, water, food)


class Camper(Player):
    """Player with balanced stats. Resting gives it back 3 strength, not 2."""

    def __init__(self, vision: Vision, brain=None) -> None:
        """Constructs Camper, with 20 strength, 20 water and 20 food before Vision cost."""
        super().__init__(20, 20, 20, vision, brain)

    def getTypeName(self) -> str:
        """@return aName    'Camper'"""
        return "Camper"

    def getRestRecovery(self) -> int:
        """@return theRecovery  3 strength"""
        return CAMPER_REST_RECOVERY


class Merchant(Player):
    """Player with balanced stats. It gets better trade deals and 50 percent more gold from gold bonuses."""

    def __init__(self, vision: Vision, brain=None) -> None:
        """Constructs Merchant, with 20 strength, 20 water and 20 food before Vision cost."""
        super().__init__(20, 20, 20, vision, brain)

    def getTypeName(self) -> str:
        """@return aName    'Merchant'"""
        return "Merchant"

    def getNegotiationBonus(self) -> float:
        """@return theBonus 0.10, which is 10 percent"""
        return MERCHANT_NEGOTIATION_BONUS

    def getGoldMultiplier(self) -> float:
        """@return theMultiplier    1.5"""
        return MERCHANT_GOLD_MULTIPLIER

# The list of player types, for the startup menu and for runs that compare the types
PLAYER_TYPES = (Climber, DesertStrider, Hunter, Camper, Merchant)