# GameEngine: set up, turn loops, status checks, and output for WSS.

from brain import BRAIN_TYPES, ManualBrain
from game_map import Map  #placeholder of Map file and class name
from items import Trader  #placeholder of items files and trader class name
from player import PLAYER_TYPES
from vision import VISION_TYPES

DIFFICULTIES = ("easy", "medium", "hard") 
MAX_DAYS = 1000 #stops a game

TERRAIN_CODES = {"plains": "pl", "mountain": "mt", "desert": "ds", "swamp": "sw", "forest": "fr"}

class GameEngine:
    """Owns the Map and the Player and runs the game."""

    def __init__(self):
        self.map = None
        self.player = None
        self.currentDay = 1
        self.gameOver = False

    def setupGame(self):
        """Asks the user for the settings, then builds the map and the player."""
        width = int(input("Map width (squares): "))
        height = int(input("Map height (squares): "))
        for i, name in enumerate(DIFFICULTIES):
            print(f"  {i + 1}. {name}")
        difficulty = DIFFICULTIES[int(input("Difficulty number: ")) - 1]

        self.map = Map(width, height, difficulty) #placeholder: map constructor
        self.map.generate() #placeholder of Map method name

        for i, playerClass in enumerate(PLAYER_TYPES):
            print(f"  {i + 1}. {playerClass.__name__}")
        playerType = PLAYER_TYPES[int(input("Player number: ")) - 1]
        for i, visionClass in enumerate(VISION_TYPES):
            print(f"  {i + 1}. {visionClass.__name__}")
        visionType = VISION_TYPES[int(input("Vision number: ")) - 1]
        for i, brainClass in enumerate(BRAIN_TYPES):
            print(f"  {i + 1}. {brainClass.__name__}")
        brainType = BRAIN_TYPES[int(input("Brain number: ")) - 1]

        # The Player needs its Vision when it is created, and the Brain needs the Player
        self.player = playerType(visionType())
        brain = brainType(self.player)
        if hasattr(brain, "setEngine"): brain.setEngine(self)
        self.player.setBrain(brain) #brain constructor placeholder
        self.player.placeOn(self.map, 0, height // 2)  # west edge, middle row

    def run(self):
        """Plays one whole game."""
        self.setupGame()
        while not self.gameOver:
            self.playTurn()
        self.displayResult()

    def playTurn(self):
        """One turn is one day: the Brain acts, then the game updates."""
        direction = self.player.getBrain().makeMove()
        if direction is None:
            self.player.rest()
        else:
            self.player.move(direction)
        self.handleSquareContents()
        self.checkGameStatus()
        self.displayGameState()
        if not self.gameOver:
            self.advanceDay()

    def handleSquareContents(self):
        """Uses any bonuses and starts a trade with any trader on the player's square."""
        square = self.player.getCurrentSquare()
        for item in square.getItems(): #square place holder
            if not item.canUse(self.currentDay): #item placehodler
                continue
            if isinstance(item, Trader):
                self.player.getBrain().tradeWith(item) #Brain placeholder
            else:
                item.use(self.player, self.currentDay) #item placeholder

    def advanceDay(self):
        """Moves to the next day and refreshes traders and repeating items."""
        self.currentDay += 1
        for y in range(self.map.getHeight()): #Map method name
            for x in range(self.map.getWidth()):
                for item in self.map.getSquare(x, y).getItems():
                    if isinstance(item, Trader):
                        item.onNewDay() #Trader placeholder
                    elif item.isRepeating(): #item place holder
                        item.reset() #placeholder

    def checkGameStatus(self):
        """Ends the game if the player escaped (east edge) or is exhausted."""
        if self.player.hasEscaped() or self.player.isExhausted() or self.currentDay > MAX_DAYS:
            self.gameOver = True

    @staticmethod
    def squareToken(square) -> str:
        """Formats a visible square as a 4-char token"""
        terrainType = square.getTerrain().getType().lower()
        if square.hasTrader(): flag = "T"
        elif square.hasGold(): flag = "G"
        elif square.hasFood() and square.hasWater(): flag = "B"
        elif square.hasFood(): flag = "F"
        elif square.hasWater(): flag = "W"
        else: flag = "."
        return f"{TERRAIN_CODES.get(terrainType, terrainType[:2].ljust(2, "?"))}{flag} "

    def formatVisibleGrid(self) -> str:
        """Builds a visual grid showing the player and visible squares around them."""
        px, py = self.player.getPosition()
        visible = self.player.getVision().lookAround(self.map, (px, py))

        xs = [px] + [pos[0] for pos in visible]
        ys = [py] + [pos[1] for pos in visible]
        minX, maxX = min(xs), max(xs)
        minY, maxY = min(ys), max(ys)

        lines = [f"  Vision ({self.player.getVision().getTypeName()}) around ({px}, {py}) [N=up (-y), S=down (+y), W=left (-x), E=right (+x)]:"]
        header = "    y\\x | " + " ".join(f"x={x:<2}" for x in range(minX, maxX + 1))
        lines.append(header)
        lines.append("  " + "-" * (len(header) - 2))

        for y in range(minY, maxY + 1):
            rowCells = []
            for x in range(minX, maxX + 1):
                if (x, y) == (px, py): rowCells.append("[@ ]")
                elif (x, y) in visible: rowCells.append(self.squareToken(visible[(x, y)]))
                else: rowCells.append(" .. ")
            lines.append(f"  y={y:<2}  | " + " ".join(rowCells))

        lines.append("  Legend: [@ ]=You | [ .. ]=Not visible/in box | Terrain: pl=plains mt=mountain ds=desert sw=swamp fr=forest | Contents: F=food W=water B=food+water G=gold T=trader .=none")

        if visible:
            details = []
            for (vx, vy), sq in sorted(visible.items(), key=lambda item: (item[0][1], item[0][0])):
                dx, dy = vx - px, vy - py
                contents = [name for name, present in (("food", sq.hasFood()), ("water", sq.hasWater()), ("gold", sq.hasGold()), ("trader", sq.hasTrader())) if present]
                extra = f" ({', '.join(contents)})" if contents else ""
                details.append(f"({vx},{vy}) [dx={dx:+d},dy={dy:+d}]: {sq.getTerrain().getType()}{extra}")
            lines.append("  Visible: " + " ; ".join(details))
        else: lines.append("  Visible: none")

        return "\n".join(lines)

    def displayVisibleGrid(self) -> None:
        """Prints the visual grid of visible tiles around the player."""
        print(self.formatVisibleGrid())

    def displayGameState(self):
        """Prints the day, the player's location, its supplies, and (for ManualBrain) the visual grid."""
        p = self.player
        terrain = p.getCurrentSquare().getTerrain().getType()
        print(f"Day {self.currentDay} | {p.getTypeName()} at {p.getPosition()} on {terrain} | "
              f"STR {p.getCurrentStrength()}/{p.getMaxStrength()} "
              f"WAT {p.getCurrentWater()}/{p.getMaxWater()} "
              f"FOOD {p.getCurrentFood()}/{p.getMaxFood()} | Gold {p.getGold()}")
        if isinstance(p.getBrain(), ManualBrain): self.displayVisibleGrid()

    def displayResult(self):
        """Prints how the game ended."""
        if self.player.hasEscaped():
            print("The player reached the east edge and escaped!")
        elif self.player.isExhausted():
            print("The player ran out of resources and could not go on.")
        else:
            print("The player ran out of resources and could not go on.")
        print(f"Days: {self.currentDay}   Gold: {self.player.getGold()}")


if __name__ == "__main__":
    GameEngine().run()
