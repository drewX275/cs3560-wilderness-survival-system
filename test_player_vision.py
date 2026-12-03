"""Unit tests for Player subclasses and Vision subclasses."""

import unittest

from direction import Direction
from player import Camper, Climber, DesertStrider, Hunter, Merchant, Player
from vision import (
    CAUTIOUS_OFFSETS,
    FAR_SIGHT_OFFSETS,
    FOCUSED_OFFSETS,
    KEEN_EYED_OFFSETS,
    Cautious,
    FarSight,
    Focused,
    KeenEyed,
)


class StubTerrain:
    """Minimal terrain stub returning fixed (movement, water, food) costs."""

    def __init__(self, terrainType: str, costs: tuple[int, int, int]) -> None:
        self.terrainType = terrainType
        self.costs = costs

    def getType(self) -> str: return self.terrainType

    def getCosts(self) -> tuple[int, int, int]: return self.costs


class StubSquare:
    """Minimal square stub for testing movement, resting, and vision queries."""

    def __init__(self, terrain: StubTerrain, food: bool = False, water: bool = False, gold: bool = False, trader: bool = False) -> None:
        self.terrain = terrain
        self.food = food
        self.water = water
        self.gold = gold
        self.trader = trader

    def getTerrain(self) -> StubTerrain: return self.terrain

    def hasFood(self) -> bool: return self.food

    def hasWater(self) -> bool: return self.water

    def hasGold(self) -> bool: return self.gold

    def hasTrader(self) -> bool: return self.trader


class StubMap:
    """Minimal 2D grid stub indexed by (x, y) where x is east and y is south."""

    def __init__(self, width: int, height: int, defaultSquare: StubSquare) -> None:
        self.width = width
        self.height = height
        self.grid = {(x, y): defaultSquare for y in range(height) for x in range(width)}

    def isInBounds(self, x: int, y: int) -> bool: return 0 <= x < self.width and 0 <= y < self.height

    def getSquare(self, x: int, y: int) -> StubSquare:
        assert self.isInBounds(x, y), f"Out of bounds: {(x, y)}"
        return self.grid[(x, y)]

    def setSquare(self, x: int, y: int, square: StubSquare) -> None:
        assert self.isInBounds(x, y), f"Out of bounds: {(x, y)}"
        self.grid[(x, y)] = square


class StubVisionCost:
    """Minimal Vision stub with a configurable stat cost for boundary checks."""

    def __init__(self, statCost: int) -> None:
        self.statCost = statCost
        self.player = None

    def getStatCost(self) -> int: return self.statCost

    def setPlayer(self, player) -> None: self.player = player


