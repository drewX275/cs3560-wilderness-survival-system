"""Brain and its subclasses"""

import random
from abc import ABC, abstractmethod

from direction import Direction


class Brain(ABC):

    def __init__(self, player):
        self.player = player
        self.engine = None
        if player is not None:
            self.vision = player.getVision()

    def setPlayer(self, player):
        self.player = player
        self.vision = player.getVision()

    def setEngine(self, engine): self.engine = engine
    
    def tradeWith(self, trader):
        """Negotiates with a Trader for needed water or food if the player has gold."""
        if self.player is None or trader is None: return
        if hasattr(trader, "isAvailable") and not trader.isAvailable():
            print("[Trade] Trader is unavailable today.")
            return
        if self.player.getGold() <= 0:
            print("[Trade] Skipped: no gold.")
            return

        missingWater = max(0, self.player.getMaxWater() - self.player.getCurrentWater())
        missingFood = max(0, self.player.getMaxFood() - self.player.getCurrentFood())
        if missingWater == 0 and missingFood == 0:
            print("[Trade] Skipped: water and food are already full.")
            return

        waterRatio = self.player.getCurrentWater() / max(1, self.player.getMaxWater())
        foodRatio = self.player.getCurrentFood() / max(1, self.player.getMaxFood())
        if missingWater > 0 and (missingFood == 0 or waterRatio <= foodRatio): resource, needed = "water", missingWater
        else: resource, needed = "food", missingFood

        stock = trader.getStock(resource)
        if stock <= 0:
            other = "food" if resource == "water" else "water"
            otherNeeded = missingFood if resource == "water" else missingWater
            if otherNeeded > 0 and trader.getStock(other) > 0: resource, needed, stock = other, otherNeeded, trader.getStock(other)
            else:
                print("[Trade] Skipped: trader has no stock for needed supplies.")
                return

        amount = min(needed, stock)
        while amount > 0 and trader.getAskingPrice(self.player, resource, amount) > self.player.getGold(): amount -= 1
        if amount <= 0:
            print("[Trade] Skipped: cannot afford asking price for any units.")
            return

        offer = trader.getLowestPrice(self.player, resource, amount)
        offer = min(offer, self.player.getGold())
        maxRounds = getattr(trader, "maxPatience", 3) + 1
        for _ in range(maxRounds):
            if offer > self.player.getGold():
                print("[Trade] Stopped: counter-offer exceeded available gold.")
                break
            status, counterOrPaid = trader.propose(self.player, resource, amount, offer)
            if status == "accepted":
                print(f"[Trade] Bought {amount} {resource} for {counterOrPaid} gold.")
                return
            if status == "refused":
                print(f"[Trade] Trader refused offer for {amount} {resource}.")
                return
            if status == "counter":
                print(f"[Trade] Trader countered with {counterOrPaid} gold for {amount} {resource}.")
                if counterOrPaid > self.player.getGold():
                    print("[Trade] Stopped: counter-offer exceeds available gold.")
                    break
                offer = counterOrPaid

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
        if self.engine is not None and hasattr(self.engine, "formatVisibleGrid"):
            print(self.engine.formatVisibleGrid())
            return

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




