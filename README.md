# Wilderness Survival System (WSS)

A turn-based survival simulation where a `Player` navigates a 2D grid from the west edge to the east edge while managing strength, water, food, gold, items, and traders.

## Project Structure

- `game_engine.py` — Interactive CLI runner (`GameEngine`) handling setup prompts, daily turn execution, item/trader interactions, status/grid display, and end-of-game checks.
- `player.py` — `Player` base class and subclasses (`Climber`, `DesertStrider`, `Hunter`, `Camper`, `Merchant`) governing movement, resting, supply bounds, gold, escape/exhaustion checks, and terrain/trade/recovery modifiers.
- `vision.py` — `Vision` base class and subclasses (`Focused`, `Cautious`, `KeenEyed`, `FarSight`) that scan visible squares, find candidate paths, and rank routes (`closestOrder`, `cheapestOrder`).
- `path.py` — Immutable `Path` representation storing moves, movement/water/food costs, and destination coordinates (including `Path.empty()`).
- `direction.py` — Eight-way `Direction` enum (`NORTH`, `SOUTH`, `EAST`, `WEST`, `NORTH_EAST`, `NORTH_WEST`, `SOUTH_EAST`, `SOUTH_WEST`) with `(dx, dy)` offsets and ranking.
- `game_map.py`, `square.py`, `terrain.py`, `items.py` — World grid (`Map`), tile state (`Square`), terrain types/costs (`Terrain`), supply/gold bonuses, and `Trader` negotiation mechanics.
- `brain.py` — Decision strategies (`GreedyBrain`, `HungryBrain`, `ThirstyBrain`, `ShortBrain`, `LowestBrain`, `ManualBrain`) for choosing moves/resting and trading.
- `test_player_vision.py`, `test_game_map.py` — Unit tests covering `Player`, `Vision`, `Map`, `Square`, and `Terrain`.

## Running the Game

Run the simulation from the project directory:

```bash
python3 game_engine.py
