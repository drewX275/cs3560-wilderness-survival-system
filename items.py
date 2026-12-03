"""Items that sit on squares: regular bonuses, one-time special items, and Traders."""
import sys
from pathlib import Path
from __future__ import annotations
from abc import ABC, abstractmethod

class Item(ABC):
    """
    Something on a square that the player gets when it stands there.
    The GameEngine asks canUse(day) and then calls use(player, day):
        - A one-time item is used up after its first use and never comes back.
        - A repeating item can be used once a day; the engine calls reset() each new day.
    Square can ask givesFood / givesWater / givesGold / isAvailable to answer hasFood() and so on.
    """

    givesFood = False
    givesWater = False
    givesGold = False

    def __init__(self, repeating: bool = False) -> None:
        """Constructs an Item that has not been used yet."""
        self.repeating = repeating
        self.usedUp = False      # one-time item that is gone for good
        self.usedOnDay = None    # repeating item: the day it was last used

    @abstractmethod
    def getName(self) -> str: """@return aName    What the item is called"""

    @abstractmethod
    def applyTo(self, player) -> None:
        """Gives the item's effect to the player."""

    def isRepeating(self) -> bool:
        """@return isRepeating  True if the item comes back every day"""
        return self.repeating

    def isAvailable(self) -> bool:
        """@return isAvailable  True unless the item is used up or already used today"""
        return not self.usedUp and self.usedOnDay is None

    def canUse(self, day: int) -> bool:
        """@return canUse  True if the player can use the item on this day"""
        return self.isAvailable()

    def use(self, player, day: int) -> bool:
        """Gives the effect to the player and marks the item as used. @return didUse"""
        if not self.canUse(day): return False
        self.applyTo(player)
        if self.repeating: self.usedOnDay = day
        else: self.usedUp = True
        return True

    def reset(self) -> None:
        """Makes a repeating item usable again (called once each new day)."""
        if self.repeating: self.usedOnDay = None

    def __str__(self) -> str: return self.getName()


# Regular bonuses

class FoodBonus(Item):
    """Gives the player some food."""

    givesFood = True

    def __init__(self, amount: int, repeating: bool = False) -> None:
        assert amount > 0, "Amount too small"
        super().__init__(repeating)
        self.amount = amount

    def getName(self) -> str: return f"Food Bonus (+{self.amount})"

    def applyTo(self, player) -> None: player.addFood(self.amount)


class WaterBonus(Item):
    """Gives the player some water."""

    givesWater = True

    def __init__(self, amount: int, repeating: bool = False) -> None:
        assert amount > 0, "Amount too small"
        super().__init__(repeating)
        self.amount = amount

    def getName(self) -> str: return f"Water Bonus (+{self.amount})"

    def applyTo(self, player) -> None: player.addWater(self.amount)


class GoldBonus(Item):
    """Gives the player some gold (the Merchant gets 50 percent more)."""

    givesGold = True

    def __init__(self, amount: int, repeating: bool = False) -> None:
        assert amount > 0, "Amount too small"
        super().__init__(repeating)
        self.amount = amount

    def getName(self) -> str: return f"Gold Bonus (+{self.amount})"

    def applyTo(self, player) -> None: player.collectGold(self.amount)


# One-time special items: never repeat, and each one is stronger than a regular bonus

class SpecialItem(Item):
    """A rare item that can be used only once."""

    def __init__(self) -> None:
        super().__init__(repeating=False)


class MedicineKit(SpecialItem):
    """Restores 8 strength and 3 water."""

    givesWater = True

    def getName(self) -> str: return "Medicine Kit"

    def applyTo(self, player) -> None:
        player.addStrength(8)
        player.addWater(3)


class Feast(SpecialItem):
    """Fills food to the maximum."""

    givesFood = True

    def getName(self) -> str: return "Feast"

    def applyTo(self, player) -> None:
        player.addFood(player.getMaxFood())


class Oasis(SpecialItem):
    """Fills water to the maximum."""

    givesWater = True

    def getName(self) -> str: return "Oasis"

    def applyTo(self, player) -> None:
        player.addWater(player.getMaxWater())


class TravelersPack(SpecialItem):
    """Restores 5 of each: strength, water and food."""

    givesFood = True
    givesWater = True

    def getName(self) -> str: return "Traveler's Pack"

    def applyTo(self, player) -> None:
        player.addStrength(5)
        player.addWater(5)
        player.addFood(5)


