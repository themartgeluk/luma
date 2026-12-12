"""Minimal, dependency-free Ed25519 verification for signed LUMA release metadata.

This module only verifies signatures; it contains no signing key or signing operation.
"""
from __future__ import annotations

import hashlib

_Q = 2**255 - 19
_L = 2**252 + 27742317777372353535851937790883648493
_D = (-121665 * pow(121666, _Q - 2, _Q)) % _Q
_I = pow(2, (_Q - 1) // 4, _Q)
_ID = (0, 1, 1, 0)


def _recover_x(y: int, sign: int) -> int:
    xx = (y * y - 1) * pow((_D * y * y + 1) % _Q, _Q - 2, _Q) % _Q
    x = pow(xx, (_Q + 3) // 8, _Q)
    if (x * x - xx) % _Q:
        x = x * _I % _Q
    if (x * x - xx) % _Q:
        raise ValueError("invalid Ed25519 point")
    if x == 0 and sign:
        raise ValueError("non-canonical Ed25519 point")
    if (x & 1) != sign:
        x = _Q - x
    return x


def _decode_point(encoded: bytes) -> tuple[int, int, int, int]:
    if len(encoded) != 32:
        raise ValueError("Ed25519 points must be 32 bytes")
    value = int.from_bytes(encoded, "little")
    sign = value >> 255
    y = value & ((1 << 255) - 1)
    if y >= _Q:
        raise ValueError("non-canonical Ed25519 point")
    x = _recover_x(y, sign)
    return (x, y, 1, x * y % _Q)


def _add(p: tuple[int, int, int, int], q: tuple[int, int, int, int]) -> tuple[int, int, int, int]:
    a = (p[1] - p[0]) * (q[1] - q[0]) % _Q
    b = (p[1] + p[0]) * (q[1] + q[0]) % _Q
    c = 2 * _D * p[3] * q[3] % _Q
    d = 2 * p[2] * q[2] % _Q
    e, f, g, h = (b - a) % _Q, (d - c) % _Q, (d + c) % _Q, (b + a) % _Q
    return (e * f % _Q, g * h % _Q, f * g % _Q, e * h % _Q)


def _multiply(point: tuple[int, int, int, int], scalar: int) -> tuple[int, int, int, int]:
    result = _ID
    current = point
    while scalar:
        if scalar & 1:
            result = _add(result, current)
        current = _add(current, current)
        scalar >>= 1
    return result


def _equal(p: tuple[int, int, int, int], q: tuple[int, int, int, int]) -> bool:
    return (p[0] * q[2] - q[0] * p[2]) % _Q == 0 and (p[1] * q[2] - q[1] * p[2]) % _Q == 0


def _encode_point(point: tuple[int, int, int, int]) -> bytes:
    inverse = pow(point[2], _Q - 2, _Q)
    x = point[0] * inverse % _Q
    y = point[1] * inverse % _Q
    return (y | ((x & 1) << 255)).to_bytes(32, "little")


_BASE_Y = (4 * pow(5, _Q - 2, _Q)) % _Q
_BASE = (_recover_x(_BASE_Y, 0), _BASE_Y, 1, _recover_x(_BASE_Y, 0) * _BASE_Y % _Q)


def verify_ed25519(public_key: bytes, message: bytes, signature: bytes) -> bool:
    """Return True only for a canonical Ed25519 signature from the supplied raw key."""
    if len(public_key) != 32 or len(signature) != 64:
        return False
    try:
        r_encoded, s_encoded = signature[:32], signature[32:]
        scalar = int.from_bytes(s_encoded, "little")
        if scalar >= _L:
            return False
        public_point = _decode_point(public_key)
        r_point = _decode_point(r_encoded)
        # Reject points outside the prime-order subgroup and small-order keys.
        if _equal(_multiply(public_point, _L), _ID) is False:
            return False
        if _equal(_multiply(r_point, _L), _ID) is False:
            return False
        if _equal(_multiply(public_point, 8), _ID) or _equal(_multiply(r_point, 8), _ID):
            return False
        challenge = int.from_bytes(hashlib.sha512(r_encoded + public_key + message).digest(), "little") % _L
        left = _multiply(_BASE, scalar)
        right = _add(r_point, _multiply(public_point, challenge))
        return _equal(left, right) and _encode_point(left) == _encode_point(right)
    except (ValueError, OverflowError):
        return False
