import pygame
import math
import random
from typing import Tuple, Optional, List
from enum import Enum
from game_engine import Entity, Vector2, CollisionGroup, SCREEN_WIDTH, SCREEN_HEIGHT
from particles import ParticleSystem
from upgrades import Resource, ResourceType, RESOURCE_COLORS

class EnemyType(Enum):
    SCOUT = "scout"
    BATTLESHIP = "battleship"
    KAMIKAZE = "kamikaze"

class EnemyState(Enum):
    PATROL = "patrol"
    CHASE = "chase"
    ATTACK = "attack"

class EnemyBullet(Entity):
    def __init__(self, pos: Vector2, velocity: Vector2, damage: float = 10):
        super().__init__(pos, CollisionGroup.ENEMY_BULLET, collision_radius=5)
        self.velocity = velocity
        self.damage = damage
        self.lifetime = 3.0
        self.angle = math.atan2(velocity.y, velocity.x)
    
    def update(self, dt: float):
        super().update(dt)
        self.pos = self.pos + self.velocity * dt
        self.lifetime -= dt
        
        if self.lifetime <= 0:
            self.kill()
        
        if (self.pos.x < -50 or self.pos.x > SCREEN_WIDTH + 50 or
            self.pos.y < -50 or self.pos.y > SCREEN_HEIGHT + 50):
            self.kill()
    
    def render(self, surface: pygame.Surface, offset: Tuple[int, int] = (0, 0)):
        if not self.alive:
            return
        
        draw_pos = (int(self.pos.x + offset[0]), int(self.pos.y + offset[1]))
        
        pygame.draw.circle(surface, (255, 100, 100), draw_pos, 5)
        pygame.draw.circle(surface, (255, 200, 200), draw_pos, 2)

class ExplosionDamage(Entity):
    def __init__(self, pos: Vector2, radius: float, damage: float, owner: Entity):
        super().__init__(pos, CollisionGroup.EXPLOSION, collision_radius=radius)
        self.damage = damage
        self.owner = owner
        self.lifetime = 0.1
        self.hit_entities = set()
    
    def update(self, dt: float):
        super().update(dt)
        self.lifetime -= dt
        if self.lifetime <= 0:
            self.kill()
    
    def on_collision(self, other: Entity):
        if other.id in self.hit_entities:
            return
        if other.id == self.owner.id:
            return
        
        self.hit_entities.add(other.id)
        
        if other.collision_group == CollisionGroup.PLAYER:
            if hasattr(other, 'take_damage'):
                other.take_damage(self.damage)
        elif other.collision_group == CollisionGroup.ENEMY:
            if hasattr(other, 'take_damage'):
                other.take_damage(self.damage)

class BaseEnemy(Entity):
    def __init__(self, pos: Vector2, enemy_type: EnemyType, health: float, 
                 speed: float, collision_radius: float):
        super().__init__(pos, CollisionGroup.ENEMY, collision_radius)
        self.enemy_type = enemy_type
        self.health = health
        self.max_health = health
        self.speed = speed
        self.angle = 0.0
        self.state = EnemyState.PATROL
        self.player_ref: Optional[Entity] = None
        self.damage_on_contact = 20
        self.death_resources: List[Tuple[ResourceType, int]] = []
        self.collision_cooldown = 0.0
        self.collision_cooldown_duration = 0.5
    
    def find_player(self) -> Optional[Entity]:
        if self.game:
            players = self.game.entity_manager.get_by_group(CollisionGroup.PLAYER)
            if players:
                return players[0]
        return None
    
    def get_distance_to_player(self) -> float:
        player = self.find_player()
        if player:
            dx = player.pos.x - self.pos.x
            dy = player.pos.y - self.pos.y
            return math.sqrt(dx * dx + dy * dy)
        return float('inf')
    
    def get_angle_to_player(self) -> float:
        player = self.find_player()
        if player:
            dx = player.pos.x - self.pos.x
            dy = player.pos.y - self.pos.y
            return math.atan2(dy, dx)
        return 0.0
    
    def take_damage(self, damage: float):
        self.health -= damage
        if self.health <= 0:
            self.die()
    
    def die(self):
        if self.game:
            ParticleSystem.create_explosion(self.game, self.pos)
            
            for resource_type, amount in self.death_resources:
                for _ in range(amount):
                    offset_angle = random.uniform(0, math.pi * 2)
                    offset_radius = random.uniform(10, 30)
                    resource_pos = Vector2(
                        self.pos.x + math.cos(offset_angle) * offset_radius,
                        self.pos.y + math.sin(offset_angle) * offset_radius
                    )
                    resource = Resource(resource_pos, resource_type, 1)
                    self.game.entity_manager.add_entity(resource, self.game)
            
            if hasattr(self.game, 'stats'):
                self.game.stats['kills'] += 1
        
        self.kill()
    
    def update(self, dt: float):
        super().update(dt)
        if self.collision_cooldown > 0:
            self.collision_cooldown -= dt
    
    def on_collision(self, other: Entity):
        if other.collision_group == CollisionGroup.PLAYER:
            if self.collision_cooldown > 0:
                return
            if hasattr(other, 'take_damage'):
                other.take_damage(self.damage_on_contact)
                self.collision_cooldown = self.collision_cooldown_duration
                self.die()

