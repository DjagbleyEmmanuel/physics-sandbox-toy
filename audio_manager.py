import pygame
import numpy as np
import math

class AudioManager:
    def __init__(self):
        pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
        self.sample_rate = 44100
        
    def generate_sine_wave(self, freq, duration, volume=0.5):
        num_samples = int(self.sample_rate * duration)
        t = np.linspace(0, duration, num_samples, False)
        wave = np.sin(2 * np.pi * freq * t) * volume
        # Fade out
        fade = np.linspace(1, 0, num_samples)
        wave = (wave * fade * 32767).astype(np.int16)
        
        # Stereo
        stereo_wave = np.column_stack((wave, wave))
        return pygame.sndarray.make_sound(stereo_wave)

    def play_thud(self, intensity):
        # Low frequency for thuds
        freq = 100 + random.uniform(-20, 20)
        volume = min(intensity * 0.5, 1.0)
        duration = 0.15
        sound = self.generate_sine_wave(freq, duration, volume)
        sound.play()

    def play_shatter(self, intensity):
        # High frequency noise burst
        num_samples = int(self.sample_rate * 0.2)
        noise = np.random.uniform(-1, 1, num_samples) * min(intensity, 1.0)
        fade = np.linspace(1, 0, num_samples)
        wave = (noise * fade * 32767).astype(np.int16)
        stereo_wave = np.column_stack((wave, wave))
        sound = pygame.sndarray.make_sound(stereo_wave)
        sound.play()

import random
