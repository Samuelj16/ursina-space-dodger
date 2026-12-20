from pathlib import Path
from ursina import *
from ursina.shaders.unlit_shader import unlit_shader
from enemies import Asteroid, BigAsteroid, Comet, Star
from macos_fix import install_macos_shaders, make_lit_shader, fix_macos_window
from meshes import ensure_meshes
from textures import ensure_textures

# Install macOS-compatible GLSL 120 shaders (no-op on Windows/Linux)
install_macos_shaders()

# Create the game window at a crisp 1280x720 windowed resolution
app = Ursina(borderless=False, fullscreen=False, size=(1280, 720))
fix_macos_window()
window.color = color.rgb(0.02, 0.03, 0.07)

# Generate/load procedural textures and sculpted .obj 3D meshes
tex_paths = ensure_textures()
mesh_paths = ensure_meshes()
ship_tex = load_texture(tex_paths['ship'])
rock_tex = load_texture(tex_paths['rock'])
sky_tex = load_texture(tex_paths['sky'])
ship_model = mesh_paths['ship']
asteroid_models = mesh_paths['asteroids']

# Lighting rig: harsh top-left space sunlight + very dim dark blue-gray ambient fill
sun = DirectionalLight(shadows=True)
sun.look_at(Vec3(0.68, -0.62, 0.39))
ambient = AmbientLight(color=color.rgba(0.07, 0.09, 0.14, 1))

# High-contrast material shaders (GLSL 120 + bump on macOS; lit_with_shadows_shader elsewhere)
ship_lit_shader = make_lit_shader(shininess=56.0, specular_strength=0.90, rim_color=(0.24, 0.62, 1.0), bump_strength=0.55)
cockpit_lit_shader = make_lit_shader(shininess=128.0, specular_strength=1.45, rim_color=(0.38, 0.78, 1.0), bump_strength=0.0)
rock_lit_shader = make_lit_shader(shininess=10.0, specular_strength=0.14, rim_color=(0.18, 0.24, 0.38), bump_strength=0.95)
comet_lit_shader = make_lit_shader(shininess=32.0, specular_strength=0.55, rim_color=(0.20, 0.95, 1.0), bump_strength=0.80, ambient_color=(0.10, 0.18, 0.26))

# Deep-space nebula skybox (dimmed slightly so harsh sunlit geometry pops dramatically)
skybox = Entity(
    model='sphere',
    texture=sky_tex,
    color=color.rgb(0.55, 0.58, 0.70),
    scale=220,
    double_sided=True,
    unlit=True,
    shader=unlit_shader,
)

# Position the camera behind and slightly above the ship, looking forward (+Z)
camera.position = (0, 2, -14)
camera.rotation_x = 6


