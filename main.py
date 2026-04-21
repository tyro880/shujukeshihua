import pygame
import random
import math
from game_engine import Game, GameState, Vector2, CollisionGroup, SCREEN_WIDTH, SCREEN_HEIGHT
from player import Player
from upgrades import UpgradeManager, Asteroid, ResourceType
from enemies import EnemySpawner, ScoutEnemy, BattleshipEnemy, KamikazeEnemy, BaseEnemy
from weapons import PlayerBullet
from ui import HUD, UpgradePanel, MainMenu, GameOverScreen

class SpaceSurvivalGame(Game):
    def __init__(self):
        super().__init__()
        
        self.player: Player = None
        self.upgrade_manager = UpgradeManager()
        self.spawner: EnemySpawner = None
        self.show_upgrade_panel = False
        
        self.hud = HUD()
        self.upgrade_panel: UpgradePanel = None
        self.main_menu: MainMenu = None
        self.game_over_screen: GameOverScreen = None
        
        self.asteroid_spawn_timer = 0.0
        self.asteroid_spawn_interval = 5.0
        self.max_asteroids = 8
        
        self.game_time = 0.0
        
        self._init_ui()
    
    def _init_ui(self):
        self.main_menu = MainMenu(
            start_callback=self._start_game,
            high_score=self.high_score
        )
        self.game_over_screen = GameOverScreen(
            restart_callback=self._restart_game,
            menu_callback=self._return_to_menu
        )
        self.upgrade_panel = UpgradePanel(self.upgrade_manager)
    
    def _start_game(self):
        self.change_state(GameState.PLAYING)
        self._init_game_world()
    
    def _init_game_world(self):
        self.entity_manager.clear()
        
        self.player = Player(Vector2(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2))
        self.player.register_upgrade_manager(self.upgrade_manager)
        self.entity_manager.add_entity(self.player, self)
        
        self.spawner = EnemySpawner(self)
        self.game_time = 0.0
        self.asteroid_spawn_timer = 0.0
        
        for _ in range(5):
            self._spawn_asteroid()
        
        self.stats = {
            'survival_time': 0.0,
            'kills': 0,
            'resources_collected': 0
        }
        
        self.upgrade_manager.reset()
        self.show_upgrade_panel = False
    
    def _spawn_asteroid(self):
        asteroids = self.entity_manager.get_by_group(CollisionGroup.ASTEROID)
        if len(asteroids) >= self.max_asteroids:
            return
        
        margin = 100
        x = random.uniform(margin, SCREEN_WIDTH - margin)
        y = random.uniform(margin, SCREEN_HEIGHT - margin)
        
        pos = Vector2(x, y)
        
        if self.player:
            dx = pos.x - self.player.pos.x
            dy = pos.y - self.player.pos.y
            distance = math.sqrt(dx * dx + dy * dy)
            if distance < 150:
                return
        
        asteroid = Asteroid(pos)
        self.entity_manager.add_entity(asteroid, self)
    
    def _restart_game(self):
        self.change_state(GameState.PLAYING)
        self._init_game_world()
    
    def _return_to_menu(self):
        self.change_state(GameState.MENU)
        self.entity_manager.clear()
    
    def _handle_state_event(self, event):
        if self.current_state == GameState.MENU:
            self.main_menu.handle_event(event)
        elif self.current_state == GameState.GAME_OVER:
            self.game_over_screen.handle_event(event)
        elif self.current_state == GameState.PLAYING:
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_TAB:
                    self.show_upgrade_panel = not self.show_upgrade_panel
                    if self.show_upgrade_panel:
                        self.previous_state = GameState.PLAYING
                        self.current_state = GameState.PAUSED
                    else:
                        self.current_state = GameState.PLAYING
        elif self.current_state == GameState.PAUSED:
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_TAB:
                    self.show_upgrade_panel = not self.show_upgrade_panel
                    if not self.show_upgrade_panel:
                        self.current_state = GameState.PLAYING
            
            if self.show_upgrade_panel:
                self.upgrade_panel.handle_event(event)
    
    def update(self):
        import time
        current_time = time.time()
        self.dt = current_time - self.last_time
        self.last_time = current_time
        
        max_dt = 1.0 / 30.0
        if self.dt > max_dt:
            self.dt = max_dt
        
        if self.state_transition.active:
            result = self.state_transition.update(self.dt)
            if result is not None:
                self._handle_transition_complete(result)
        
        self._update_screen_shake(self.dt)
        self._update_stars(self.dt)
        
        if self.current_state == GameState.MENU:
            self.main_menu.update(self.dt)
        
        elif self.current_state == GameState.PLAYING:
            self._update_playing()
        
        elif self.current_state == GameState.PAUSED:
            pass
        
        elif self.current_state == GameState.GAME_OVER:
            pass
    
    def _update_playing(self):
        keys = pygame.key.get_pressed()
        mouse_pos = pygame.mouse.get_pos()
        mouse_buttons = pygame.mouse.get_pressed()
        
        if self.player and self.player.alive:
            self.player.handle_input(keys, mouse_pos, mouse_buttons)
        
        self.entity_manager.update_all(self.dt)
        
        self.collision_system.update(self.entity_manager)
        
        if self.spawner:
            self.spawner.update(self.dt)
        
        self.game_time += self.dt
        self.stats['survival_time'] = self.game_time
        
        self.asteroid_spawn_timer += self.dt
        if self.asteroid_spawn_timer >= self.asteroid_spawn_interval:
            self.asteroid_spawn_timer = 0.0
            self._spawn_asteroid()
        
        self._cleanup_dead_entities()
    
    def _cleanup_dead_entities(self):
        bullets = self.entity_manager.get_by_group(CollisionGroup.PLAYER_BULLET)
        for bullet in bullets[:]:
            if isinstance(bullet, PlayerBullet):
                enemies = self.entity_manager.get_by_group(CollisionGroup.ENEMY)
                for enemy in enemies:
                    if isinstance(enemy, BaseEnemy):
                        dx = bullet.pos.x - enemy.pos.x
                        dy = bullet.pos.y - enemy.pos.y
                        distance_sq = dx * dx + dy * dy
                        radius_sum = bullet.collision_radius + enemy.collision_radius
                        if distance_sq <= radius_sum * radius_sum:
                            enemy.take_damage(bullet.damage)
                            bullet.kill()
                            break
    
    def render(self):
        self.screen.fill((10, 10, 20))
        
        self._render_stars()
        
        offset = self._get_state_offset()
        
        if self.current_state == GameState.PLAYING or self.current_state == GameState.PAUSED:
            self.entity_manager.render_all(self.screen, offset)
        
        if self.current_state == GameState.MENU:
            self.main_menu.render(self.screen)
        
        elif self.current_state == GameState.PLAYING:
            if self.player and self.spawner:
                self.hud.render(
                    self.screen,
                    self.player,
                    self.upgrade_manager,
                    self.spawner,
                    self.game_time
                )
        
        elif self.current_state == GameState.PAUSED:
            if self.player and self.spawner:
                self.hud.render(
                    self.screen,
                    self.player,
                    self.upgrade_manager,
                    self.spawner,
                    self.game_time
                )
            
            if self.show_upgrade_panel:
                self.upgrade_panel.render(self.screen)
        
        elif self.current_state == GameState.GAME_OVER:
            self.game_over_screen.set_stats(self.stats)
            self.game_over_screen.render(self.screen)
        
        self.state_transition.render(self.screen)
        
        pygame.display.flip()
    
    def _handle_transition_complete(self, target_state: GameState):
        self.current_state = target_state
        
        if target_state == GameState.GAME_OVER:
            score = int(self.stats['survival_time'] * 10 + self.stats['kills'] * 50)
            if score > self.high_score:
                self.high_score = score
                self.main_menu.high_score = self.high_score

def main():
    game = SpaceSurvivalGame()
    game.run()

if __name__ == "__main__":
    main()
