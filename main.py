from ursina import *
from enemies import Asteroid, BigAsteroid, Comet, Star

# Create the game window with a black deep-space background
app = Ursina()
window.color = color.black

# Position the camera behind and slightly above the ship, looking forward (+Z)
camera.position = (0, 2, -14)
camera.rotation_x = 6


class GameState:
    # Plain Python class (no Entity needed!) to hold game data with ZERO global variables
    def __init__(self):
        self.score = 0
        self.lives = 3
        self.game_over = False
        self.hud = Text(text='', position=(-0.85, 0.45), scale=1.5)
        self.banner = Text(text='', origin=(0, 0), scale=2, color=color.yellow)
        self.refresh_hud()

    def refresh_hud(self):
        self.hud.text = f'Score: {self.score}   Lives: {self.lives}'

    def add_score(self, points=1):
        self.score += points
        self.refresh_hud()

    def lose_life(self):
        self.lives -= 1
        self.refresh_hud()
        if self.lives <= 0:
            self.game_over = True
            self.banner.text = 'Game Over! Press R to Restart'

    def restart(self):
        self.score = 0
        self.lives = 3
        self.game_over = False
        self.banner.text = ''
        self.refresh_hud()
        player.position = (0, 0, -4)
        player.invuln_timer = 0
        for asteroid in asteroids:
            asteroid.respawn()


class Player(Entity):
    def __init__(self):
        # Set up the main ship body using Ursina's Entity blueprint
        super().__init__(
            model='cube',
            color=color.azure,
            scale=(0.9, 0.4, 1.4),
            position=(0, 0, -4),
            collider='box',
        )
        # Attach wings and an orange thruster right onto the ship
        Entity(parent=self, model='cube', color=color.cyan, scale=(2.4, 0.25, 0.5), position=(0, 0, -0.15))
        Entity(parent=self, model='cube', color=color.orange, scale=(0.45, 0.45, 0.4), position=(0, 0, -0.65))

        # Attributes belonging only to this Player ship
        self.speed = 8
        self.x_limit = 6.5
        self.y_limit = 3.5
        self.invuln_timer = 0

    def update(self):
        if state.game_over:
            return
        self.invuln_timer = max(0, self.invuln_timer - time.dt)

        # Read 4-way movement from both WASD and Arrow keys
        move_x = max(held_keys['d'], held_keys['right arrow']) - max(held_keys['a'], held_keys['left arrow'])
        move_y = max(held_keys['w'], held_keys['up arrow']) - max(held_keys['s'], held_keys['down arrow'])

        self.x += move_x * self.speed * time.dt
        self.y += move_y * self.speed * time.dt

        # Keep the ship inside the flight box
        self.x = max(-self.x_limit, min(self.x_limit, self.x))
        self.y = max(-self.y_limit, min(self.y_limit, self.y))

        # Bank right/left and pitch nose up/down as you fly
        self.rotation_z = move_x * 20
        self.rotation_x = -move_y * 12

    def input(self, key):
        # Fires a Laser on Space, or restarts on R after Game Over
        if key == 'space' and not state.game_over:
            Laser(self.position + Vec3(0, 0, 1.2))
        elif key == 'r' and state.game_over:
            state.restart()


class Laser(Entity):
    def __init__(self, start_position):
        # Spawn a bright green laser bolt at the position passed in
        super().__init__(
            model='cube',
            color=color.lime,
            scale=(0.18, 0.18, 1.4),
            position=start_position,
            collider='box',
        )
        self.speed = 34

    def update(self):
        if state.game_over:
            destroy(self)
            return
        self.z += self.speed * time.dt
        for asteroid in asteroids:
            if self.intersects(asteroid).hit:
                asteroid.hit()
                destroy(self)
                return
        # Clean up missed lasers once they fly far into deep space
        if self.z > 50:
            destroy(self)


# Create our GameState, Player ship, mixed Asteroids, and drifting Starfield
state = GameState()
player = Player()
asteroids = (
    [Asteroid(state, player) for _ in range(4)]
    + [BigAsteroid(state, player) for _ in range(2)]
    + [Comet(state, player) for _ in range(2)]
)
stars = [Star() for _ in range(35)]

app.run()
