import pygame
import math
import random
from typing import List, Tuple, Optional
from enum import Enum
from game_engine import Entity, Vector2, CollisionGroup, SCREEN_WIDTH, SCREEN_HEIGHT
from particles import ParticleSystem

class WeaponType(Enum):
    SINGLE = "single"
    DOUBLE = "double"
    TRIPLE = "triple"

WEAPON_CONFIGS = {
    WeaponType.SINGLE: {
        "name": "单发",
        "fire_rate": 0.25,
        "damage": 10,
        "bullet_speed": 600,
        "spread_angles": [0.0]
    },
    WeaponType.DOUBLE: {
        "name": "双发",
        "fire_rate": 0.28,
        "damage": 10,
        "bullet_speed": 600,
        "spread_angles": [-0.1, 0.1]
    },
    WeaponType.TRIPLE: {
        "name": "三发",
        "fire_rate": 0.3,
        "damage": 10,
        "bullet_speed": 600,
        "spread_angles": [-0.15, 0.0, 0.15]
    }
}

class PlayerBullet(Entity):
    def __init__(self, pos: Vector2, velocity: Vector2, damage: float = 10):
        super().__init__(pos, CollisionGroup.PLAYER_BULLET, collision_radius=4)
        self.velocity = velocity
        self.damage = damage
        self.lifetime = 2.0
        self.angle = math.atan2(velocity.y, velocity.x)
        self.trail_timer = 0.0
        self.trail_interval = 0.02
    
    def update(self, dt: float):
        super().update(dt)
        self.pos = self.pos + self.velocity * dt
        self.lifetime -= dt
        
        self.trail_timer += dt
        if self.trail_timer >= self.trail_interval and self.game:
            self.trail_timer = 0.0
            ParticleSystem.create_resource_trail(self.game, self.pos, (150, 200, 255))
        
        if self.lifetime <= 0:
            self.kill()
        
        if (self.pos.x < -20 or self.pos.x > SCREEN_WIDTH + 20 or
            self.pos.y < -20 or self.pos.y > SCREEN_HEIGHT + 20):
            self.kill()
    
    def render(self, surface: pygame.Surface, offset: Tuple[int, int] = (0, 0)):
        if not self.alive:
            return
        
        draw_pos = (int(self.pos.x + offset[0]), int(self.pos.y + offset[1]))
        
        pygame.draw.circle(surface, (100, 180, 255), draw_pos, 5)
        pygame.draw.circle(surface, (200, 230, 255), draw_pos, 2)

class WeaponSystem:
    def __init__(self, owner: Entity):
        self.owner = owner
        self.current_type = WeaponType.SINGLE
        self.fire_timer = 0.0
        self.is_firing = False
        self.damage_multiplier = 1.0
        self.fire_rate_multiplier = 1.0
    
    def set_weapon_type(self, weapon_type: WeaponType):
        self.current_type = weapon_type
    
    def set_damage_multiplier(self, multiplier: float):
        self.damage_multiplier = multiplier
    
    def set_fire_rate_multiplier(self, multiplier: float):
        self.fire_rate_multiplier = multiplier
    
    def start_firing(self):
        self.is_firing = True
    
    def stop_firing(self):
        self.is_firing = False
    
    def update(self, dt: float, target_angle: float = 0.0):
        config = WEAPON_CONFIGS[self.current_type]
        actual_fire_rate = config["fire_rate"] / self.fire_rate_multiplier
        
        self.fire_timer += dt
        
        if self.is_firing and self.fire_timer >= actual_fire_rate:
            self.fire_timer = 0.0
            self._fire(target_angle)
    
    def _fire(self, angle: float):
        if not self.owner.game:
            return
        
        config = WEAPON_CONFIGS[self.current_type]
        actual_damage = config["damage"] * self.damage_multiplier
        bullet_speed = config["bullet_speed"]
        
        for spread_angle in config["spread_angles"]:
            total_angle = angle + spread_angle
            
            bullet_pos = Vector2(
                self.owner.pos.x + math.cos(total_angle) * 25,
                self.owner.pos.y + math.sin(total_angle) * 25
            )
            
            bullet_velocity = Vector2(
                math.cos(total_angle) * bullet_speed,
                math.sin(total_angle) * bullet_speed
            )
            
            bullet = PlayerBullet(bullet_pos, bullet_velocity, actual_damage)
            self.owner.game.entity_manager.add_entity(bullet, self.owner.game)
    
    def on_collision_with_enemy(self, bullet: PlayerBullet, enemy: Entity):
        if hasattr(enemy, 'take_damage'):
            enemy.take_damage(bullet.damage)
