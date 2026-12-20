import math
import random
from ursina import *
from ursina.shaders.unlit_shader import unlit_shader


class Asteroid(Entity):
    # Class attributes: shared by EVERY asteroid made from this blueprint
    x_range = 7.0
    y_range = 4.0
    min_z = 22
    max_z = 48

    def __init__(self, state, player, lit_shader=None, rock_texture=None, asteroid_model='sphere'):
        # Receive state, player, shader, texture, and .obj mesh so enemies.py stays decoupled
        self.state = state
        self.player = player
        super().__init__(
            model=asteroid_model,
            color=color.white,
            texture=rock_texture,
            shader=lit_shader or unlit_shader,
            collider='sphere',
        )
        self.respawn()

    def respawn(self):
        # Slightly irregular scale makes each asteroid look like a sculpted boulder
        base = random.uniform(0.65, 1.35)
        self.scale = (
            base * random.uniform(0.85, 1.25),
            base * random.uniform(0.80, 1.20),
            base * random.uniform(0.85, 1.25),
        )
        self.position = (
            random.uniform(-self.x_range, self.x_range),
            random.uniform(-self.y_range, self.y_range),
            random.uniform(self.min_z, self.max_z),
        )
        self.speed = random.uniform(8, 16)
        self.spin_x = random.uniform(-60, 60)
        self.spin_y = random.uniform(-60, 60)

    def take_damage(self):
        self.state.add_score(1)
        self.respawn()

    def update(self):
        if not self.state.started or self.state.game_over:
            return
        self.z -= self.speed * time.dt
        self.rotation_x += self.spin_x * time.dt
        self.rotation_y += self.spin_y * time.dt
        if self.player.invuln_timer == 0 and self.intersects(self.player).hit:
            self.state.lose_life()
            self.player.invuln_timer = 1.5
            self.player.blink(color.red, duration=0.3, shader=unlit_shader)
            self.respawn()
        elif self.z < -12:
            self.respawn()


class BigAsteroid(Asteroid):
    # Subclass of Asteroid: 2 HP, cratered violet-tinted boulder (worth 3 points)
    def respawn(self):
        super().respawn()
        self.hp = 2
        base = random.uniform(1.9, 2.5)
        self.scale = (base * 1.1, base * 0.9, base)
        self.color = color.rgb(0.82, 0.56, 1.0)
        self.speed = random.uniform(5, 9)

    def take_damage(self):
        self.hp -= 1
        if self.hp <= 0:
            self.state.add_score(3)
            self.respawn()
        else:
            # Cracked molten glow when down to 1 HP
            self.color = color.rgb(1.0, 0.55, 0.18)


class Comet(Asteroid):
    # Subclass of Asteroid: icy cratered basalt core with high-contrast rim light & glowing tail
    def __init__(self, state, player, lit_shader=None, rock_texture=None, asteroid_model='sphere'):
        super().__init__(state, player, lit_shader=lit_shader or unlit_shader, rock_texture=rock_texture, asteroid_model=asteroid_model)
        self.tail = Entity(
            parent=self,
            model='sphere',
            color=color.rgba(0.18, 0.96, 1.0, 0.45),
            scale=(0.68, 0.68, 5.2),
            position=(0, 0, 2.3),
            unlit=True,
            shader=unlit_shader,
        )
        # Bright inner plasma core inside the comet's tail
        Entity(
            parent=self.tail,
            model='sphere',
            color=color.rgba(0.75, 1.0, 1.0, 0.72),
            scale=(0.45, 0.45, 0.55),
            position=(0, 0, -0.35),
            unlit=True,
            shader=unlit_shader,
        )

    def respawn(self):
        super().respawn()
        self.scale = 0.56
        self.color = color.rgb(0.65, 0.92, 1.0)
        self.speed = random.uniform(18, 25)
        self.wobble_offset = random.uniform(0, math.tau)

    def take_damage(self):
        self.state.add_score(2)
        self.respawn()

    def update(self):
        if not self.state.started or self.state.game_over:
            return
        # Keep the tail pointing straight back (+Z) instead of tumbling sideways
        self.z -= self.speed * time.dt
        self.x += math.sin(time.time() * 4 + self.wobble_offset) * 2.5 * time.dt
        if self.player.invuln_timer == 0 and self.intersects(self.player).hit:
            self.state.lose_life()
            self.player.invuln_timer = 1.5
            self.player.blink(color.red, duration=0.3, shader=unlit_shader)
            self.respawn()
        elif self.z < -12:
            self.respawn()


class Star(Entity):
    def __init__(self):
        tint = random.choice([color.white, color.rgb(0.82, 0.92, 1.0), color.rgb(1.0, 0.95, 0.82)])
        super().__init__(
            model='sphere',
            color=tint,
            scale=random.uniform(0.05, 0.12),
            unlit=True,
            shader=unlit_shader,
        )
        self.position = (random.uniform(-18, 18), random.uniform(-11, 11), random.uniform(-10, 60))
        self.speed = random.uniform(14, 28)

    def update(self):
        self.z -= self.speed * time.dt
        if self.z < -12:
            self.position = (random.uniform(-18, 18), random.uniform(-11, 11), 60)
