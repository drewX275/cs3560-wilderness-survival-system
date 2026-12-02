"""
Items: the things a square can hold, and the Traders.
    - Item is the base class. A non-repeating item can be used once; a repeating item can be used once per day.
    - Bonus (FoodBonus, WaterBonus, GoldBonus) hands the player a fixed amount of one supply.
    - Trader (FoodTrader, WaterTrader, GoldTrader) haggles with the player over an Offer and answers with a Response.
    - Temperament (Friendly, Impatient, Greedy, Moody) is the Trader's strategy for deciding to accept, counter, or reject.
The player cannot tell which kind of Trader or Temperament it is talking to.
"""

from __future__ import annotations

import math
import random
from abc import ABC, abstractmethod
from enum import Enum

FIRST_DAY = 1     # GameEngine starts its days at 1
FAIR_MARKUP = 1.0 # a trader never sells below fair value, whatever the player's negotiation bonus


# Resources, Offers & Responses

class ResourceType(Enum):
    """The three supplies that can change hands in a trade."""

    FOOD = "food"
    WATER = "water"
    GOLD = "gold"


class Offer:
    """
    One proposed trade: what the player gives and what the player wants back. Never changes after it is created.
    Expectations:
        - Every amount is a whole number, 0 or more.
    """

    def __init__(self, give: dict[ResourceType, int] | None = None, want: dict[ResourceType, int] | None = None) -> None:
        """Constructs Offer, for example Offer({ResourceType.GOLD: 2}, {ResourceType.FOOD: 3}) is '2 gold for 3 food'."""
        give = give or {}
        want = want or {}
        assert all(amount >= 0 for amount in give.values()), "Amount given too small"
        assert all(amount >= 0 for amount in want.values()), "Amount wanted too small"
        self.give = {resource: give.get(resource, 0) for resource in ResourceType}
        self.want = {resource: want.get(resource, 0) for resource in ResourceType}

    def getGive(self, resource: ResourceType) -> int:
        """@return theAmount   How much of a resource the player gives"""
        return self.give[resource]

    def getWant(self, resource: ResourceType) -> int:
        """@return theAmount   How much of a resource the player wants back"""
        return self.want[resource]

    def wantsNothing(self) -> bool:
        """@return isEmpty  True if the player asks for nothing"""
        return not any(self.want.values())

    def withWant(self, want: dict[ResourceType, int]) -> Offer:
        """@return anOffer  A copy of this Offer that asks for different amounts"""
        return Offer(self.give, want)

    def isAffordableBy(self, player) -> bool:
        """@return canPay   True if the player has everything it is giving"""
        return (player.getCurrentFood() >= self.give[ResourceType.FOOD]
                and player.getCurrentWater() >= self.give[ResourceType.WATER]
                and player.getGold() >= self.give[ResourceType.GOLD])

    def carryOut(self, player) -> bool:
        """Makes the trade: takes what the player gives, then hands over what it wants. Food and water stop at the player's maximum. Does nothing if the player cannot pay."""
        if not self.isAffordableBy(player): return False
        player.spendFood(self.give[ResourceType.FOOD])
        player.spendWater(self.give[ResourceType.WATER])
        player.spendGold(self.give[ResourceType.GOLD])
        player.addFood(self.want[ResourceType.FOOD])
        player.addWater(self.want[ResourceType.WATER])
        player.addGold(self.want[ResourceType.GOLD])   # exact amount: the Merchant's +50 percent is only for gold bonuses
        return True

    @staticmethod
    def describe(amounts: dict[ResourceType, int]) -> str:
        """Formats amounts like '2 gold, 1 water', or 'nothing'."""
        parts = [f"{amount} {resource.value}" for resource, amount in amounts.items() if amount > 0]
        return ", ".join(parts) if parts else "nothing"

    def __str__(self) -> str:
        return f"{self.describe(self.give)} for {self.describe(self.want)}"


class ResponseType(Enum):
    """The three ways a Trader can answer an Offer."""

    ACCEPT = "accept"
    COUNTER = "counter"
    REJECT = "reject"


