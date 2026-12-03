# GameEngine: set up, turn loops, status checks, and output for WSS.

from game_map import Map #placeholder of Map file and class name
from player import PLAYER_TYPES
from vision import VISION_TYPES
from brain import BRAIN_TYPES
from items import Trader #placeholder of items files and trader class name

DIFFICULTIES = ("easy", "medium", "hard") 
MAX_DAYS = 1000 #stops a game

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
        self.player.setBrain(brainType(self.player)) #brain constructor placeholder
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

    def displayGameState(self):
        """Prints the day, the player's location and its supplies."""
        p = self.player
        terrain = p.getCurrentSquare().getTerrain().getType()
        print(f"Day {self.currentDay} | {p.getTypeName()} at {p.getPosition()} on {terrain} | "
              f"STR {p.getCurrentStrength()}/{p.getMaxStrength()} "
              f"WAT {p.getCurrentWater()}/{p.getMaxWater()} "
              f"FOOD {p.getCurrentFood()}/{p.getMaxFood()} | Gold {p.getGold()}")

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
