from math import isfinite

BITS = 12
MAX_CODE = 2**BITS - 1
MIN_G, MAX_G = -2, 550
STEP = (MAX_G - MIN_G) / MAX_CODE


def encode(x):
    if type(x) not in (float, int) or not MIN_G <= x <= MAX_G or not isfinite(x):
        raise ValueError('Недопустимая масса')
    return round((x - MIN_G) / STEP)


def decode(code):
    if type(code) is not int or not 0 <= code <= MAX_CODE:
        raise ValueError('Недопустимый код АЦП')
    return MIN_G + code * STEP