class Response:
    """A Trader's answer to an Offer. ACCEPT carries the accepted Offer, COUNTER carries the Trader's new Offer, REJECT carries none."""

    def __init__(self, kind: ResponseType, offer: Offer | None = None, message: str = "") -> None:
        """Constructs Response; use accept, counter or reject instead."""
        assert (offer is None) == (kind is ResponseType.REJECT), "Only a REJECT has no offer"
        self.kind = kind
        self.offer = offer
        self.message = message

    @classmethod
    def accept(cls, offer: Offer, message: str = "Deal.") -> Response:
        return cls(ResponseType.ACCEPT, offer, message)

    @classmethod
    def counter(cls, offer: Offer, message: str = "How about this instead?") -> Response:
        return cls(ResponseType.COUNTER, offer, message)

    @classmethod
    def reject(cls, message: str = "No deal.") -> Response:
        return cls(ResponseType.REJECT, None, message)

    def getKind(self) -> ResponseType:
        """@return theKind  ACCEPT, COUNTER or REJECT"""
        return self.kind

    def getOffer(self) -> Offer | None:
        """@return anOffer  The accepted Offer or the counter-offer; None for a REJECT"""
        return self.offer

    def getMessage(self) -> str:
        """@return theMessage   What the trader says"""
        return self.message

    def isAccepted(self) -> bool:
        return self.kind is ResponseType.ACCEPT

    def isCounter(self) -> bool:
        return self.kind is ResponseType.COUNTER

    def isRejected(self) -> bool:
        return self.kind is ResponseType.REJECT

    def __str__(self) -> str:
        return f"{self.kind.value}: {self.message}" + (f" ({self.offer})" if self.offer else "")


# Items

class Item(ABC):
    """
    Something on a square that the player can use.
        - A non-repeating item is used once and is then exhausted until reset().
        - A repeating item can be used once per day.
    Subclasses say what using it does by overriding apply(player).
    """

    def __init__(self, repeating: bool = False) -> None:
        """Constructs an unused Item."""
        self.repeating = repeating
        self.used = False
        self.lastUsedDay = None

    def isRepeating(self) -> bool:
        """@return isRepeating  True if it can be used once every day"""
        return self.repeating

    def canUse(self, day: int) -> bool:
        """@return canUse   True if the player can use it on this day"""
        if self.repeating: return self.lastUsedDay != day
        return not self.used

    def use(self, player, day: int) -> None:
        """Applies the item to the player and remembers that it was used on this day."""
        assert self.canUse(day), "Item cannot be used today"
        self.apply(player)
        self.used = True
        self.lastUsedDay = day

    @abstractmethod
    def apply(self, player) -> None:
        """Does what this item does to the player."""

    def isExhausted(self) -> bool:
        """@return isGone   True if it was a one-time item and has been used"""
        return self.used and not self.repeating

    def reset(self) -> None:
        """Makes the item unused again (each new day for repeating items, or for the next player through the map)."""
        self.used = False
        self.lastUsedDay = None

    def getTypeName(self) -> str:
        """@return aName    The item's kind, for display"""
        return type(self).__name__


class Bonus(Item):
    """An Item that gives the player a fixed amount of one supply."""

    def __init__(self, amount: int, repeating: bool = False) -> None:
        """Constructs Bonus of the given amount."""
        assert amount >= 1, "Bonus amount too small"
        super().__init__(repeating)
        self.amount = amount

    def getAmount(self) -> int:
        """@return theAmount   How much the bonus gives"""
        return self.amount

    @abstractmethod
    def apply(self, player) -> None:
        """Gives the player the bonus."""

    def __str__(self) -> str:
        return f"{self.getTypeName()}({self.amount}{', repeating' if self.repeating else ''})"


class FoodBonus(Bonus):
    """Extra food, e.g. berries (one-time) or a herd of animals (repeating)."""

    def apply(self, player) -> None:
        """Gives the player food, never past its maximum."""
        player.addFood(self.amount)


