"""Regenere icon.png (Android) et icon.ico (Windows) a partir du logo dessine par le jeu.
   pip install pygame-ce pillow, puis : python make_icon.py"""
import os
os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
import pygame
from PIL import Image
import lancerfrappe

pygame.init()
pygame.display.set_mode((1, 1))
pygame.image.save(lancerfrappe.make_logo(512), 'icon.png')
Image.open('icon.png').save('icon.ico', sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
print('icon.png et icon.ico ecrits')
