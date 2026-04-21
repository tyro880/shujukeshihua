import pygame
import time
from enum import Enum
from typing import List, Dict, Any, Optional, Callable, Tuple
from dataclasses import dataclass
import math

SCREEN_WIDTH = 1280
SCREEN_HEIGHT = 720
TARGET_FPS = 60

class GameState(Enum):
    MENU = "menu"
    PLAYING = "playing"
    PAUSED = "paused"
    GAME_OVER = "game_over"
    TRANSITION = "transition"

class CollisionGroup(Enum):
    PLAYER = "player"
    PLAYER_BULLET = "player_bullet"
    ENEMY = "enemy"
    ENEMY_BULLET = "enemy_bullet"
    RESOURCE = "resource"
    ASTEROID = "asteroid"
    EXPLOSION = "explosion"

@dataclass
class Vector2:
    x: float = 0.0
    y: float = 0.0
    
    def __add__(self, other: 'Vector2') -> 'Vector2':
        return Vector2(self.x + other.x, self.y + other.y)
    
    def __sub__(self, other: 'Vector2') -> 'Vector2':
        return Vector2(self.x - other.x, self.y - other.y)
    
    def __mul__(self, scalar: float) -> 'Vector2':
        return Vector2(self.x * scalar, self.y * scalar)
    
    def magnitude(self) -> float:
        return math.sqrt(self.x * self.x + self.y * self.y)
    
    def normalized(self) -> 'Vector2':
        mag = self.magnitude()
        if mag > 0:
            return Vector2(self.x / mag, self.y / mag)
        return Vector2(0, 0)
    
    def dot(self, other: 'Vector2') -> float:
        return self.x * other.x + self.y * other.y
    
    def rotate(self, angle: float) -> 'Vector2':
        cos = math.cos(angle)
        sin = math.sin(angle)
        return Vector2(
            self.x * cos - self.y * sin,
            self.x * sin + self.y * cos
        )

class Entity:
    def __init__(self, pos: Vector2, collision_group: CollisionGroup, collision_radius: float = 0):
        self.pos = pos
        self.velocity = Vector2(0, 0)
        self.collision_group = collision_group
        self.collision_radius = collision_radius
        self.alive = True
        self.id = id(self)
        self.angle = 0.0
        self.game: Optional['Game'] = None
    
    def update(self, dt: float):
        pass
    
    def render(self, surface: pygame.Surface, offset: Tuple[int, int] = (0, 0)):
        pass
    
    def on_collision(self, other: 'Entity'):
        pass
    
    def kill(self):
        self.alive = False

class EntityManager:
    def __init__(self):
        self.entities: Dict[int, Entity] = {}
        self.entities_by_group: Dict[CollisionGroup, List[Entity]] = {}
        for group in CollisionGroup:
            self.entities_by_group[group] = []
    
    def add_entity(self, entity: Entity, game: 'Game'):
        entity.game = game
        self.entities[entity.id] = entity
        if entity.collision_group not in self.entities_by_group:
            self.entities_by_group[entity.collision_group] = []
        self.entities_by_group[entity.collision_group].append(entity)
    
    def remove_entity(self, entity: Entity):
        if entity.id in self.entities:
            del self.entities[entity.id]
        group_list = self.entities_by_group.get(entity.collision_group, [])
        if entity in group_list:
            group_list.remove(entity)
    
    def update_all(self, dt: float):
        entities_to_remove = []
        for entity in list(self.entities.values()):
            if entity.alive:
                entity.update(dt)
            if not entity.alive:
                entities_to_remove.append(entity)
        
        for entity in entities_to_remove:
            self.remove_entity(entity)
    
    def render_all(self, surface: pygame.Surface, offset: Tuple[int, int] = (0, 0)):
        for entity in self.entities.values():
            entity.render(surface, offset)
    
    def get_by_group(self, group: CollisionGroup) -> List[Entity]:
        return self.entities_by_group.get(group, [])
    
    def clear(self):
        self.entities.clear()
        for group in self.entities_by_group:
            self.entities_by_group[group].clear()