class GameState:
    # Plain Python class (no Entity needed!) to hold game data with ZERO global variables
    def __init__(self):
        self.score = 0
        self.lives = 3
        self.started = False
        self.game_over = False
        self.hud = Text(text='', position=(-0.76, 0.45), scale=1.5, enabled=False)
        self.banner = Text(text='', origin=(0, 0), scale=2, color=color.yellow)
        self.refresh_hud()
        self._build_title_screen()

    def _build_title_screen(self):
        # Parent everything to one UI container so hiding the title screen takes 1 line
        self.title_overlay = Entity(parent=camera.ui, z=-1)
        Entity(
            parent=self.title_overlay,
            model='quad',
            scale=(2.2, 1.3),
            color=color.rgba(0.01, 0.02, 0.06, 0.90),
            unlit=True,
            shader=unlit_shader,
        )
        banner_path = Path(__file__).parent / 'assets' / 'banner.png'
        banner_tex = load_texture('assets/banner.png') if banner_path.exists() else None
        if banner_tex:
            # Preserve the banner image's aspect ratio so it never looks stretched
            aspect = banner_tex.width / banner_tex.height if banner_tex.height else 16 / 9
            target_h = 0.62
            target_w = min(1.38, target_h * aspect)
            target_h = target_w / aspect
            Entity(
                parent=self.title_overlay,
                model='quad',
                texture=banner_tex,
                scale=(target_w, target_h),
                position=(0, 0.08),
                unlit=True,
                shader=unlit_shader,
            )
        else:
            Text(
                text='3D SPACE ASTEROID DODGER',
                parent=self.title_overlay,
                origin=(0, 0),
                position=(0, 0.10),
                scale=2.4,
                color=color.cyan,
            )
        self.start_prompt = Text(
            text='Press SPACE or ENTER to Launch',
            parent=self.title_overlay,
            origin=(0, 0),
            position=(0, -0.34),
            scale=1.5,
            color=color.yellow,
        )

    def start_game(self):
        self.started = True
        self.title_overlay.enabled = False
        self.hud.enabled = True

    def refresh_hud(self):
        self.hud.text = f'Score: {self.score}   Lives: {self.lives}'

    def add_score(self, points=1):
        self.score += points
        self.refresh_hud()

    def lose_life(self):
        if self.game_over:
            return
        self.lives = max(0, self.lives - 1)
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
        # Sculpted wedge-nose starfighter (.obj) with dark weathered titanium plating
        hull_tint = color.rgb(0.72, 0.76, 0.82)
        gunmetal = color.rgb(0.32, 0.35, 0.40)
        super().__init__(
            model=ship_model,
            color=hull_tint,
            texture=ship_tex,
            shader=ship_lit_shader,
            scale=1.0,
            position=(0, 0, -4),
            collider='box',
        )
        # Ultra-glossy tinted cockpit canopy nestled into the mid-fuselage shoulder
        Entity(parent=self, model='sphere', color=color.rgb(0.08, 0.18, 0.30), shader=cockpit_lit_shader, scale=(0.50, 0.28, 0.72), position=(0, 0.26, 0.12))
        # Twin gunmetal wing-mounted blasters with glowing cyan muzzle tips
        for side in (-1.30, 1.30):
            Entity(parent=self, model='cube', color=gunmetal, shader=ship_lit_shader, scale=(0.08, 0.08, 0.76), position=(side, -0.02, -0.14))
            Entity(parent=self, model='sphere', color=color.cyan, scale=0.075, position=(side, -0.02, 0.24), unlit=True, shader=unlit_shader)
        # Incandescent dual ion thrusters nested inside the sculpted nacelle nozzles
        for side in (-0.44, 0.44):
            Entity(parent=self, model='sphere', color=color.rgb(1.0, 0.48, 0.06), scale=(0.34, 0.34, 0.32), position=(side, -0.02, -1.10), unlit=True, shader=unlit_shader)
            Entity(parent=self, model='sphere', color=color.rgb(0.95, 0.98, 1.0), scale=(0.20, 0.20, 0.26), position=(side, -0.02, -1.18), unlit=True, shader=unlit_shader)
        # Cyan navigation lights mounted on the canted vertical tail fin tips
        for side in (-1.27, 1.27):
            Entity(parent=self, model='sphere', color=color.cyan, scale=0.085, position=(side, 0.60, -0.74), unlit=True, shader=unlit_shader)

        # Attributes belonging only to this Player ship
        self.speed = 8.5
        self.x_limit = 6.5
        self.y_limit = 3.5
        self.invuln_timer = 0

    def update(self):
        # Slowly drift the distant nebula skybox for cinematic motion
        skybox.rotation_y += 0.6 * time.dt
        if not state.started or state.game_over:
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
        self.rotation_z = move_x * 22
        self.rotation_x = -move_y * 12

    def input(self, key):
        # Launch from the title screen first (without firing a laser on frame 0!)
        if not state.started:
            if key in ('space', 'enter'):
                state.start_game()
            return
        # Fires a glowing Laser on Space, or restarts on R after Game Over
        if key == 'space' and not state.game_over:
            Laser(self.position + Vec3(0, 0, 1.3))
        elif key == 'r' and state.game_over:
            state.restart()


class Laser(Entity):
    def __init__(self, start_position):
        # Bright emissive unlit plasma bolt with soft outer glow
        super().__init__(
            model='cube',
            color=color.rgb(0.45, 1.0, 0.55),
            scale=(0.14, 0.14, 1.6),
            position=start_position,
            collider='box',
            unlit=True,
            shader=unlit_shader,
        )
        Entity(parent=self, model='cube', color=color.rgba(0.2, 1.0, 0.5, 0.35), scale=(2.2, 2.2, 1.25), unlit=True, shader=unlit_shader)
        self.speed = 36

    def update(self):
        if state.game_over:
            destroy(self)
            return
        self.z += self.speed * time.dt
        for asteroid in asteroids:
            if self.intersects(asteroid).hit:
                asteroid.take_damage()
                destroy(self)
                return
        # Clean up missed lasers once they fly far into deep space
        if self.z > 50:
            destroy(self)


# Create our GameState, Player ship, mixed Asteroids, and drifting Starfield
state = GameState()
player = Player()
asteroids = (
    [Asteroid(state, player, lit_shader=rock_lit_shader, rock_texture=rock_tex, asteroid_model=asteroid_models[i % 3]) for i in range(4)]
    + [BigAsteroid(state, player, lit_shader=rock_lit_shader, rock_texture=rock_tex, asteroid_model=asteroid_models[(i + 1) % 3]) for i in range(2)]
    + [Comet(state, player, lit_shader=comet_lit_shader, rock_texture=rock_tex, asteroid_model=asteroid_models[(i + 2) % 3]) for i in range(2)]
)
stars = [Star() for _ in range(40)]

app.run()