class TreasureChest(SpecialItem):
    """Holds 25 gold (the Merchant gets 50 percent more)."""

    givesGold = True

    def getName(self) -> str: return "Treasure Chest"

    def applyTo(self, player) -> None:
        player.collectGold(25)


# The list of special item types, for Map.generate() to pick from
SPECIAL_ITEM_TYPES = (MedicineKit, Feast, Oasis, TravelersPack, TreasureChest)


# Trader

class Trader:
    """
    Sells water and food for gold. Not an Item: the engine hands it to the Brain's tradeWith.
    How a trade goes:
        1. The Brain asks getAskingPrice(player, resource, amount).
        2. The Brain calls propose(player, resource, amount, offeredGold).
           - At or above the asking price: the trade happens.
           - Below it: the trader counters with a lower price and loses 1 patience.
           - Out of patience: the trader refuses until the next day.
    The trader trades with the player at most once a day, and restocks every day.
    """

    RESOURCES = ("water", "food")

    def __init__(self, waterPrice: int = 2, foodPrice: int = 2, stock: int = 10, patience: int = 3) -> None:
        """Constructs a Trader with its gold price per unit and how much of each resource it holds."""
        assert waterPrice > 0 and foodPrice > 0, "Price too small"
        assert stock > 0, "Stock too small"
        assert patience >= 0, "Patience too small"
        self.prices = {"water": waterPrice, "food": foodPrice}
        self.fullStock = stock
        self.stock = {"water": stock, "food": stock}
        self.maxPatience = patience
        self.patience = patience
        self.tradedToday = False

    def getName(self) -> str: return "Trader"

    def canUse(self, day: int) -> bool:
        """@return canTrade  True if the trader has not traded today"""
        return not self.tradedToday

    def isAvailable(self) -> bool: return not self.tradedToday

    def isRepeating(self) -> bool: return True

    def getStock(self, resource: str) -> int:
        """@return theStock  How much of the resource the trader has left"""
        return self.stock[resource]

    def getAskingPrice(self, player, resource: str, amount: int) -> int:
        """@return thePrice  The gold asked, after the player's negotiation bonus (always at least 1)"""
        assert resource in self.RESOURCES, "Unknown resource"
        assert amount > 0, "Amount too small"
        price = self.prices[resource] * amount * (1 - player.getNegotiationBonus())
        return max(1, round(price))

    def getLowestPrice(self, player, resource: str, amount: int) -> int:
        """@return thePrice  The least the trader will ever take (75 percent of the asking price)"""
        return max(1, round(self.getAskingPrice(player, resource, amount) * 0.75))

    def propose(self, player, resource: str, amount: int, offeredGold: int) -> tuple[str, int]:
        """
        The player offers gold for some of a resource.
        @return (result, price)  result is "accepted", "counter" or "refused";
                                 price is what was paid, the counter-offer, or 0
        """
        assert offeredGold >= 0, "Offer too small"
        if self.tradedToday or amount > self.stock[resource] or offeredGold > player.getGold():
            return ("refused", 0)

        asking = self.getAskingPrice(player, resource, amount)
        lowest = self.getLowestPrice(player, resource, amount)
        if offeredGold >= asking or (offeredGold >= lowest and self.patience < self.maxPatience):
            self.completeTrade(player, resource, amount, offeredGold)
            return ("accepted", offeredGold)
        if self.patience == 0:
            self.tradedToday = True
            return ("refused", 0)
        self.patience -= 1
        counter = max(lowest, (offeredGold + asking) // 2)  # meet the player halfway, never below the lowest
        return ("counter", counter)

    def completeTrade(self, player, resource: str, amount: int, price: int) -> None:
        """Takes the gold and gives the resource."""
        player.spendGold(price)
        if resource == "water": player.addWater(amount)
        else: player.addFood(amount)
        self.stock[resource] -= amount
        self.tradedToday = True

    def onNewDay(self) -> None:
        """Restocks, restores patience, and allows another trade."""
        self.stock = {"water": self.fullStock, "food": self.fullStock}
        self.patience = self.maxPatience
        self.tradedToday = False

    def __str__(self) -> str: return self.getName()
