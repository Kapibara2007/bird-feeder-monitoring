from struct import pack
from zlib import crc32


def checksum(t, code):
    return crc32(pack('>dH', t, code))
