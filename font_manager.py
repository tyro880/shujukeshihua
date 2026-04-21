import pygame
import os

FONT_CACHE = {}

def get_chinese_font_path():
    font_paths = [
        "C:/Windows/Fonts/simhei.ttf",
        "C:/Windows/Fonts/msyh.ttc",
        "C:/Windows/Fonts/simsun.ttc",
        "C:/Windows/Fonts/simkai.ttf",
        "C:/Windows/Fonts/fangsong.ttf",
        "C:/Windows/Fonts/STKAITI.TTF",
        "C:/Windows/Fonts/STSONG.TTF",
        "/System/Library/Fonts/PingFang.ttc",
        "/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf",
    ]
    
    for path in font_paths:
        if os.path.exists(path):
            return path
    return None

def get_font(size: int):
    if size in FONT_CACHE:
        return FONT_CACHE[size]
    
    font_path = get_chinese_font_path()
    if font_path:
        try:
            font = pygame.font.Font(font_path, size)
            FONT_CACHE[size] = font
            return font
        except:
            pass
    
    try:
        font = pygame.font.SysFont("simhei", size)
        test = font.render("测试", True, (255, 255, 255))
        if test.get_width() > 10:
            FONT_CACHE[size] = font
            return font
    except:
        pass
    
    try:
        font = pygame.font.SysFont("microsoftyahei", size)
        FONT_CACHE[size] = font
        return font
    except:
        pass
    
    font = pygame.font.Font(None, size)
    FONT_CACHE[size] = font
    return font
