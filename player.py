import pygame
import math
from typing import Tuple, Optional, List
from game_engine import Entity, Vector2, CollisionGroup, SCREEN_WIDTH, SCREEN_HEIGHT, GameState
from weapons import WeaponSystem, WeaponType
from particles import ParticleSystem, CollectionBeam
from upgrades import UpgradeType, UpgradeManager, Asteroid, Resource, ResourceType
from enemies import EnemyBullet, BaseEnemy

class Player(Entity):
    def __init__(self, pos: Vector2):
        super().__init__(pos, CollisionGroup.PLAYER, collision_radius=20)
        self.angle = 0.0
        self.base_speed = 250
        self.current_speed = self.base_speed
        
        self.max_health = 100
        self.health = self.max_health
        self.max_shield = 100
        self.shield = self.max_shield
        self.shield_regen_rate = 5.0
        
        self.weapon = WeaponSystem(self)
        self.weapon_type = WeaponType.SINGLE
        
        self.invincible = False
        self.invincible_timer = 0.0
        self.invincible_duration = 1.0
        self.flash_timer = 0.0
        self.flash_interval = 0.1
        self.visible = True
        
        self.engine_particle_timer = 0.0
        self.engine_particle_interval = 0.05
        self.is_moving = False
        
        self.nearby_asteroid: Optional[Asteroid] = None
        self.collection_beam: Optional[CollectionBeam] = None
        self.collect_distance = 80
        
        self.upgrade_manager: Optional[UpgradeManager] = None
    
    def register_upgrade_manager(self, upgrade_manager: UpgradeManager):
        self.upgrade_manager = upgrade_manager
        
        upgrade_manager.register_callback(UpgradeType.WEAPON_DAMAGE, self._on_weapon_damage_upgrade)
        upgrade_manager.register_callback(UpgradeType.WEAPON_SCATTER, self._on_weapon_scatter_upgrade)
        upgrade_manager.register_callback(UpgradeType.SHIELD_CAPACITY, self._on_shield_capacity_upgrade)
        upgrade_manager.register_callback(UpgradeType.SHIELD_REGEN, self._on_shield_regen_upgrade)
        upgrade_manager.register_callback(UpgradeType.MOVE_SPEED, self._on_move_speed_upgrade)
    
    def _on_weapon_damage_upgrade(self):
        if self.upgrade_manager:
            level = self.upgrade_manager.get_level(UpgradeType.WEAPON_DAMAGE)
            self.weapon.set_damage_multiplier(1.0 + level * 0.2)
    
    def _on_weapon_scatter_upgrade(self):
        if self.upgrade_manager:
            level = self.upgrade_manager.get_level(UpgradeType.WEAPON_SCATTER)
            if level == 0:
                self.weapon.set_weapon_type(WeaponType.SINGLE)
            elif level == 1:
                self.weapon.set_weapon_type(WeaponType.DOUBLE)
            elif level >= 2:
                self.weapon.set_weapon_type(WeaponType.TRIPLE)
    
    def _on_shield_capacity_upgrade(self):
        if self.upgrade_manager:
            level = self.upgrade_manager.get_level(UpgradeType.SHIELD_CAPACITY)
            self.max_shield = 100 * (1.0 + level * 0.25)
            self.shield = min(self.shield, self.max_shield)
    
    def _on_shield_regen_upgrade(self):
        if self.upgrade_manager:
            level = self.upgrade_manager.get_level(UpgradeType.SHIELD_REGEN)
            self.shield_regen_rate = 5.0 * (1.0 + level * 0.5)
    
    def _on_move_speed_upgrade(self):
        if self.upgrade_manager:
            level = self.upgrade_manager.get_level(UpgradeType.MOVE_SPEED)
            self.current_speed = self.base_speed * (1.0 + level * 0.15)
    
    def handle_input(self, keys: pygame.key.ScancodeWrapper, mouse_pos: Tuple[int, int], 
                     mouse_buttons: Tuple[bool, bool, bool]):
        move_x = 0
        move_y = 0
        
        if keys[pygame.K_w] or keys[pygame.K_UP]:
            move_y -= 1
        if keys[pygame.K_s] or keys[pygame.K_DOWN]:
            move_y += 1
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:
            move_x -= 1
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
            move_x += 1
        
        self.is_moving = move_x != 0 or move_y != 0
        
        if self.is_moving:
            move_vec = Vector2(move_x, move_y)
            normalized = move_vec.normalized()
            self.velocity = normalized * self.current_speed
        else:
            self.velocity = Vector2(0, 0)
        
        dx = mouse_pos[0] - self.pos.x
        dy = mouse_pos[1] - self.pos.y
        self.angle = math.atan2(dy, dx)
        
        if mouse_buttons[0]:
            self.weapon.start_firing()
        else:
            self.weapon.stop_firing()
    
    def update(self, dt: float):
        super().update(dt)
        
        self.pos = self.pos + self.velocity * dt
        
        margin = 20
        self.pos.x = max(margin, min(SCREEN_WIDTH - margin, self.pos.x))
        self.pos.y = max(margin, min(SCREEN_HEIGHT - margin, self.pos.y))
        
        self.weapon.update(dt, self.angle)
        
        if self.invincible:
            self.invincible_timer -= dt
            self.flash_timer += dt
            
            if self.flash_timer >= self.flash_interval:
                self.flash_timer = 0.0
                self.visible = not self.visible
            
            if self.invincible_timer <= 0:
                self.invincible = False
                self.visible = True
        
        if self.shield < self.max_shield:
            self.shield = min(self.shield + self.shield_regen_rate * dt, self.max_shield)
        
        if self.is_moving:
            self.engine_particle_timer += dt
            if self.engine_particle_timer >= self.engine_particle_interval:
                self.engine_particle_timer = 0.0
                ParticleSystem.create_engine_trail(self.game, self.pos, self.angle)
        
        self._check_nearby_asteroids()
        self._check_nearby_resources()
        
        if self.collection_beam:
            self.collection_beam.update(dt)
            if self.nearby_asteroid is None or not self.nearby_asteroid.collecting:
                self.collection_beam.active = False
                self.collection_beam = None
    
    def _check_nearby_asteroids(self):
        if not self.game:
            return
        
        asteroids = self.game.entity_manager.get_by_group(CollisionGroup.ASTEROID)
        closest_asteroid = None
        closest_distance = float('inf')
        
        for asteroid in asteroids:
            if not isinstance(asteroid, Asteroid):
                continue
            
            dx = asteroid.pos.x - self.pos.x
            dy = asteroid.pos.y - self.pos.y
            distance = math.sqrt(dx * dx + dy * dy)
            
            if distance < self.collect_distance and distance < closest_distance:
                closest_distance = distance
                closest_asteroid = asteroid
        
        if self.nearby_asteroid and self.nearby_asteroid != closest_asteroid:
            self.nearby_asteroid.stop_collecting()
        
        self.nearby_asteroid = closest_asteroid
        
        if self.nearby_asteroid and not self.nearby_asteroid.collecting:
            self.nearby_asteroid.start_collecting(self.pos)
            self.collection_beam = CollectionBeam(self.pos, self.nearby_asteroid.pos)
    
    def _check_nearby_resources(self):
        if not self.game:
            return
        
        resources = self.game.entity_manager.get_by_group(CollisionGroup.RESOURCE)
        attract_distance = 120
        
        for resource in resources:
            if not isinstance(resource, Resource):
                continue
            
            dx = resource.pos.x - self.pos.x
            dy = resource.pos.y - self.pos.y
            distance = math.sqrt(dx * dx + dy * dy)
            
            if distance < attract_distance and not resource.attracted:
                resource.attract_to(self.pos)
    
    def take_damage(self, damage: float):
        if self.invincible:
            return
        
        actual_damage = damage
        
        if self.shield > 0:
            if self.shield >= actual_damage:
                self.shield -= actual_damage
                actual_damage = 0
            else:
                actual_damage -= self.shield
                self.shield = 0
        
        self.health -= actual_damage
        
        if self.game:
            self.game.add_screen_shake(8.0, 0.2)
        
        self.invincible = True
        self.invincible_timer = self.invincible_duration
        self.flash_timer = 0.0
        
        if self.health <= 0:
            self._die()
    
    def _die(self):
        if self.game:
            ParticleSystem.create_explosion(self.game, self.pos, 40, (255, 100, 100))
            self.game.add_screen_shake(15.0, 0.5)
            self.game.change_state(GameState.GAME_OVER)
        
        self.kill()
    
    def on_collision(self, other: Entity):
        if isinstance(other, EnemyBullet):
            self.take_damage(other.damage)
            other.kill()
        elif isinstance(other, Resource):
            if self.upgrade_manager and other.collected is False:
                self.upgrade_manager.add_resource(other.resource_type, other.amount)
                if self.game:
                    self.game.stats['resources_collected'] += other.amount
                other.collected = True
                other.kill()
    
    def render(self, surface: pygame.Surface, offset: Tuple[int, int] = (0, 0)):
        if not self.alive:
            return
        
        if not self.visible:
            return
        
        center_x = int(self.pos.x + offset[0])
        center_y = int(self.pos.y + offset[1])
        
        if self.collection_beam:
            self.collection_beam.render(surface, offset)
        
        temp_surface = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        
        body_points = [
            (25, 0),
            (-15, -18),
            (-8, 0),
            (-15, 18)
        ]
        
        rotated_points = []
        for px, py in body_points:
            cos_r = math.cos(self.angle)
            sin_r = math.sin(self.angle)
            rx = px * cos_r - py * sin_r
            ry = px * sin_r + py * cos_r
            rotated_points.append((int(center_x + rx), int(center_y + ry)))
        
        pygame.draw.polygon(temp_surface, (80, 120, 200), rotated_points)
        pygame.draw.polygon(temp_surface, (120, 180, 255), rotated_points, 2)
        
        cockpit_x = center_x + math.cos(self.angle) * 8
        cockpit_y = center_y + math.sin(self.angle) * 8
        pygame.draw.circle(temp_surface, (180, 220, 255), (int(cockpit_x), int(cockpit_y)), 6)
        pygame.draw.circle(temp_surface, (220, 240, 255), (int(cockpit_x), int(cockpit_y)), 3)
        
        left_wing_points = [
            (-10, -10),
            (-25, -25),
            (-15, -12)
        ]
        right_wing_points = [
            (-10, 10),
            (-25, 25),
            (-15, 12)
        ]
        
        rotated_left = []
        for px, py in left_wing_points:
            cos_r = math.cos(self.angle)
            sin_r = math.sin(self.angle)
            rx = px * cos_r - py * sin_r
            ry = px * sin_r + py * cos_r
            rotated_left.append((int(center_x + rx), int(center_y + ry)))
        
        rotated_right = []
        for px, py in right_wing_points:
            cos_r = math.cos(self.angle)
            sin_r = math.sin(self.angle)
            rx = px * cos_r - py * sin_r
            ry = px * sin_r + py * cos_r
            rotated_right.append((int(center_x + rx), int(center_y + ry)))
        
        pygame.draw.polygon(temp_surface, (100, 140, 220), rotated_left)
        pygame.draw.polygon(temp_surface, (100, 140, 220), rotated_right)
        
        if self.shield > 0:
            shield_alpha = int(30 + (self.shield / self.max_shield) * 50)
            pygame.draw.circle(
                temp_surface,
                (100, 180, 255, shield_alpha),
                (center_x, center_y),
                28,
                2
            )
        
        surface.blit(temp_surface, (0, 0))
    
    def reset(self):
        self.pos = Vector2(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2)
        self.velocity = Vector2(0, 0)
        self.angle = 0.0
        self.health = self.max_health
        self.shield = self.max_shield
        self.invincible = False
        self.invincible_timer = 0.0
        self.flash_timer = 0.0
        self.visible = True
        self.nearby_asteroid = None
        self.collection_beam = None
        self.alive = True
        self.is_moving = False
        self.engine_particle_timer = 0.0
        
        self.weapon = WeaponSystem(self)
        self.weapon_type = WeaponType.SINGLE
        self.current_speed = self.base_speed
        self.shield_regen_rate = 5.0
