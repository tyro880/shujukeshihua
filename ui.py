import pygame
import math
from typing import Tuple, Optional, List, Callable
from game_engine import SCREEN_WIDTH, SCREEN_HEIGHT, GameState
from upgrades import UpgradeType, UpgradeManager, UPGRADE_INFO, RESOURCE_COLORS, ResourceType
from enemies import EnemySpawner

class Button:
    def __init__(self, rect: pygame.Rect, text: str, callback: Optional[Callable] = None,
                 color: Tuple[int, int, int] = (100, 150, 200),
                 hover_color: Tuple[int, int, int] = (150, 200, 255),
                 text_color: Tuple[int, int, int] = (255, 255, 255)):
        self.rect = rect
        self.text = text
        self.callback = callback
        self.color = color
        self.hover_color = hover_color
        self.text_color = text_color
        self.is_hovered = False
        self.font = pygame.font.Font(None, 36)
    
    def handle_event(self, event: pygame.event.Event):
        if event.type == pygame.MOUSEMOTION:
            self.is_hovered = self.rect.collidepoint(event.pos)
        elif event.type == pygame.MOUSEBUTTONDOWN:
            if self.is_hovered and self.callback:
                self.callback()
    
    def render(self, surface: pygame.Surface):
        color = self.hover_color if self.is_hovered else self.color
        pygame.draw.rect(surface, color, self.rect, border_radius=8)
        pygame.draw.rect(surface, (200, 200, 200), self.rect, 2, border_radius=8)
        
        text_surface = self.font.render(self.text, True, self.text_color)
        text_rect = text_surface.get_rect(center=self.rect.center)
        surface.blit(text_surface, text_rect)