class ScoutEnemy(BaseEnemy):
    def __init__(self, pos: Vector2, wave_multiplier: float = 1.0):
        super().__init__(
            pos,
            EnemyType.SCOUT,
            health=30 * wave_multiplier,
            speed=200,
            collision_radius=18
        )
        self.patrol_angle = random.uniform(0, math.pi * 2)
        self.patrol_timer = 0.0
        self.patrol_change_interval = 2.0
        self.chase_distance = 300
        self.chase_speed = 300
        self.death_resources = [
            (ResourceType.ENERGY_CRYSTAL, random.randint(1, 2)),
            (ResourceType.ENGINE_MODULE, random.randint(0, 1))
        ]
    
    def update(self, dt: float):
        super().update(dt)
        
        distance_to_player = self.get_distance_to_player()
        
        if distance_to_player < self.chase_distance:
            self.state = EnemyState.CHASE
            player_angle = self.get_angle_to_player()
            self.angle = player_angle
            current_speed = self.chase_speed
            
            direction = Vector2(
                math.cos(self.angle) * current_speed,
                math.sin(self.angle) * current_speed
            )
            self.pos = self.pos + direction * dt
        else:
            self.state = EnemyState.PATROL
            self.patrol_timer += dt
            
            if self.patrol_timer >= self.patrol_change_interval:
                self.patrol_timer = 0.0
                self.patrol_angle += random.uniform(-math.pi / 2, math.pi / 2)
            
            angle_diff = self.patrol_angle - self.angle
            while angle_diff > math.pi:
                angle_diff -= math.pi * 2
            while angle_diff < -math.pi:
                angle_diff += math.pi * 2
            self.angle += angle_diff * dt * 2
            
            direction = Vector2(
                math.cos(self.angle) * self.speed,
                math.sin(self.angle) * self.speed
            )
            self.pos = self.pos + direction * dt
        
        self._keep_in_bounds()
    
    def _keep_in_bounds(self):
        margin = 50
        if self.pos.x < margin:
            self.pos.x = margin
            self.patrol_angle = math.pi - self.patrol_angle + random.uniform(-0.5, 0.5)
        elif self.pos.x > SCREEN_WIDTH - margin:
            self.pos.x = SCREEN_WIDTH - margin
            self.patrol_angle = math.pi - self.patrol_angle + random.uniform(-0.5, 0.5)
        
        if self.pos.y < margin:
            self.pos.y = margin
            self.patrol_angle = -self.patrol_angle + random.uniform(-0.5, 0.5)
        elif self.pos.y > SCREEN_HEIGHT - margin:
            self.pos.y = SCREEN_HEIGHT - margin
            self.patrol_angle = -self.patrol_angle + random.uniform(-0.5, 0.5)
    
    def render(self, surface: pygame.Surface, offset: Tuple[int, int] = (0, 0)):
        if not self.alive:
            return
        
        center_x = int(self.pos.x + offset[0])
        center_y = int(self.pos.y + offset[1])
        
        body_points = [
            (20, 0),
            (-15, -12),
            (-10, 0),
            (-15, 12)
        ]
        
        rotated_points = []
        for px, py in body_points:
            cos_r = math.cos(self.angle)
            sin_r = math.sin(self.angle)
            rx = px * cos_r - py * sin_r
            ry = px * sin_r + py * cos_r
            rotated_points.append((int(center_x + rx), int(center_y + ry)))
        
        pygame.draw.polygon(surface, (100, 200, 100), rotated_points)
        pygame.draw.polygon(surface, (150, 255, 150), rotated_points, 2)
        
        cockpit_angle = self.angle
        cockpit_x = center_x + math.cos(cockpit_angle) * 5
        cockpit_y = center_y + math.sin(cockpit_angle) * 5
        pygame.draw.circle(surface, (200, 255, 200), (int(cockpit_x), int(cockpit_y)), 4)
        
        if self.health < self.max_health:
            bar_width = 30
            bar_height = 4
            bar_x = center_x - bar_width // 2
            bar_y = center_y - 30
            
            pygame.draw.rect(surface, (60, 60, 60), (bar_x, bar_y, bar_width, bar_height))
            health_percent = self.health / self.max_health
            health_width = int(bar_width * health_percent)
            pygame.draw.rect(surface, (255, 80, 80), (bar_x, bar_y, health_width, bar_height))