class TestPlayer(unittest.TestCase):
    """Tests Player stat initialization, subclass modifiers, movement, resting, and caps."""

    def setUp(self) -> None:
        self.plains = StubTerrain("plains", (1, 1, 1))
        self.mountain = StubTerrain("mountain", (3, 1, 1))
        self.desert = StubTerrain("desert", (1, 3, 1))
        self.forest = StubTerrain("forest", (1, 1, 3))
        self.gameMap = StubMap(4, 3, StubSquare(self.plains))

    def test_vision_stat_costs(self) -> None:
        keenPlayer = Camper(KeenEyed())
        self.assertEqual(keenPlayer.getMaxStrength(), 19)
        self.assertEqual(keenPlayer.getMaxWater(), 19)
        self.assertEqual(keenPlayer.getMaxFood(), 19)
        self.assertEqual(keenPlayer.getGold(), 0)

        farPlayer = Climber(FarSight())
        self.assertEqual(farPlayer.getMaxStrength(), 28)
        self.assertEqual(farPlayer.getMaxWater(), 13)
        self.assertEqual(farPlayer.getMaxFood(), 13)

    def test_halve_rounding_up_and_subclass_discounts(self) -> None:
        self.assertEqual(Player.halveRoundingUp(0), 0)
        self.assertEqual(Player.halveRoundingUp(1), 1)
        self.assertEqual(Player.halveRoundingUp(2), 1)
        self.assertEqual(Player.halveRoundingUp(3), 2)

        climber = Climber(Focused())
        self.assertEqual(climber.getCostToEnter(StubSquare(self.mountain)), (2, 1, 1))
        self.assertEqual(climber.getCostToEnter(StubSquare(self.desert)), (1, 3, 1))

        strider = DesertStrider(Focused())
        self.assertEqual(strider.getCostToEnter(StubSquare(self.desert)), (1, 2, 1))

        hunter = Hunter(Focused())
        self.assertEqual(hunter.getCostToEnter(StubSquare(self.forest)), (1, 1, 2))

    def test_move_deducts_costs_and_rejects_unaffordable_or_off_map_steps(self) -> None:
        player = Camper(Focused())
        player.placeOn(self.gameMap, 0, 1)

        # Stepping WEST from x=0 is off-map and leaves state unchanged.
        self.assertFalse(player.move(Direction.WEST))
        self.assertEqual(player.getPosition(), (0, 1))
        self.assertEqual(player.getCurrentStrength(), 20)

        # Stepping EAST onto a mountain square costs (3, 1, 1) for Camper.
        self.gameMap.setSquare(1, 1, StubSquare(self.mountain))
        self.assertTrue(player.move(Direction.EAST))
        self.assertEqual(player.getPosition(), (1, 1))
        self.assertEqual(player.getCurrentStrength(), 17)
        self.assertEqual(player.getCurrentWater(), 19)
        self.assertEqual(player.getCurrentFood(), 19)

        # Drain strength so a step costing 3 is unaffordable; position and supplies stay unchanged.
        player.currentStrength = 2
        self.gameMap.setSquare(2, 1, StubSquare(self.mountain))
        self.assertFalse(player.move(Direction.EAST))
        self.assertEqual(player.getPosition(), (1, 1))
        self.assertEqual(player.getCurrentStrength(), 2)

    def test_rest_and_supply_clamping(self) -> None:
        self.gameMap.setSquare(1, 1, StubSquare(StubTerrain("plains", (1, 3, 2))))
        camper = Camper(Focused())
        camper.placeOn(self.gameMap, 1, 1)
        camper.currentStrength = 10
        camper.currentWater = 10
        camper.currentFood = 10

        # Rest cost on (1, 3, 2) is halveRoundingUp(3)=2 water and halveRoundingUp(2)=1 food.
        self.assertEqual(camper.getRestCost(), (2, 1))
        self.assertTrue(camper.rest())
        self.assertEqual(camper.getCurrentWater(), 8)
        self.assertEqual(camper.getCurrentFood(), 9)
        self.assertEqual(camper.getCurrentStrength(), 13)

        # Supply additions cannot exceed maximums.
        camper.addStrength(50)
        camper.addWater(50)
        camper.addFood(50)
        self.assertEqual(camper.getCurrentStrength(), camper.getMaxStrength())
        self.assertEqual(camper.getCurrentWater(), camper.getMaxWater())
        self.assertEqual(camper.getCurrentFood(), camper.getMaxFood())

    def test_gold_and_format_status(self) -> None:
        merchant = Merchant(Focused())
        self.assertIn("is not on a map", merchant.formatStatus())

        merchant.placeOn(self.gameMap, 0, 0)
        merchant.collectGold(5)  # 5 * 1.5 = 7.5 -> rounds to 8
        self.assertEqual(merchant.getGold(), 8)
        self.assertFalse(merchant.spendGold(9))
        self.assertTrue(merchant.spendGold(3))
        self.assertEqual(merchant.getGold(), 5)
        self.assertIn("at (0, 0)", merchant.formatStatus())

    def test_has_escaped(self) -> None:
        player = Camper(Focused())
        player.placeOn(self.gameMap, 2, 0)
        self.assertFalse(player.hasEscaped())

        player.placeOn(self.gameMap, 3, 0)
        self.assertTrue(player.hasEscaped())

    def test_is_exhausted_when_cannot_move_or_rest(self) -> None:
        for x in range(4):
            for y in range(3): self.gameMap.setSquare(x, y, StubSquare(StubTerrain("cliff", (5, 5, 5))))

        player = Camper(Focused())
        player.placeOn(self.gameMap, 1, 1)
        player.currentStrength = 0
        player.currentWater = 0
        player.currentFood = 0

        self.assertFalse(player.canRest())
        self.assertTrue(player.isExhausted())

        # Giving enough water and food for resting (halveRoundingUp(5) = 3 each) means not exhausted.
        player.currentWater = 3
        player.currentFood = 3
        self.assertTrue(player.canRest())
        self.assertFalse(player.isExhausted())

    def test_unplaced_player_and_invalid_stat_cost_assertions(self) -> None:
        player = Camper(Focused())
        with self.assertRaises(AssertionError): player.getMap()
        with self.assertRaises(AssertionError): player.getPosition()
        with self.assertRaises(AssertionError): player.move(Direction.EAST)
        with self.assertRaises(AssertionError): player.rest()

        # Negative vision stat cost and over-large stat cost should fail assertions.
        with self.assertRaises(AssertionError): Camper(StubVisionCost(-1))
        with self.assertRaises(AssertionError): Camper(StubVisionCost(20))

        # Placing off-map should fail assertion.
        with self.assertRaises(AssertionError): player.placeOn(self.gameMap, 4, 0)

    def test_spend_water_and_spend_food_boundaries(self) -> None:
        player = Camper(Focused())
        self.assertTrue(player.spendWater(20))
        self.assertEqual(player.getCurrentWater(), 0)
        self.assertFalse(player.spendWater(1))

        self.assertTrue(player.spendFood(20))
        self.assertEqual(player.getCurrentFood(), 0)
        self.assertFalse(player.spendFood(1))


