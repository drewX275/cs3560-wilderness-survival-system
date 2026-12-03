"""Unit tests for the Map, Square and Terrain modules."""

import unittest

from game_map import Map
from items import FoodBonus, GoldBonus, Trader, WaterBonus
from player import Camper, Climber, DesertStrider, Hunter
from square import Square
from terrain import Terrain
from vision import Focused


class TestTerrainAndSquare(unittest.TestCase):
    def test_costs_and_types(self):
        for name in Terrain.COSTS:
            terrain = Terrain(name)
            self.assertEqual(terrain.getType(), name)
            self.assertEqual(len(terrain.getCosts()), 3)
            self.assertTrue(all(cost > 0 for cost in terrain.getCosts()))
        with self.assertRaises(ValueError):
            Terrain("ocean")

    def test_contents_and_collected_bonus(self):
        square = Square(2, 3, Terrain("plains"))
        food = FoodBonus(3)
        square.addItem(food)
        square.addItem(WaterBonus(2))
        square.addItem(GoldBonus(2))
        self.assertTrue(square.hasFood())
        self.assertTrue(square.hasWater())
        self.assertTrue(square.hasGold())
        self.assertFalse(square.hasTrader())
        player = Camper(Focused())
        food.use(player, 1)
        self.assertFalse(square.hasFood())


class TestMap(unittest.TestCase):
    def test_dimensions_bounds_and_start(self):
        gameMap = Map(7, 5, "easy", seed=4)
        gameMap.generate()
        self.assertEqual((gameMap.getWidth(), gameMap.getHeight()), (7, 5))
        self.assertTrue(gameMap.isInBounds(6, 4))
        self.assertFalse(gameMap.isInBounds(7, 0))
        self.assertEqual(gameMap.getSquare(0, 2).getTerrain().getType(), "plains")
        self.assertEqual(gameMap.getSquare(6, 4).getPosition(), (6, 4))
        with self.assertRaises(IndexError):
            gameMap.getSquare(7, 4)

    def test_invalid_inputs(self):
        for dimensions in ((0, 2), (2, 0), (-1, 1)):
            with self.assertRaises(ValueError):
                Map(*dimensions)
        with self.assertRaises(ValueError):
            Map(3, 3, "impossible")

    def test_reproducible_generation(self):
        one = Map(20, 10, "medium", seed=12)
        two = Map(20, 10, "medium", seed=12)
        one.generate()
        two.generate()
        signature = lambda gameMap: [
            (sq.getTerrain().getType(), tuple(type(it).__name__ for it in sq.getItems()))
            for row in gameMap.grid for sq in row
        ]
        self.assertEqual(signature(one), signature(two))
        self.assertEqual(sum(1 for row in one.grid for square in row
                             if square.getItems()),
                         sum(1 for row in two.grid for square in row
                             if square.getItems()))

    def test_difficulty_changes_terrain_distribution(self):
        # A large sample to avoid a flaky statistical test.
        def plainsShare(difficulty):
            gameMap = Map(100, 100, difficulty, seed=3)
            gameMap.generate()
            return sum(square.getTerrain().getType() == "plains"
                       for row in gameMap.grid for square in row)
        self.assertGreater(plainsShare("easy"), plainsShare("medium"))
        self.assertGreater(plainsShare("medium"), plainsShare("hard"))

    def test_sparse_items_and_real_player_interface(self):
        gameMap = Map(30, 20, "hard", seed=5)
        gameMap.generate()
        start = gameMap.getSquare(0, 10)
        self.assertEqual(start.getItems(), [])
        count = sum(bool(square.getItems()) for row in gameMap.grid for square in row)
        self.assertLess(count, 150)
        self.assertGreater(count, 0)
        self.assertTrue(any(isinstance(item, Trader)
                            for row in gameMap.grid for square in row
                            for item in square.getItems()))
        player = Camper(Focused())
        player.placeOn(gameMap, 0, 10)
        self.assertEqual(player.getPosition(), (0, 10))
        path = player.getVision().easiestPath()
        self.assertFalse(path.isEmpty())

    def test_gold_does_not_repeat(self):
        gameMap = Map(50, 25, "easy", seed=19)
        gameMap.generate()
        goldBonuses = [item for row in gameMap.grid for square in row
                       for item in square.getItems() if isinstance(item, GoldBonus)]
        self.assertGreater(len(goldBonuses), 0)
        self.assertTrue(all(not bonus.isRepeating() for bonus in goldBonuses))

    def test_player_subclass_terrain_specials(self):
        mountain = Square(0, 0, Terrain("mountain"))
        desert = Square(0, 0, Terrain("desert"))
        forest = Square(0, 0, Terrain("forest"))
        self.assertEqual(Climber(Focused()).getCostToEnter(mountain), (2, 1, 1))
        self.assertEqual(DesertStrider(Focused()).getCostToEnter(desert), (1, 2, 1))
        self.assertEqual(Hunter(Focused()).getCostToEnter(forest), (1, 1, 2))


if __name__ == "__main__":
    unittest.main()
