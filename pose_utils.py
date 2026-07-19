"""
pose_utils.py
Small geometry helpers used to turn raw MediaPipe pose landmarks into
angles and distances we can reason about (elbow angle, torso lean, etc).
"""

import math


def calculate_angle(a, b, c):
    """
    Returns the angle ABC (at point b) in degrees, given three points
    a, b, c that are (x, y) tuples (normalized 0-1 image coordinates,
    but any consistent unit works).
    """
    ax, ay = a
    bx, by = b
    cx, cy = c

    ang = math.degrees(
        math.atan2(cy - by, cx - bx) - math.atan2(ay - by, ax - bx)
    )
    ang = abs(ang)
    if ang > 180:
        ang = 360 - ang
    return ang


def landmark_xy(landmarks, idx, image_w, image_h):
    """Convert a normalized MediaPipe landmark to pixel (x, y)."""
    lm = landmarks[idx]
    return (lm.x * image_w, lm.y * image_h)


def euclidean(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def smooth(value, history, window=5):
    """
    Simple moving-average smoother. `history` is a list you keep
    around per-metric; this appends and returns the averaged value.
    """
    history.append(value)
    if len(history) > window:
        history.pop(0)
    return sum(history) / len(history)
