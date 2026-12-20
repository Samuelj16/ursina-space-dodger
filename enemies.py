import math
import random
from ursina import *


class Asteroid(Entity):
    # Class attributes: shared by EVERY asteroid made from this blueprint
    x_range = 7.0
    y_range = 4.0
    min_z = 22
    max_z = 48

    def __init__(self, state, player):
        # Receive state and player so enemies.py never needs to import main.py!
        self.state = state
        self.player = player
        super().__init__(model='cube', color=color.light_gray, collider='box')
        self.respawn()

    def respawn(self):
        self.scale = random.uniform(0.7, 1.6)
        self.position = (
            random.uniform(-self.x_range, self.x_range),
            random.uniform(-self.y_range, self.y_range),
            random.uniform(self.min_z, self.max_z),
        )
        self.speed = random.uniform(8, 16)
        self.spin_x = random.uniform(-60, 60)
        self.spin_y = random.uniform(-60, 60)

    def hit(self):
        self.state.add_score(1)
        self.respawn()

    def update(self):
        if self.state.game_over:
            return
        self.z -= self.speed * time.dt
        self.rotation_x += self.spin_x * time.dt
        self.rotation_y += self.spin_y * time.dt
        if self.player.invuln_timer == 0 and self.intersects(self.player).hit:
            self.state.lose_life()
            self.player.invuln_timer = 1.5
            self.player.blink(color.red, duration=0.3)
            self.respawn()
        elif self.z < -12:
            self.respawn()


class BigAsteroid(Asteroid):
    # Subclass of Asteroid: 2 HP, cracks orange on hit 1, worth 3 points on hit 2
    def respawn(self):
        super().respawn()
        self.hp = 2
        self.scale = random.uniform(2.2, 2.8)
        self.color = color.violet
        self.speed = random.uniform(5, 9)

    def hit(self):
        self.hp -= 1
        if self.hp <= 0:
            self.state.add_score(3)
            self.respawn()
        else:
            self.color = color.orange


class Comet(Asteroid):
    # Subclass of Asteroid: tiny, fast, cyan, wobbles side to side (worth 2 points!)
    def respawn(self):
        super().respawn()
        self.scale = 0.5
        self.color = color.cyan
        self.speed = random.uniform(18, 25)
        self.wobble_offset = random.uniform(0, math.tau)

    def hit(self):
        self.state.add_score(2)
        self.respawn()

    def update(self):
        super().update()
        if not self.state.game_over:
            self.x += math.sin(time.time() * 4 + self.wobble_offset) * 2.5 * time.dt


class Star(Entity):
    def __init__(self):
        super().__init__(model='sphere', color=color.white, scale=0.09)
        self.position = (random.uniform(-16, 16), random.uniform(-10, 10), random.uniform(-10, 60))
        self.speed = random.uniform(12, 24)

    def update(self):
        self.z -= self.speed * time.dt
        if self.z < -12:
            self.position = (random.uniform(-16, 16), random.uniform(-10, 10), 60)