class TestVision(unittest.TestCase):
    """Tests Vision visibility sets, search results, empty paths, and tie-breaking."""

    def setUp(self) -> None:
        self.plains = StubTerrain("plains", (1, 1, 1))
        self.rough = StubTerrain("rough", (4, 1, 1))
        self.gameMap = StubMap(7, 7, StubSquare(self.plains))

    def test_vision_offsets_and_stat_costs(self) -> None:
        self.assertEqual(Focused().getVisibleOffsets(), FOCUSED_OFFSETS)
        self.assertEqual(Cautious().getVisibleOffsets(), CAUTIOUS_OFFSETS)
        self.assertEqual(KeenEyed().getVisibleOffsets(), KEEN_EYED_OFFSETS)
        self.assertEqual(FarSight().getVisibleOffsets(), FAR_SIGHT_OFFSETS)
        self.assertEqual(Focused().getStatCost(), 0)
        self.assertEqual(Cautious().getStatCost(), 0)
        self.assertEqual(KeenEyed().getStatCost(), 1)
        self.assertEqual(FarSight().getStatCost(), 2)

    def test_closest_food_and_empty_path_when_absent(self) -> None:
        player = Camper(Focused())
        player.placeOn(self.gameMap, 1, 2)

        empty = player.getVision().closestFood()
        self.assertTrue(empty.isEmpty())
        self.assertIsNone(empty.getDestination())

        self.gameMap.setSquare(2, 2, StubSquare(self.plains, food=True))
        found = player.getVision().closestFood()
        self.assertFalse(found.isEmpty())
        self.assertEqual(found.getDestination(), (2, 2))
        self.assertEqual(found.getFirstMove(), Direction.EAST)

    def test_tie_breaking(self) -> None:
        # Place player at (1, 2) with Focused vision: sees (2, 1), (2, 2), (2, 3).
        player = Camper(Focused())
        player.placeOn(self.gameMap, 1, 2)

        # (2, 1) and (2, 3) are both 1 step away; make (2, 1) cheaper movement (1 vs 4).
        self.gameMap.setSquare(2, 1, StubSquare(self.plains, water=True))
        self.gameMap.setSquare(2, 3, StubSquare(self.rough, water=True))

        self.assertEqual(player.getVision().closestWater().getDestination(), (2, 1))
        self.assertEqual(player.getVision().secondClosestWater().getDestination(), (2, 3))

        # With KeenEyed at (1, 2), (3, 2) is furthest east (x=3) and 2 moves away.
        keenPlayer = Camper(KeenEyed())
        keenPlayer.placeOn(self.gameMap, 1, 2)
        self.gameMap.setSquare(3, 2, StubSquare(self.plains, gold=True))
        self.assertEqual(keenPlayer.getVision().closestGold().getDestination(), (3, 2))

    def test_tie_breaking_furthest_east_on_equal(self) -> None:
        player = Camper(FarSight())
        player.placeOn(self.gameMap, 1, 3)
        self.gameMap.setSquare(2, 2, StubSquare(self.plains, trader=True))
        self.gameMap.setSquare(2, 4, StubSquare(self.plains, trader=True))

        ranked = player.getVision().rankedPaths(self.gameMap, lambda sq: sq.hasTrader())
        self.assertEqual(len(ranked), 2)
        self.assertEqual(ranked[0].getDestination(), (2, 2))
        self.assertEqual(ranked[1].getDestination(), (2, 4))

    def test_far_sight_boundary_and_out_of_scope_target(self) -> None:
        player = Camper(FarSight())
        player.placeOn(self.gameMap, 2, 3)

        self.assertIn((2, 0), FAR_SIGHT_OFFSETS)
        self.assertNotIn((3, 0), FAR_SIGHT_OFFSETS)

        self.gameMap.setSquare(5, 3, StubSquare(self.plains, gold=True))
        self.assertTrue(player.getVision().closestGold().isEmpty())

        self.gameMap.setSquare(4, 3, StubSquare(self.plains, gold=True))
        found = player.getVision().closestGold()
        self.assertFalse(found.isEmpty())
        self.assertEqual(found.getDestination(), (4, 3))

    def test_easiest_path_prefers_lower_movement_cost(self) -> None:
        player = Camper(Focused())
        player.placeOn(self.gameMap, 1, 2)
        self.gameMap.setSquare(2, 1, StubSquare(self.rough))
        self.gameMap.setSquare(2, 2, StubSquare(self.plains))
        self.gameMap.setSquare(2, 3, StubSquare(self.rough))

        easiest = player.getVision().easiestPath()
        self.assertEqual(easiest.getDestination(), (2, 2))
        self.assertEqual(easiest.getMovementCost(), 1)


if __name__ == "__main__":
    unittest.main()