class BattleshipEnemy(BaseEnemy):
    def __init__(self, pos: Vector2, wave_multiplier: float = 1.0):
        super().__init__(
            pos,
            EnemyType.BATTLESHIP,
            health=150 * wave_multiplier,
            speed=60,
            collision_radius=35
        )
        self.fire_timer = 0.0
        self.fire_rate = 1.5
        self.bullet_speed = 250
        self.bullet_damage = 25
        self.death_resources = [
            (ResourceType.SHIELD_CORE, random.randint(2, 4)),
            (ResourceType.ENERGY_CRYSTAL, random.randint(1, 3))
        ]
        self.target_angle = 0.0
    
    def update(self, dt: float):
        super().update(dt)
        
        self.target_angle = self.get_angle_to_player()
        angle_diff = self.target_angle - self.angle
        while angle_diff > math.pi:
            angle_diff -= math.pi * 2
        while angle_diff < -math.pi:
            angle_diff += math.pi * 2
        self.angle += angle_diff * dt * 1.5
        
        distance_to_player = self.get_distance_to_player()
        preferred_distance = 400
        
        if distance_to_player > preferred_distance + 50:
            direction = Vector2(
                math.cos(self.angle) * self.speed,
                math.sin(self.angle) * self.speed
            )
            self.pos = self.pos + direction * dt
        elif distance_to_player < preferred_distance - 50:
            direction = Vector2(
                math.cos(self.angle + math.pi) * self.speed * 0.5,
                math.sin(self.angle + math.pi) * self.speed * 0.5
            )
            self.pos = self.pos + direction * dt
        
        self._keep_in_bounds()
        
        self.fire_timer += dt
        if self.fire_timer >= self.fire_rate:
            self.fire_timer = 0.0
            self._shoot()
    
    def _keep_in_bounds(self):
        margin = 60
        self.pos.x = max(margin, min(SCREEN_WIDTH - margin, self.pos.x))
        self.pos.y = max(margin, min(SCREEN_HEIGHT - margin, self.pos.y))
    
    def _shoot(self):
        if self.game:
            bullet_velocity = Vector2(
                math.cos(self.angle) * self.bullet_speed,
                math.sin(self.angle) * self.bullet_speed
            )
            bullet_pos = Vector2(
                self.pos.x + math.cos(self.angle) * 40,
                self.pos.y + math.sin(self.angle) * 40
            )
            bullet = EnemyBullet(bullet_pos, bullet_velocity, self.bullet_damage)
            self.game.entity_manager.add_entity(bullet, self.game)
    
    def render(self, surface: pygame.Surface, offset: Tuple[int, int] = (0, 0)):
        if not self.alive:
            return
        
        center_x = int(self.pos.x + offset[0])
        center_y = int(self.pos.y + offset[1])
        
        body_points = [
            (35, 0),
            (20, -20),
            (-15, -25),
            (-30, -15),
            (-30, 15),
            (-15, 25),
            (20, 20)
        ]
        
        rotated_points = []
        for px, py in body_points:
            cos_r = math.cos(self.angle)
            sin_r = math.sin(self.angle)
            rx = px * cos_r - py * sin_r
            ry = px * sin_r + py * cos_r
            rotated_points.append((int(center_x + rx), int(center_y + ry)))
        
        pygame.draw.polygon(surface, (150, 80, 150), rotated_points)
        pygame.draw.polygon(surface, (200, 120, 200), rotated_points, 3)
        
        turret_x = center_x + math.cos(self.angle) * 15
        turret_y = center_y + math.sin(self.angle) * 15
        pygame.draw.circle(surface, (180, 100, 180), (int(turret_x), int(turret_y)), 12)
        
        barrel_x = turret_x + math.cos(self.angle) * 25
        barrel_y = turret_y + math.sin(self.angle) * 25
        pygame.draw.line(surface, (200, 140, 200),
                        (int(turret_x), int(turret_y)),
                        (int(barrel_x), int(barrel_y)), 6)
        
        if self.health < self.max_health:
            bar_width = 50
            bar_height = 5
            bar_x = center_x - bar_width // 2
            bar_y = center_y - 45
            
            pygame.draw.rect(surface, (60, 60, 60), (bar_x, bar_y, bar_width, bar_height))
            health_percent = self.health / self.max_health
            health_width = int(bar_width * health_percent)
            pygame.draw.rect(surface, (255, 80, 80), (bar_x, bar_y, health_width, bar_height))

