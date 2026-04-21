import pygame
import math
import random
from typing import Dict, Any, Callable, Optional, Tuple
from enum import Enum
from game_engine import Entity, Vector2, CollisionGroup, SCREEN_WIDTH, SCREEN_HEIGHT
from particles import ParticleSystem

class ResourceType(Enum):
    ENERGY_CRYSTAL = "energy"
    SHIELD_CORE = "shield"
    ENGINE_MODULE = "engine"

RESOURCE_COLORS = {
    ResourceType.ENERGY_CRYSTAL: (255, 80, 80),
    ResourceType.SHIELD_CORE: (80, 150, 255),
    ResourceType.ENGINE_MODULE: (255, 220, 80)
}

RESOURCE_GLOW_COLORS = {
    ResourceType.ENERGY_CRYSTAL: (255, 150, 150),
    ResourceType.SHIELD_CORE: (150, 200, 255),
    ResourceType.ENGINE_MODULE: (255, 240, 150)
}

class Resource(Entity):
    def __init__(self, pos: Vector2, resource_type: ResourceType, amount: int = 1):
        super().__init__(pos, CollisionGroup.RESOURCE, collision_radius=15)
        self.resource_type = resource_type
        self.amount = amount
        self.rotation = 0.0
        self.rotation_speed = random.uniform(2.0, 4.0)
        self.bob_phase = random.uniform(0, math.pi * 2)
        self.bob_speed = 3.0
        self.collected = False
        self.attracted = False
        self.attract_target: Optional[Vector2] = None
        self.attract_speed = 0.0
    
    def update(self, dt: float):
        super().update(dt)
        self.rotation += self.rotation_speed * dt
        self.bob_phase += self.bob_speed * dt
        
        if self.attracted and self.attract_target:
            direction = self.attract_target - self.pos
            distance = direction.magnitude()
            
            if distance > 5:
                self.attract_speed = min(self.attract_speed + 500 * dt, 600)
                normalized = direction.normalized()
                self.pos = self.pos + normalized * self.attract_speed * dt
                
                if self.game:
                    ParticleSystem.create_resource_trail(
                        self.game, self.pos, RESOURCE_COLORS[self.resource_type]
                    )
            else:
                self.collected = True
                self.kill()
    
    def attract_to(self, target: Vector2):
        self.attracted = True
        self.attract_target = Vector2(target.x, target.y)
    
    def render(self, surface: pygame.Surface, offset: Tuple[int, int] = (0, 0)):
        if not self.alive:
            return
        
        bob_offset = math.sin(self.bob_phase) * 3
        center_x = int(self.pos.x + offset[0])
        center_y = int(self.pos.y + offset[1] + bob_offset)
        
        size = 12
        color = RESOURCE_COLORS[self.resource_type]
        glow_color = RESOURCE_GLOW_COLORS[self.resource_type]
        
        temp_surface = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        
        for i in range(3):
            glow_size = size + 6 - i * 2
            alpha = 30 + i * 20
            glow_surface = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            glow_color_with_alpha = (*glow_color, alpha)
            self._draw_diamond(glow_surface, center_x, center_y, glow_size, 
                               self.rotation, glow_color_with_alpha)
            temp_surface.blit(glow_surface, (0, 0))
        
        self._draw_diamond(temp_surface, center_x, center_y, size, self.rotation, color)
        
        inner_color = (min(255, color[0] + 50), min(255, color[1] + 50), min(255, color[2] + 50))
        self._draw_diamond(temp_surface, center_x, center_y, size // 2, self.rotation, inner_color)
        
        surface.blit(temp_surface, (0, 0))
    
    def _draw_diamond(self, surface: pygame.Surface, x: int, y: int, size: int, 
                      rotation: float, color: Tuple[int, ...]):
        points = [
            (0, -size),
            (size, 0),
            (0, size),
            (-size, 0)
        ]
        
        rotated_points = []
        for px, py in points:
            cos_r = math.cos(rotation)
            sin_r = math.sin(rotation)
            rx = px * cos_r - py * sin_r
            ry = px * sin_r + py * cos_r
            rotated_points.append((int(x + rx), int(y + ry)))
        
        if len(color) == 4:
            pygame.draw.polygon(surface, color, rotated_points)
        else:
            pygame.draw.polygon(surface, color, rotated_points)

class UpgradeType(Enum):
    WEAPON_DAMAGE = "weapon_damage"
    WEAPON_SCATTER = "weapon_scatter"
    SHIELD_CAPACITY = "shield_capacity"
    SHIELD_REGEN = "shield_regen"
    MOVE_SPEED = "move_speed"
    COLLECTION_EFFICIENCY = "collection_efficiency"

UPGRADE_INFO = {
    UpgradeType.WEAPON_DAMAGE: {
        "name": "武器伤害",
        "max_level": 5,
        "base_cost": 10,
        "cost_multiplier": 2.0,
        "resource_type": ResourceType.ENERGY_CRYSTAL,
        "description": "提升武器伤害 +20%"
    },
    UpgradeType.WEAPON_SCATTER: {
        "name": "散射模式",
        "max_level": 3,
        "base_cost": 25,
        "cost_multiplier": 3.0,
        "resource_type": ResourceType.ENERGY_CRYSTAL,
        "description": "单发 → 双发 → 三发"
    },
    UpgradeType.SHIELD_CAPACITY: {
        "name": "护盾容量",
        "max_level": 5,
        "base_cost": 10,
        "cost_multiplier": 2.0,
        "resource_type": ResourceType.SHIELD_CORE,
        "description": "提升护盾上限 +25%"
    },
    UpgradeType.SHIELD_REGEN: {
        "name": "护盾恢复",
        "max_level": 3,
        "base_cost": 20,
        "cost_multiplier": 2.5,
        "resource_type": ResourceType.SHIELD_CORE,
        "description": "恢复速度 +50%"
    },
    UpgradeType.MOVE_SPEED: {
        "name": "飞船移速",
        "max_level": 5,
        "base_cost": 8,
        "cost_multiplier": 2.0,
        "resource_type": ResourceType.ENGINE_MODULE,
        "description": "移动速度 +15%"
    },
    UpgradeType.COLLECTION_EFFICIENCY: {
        "name": "采集效率",
        "max_level": 3,
        "base_cost": 15,
        "cost_multiplier": 2.0,
        "resource_type": ResourceType.ENGINE_MODULE,
        "description": "采集速度 +50%"
    }
}

class UpgradeManager:
    def __init__(self):
        self.levels: Dict[UpgradeType, int] = {
            UpgradeType.WEAPON_DAMAGE: 0,
            UpgradeType.WEAPON_SCATTER: 0,
            UpgradeType.SHIELD_CAPACITY: 0,
            UpgradeType.SHIELD_REGEN: 0,
            UpgradeType.MOVE_SPEED: 0,
            UpgradeType.COLLECTION_EFFICIENCY: 0
        }
        
        self.resources: Dict[ResourceType, int] = {
            ResourceType.ENERGY_CRYSTAL: 0,
            ResourceType.SHIELD_CORE: 0,
            ResourceType.ENGINE_MODULE: 0
        }
        
        self.callbacks: Dict[UpgradeType, Callable] = {}
    
    def register_callback(self, upgrade_type: UpgradeType, callback: Callable):
        self.callbacks[upgrade_type] = callback
    
    def get_upgrade_cost(self, upgrade_type: UpgradeType) -> int:
        info = UPGRADE_INFO[upgrade_type]
        current_level = self.levels[upgrade_type]
        if current_level >= info["max_level"]:
            return -1
        
        cost = int(info["base_cost"] * (info["cost_multiplier"] ** current_level))
        return cost
    
    def can_upgrade(self, upgrade_type: UpgradeType) -> bool:
        cost = self.get_upgrade_cost(upgrade_type)
        if cost == -1:
            return False
        
        info = UPGRADE_INFO[upgrade_type]
        resource_type = info["resource_type"]
        return self.resources[resource_type] >= cost
    
    def upgrade(self, upgrade_type: UpgradeType) -> bool:
        if not self.can_upgrade(upgrade_type):
            return False
        
        cost = self.get_upgrade_cost(upgrade_type)
        info = UPGRADE_INFO[upgrade_type]
        resource_type = info["resource_type"]
        
        self.resources[resource_type] -= cost
        self.levels[upgrade_type] += 1
        
        if upgrade_type in self.callbacks:
            self.callbacks[upgrade_type]()
        
        return True
    
    def add_resource(self, resource_type: ResourceType, amount: int = 1):
        self.resources[resource_type] += amount
    
    def get_level(self, upgrade_type: UpgradeType) -> int:
        return self.levels[upgrade_type]
    
    def get_resource_count(self, resource_type: ResourceType) -> int:
        return self.resources[resource_type]
    
    def reset(self):
        for upgrade_type in self.levels:
            self.levels[upgrade_type] = 0
        for resource_type in self.resources:
            self.resources[resource_type] = 0

class Asteroid(Entity):
    def __init__(self, pos: Vector2):
        super().__init__(pos, CollisionGroup.ASTEROID, collision_radius=35)
        self.vertices = self._generate_vertices()
        self.rotation = 0.0
        self.rotation_speed = random.uniform(-0.5, 0.5)
        self.health = 100
        self.max_health = 100
        self.resource_type = random.choice(list(ResourceType))
        self.resource_amount = random.randint(2, 5)
        self.collecting = False
        self.collect_progress = 0.0
        self.collect_target: Optional[Vector2] = None
    
    def _generate_vertices(self) -> list:
        import random
        vertices = []
        num_vertices = random.randint(6, 10)
        for i in range(num_vertices):
            angle = (i / num_vertices) * math.pi * 2
            radius = random.uniform(25, 40)
            vertices.append((
                math.cos(angle) * radius,
                math.sin(angle) * radius
            ))
        return vertices
    
    def update(self, dt: float):
        super().update(dt)
        self.rotation += self.rotation_speed * dt
        
        if self.collecting and self.collect_target:
            if self.game:
                efficiency_level = 0
                if hasattr(self.game, 'upgrade_manager'):
                    efficiency_level = self.game.upgrade_manager.get_level(
                        UpgradeType.COLLECTION_EFFICIENCY
                    )
                speed_multiplier = 1.0 + efficiency_level * 0.5
                
                collect_speed = 0.3 * speed_multiplier
                self.collect_progress += dt * collect_speed
                
                if self.collect_progress >= 1.0:
                    self._drop_resources()
                    self.kill()
    
    def start_collecting(self, target: Vector2):
        self.collecting = True
        self.collect_target = Vector2(target.x, target.y)
    
    def stop_collecting(self):
        self.collecting = False
        self.collect_target = None
    
    def _drop_resources(self):
        if self.game:
            for _ in range(self.resource_amount):
                offset_angle = random.uniform(0, math.pi * 2)
                offset_radius = random.uniform(10, 30)
                resource_pos = Vector2(
                    self.pos.x + math.cos(offset_angle) * offset_radius,
                    self.pos.y + math.sin(offset_angle) * offset_radius
                )
                resource = Resource(resource_pos, self.resource_type, 1)
                self.game.entity_manager.add_entity(resource, self.game)
    
    def render(self, surface: pygame.Surface, offset: Tuple[int, int] = (0, 0)):
        if not self.alive:
            return
        
        center_x = int(self.pos.x + offset[0])
        center_y = int(self.pos.y + offset[1])
        
        transformed_vertices = []
        for vx, vy in self.vertices:
            cos_r = math.cos(self.rotation)
            sin_r = math.sin(self.rotation)
            rx = vx * cos_r - vy * sin_r
            ry = vx * sin_r + vy * cos_r
            transformed_vertices.append((int(center_x + rx), int(center_y + ry)))
        
        pygame.draw.polygon(surface, (60, 60, 70), transformed_vertices)
        pygame.draw.polygon(surface, (100, 100, 110), transformed_vertices, 2)
        
        for i, (vx, vy) in enumerate(self.vertices[:3]):
            cos_r = math.cos(self.rotation)
            sin_r = math.sin(self.rotation)
            rx = vx * cos_r - vy * sin_r
            ry = vx * sin_r + vy * cos_r
            pygame.draw.circle(surface, (80, 80, 90),
                              (int(center_x + rx * 0.5), int(center_y + ry * 0.5)), 5)
        
        if self.collecting:
            bar_width = 50
            bar_height = 6
            bar_x = center_x - bar_width // 2
            bar_y = center_y - 50
            
            pygame.draw.rect(surface, (40, 40, 50), (bar_x, bar_y, bar_width, bar_height))
            
            progress_color = RESOURCE_COLORS[self.resource_type]
            progress_width = int(bar_width * self.collect_progress)
            pygame.draw.rect(surface, progress_color, (bar_x, bar_y, progress_width, bar_height))
            
            pygame.draw.rect(surface, (150, 150, 150), (bar_x, bar_y, bar_width, bar_height), 1)