class CollisionSystem:
    def __init__(self):
        self.collision_pairs: List[Tuple[CollisionGroup, CollisionGroup]] = []
    
    def add_collision_pair(self, group1: CollisionGroup, group2: CollisionGroup):
        self.collision_pairs.append((group1, group2))
    
    def check_collision(self, a: Entity, b: Entity) -> bool:
        if a.collision_radius == 0 or b.collision_radius == 0:
            return False
        dx = a.pos.x - b.pos.x
        dy = a.pos.y - b.pos.y
        distance_sq = dx * dx + dy * dy
        radius_sum = a.collision_radius + b.collision_radius
        return distance_sq <= radius_sum * radius_sum
    
    def update(self, entity_manager: EntityManager):
        for group1, group2 in self.collision_pairs:
            entities1 = entity_manager.get_by_group(group1)
            entities2 = entity_manager.get_by_group(group2)
            
            for a in entities1:
                if not a.alive:
                    continue
                for b in entities2:
                    if not b.alive:
                        continue
                    if a.id == b.id:
                        continue
                    if self.check_collision(a, b):
                        a.on_collision(b)
                        b.on_collision(a)

class StateTransition:
    def __init__(self, duration: float = 0.2):
        self.duration = duration
        self.elapsed = 0.0
        self.active = False
        self.from_state: Optional[GameState] = None
        self.to_state: Optional[GameState] = None
    
    def start(self, from_state: GameState, to_state: GameState):
        self.active = True
        self.elapsed = 0.0
        self.from_state = from_state
        self.to_state = to_state
    
    def update(self, dt: float) -> Optional[GameState]:
        if not self.active:
            return None
        
        self.elapsed += dt
        progress = min(self.elapsed / self.duration, 1.0)
        
        if progress >= 1.0:
            self.active = False
            return self.to_state
        
        return None
    
    def get_alpha(self) -> float:
        if not self.active:
            return 0.0
        progress = self.elapsed / self.duration
        if progress < 0.5:
            return progress * 2
        else:
            return 2 - progress * 2
    
    def render(self, surface: pygame.Surface):
        if not self.active:
            return
        alpha = int(self.get_alpha() * 255)
        if alpha > 0:
            overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, alpha))
            surface.blit(overlay, (0, 0))