class HUD:
    def __init__(self):
        self.font_small = pygame.font.Font(None, 24)
        self.font_medium = pygame.font.Font(None, 32)
        self.font_large = pygame.font.Font(None, 48)
    
    def render(self, surface: pygame.Surface, player, upgrade_manager: UpgradeManager,
               spawner: EnemySpawner, game_time: float):
        self._render_health_bar(surface, player)
        self._render_resources(surface, upgrade_manager)
        self._render_wave_info(surface, spawner, game_time)
    
    def _render_health_bar(self, surface: pygame.Surface, player):
        bar_width = 200
        bar_height = 20
        x = 20
        y = 20
        padding = 5
        
        pygame.draw.rect(surface, (40, 40, 50), (x - 5, y - 5, bar_width + 10, bar_height * 2 + padding * 3 + 10))
        pygame.draw.rect(surface, (80, 80, 90), (x - 5, y - 5, bar_width + 10, bar_height * 2 + padding * 3 + 10), 2)
        
        pygame.draw.rect(surface, (60, 60, 70), (x, y, bar_width, bar_height))
        health_percent = player.health / player.max_health
        health_width = int(bar_width * health_percent)
        health_color = (80, 200, 80) if health_percent > 0.5 else (200, 150, 80) if health_percent > 0.25 else (200, 80, 80)
        pygame.draw.rect(surface, health_color, (x, y, health_width, bar_height))
        pygame.draw.rect(surface, (150, 150, 150), (x, y, bar_width, bar_height), 1)
        
        health_text = self.font_small.render(f"生命: {int(player.health)}/{int(player.max_health)}", True, (200, 200, 200))
        surface.blit(health_text, (x + 5, y + 2))
        
        y += bar_height + padding
        
        pygame.draw.rect(surface, (40, 40, 60), (x, y, bar_width, bar_height))
        shield_percent = player.shield / player.max_shield
        shield_width = int(bar_width * shield_percent)
        pygame.draw.rect(surface, (80, 150, 255), (x, y, shield_width, bar_height))
        pygame.draw.rect(surface, (100, 180, 255), (x, y, bar_width, bar_height), 1)
        
        shield_text = self.font_small.render(f"护盾: {int(player.shield)}/{int(player.max_shield)}", True, (200, 200, 200))
        surface.blit(shield_text, (x + 5, y + 2))
    
    def _render_resources(self, surface: pygame.Surface, upgrade_manager: UpgradeManager):
        x = SCREEN_WIDTH - 180
        y = 20
        spacing = 35
        
        resources = [
            (ResourceType.ENERGY_CRYSTAL, "能量水晶"),
            (ResourceType.SHIELD_CORE, "护盾核心"),
            (ResourceType.ENGINE_MODULE, "引擎模块")
        ]
        
        for resource_type, name in resources:
            color = RESOURCE_COLORS[resource_type]
            count = upgrade_manager.get_resource_count(resource_type)
            
            pygame.draw.polygon(surface, color, [
                (x + 10, y),
                (x + 20, y + 10),
                (x + 10, y + 20),
                (x, y + 10)
            ])
            pygame.draw.polygon(surface, (200, 200, 200), [
                (x + 10, y),
                (x + 20, y + 10),
                (x + 10, y + 20),
                (x, y + 10)
            ], 1)
            
            text = self.font_medium.render(f": {count}", True, (220, 220, 220))
            surface.blit(text, (x + 28, y))
            
            y += spacing
    
    def _render_wave_info(self, surface: pygame.Surface, spawner: EnemySpawner, game_time: float):
        wave_number = spawner.get_wave_number()
        wave_progress = spawner.get_wave_progress()
        
        bar_width = 300
        bar_height = 15
        x = (SCREEN_WIDTH - bar_width) // 2
        y = SCREEN_HEIGHT - 50
        
        wave_text = self.font_medium.render(f"第 {wave_number} 波", True, (255, 220, 100))
        wave_text_rect = wave_text.get_rect(center=(SCREEN_WIDTH // 2, y - 25))
        surface.blit(wave_text, wave_text_rect)
        
        minutes = int(game_time // 60)
        seconds = int(game_time % 60)
        time_text = self.font_small.render(f"存活时间: {minutes:02d}:{seconds:02d}", True, (180, 180, 180))
        time_text_rect = time_text.get_rect(center=(SCREEN_WIDTH // 2, y + bar_height + 10))
        surface.blit(time_text, time_text_rect)
        
        pygame.draw.rect(surface, (40, 40, 50), (x, y, bar_width, bar_height))
        
        progress_width = int(bar_width * wave_progress)
        pygame.draw.rect(surface, (200, 150, 80), (x, y, progress_width, bar_height))
        pygame.draw.rect(surface, (150, 150, 150), (x, y, bar_width, bar_height), 1)
        
        next_wave_seconds = int((1 - wave_progress) * 60)
        next_wave_text = self.font_small.render(f"下一波: {next_wave_seconds}s", True, (150, 150, 150))
        surface.blit(next_wave_text, (x + bar_width + 10, y))

class UpgradePanel:
    def __init__(self, upgrade_manager: UpgradeManager):
        self.upgrade_manager = upgrade_manager
        self.font_small = pygame.font.Font(None, 24)
        self.font_medium = pygame.font.Font(None, 32)
        self.font_large = pygame.font.Font(None, 48)
        
        self.panel_width = 600
        self.panel_height = 500
        self.panel_x = (SCREEN_WIDTH - self.panel_width) // 2
        self.panel_y = (SCREEN_HEIGHT - self.panel_height) // 2
        
        self.upgrade_buttons: List[Tuple[UpgradeType, Button]] = []
        self._create_upgrade_buttons()
    
    def _create_upgrade_buttons(self):
        cols = 2
        rows = 3
        button_width = 240
        button_height = 100
        padding_x = (self.panel_width - cols * button_width) // (cols + 1)
        padding_y = (self.panel_height - rows * button_height - 80) // (rows + 1)
        
        upgrade_order = [
            UpgradeType.WEAPON_DAMAGE,
            UpgradeType.SHIELD_CAPACITY,
            UpgradeType.WEAPON_SCATTER,
            UpgradeType.SHIELD_REGEN,
            UpgradeType.MOVE_SPEED,
            UpgradeType.COLLECTION_EFFICIENCY
        ]
        
        for i, upgrade_type in enumerate(upgrade_order):
            col = i % cols
            row = i // cols
            
            x = self.panel_x + padding_x + col * (button_width + padding_x)
            y = self.panel_y + 80 + padding_y + row * (button_height + padding_y)
            
            rect = pygame.Rect(x, y, button_width, button_height)
            button = Button(rect, "", lambda t=upgrade_type: self._upgrade(t))
            self.upgrade_buttons.append((upgrade_type, button))
    
    def _upgrade(self, upgrade_type: UpgradeType):
        self.upgrade_manager.upgrade(upgrade_type)
    
    def handle_event(self, event: pygame.event.Event):
        for _, button in self.upgrade_buttons:
            button.handle_event(event)
    
    def render(self, surface: pygame.Surface):
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        surface.blit(overlay, (0, 0))
        
        pygame.draw.rect(surface, (30, 35, 45), 
                        (self.panel_x, self.panel_y, self.panel_width, self.panel_height),
                        border_radius=15)
        pygame.draw.rect(surface, (80, 90, 100), 
                        (self.panel_x, self.panel_y, self.panel_width, self.panel_height),
                        3, border_radius=15)
        
        title_text = self.font_large.render("升级面板", True, (220, 220, 220))
        title_rect = title_text.get_rect(center=(SCREEN_WIDTH // 2, self.panel_y + 40))
        surface.blit(title_text, title_rect)
        
        tab_text = self.font_small.render("按 Tab 关闭", True, (150, 150, 150))
        tab_rect = tab_text.get_rect(center=(SCREEN_WIDTH // 2, self.panel_y + self.panel_height - 25))
        surface.blit(tab_text, tab_rect)
        
        for upgrade_type, button in self.upgrade_buttons:
            info = UPGRADE_INFO[upgrade_type]
            level = self.upgrade_manager.get_level(upgrade_type)
            cost = self.upgrade_manager.get_upgrade_cost(upgrade_type)
            can_upgrade = self.upgrade_manager.can_upgrade(upgrade_type)
            
            if level >= info["max_level"]:
                button.color = (60, 60, 70)
                button.hover_color = (60, 60, 70)
            elif can_upgrade:
                button.color = (80, 120, 80)
                button.hover_color = (100, 150, 100)
            else:
                button.color = (80, 80, 90)
                button.hover_color = (80, 80, 90)
            
            button.render(surface)
            
            cx = button.rect.centerx
            cy = button.rect.top + 15
            
            name_text = self.font_medium.render(info["name"], True, (220, 220, 220))
            name_rect = name_text.get_rect(center=(cx, cy))
            surface.blit(name_text, name_rect)
            
            cy += 25
            level_text = self.font_small.render(f"等级: {level}/{info['max_level']}", True, (180, 180, 180))
            level_rect = level_text.get_rect(center=(cx, cy))
            surface.blit(level_text, level_rect)
            
            cy += 20
            if level >= info["max_level"]:
                max_text = self.font_small.render("已满级", True, (150, 200, 150))
                max_rect = max_text.get_rect(center=(cx, cy))
                surface.blit(max_text, max_rect)
            else:
                resource_color = RESOURCE_COLORS[info["resource_type"]]
                cost_text = self.font_small.render(f"消耗: {cost}", True, resource_color)
                cost_rect = cost_text.get_rect(center=(cx, cy))
                surface.blit(cost_text, cost_rect)

class MainMenu:
    def __init__(self, start_callback: Callable, high_score: int = 0):
        self.start_callback = start_callback
        self.high_score = high_score
        self.font_title = pygame.font.Font(None, 72)
        self.font_medium = pygame.font.Font(None, 48)
        self.font_small = pygame.font.Font(None, 32)
        
        button_x = (SCREEN_WIDTH - 200) // 2
        button_y = SCREEN_HEIGHT // 2 + 50
        self.start_button = Button(
            pygame.Rect(button_x, button_y, 200, 60),
            "开始游戏",
            self.start_callback,
            (80, 150, 100),
            (100, 200, 120)
        )
        
        self.pulse_phase = 0.0
    
    def handle_event(self, event: pygame.event.Event):
        self.start_button.handle_event(event)
    
    def update(self, dt: float):
        self.pulse_phase += dt * 2.0
    
    def render(self, surface: pygame.Surface):
        title_y = SCREEN_HEIGHT // 3
        pulse_scale = 1.0 + 0.05 * math.sin(self.pulse_phase)
        
        title_text = "太空生存"
        title_surface = self.font_title.render(title_text, True, (100, 180, 255))
        title_shadow = self.font_title.render(title_text, True, (50, 100, 180))
        
        scaled_width = int(title_surface.get_width() * pulse_scale)
        scaled_height = int(title_surface.get_height() * pulse_scale)
        
        scaled_shadow = pygame.transform.scale(title_shadow, (scaled_width, scaled_height))
        scaled_title = pygame.transform.scale(title_surface, (scaled_width, scaled_height))
        
        shadow_rect = scaled_shadow.get_rect(center=(SCREEN_WIDTH // 2 + 3, title_y + 3))
        surface.blit(scaled_shadow, shadow_rect)
        
        title_rect = scaled_title.get_rect(center=(SCREEN_WIDTH // 2, title_y))
        surface.blit(scaled_title, title_rect)
        
        subtitle = "在小行星带采集资源，抵御外星袭击！"
        subtitle_surface = self.font_small.render(subtitle, True, (180, 180, 180))
        subtitle_rect = subtitle_surface.get_rect(center=(SCREEN_WIDTH // 2, title_y + 60))
        surface.blit(subtitle_surface, subtitle_rect)
        
        controls_text = [
            "WASD / 方向键 - 移动",
            "鼠标 - 瞄准",
            "左键 - 射击",
            "Tab - 升级面板"
        ]
        
        controls_y = SCREEN_HEIGHT - 120
        for i, text in enumerate(controls_text):
            control_surface = self.font_small.render(text, True, (150, 150, 150))
            control_rect = control_surface.get_rect(center=(SCREEN_WIDTH // 2, controls_y + i * 25))
            surface.blit(control_surface, control_rect)
        
        if self.high_score > 0:
            high_score_text = f"最高分: {self.high_score}"
            high_score_surface = self.font_medium.render(high_score_text, True, (255, 220, 100))
            high_score_rect = high_score_surface.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2))
            surface.blit(high_score_surface, high_score_rect)
        
        self.start_button.render(surface)

class GameOverScreen:
    def __init__(self, restart_callback: Callable, menu_callback: Callable):
        self.restart_callback = restart_callback
        self.menu_callback = menu_callback
        self.font_large = pygame.font.Font(None, 64)
        self.font_medium = pygame.font.Font(None, 40)
        self.font_small = pygame.font.Font(None, 32)
        
        button_width = 180
        button_height = 50
        spacing = 30
        total_width = button_width * 2 + spacing
        
        restart_x = (SCREEN_WIDTH - total_width) // 2
        menu_x = restart_x + button_width + spacing
        button_y = SCREEN_HEIGHT // 2 + 100
        
        self.restart_button = Button(
            pygame.Rect(restart_x, button_y, button_width, button_height),
            "再来一局",
            self.restart_callback,
            (80, 150, 100),
            (100, 200, 120)
        )
        
        self.menu_button = Button(
            pygame.Rect(menu_x, button_y, button_width, button_height),
            "返回菜单",
            self.menu_callback,
            (100, 100, 120),
            (130, 130, 150)
        )
        
        self.stats = {
            'survival_time': 0.0,
            'kills': 0,
            'resources_collected': 0
        }
    
    def set_stats(self, stats: dict):
        self.stats = stats
    
    def handle_event(self, event: pygame.event.Event):
        self.restart_button.handle_event(event)
        self.menu_button.handle_event(event)
    
    def render(self, surface: pygame.Surface):
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 200))
        surface.blit(overlay, (0, 0))
        
        game_over_text = "游戏结束"
        game_over_surface = self.font_large.render(game_over_text, True, (255, 80, 80))
        game_over_rect = game_over_surface.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 4))
        surface.blit(game_over_surface, game_over_rect)
        
        stats_y = SCREEN_HEIGHT // 3 + 50
        spacing = 50
        
        minutes = int(self.stats['survival_time'] // 60)
        seconds = int(self.stats['survival_time'] % 60)
        time_text = f"存活时间: {minutes:02d}:{seconds:02d}"
        time_surface = self.font_medium.render(time_text, True, (220, 220, 220))
        time_rect = time_surface.get_rect(center=(SCREEN_WIDTH // 2, stats_y))
        surface.blit(time_surface, time_rect)
        
        stats_y += spacing
        kills_text = f"击杀数: {self.stats['kills']}"
        kills_surface = self.font_medium.render(kills_text, True, (255, 180, 100))
        kills_rect = kills_surface.get_rect(center=(SCREEN_WIDTH // 2, stats_y))
        surface.blit(kills_surface, kills_rect)
        
        stats_y += spacing
        resources_text = f"采集资源: {self.stats['resources_collected']}"
        resources_surface = self.font_medium.render(resources_text, True, (150, 255, 180))
        resources_rect = resources_surface.get_rect(center=(SCREEN_WIDTH // 2, stats_y))
        surface.blit(resources_surface, resources_rect)
        
        self.restart_button.render(surface)
        self.menu_button.render(surface)
