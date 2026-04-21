import pygame
import os
import sys

CHINESE_FONTS = [
    'simhei',
    'msyh',
    'simsun',
    'simkai',
    'fangsong',
    'microsoftyahei',
    'mingliu',
    'pmingliu',
]

FONT_CACHE = {}

def get_font(size: int):
    if size in FONT_CACHE:
        return FONT_CACHE[size]
    
    for font_name in CHINESE_FONTS:
        try:
            font = pygame.font.SysFont(font_name, size)
            test_surface = font.render("测试", True, (255, 255, 255))
            if test_surface.get_width() > 0:
                FONT_CACHE[size] = font
                return font
        except:
            continue
    
    try:
        font = pygame.font.Font(None, size)
        FONT_CACHE[size] = font
        return font
    except:
        font = pygame.font.SysFont(None, size)
        FONT_CACHE[size] = font
        return font

def get_font_small():
    return get_font(24)

def get_font_medium():
    return get_font(32)

def get_font_large():
    return get_font(48)

def get_font_title():
    return get_font(64)

def get_font_huge():
    return get_font(72)
