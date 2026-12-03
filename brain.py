"""Brain and its subclasses"""

from path import Path
from direction import Direction
from abc import ABC, abstractmethod
import random

class Brain(ABC):

    def __init__(self, player):
        self.player = player
        if player is not None:
            self.vision = player.getVision()

    def setPlayer(self, player):
        self.player = player
        self.vision = player.getVision()
    
    @abstractmethod
    def makeMove(self):
        pass





"""Greedy Brain: prioritizes gold and trader"""

class GreedyBrain(Brain):
    
    def makeMove(self):
        # Prioritize gold
        gold = self.vision.closestGold()
        if gold.isEmpty() is False:
            return gold.getFirstMove()
        
        # Prioritize trader
        trader = self.vision.closestTrader()
        if trader.isEmpty() is False:
            return trader.getFirstMove()
        
        # Move randomly if no gold or trader is visible
        return random.choice([Direction.NORTH_EAST, Direction.EAST, Direction.SOUTH_EAST])


class HungryBrain(Brain):

    def makeMove(self):
        food = self.vision.closestFood()
        if not food.isEmpty():
            return food.getFirstMove()

        return random.choice([Direction.NORTH_EAST, Direction.EAST, Direction.SOUTH_EAST])


class ThirstyBrain(Brain):

    def makeMove(self):
        water = self.vision.closestWater()
        if not water.isEmpty():
            return water.getFirstMove()

        return random.choice([Direction.NORTH_EAST, Direction.EAST, Direction.SOUTH_EAST])


class ShortBrain(Brain):

    def makeMove(self):
        path = self.vision.easiestPath()
        if not path.isEmpty():
            return path.getFirstMove()

        return random.choice([Direction.NORTH_EAST, Direction.EAST, Direction.SOUTH_EAST])


class LowestBrain(Brain):

    def makeMove(self):
        path = self.vision.lowestPath()
        if not path.isEmpty():
            return path.getFirstMove()

        return random.choice([Direction.NORTH_EAST, Direction.EAST, Direction.SOUTH_EAST])


class ManualBrain(Brain):

    def makeMove(self):
        self.printAvailableInfo()
        directions = [direction for direction in Direction if self.player.canMove(direction)]

        if directions:
            print("Available moves:")
            for index, direction in enumerate(directions, start=1):
                print(f"  {index}. {direction.name}")

        canRest = self.player.canRest()
        if canRest:
            print("  R. REST")

        if not directions and not canRest:
            print("No legal moves or rest available.")
            return None

        while True:
            choice = input("Choose a direction by name or number" + (" (or R to rest): " if canRest else ": ")).strip().upper()
            if choice == "R" and canRest:
                return None

            if choice.isdigit() and 1 <= int(choice) <= len(directions):
                return directions[int(choice) - 1]

            try:
                direction = Direction[choice]
            except KeyError:
                direction = None
            if direction in directions:
                return direction

            print("Please choose one of the listed moves" + (" or R to rest." if canRest else "."))

    def printAvailableInfo(self):
        player = self.player
        x, y = player.getPosition()
        square = player.getCurrentSquare()
        print(f"{player.getTypeName()} at ({x}, {y}) on {square.getTerrain().getType()}")
        print(f"Strength {player.getCurrentStrength()}/{player.getMaxStrength()} | "
              f"Water {player.getCurrentWater()}/{player.getMaxWater()} | "
              f"Food {player.getCurrentFood()}/{player.getMaxFood()} | Gold {player.getGold()}")
        print("Visible tiles:")

        visible = self.vision.lookAround(player.getMap(), player.getPosition())
        for position, visibleSquare in visible.items():
            contents = [name for name, present in (
                ("food", visibleSquare.hasFood()),
                ("water", visibleSquare.hasWater()),
                ("gold", visibleSquare.hasGold()),
                ("trader", visibleSquare.hasTrader()),
            ) if present]
            description = ", ".join(contents) if contents else "empty"
            print(f"  {position}: {visibleSquare.getTerrain().getType()}, {description}")


BRAIN_TYPES = (GreedyBrain, HungryBrain, ThirstyBrain, ShortBrain, LowestBrain, ManualBrain)