class WaterBonus(Bonus):
    """Extra water, e.g. a puddle (one-time) or a stream (repeating)."""

    def apply(self, player) -> None:
        """Gives the player water, never past its maximum."""
        player.addWater(self.amount)


class GoldBonus(Bonus):
    """Gold coins. The player's gold multiplier applies (a Merchant gets 50 percent more)."""

    def apply(self, player) -> None:
        """Gives the player gold through collectGold, which applies its multiplier."""
        player.collectGold(self.amount)


# Temperaments (the Trader's decision strategy)

class Mood(Enum):
    """A Moody trader's mood for the day."""

    GOOD = "good"
    NEUTRAL = "neutral"
    BAD = "bad"


class Temperament(ABC):
    """
    How a Trader haggles. Given how fair an offer is, it decides to accept, counter or reject.
        - patience is how many counter-offers the trader will make in one conversation.
        - markup() is how much more than the fair rate the trader wants (1.2 means 20 percent more).
    fairness, passed to decide, is the value of what the player gives divided by the trader's asking price; 1 or more means the trader is getting its price.
    """

    def __init__(self, patience: int) -> None:
        """Constructs Temperament with a patience of 0 or more."""
        assert patience >= 0, "Patience too small"
        self.patience = patience

    def getTypeName(self) -> str:
        """@return aName    The temperament's kind, for display"""
        return type(self).__name__

    @abstractmethod
    def markup(self) -> float:
        """@return theMarkup   1 or more"""

    def maxCounters(self) -> int:
        """@return theLimit    How many counter-offers before the trader gives up"""
        return self.patience

    def decide(self, offer: Offer, count: int, fairness: float, counterOffer: Offer | None) -> Response:
        """Default haggling: accept a fair offer, counter while patience lasts, then reject. counterOffer is None if no counter is possible."""
        if fairness >= 1: return Response.accept(offer)
        if counterOffer is not None and count < self.maxCounters(): return Response.counter(counterOffer)
        return Response.reject("I've heard enough. Come back tomorrow.")

    def onNewDay(self) -> None:
        """Called at the start of each day; most temperaments stay the same."""


class Friendly(Temperament):
    """Patient and fair: a small markup and many counter-offers."""

    PATIENCE = 5
    MARKUP = 1.1

    def __init__(self) -> None:
        super().__init__(self.PATIENCE)

    def markup(self) -> float:
        """@return theMarkup   1.1"""
        return self.MARKUP


class Impatient(Temperament):
    """Few counter-offers, and walks away at once from an insulting offer."""

    PATIENCE = 2
    MARKUP = 1.2
    INSULT = 0.5   # an offer worth under half its price is an insult

    def __init__(self) -> None:
        super().__init__(self.PATIENCE)

    def markup(self) -> float:
        """@return theMarkup   1.2"""
        return self.MARKUP

    def decide(self, offer: Offer, count: int, fairness: float, counterOffer: Offer | None) -> Response:
        """Rejects an insulting offer outright; otherwise haggles as usual."""
        if fairness < self.INSULT: return Response.reject("Don't waste my time!")
        return super().decide(offer, count, fairness, counterOffer)


class Greedy(Temperament):
    """A big markup, and never takes the player's first offer, even a fair one."""

    PATIENCE = 3
    MARKUP = 1.5

    def __init__(self) -> None:
        super().__init__(self.PATIENCE)

    def markup(self) -> float:
        """@return theMarkup   1.5"""
        return self.MARKUP

    def decide(self, offer: Offer, count: int, fairness: float, counterOffer: Offer | None) -> Response:
        """Always counters the opening offer if it can; otherwise haggles as usual."""
        if count == 0 and counterOffer is not None: return Response.counter(counterOffer, "Hmm, I can do a bit less than that.")
        return super().decide(offer, count, fairness, counterOffer)


