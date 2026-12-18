"""Учебная модель. Время в секундах, масса в граммах."""
from math import sin, pi

# Вариант 1. Две частоты совпадают по условию.
A = (1.0, 0.5, 0.25)
F = (0.1, 0.1, 0.4)


def mass(t):
    # Ускоренный расход для демонстрации. На 45-й секунде досыпают 30 г.
    return max(0.0, 120 - 0.6 * t + (30 if t >= 45 else 0))


def read_weight(t):
    noise = sum(a * sin(2 * pi * f * t) for a, f in zip(A, F))
    bird = 18 if 15 <= t < 17 else 0
    return mass(t) + noise + bird