class KamikazeEnemy(BaseEnemy):
    def __init__(self, pos: Vector2, wave_multiplier: float = 1.0):
        super().__init__(
            pos,
            EnemyType.KAMIKAZE,
            health=40 * wave_multiplier,
            speed=180,
            collision_radius=20
        )
        self.explosion_radius = 80
        self.explosion_damage = 50
        self.warning_phase = 0.0
        self.warning_speed = 8.0
        self.is_warning = False
        self.trigger_distance = 100
        self.death_resources = [
            (ResourceType.ENGINE_MODULE, random.randint(1, 2))
        ]
        self.damage_on_contact = 0
    
    def update(self, dt: float):
        super().update(dt)
        
        distance_to_player = self.get_distance_to_player()
        
        self.angle = self.get_angle_to_player()
        
        if distance_to_player < self.trigger_distance:
            self.is_warning = True
            self.warning_phase += self.warning_speed * dt
            
            if distance_to_player < 40:
                self._explode()
        else:
            self.is_warning = False
            
            direction = Vector2(
                math.cos(self.angle) * self.speed,
                math.sin(self.angle) * self.speed
            )
            self.pos = self.pos + direction * dt
        
        self._keep_in_bounds()
    
    def _keep_in_bounds(self):
        margin = 30
        self.pos.x = max(margin, min(SCREEN_WIDTH - margin, self.pos.x))
        self.pos.y = max(margin, min(SCREEN_HEIGHT - margin, self.pos.y))
    
    def _explode(self):
        if self.game:
            ParticleSystem.create_explosion(self.game, self.pos, 30, (255, 150, 50))
            
            explosion = ExplosionDamage(
                self.pos,
                self.explosion_radius,
                self.explosion_damage,
                self
            )
            self.game.entity_manager.add_entity(explosion, self.game)
            
            self.game.add_screen_shake(10.0, 0.3)
        
        self.kill()
    
    def die(self):
        self._explode()
    
    def render(self, surface: pygame.Surface, offset: Tuple[int, int] = (0, 0)):
        if not self.alive:
            return
        
        center_x = int(self.pos.x + offset[0])
        center_y = int(self.pos.y + offset[1])
        
        flash_alpha = 1.0
        if self.is_warning:
            flash_alpha = 0.5 + 0.5 * math.sin(self.warning_phase)
        
        body_color = (
            int(255 * flash_alpha),
            int(120 * flash_alpha),
            int(50 * flash_alpha)
        )
        outline_color = (
            int(255 * flash_alpha),
            int(180 * flash_alpha),
            int(100 * flash_alpha)
        )
        
        body_points = [
            (22, 0),
            (5, -15),
            (-18, -12),
            (-18, 12),
            (5, 15)
        ]
        
        rotated_points = []
        for px, py in body_points:
            cos_r = math.cos(self.angle)
            sin_r = math.sin(self.angle)
            rx = px * cos_r - py * sin_r
            ry = px * sin_r + py * cos_r
            rotated_points.append((int(center_x + rx), int(center_y + ry)))
        
        pygame.draw.polygon(surface, body_color, rotated_points)
        pygame.draw.polygon(surface, outline_color, rotated_points, 2)
        
        core_x = center_x + math.cos(self.angle) * -5
        core_y = center_y + math.sin(self.angle) * -5
        pygame.draw.circle(surface, (255, 200, 100), (int(core_x), int(core_y)), 6)
        pygame.draw.circle(surface, (255, 255, 200), (int(core_x), int(core_y)), 3)
        
        if self.is_warning:
            warning_radius = int(20 + 10 * math.sin(self.warning_phase))
            warning_surface = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            pygame.draw.circle(
                warning_surface,
                (255, 100, 50, int(50 * flash_alpha)),
                (center_x, center_y),
                warning_radius,
                2
            )
            surface.blit(warning_surface, (0, 0))
        
        if self.health < self.max_health:
            bar_width = 30
            bar_height = 4
            bar_x = center_x - bar_width // 2
            bar_y = center_y - 30
            
            pygame.draw.rect(surface, (60, 60, 60), (bar_x, bar_y, bar_width, bar_height))
            health_percent = self.health / self.max_health
            health_width = int(bar_width * health_percent)
            pygame.draw.rect(surface, (255, 80, 80), (bar_x, bar_y, health_width, bar_height))