class Moody(Temperament):
    """Its markup and patience change with its mood, which changes at random each day."""

    MARKUPS = {Mood.GOOD: 1.05, Mood.NEUTRAL: 1.25, Mood.BAD: 1.6}
    PATIENCES = {Mood.GOOD: 4, Mood.NEUTRAL: 2, Mood.BAD: 0}

    def __init__(self, mood: Mood | None = None, rng: random.Random | None = None) -> None:
        """Constructs Moody in the given mood, or a random one. rng lets tests make the moods repeatable."""
        self.rng = rng or random.Random()
        self.mood = mood or self.rng.choice(list(Mood))
        super().__init__(self.PATIENCES[self.mood])

    def getMood(self) -> Mood:
        """@return theMood  Today's mood"""
        return self.mood

    def markup(self) -> float:
        """@return theMarkup   1.05 in a good mood, 1.25 neutral, 1.6 bad"""
        return self.MARKUPS[self.mood]

    def decide(self, offer: Offer, count: int, fairness: float, counterOffer: Offer | None) -> Response:
        """Haggles as usual, but in a bad mood it never counters."""
        if self.mood is Mood.BAD and fairness < 1: return Response.reject("Not today. Leave me alone.")
        return super().decide(offer, count, fairness, counterOffer)

    def onNewDay(self) -> None:
        """Picks a new mood, and the patience that goes with it."""
        self.mood = self.rng.choice(list(Mood))
        self.patience = self.PATIENCES[self.mood]


# Traders

class Trader(Item):
    """
    A person on a square who trades with the player. Always repeating and never exhausted, since its supply is endless.
        - Each Trader specialises in one commodity, which it values at 1; fairRate says what the other resources are worth in that commodity.
        - It asks for the fair value of what the player wants, times its temperament's markup.
        - The player's negotiation bonus (a Merchant's 10 percent) comes off that markup, but never below the fair value (a markup of 1),
          so a Merchant gets better deals from every temperament yet cannot profit by trading back and forth.
        - Once it rejects, it will not trade again until the next day, so the player cannot keep asking.
    The Brain haggles by calling respond(offer, player) and, on an accepted Response, offer.carryOut(player).
    """

    def __init__(self, temperament: Temperament) -> None:
        """Constructs Trader with its haggling strategy."""
        super().__init__(repeating=True)
        self.temperament = temperament
        self.counterCount = 0
        self.lockedUntilDay = FIRST_DAY
        self.today = FIRST_DAY   # moved on by onNewDay, in step with GameEngine.currentDay

    @abstractmethod
    def commodity(self) -> ResourceType:
        """@return theResource  What this trader specialises in"""

    @abstractmethod
    def fairRate(self, payment: ResourceType) -> float:
        """@return theRate  How many units of the commodity one unit of payment is worth (1 for the commodity itself)"""

    def getTemperament(self) -> Temperament:
        """@return theTemperament   Hidden from the player's Brain by convention; for display and tests"""
        return self.temperament

    def getCounterCount(self) -> int:
        """@return theCount    Counter-offers made in today's conversation"""
        return self.counterCount

    def canUse(self, day: int) -> bool:
        """@return willTrade    True unless the trader walked away and is waiting for a later day"""
        return day >= self.lockedUntilDay

    def isLocked(self) -> bool:
        """@return isLocked True if the trader refuses to talk today"""
        return not self.canUse(self.today)

    def apply(self, player) -> None:
        """A Trader hands nothing out on its own; the trade itself happens through respond and Offer.carryOut."""

    def isExhausted(self) -> bool:
        """@return False   A trader's supply never runs out"""
        return False

    def valueOf(self, amounts: dict[ResourceType, int]) -> float:
        """@return theValue    What some resources are worth to this trader, in units of its commodity"""
        return sum(amount * self.fairRate(resource) for resource, amount in amounts.items())

    def markupFor(self, player) -> float:
        """@return theMarkup   The temperament's markup less the player's negotiation bonus, never below 1 (the fair rate)"""
        bonus = player.getNegotiationBonus()
        assert 0 <= bonus < 1, "Negotiation bonus out of range"
        return max(FAIR_MARKUP, self.temperament.markup() * (1 - bonus))

    def askingPrice(self, offer: Offer, player) -> float:
        """@return thePrice    What the trader wants from this player in return for what the offer asks for"""
        return self.valueOf(offer.want) * self.markupFor(player)

    def fairnessOf(self, offer: Offer, player) -> float:
        """@return theFairness What the player gives divided by the asking price; 1 or more meets the price"""
        price = self.askingPrice(offer, player)
        return math.inf if price == 0 else self.valueOf(offer.give) / price

    def makeCounterOffer(self, offer: Offer, player) -> Offer | None:
        """Keeps what the player gives and shrinks what it gets until the price is met. Returns None if that leaves nothing to give."""
        scale = self.fairnessOf(offer, player)
        counter = offer.withWant({resource: math.floor(amount * scale) for resource, amount in offer.want.items()})
        return None if counter.wantsNothing() else counter

    def respond(self, offer: Offer, player) -> Response:
        """Answers the player's offer: ACCEPT, COUNTER (with a new Offer) or REJECT. The player is needed for its negotiation bonus."""
        if self.isLocked(): return Response.reject("I'm done trading for today.")
        if offer.wantsNothing(): return Response.reject("You haven't asked for anything.")
        fairness = self.fairnessOf(offer, player)
        response = self.temperament.decide(offer, self.counterCount, fairness, self.makeCounterOffer(offer, player))
        if response.isCounter():
            self.counterCount += 1
        else:
            self.endConversation()
            if response.isRejected(): self.lockedUntilDay = self.today + 1
        return response

    def endConversation(self) -> None:
        """Resets the counter-offer count, after a deal or when the player walks away."""
        self.counterCount = 0

    def onNewDay(self) -> None:
        """Starts a new day: a fresh conversation, and the temperament may change."""
        self.today += 1
        self.counterCount = 0
        self.temperament.onNewDay()

    def reset(self) -> None:
        """Puts the trader back to day one, for the next player through the map."""
        super().reset()
        self.counterCount = 0
        self.lockedUntilDay = FIRST_DAY
        self.today = FIRST_DAY

    def __str__(self) -> str:
        return f"{self.getTypeName()}({self.commodity().value})"


