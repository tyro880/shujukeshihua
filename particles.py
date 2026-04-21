import pygame
import math
import random
from typing import Tuple, Optional, List
from game_engine import Entity, Vector2, CollisionGroup, SCREEN_WIDTH, SCREEN_HEIGHT

class Particle(Entity):
    def __init__(self, pos: Vector2, velocity: Vector2, color: Tuple[int, int, int],
                 size: float = 3.0, lifetime: float = 1.0, fade: bool = True,
                 gravity: float = 0.0):
        super().__init__(pos, CollisionGroup.EXPLOSION, 0)
        self.velocity = velocity
        self.color = color
        self.size = size
        self.lifetime = lifetime
        self.max_lifetime = lifetime
        self.fade = fade
        self.gravity = gravity
        self.alpha = 255
    
    def update(self, dt: float):
        super().update(dt)
        self.pos = self.pos + self.velocity * dt
        self.velocity.y += self.gravity * dt
        
        self.lifetime -= dt
        if self.lifetime <= 0:
            self.kill()
        
        if self.fade:
            progress = self.lifetime / self.max_lifetime
            self.alpha = int(255 * max(0, progress))
    
    def render(self, surface: pygame.Surface, offset: Tuple[int, int] = (0, 0)):
        if not self.alive:
            return
        
        draw_pos = (int(self.pos.x + offset[0]), int(self.pos.y + offset[1]))
        
        if self.fade and self.alpha < 255:
            temp_surface = pygame.Surface((int(self.size * 4), int(self.size * 4)), pygame.SRCALPHA)
            temp_surface.set_alpha(self.alpha)
            color_with_alpha = (*self.color, self.alpha)
            pygame.draw.circle(temp_surface, color_with_alpha,
                             (int(self.size * 2), int(self.size * 2)), int(self.size))
            surface.blit(temp_surface, (draw_pos[0] - int(self.size * 2), 
                                        draw_pos[1] - int(self.size * 2)))
        else:
            pygame.draw.circle(surface, self.color, draw_pos, int(self.size))

class EngineTrailParticle(Particle):
    def __init__(self, pos: Vector2, angle: float):
        spread = random.uniform(-0.3, 0.3)
        speed = random.uniform(50, 120)
        
        velocity = Vector2(
            math.cos(angle + math.pi + spread) * speed,
            math.sin(angle + math.pi + spread) * speed
        )
        
        colors = [
            (255, 150, 50),
            (255, 100, 30),
            (255, 200, 100),
            (200, 80, 20)
        ]
        color = random.choice(colors)
        size = random.uniform(2, 5)
        lifetime = random.uniform(0.3, 0.6)
        
        super().__init__(pos, velocity, color, size, lifetime, fade=True)

class ExplosionParticle(Particle):
    def __init__(self, pos: Vector2, color: Optional[Tuple[int, int, int]] = None):
        angle = random.uniform(0, math.pi * 2)
        speed = random.uniform(100, 300)
        
        velocity = Vector2(
            math.cos(angle) * speed,
            math.sin(angle) * speed
        )
        
        if color is None:
            colors = [
                (255, 200, 50),
                (255, 100, 30),
                (255, 255, 200),
                (200, 150, 50)
            ]
            color = random.choice(colors)
        
        size = random.uniform(3, 8)
        lifetime = random.uniform(0.5, 1.2)
        
        super().__init__(pos, velocity, color, size, lifetime, fade=True)

class CollectionBeam:
    def __init__(self, start_pos: Vector2, end_pos: Vector2):
        self.start_pos = start_pos
        self.end_pos = end_pos
        self.progress = 0.0
        self.pulse_phase = 0.0
        self.active = True
    
    def update(self, dt: float):
        self.pulse_phase += dt * 5.0
        self.progress = min(self.progress + dt * 2.0, 1.0)
    
    def render(self, surface: pygame.Surface, offset: Tuple[int, int] = (0, 0)):
        if not self.active:
            return
        
        start = (int(self.start_pos.x + offset[0]), int(self.start_pos.y + offset[1]))
        end = (int(self.end_pos.x + offset[0]), int(self.end_pos.y + offset[1]))
        
        pulse_alpha = int(100 + 50 * math.sin(self.pulse_phase))
        beam_color = (100, 255, 200, pulse_alpha)
        
        temp_surface = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        
        pygame.draw.line(temp_surface, beam_color, start, end, 2)
        
        dot_pos_x = start[0] + (end[0] - start[0]) * self.progress
        dot_pos_y = start[1] + (end[1] - start[1]) * self.progress
        pygame.draw.circle(temp_surface, (200, 255, 230),
                          (int(dot_pos_x), int(dot_pos_y)), 4)
        
        surface.blit(temp_surface, (0, 0))

class ResourceTrailParticle(Particle):
    def __init__(self, pos: Vector2, color: Tuple[int, int, int]):
        angle = random.uniform(0, math.pi * 2)
        speed = random.uniform(20, 60)
        
        velocity = Vector2(
            math.cos(angle) * speed,
            math.sin(angle) * speed
        )
        
        size = random.uniform(2, 4)
        lifetime = random.uniform(0.3, 0.5)
        
        super().__init__(pos, velocity, color, size, lifetime, fade=True)

class ParticleSystem:
    @staticmethod
    def create_engine_trail(game, pos: Vector2, angle: float):
        particle = EngineTrailParticle(Vector2(pos.x, pos.y), angle)
        game.entity_manager.add_entity(particle, game)
    
    @staticmethod
    def create_explosion(game, pos: Vector2, count: int = 20, 
                         color: Optional[Tuple[int, int, int]] = None):
        particle_count = random.randint(15, 30)
        for _ in range(particle_count):
            particle = ExplosionParticle(Vector2(pos.x, pos.y), color)
            game.entity_manager.add_entity(particle, game)
    
    @staticmethod
    def create_resource_trail(game, pos: Vector2, color: Tuple[int, int, int]):
        particle = ResourceTrailParticle(Vector2(pos.x, pos.y), color)
        game.entity_manager.add_entity(particle, game)
    
    @staticmethod
    def create_collection_beam(start_pos: Vector2, end_pos: Vector2) -> CollectionBeam:
        return CollectionBeam(start_pos, end_pos)

class StarParticle(Entity):
    def __init__(self):
        import random
        pos = Vector2(
            random.randint(0, SCREEN_WIDTH),
            random.randint(0, SCREEN_HEIGHT)
        )
        super().__init__(pos, CollisionGroup.EXPLOSION, 0)
        self.size = random.randint(1, 2)
        self.speed = random.uniform(10, 30)
        self.brightness = random.randint(100, 200)
    
    def update(self, dt: float):
        super().update(dt)
        self.pos.y += self.speed * dt
        if self.pos.y > SCREEN_HEIGHT:
            self.pos.y = -5
            import random
            self.pos.x = random.randint(0, SCREEN_WIDTH)
    
    def render(self, surface: pygame.Surface, offset: Tuple[int, int] = (0, 0)):
        draw_pos = (int(self.pos.x + offset[0]), int(self.pos.y + offset[1]))
        pygame.draw.circle(surface, (self.brightness, self.brightness, self.brightness),
                          draw_pos, self.size)