class EnemySpawner:
    def __init__(self, game):
        self.game = game
        self.wave_number = 1
        self.wave_timer = 0.0
        self.wave_duration = 60.0
        self.spawn_timer = 0.0
        self.base_spawn_interval = 3.0
        
        self._update_difficulty()
    
    def _update_difficulty(self):
        self.spawn_interval = max(0.8, self.base_spawn_interval - self.wave_number * 0.3)
        self.wave_multiplier = 1.0 + (self.wave_number - 1) * 0.2
    
    def update(self, dt: float):
        self.wave_timer += dt
        if self.wave_timer >= self.wave_duration:
            self.wave_timer = 0.0
            self.wave_number += 1
            self._update_difficulty()
        
        self.spawn_timer += dt
        if self.spawn_timer >= self.spawn_interval:
            self.spawn_timer = 0.0
            self._spawn_enemy()
    
    def _get_spawn_position(self) -> Vector2:
        import random
        margin = 50
        side = random.randint(0, 3)
        
        if side == 0:
            return Vector2(random.uniform(margin, SCREEN_WIDTH - margin), -margin)
        elif side == 1:
            return Vector2(SCREEN_WIDTH + margin, random.uniform(margin, SCREEN_HEIGHT - margin))
        elif side == 2:
            return Vector2(random.uniform(margin, SCREEN_WIDTH - margin), SCREEN_HEIGHT + margin)
        else:
            return Vector2(-margin, random.uniform(margin, SCREEN_HEIGHT - margin))
    
    def _spawn_enemy(self):
        import random
        if not self.game:
            return
        
        pos = self._get_spawn_position()
        
        scout_chance = 0.5
        battleship_chance = 0.3
        kamikaze_chance = 0.2
        
        if self.wave_number >= 3:
            battleship_chance += 0.1
            kamikaze_chance += 0.1
        
        roll = random.random()
        
        if roll < scout_chance:
            enemy = ScoutEnemy(pos, self.wave_multiplier)
        elif roll < scout_chance + battleship_chance:
            enemy = BattleshipEnemy(pos, self.wave_multiplier)
        else:
            enemy = KamikazeEnemy(pos, self.wave_multiplier)
        
        self.game.entity_manager.add_entity(enemy, self.game)
    
    def get_wave_number(self) -> int:
        return self.wave_number
    
    def get_wave_progress(self) -> float:
        return self.wave_timer / self.wave_duration
    
    def reset(self):
        self.wave_number = 1
        self.wave_timer = 0.0
        self.spawn_timer = 0.0
        self._update_difficulty()