class FoodTrader(Trader):
    """Specialises in food: 1 gold is worth 2 food, 1 water is worth 0.8 food."""

    RATES = {ResourceType.FOOD: 1.0, ResourceType.WATER: 0.8, ResourceType.GOLD: 2.0}

    def commodity(self) -> ResourceType:
        return ResourceType.FOOD

    def fairRate(self, payment: ResourceType) -> float:
        return self.RATES[payment]


class WaterTrader(Trader):
    """Specialises in water: 1 gold is worth 2 water, 1 food is worth 0.8 water."""

    RATES = {ResourceType.WATER: 1.0, ResourceType.FOOD: 0.8, ResourceType.GOLD: 2.0}

    def commodity(self) -> ResourceType:
        return ResourceType.WATER

    def fairRate(self, payment: ResourceType) -> float:
        return self.RATES[payment]


class GoldTrader(Trader):
    """Specialises in gold: buys food and water for gold at 0.4 gold each (2.5 per gold)."""

    RATES = {ResourceType.GOLD: 1.0, ResourceType.FOOD: 0.4, ResourceType.WATER: 0.4}

    def commodity(self) -> ResourceType:
        return ResourceType.GOLD

    def fairRate(self, payment: ResourceType) -> float:
        return self.RATES[payment]


# The lists of types, for the map generator and for runs that compare the types
BONUS_TYPES = (FoodBonus, WaterBonus, GoldBonus)
TRADER_TYPES = (FoodTrader, WaterTrader, GoldTrader)
TEMPERAMENT_TYPES = (Friendly, Impatient, Greedy, Moody)


def makeRandomTrader(rng: random.Random | None = None) -> Trader:
    """@return aTrader  A trader of a random kind with a random temperament, for the map generator"""
    rng = rng or random.Random()
    temperamentType = rng.choice(TEMPERAMENT_TYPES)
    temperament = Moody(rng=rng) if temperamentType is Moody else temperamentType()
    return rng.choice(TRADER_TYPES)(temperament)