class Game:
    def __init__(self):
        pygame.init()
        pygame.mixer.init()
        
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("太空生存 - Space Survival")
        
        self.clock = pygame.time.Clock()
        self.running = True
        
        self.entity_manager = EntityManager()
        self.collision_system = CollisionSystem()
        
        self.current_state = GameState.MENU
        self.previous_state: Optional[GameState] = None
        self.state_transition = StateTransition(0.2)
        
        self.screen_shake = Vector2(0, 0)
        self.shake_duration = 0.0
        self.shake_intensity = 0.0
        
        self.dt = 0.0
        self.last_time = time.time()
        
        self.high_score = 0
        self.stats = {
            'survival_time': 0.0,
            'kills': 0,
            'resources_collected': 0
        }
        
        self._setup_collisions()
        self._init_stars()
    
    def _setup_collisions(self):
        self.collision_system.add_collision_pair(CollisionGroup.PLAYER_BULLET, CollisionGroup.ENEMY)
        self.collision_system.add_collision_pair(CollisionGroup.PLAYER, CollisionGroup.ENEMY_BULLET)
        self.collision_system.add_collision_pair(CollisionGroup.PLAYER, CollisionGroup.ENEMY)
        self.collision_system.add_collision_pair(CollisionGroup.PLAYER, CollisionGroup.RESOURCE)
        self.collision_system.add_collision_pair(CollisionGroup.EXPLOSION, CollisionGroup.PLAYER)
        self.collision_system.add_collision_pair(CollisionGroup.EXPLOSION, CollisionGroup.ENEMY)
    
    def _init_stars(self):
        self.stars = []
        for _ in range(100):
            self.stars.append({
                'x': pygame.Vector2(0, 0).x + pygame.Vector2(SCREEN_WIDTH, SCREEN_HEIGHT).x * (pygame.Vector2(0, 0).x + pygame.Vector2(1, 1).x) / 1,
                'y': pygame.Vector2(0, 0).y + pygame.Vector2(SCREEN_WIDTH, SCREEN_HEIGHT).y * (pygame.Vector2(0, 0).y + pygame.Vector2(1, 1).y) / 1,
                'size': pygame.Vector2(1, 1).x + pygame.Vector2(2, 2).x * (pygame.Vector2(0, 0).x + pygame.Vector2(1, 1).x) / 1,
                'speed': pygame.Vector2(10, 10).x + pygame.Vector2(30, 30).x * (pygame.Vector2(0, 0).x + pygame.Vector2(1, 1).x) / 1
            })
        import random
        self.stars = []
        for _ in range(100):
            self.stars.append({
                'x': random.randint(0, SCREEN_WIDTH),
                'y': random.randint(0, SCREEN_HEIGHT),
                'size': random.randint(1, 2),
                'speed': random.uniform(10, 30)
            })
    
    def add_screen_shake(self, intensity: float = 5.0, duration: float = 0.2):
        self.shake_intensity = intensity
        self.shake_duration = duration
    
    def _update_screen_shake(self, dt: float):
        if self.shake_duration > 0:
            self.shake_duration -= dt
            import random
            self.screen_shake = Vector2(
                random.uniform(-self.shake_intensity, self.shake_intensity),
                random.uniform(-self.shake_intensity, self.shake_intensity)
            )
        else:
            self.screen_shake = Vector2(0, 0)
    
    def _update_stars(self, dt: float):
        for star in self.stars:
            star['y'] += star['speed'] * dt
            if star['y'] > SCREEN_HEIGHT:
                star['y'] = 0
                import random
                star['x'] = random.randint(0, SCREEN_WIDTH)
    
    def change_state(self, new_state: GameState):
        if self.state_transition.active:
            return
        self.previous_state = self.current_state
        self.state_transition.start(self.current_state, new_state)
        self.current_state = GameState.TRANSITION
    
    def _handle_transition_complete(self, target_state: GameState):
        self.current_state = target_state
    
    def _get_state_offset(self) -> Tuple[int, int]:
        return (int(self.screen_shake.x), int(self.screen_shake.y))
    
    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            self._handle_state_event(event)
    
    def _handle_state_event(self, event):
        pass
    
    def update(self):
        current_time = time.time()
        self.dt = current_time - self.last_time
        self.last_time = current_time
        
        max_dt = 1.0 / 30.0
        if self.dt > max_dt:
            self.dt = max_dt
        
        target_dt = 1.0 / TARGET_FPS
        
        if self.state_transition.active:
            result = self.state_transition.update(self.dt)
            if result is not None:
                self._handle_transition_complete(result)
        
        self._update_screen_shake(self.dt)
        self._update_stars(self.dt)
        
        if self.current_state == GameState.PLAYING:
            self.entity_manager.update_all(self.dt)
            self.collision_system.update(self.entity_manager)
    
    def render(self):
        self.screen.fill((10, 10, 20))
        
        self._render_stars()
        
        offset = self._get_state_offset()
        if self.current_state == GameState.PLAYING or self.current_state == GameState.PAUSED:
            self.entity_manager.render_all(self.screen, offset)
        
        self.state_transition.render(self.screen)
        
        pygame.display.flip()
    
    def _render_stars(self):
        for star in self.stars:
            brightness = int(100 + (star['size'] / 2) * 155)
            pygame.draw.circle(self.screen, (brightness, brightness, brightness),
                             (int(star['x']), int(star['y'])), star['size'])
    
    def run(self):
        while self.running:
            self.handle_events()
            self.update()
            self.render()
            self.clock.tick(TARGET_FPS)
        
        pygame.quit()
