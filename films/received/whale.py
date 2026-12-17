"""Parametric humpback, in side view. One unit is one pixel at the plate scale."""
import numpy as np

# Stations from the rostrum to the tail stock: longitudinal position, offset,
# vertical radius, half breadth. The shallow upper jaw overhangs the chin.
BODY = [
    (0, -24, 0.4, 0.4), (4, -22, 12, 19), (14, -19, 23, 34),
    (42, -12, 41, 59), (99, -5, 62, 84), (162, 0, 78, 102),
    (232, 2, 89, 111), (329, 1, 99, 114), (420, -1, 96, 105),
    (529, -5, 76, 84), (624, -4, 55, 60), (710, 0, 36, 36),
    (786, 2, 22, 20), (856, 0, 14, 16), (900, 0, 4, 4),
]


def profile(stations, steps):
    """Cubic interpolation between cross-sections, including both end caps."""
    p = np.array([stations[0], *stations, stations[-1]], dtype='f')
    sections = []
    for i in range(len(stations) - 1):
        a, b, c, d = p[i:i+4]
        u = np.linspace(0, 1, steps, endpoint=False)[:, None]
        sections.append(b + 0.5*u*((c-a) + u*((2*a-5*b+4*c-d) + u*(3*b-3*c+d-a))))
    return np.vstack([*sections, p[-1]])


def append_ring_mesh(parts, xyz, kind):
    rows, cols = xyz.shape[:2]
    indices = np.arange(rows * cols).reshape(rows, cols)
    left = indices[:-1]
    right = np.roll(left, -1, axis=1)
    tris = np.stack([left, right, left+cols, right, right+cols, left+cols], axis=-1)
    data = np.empty((rows, cols, 6), dtype='f')
    data[..., :3] = xyz
    data[..., 3] = np.linspace(0, 1, rows)[:, None]
    data[..., 4] = np.arange(cols)[None, :] / cols
    data[..., 5] = kind
    parts.append((data.reshape(-1, 6), tris.reshape(-1)))


def build_whale():
    parts = []
    x, center, ry, rz = profile(BODY, 10).T[..., None]
    theta = np.arange(112)[None, :] * (2*np.pi / 112)
    y = center + ry * np.sin(theta)
    z = rz * np.cos(theta)
    # Low knuckles on the rostrum and the hooked dorsal over the final third.
    y -= (np.maximum(0, -np.sin(theta)) ** 20) * (
        14*np.exp(-((x-614)/28)**2) + 14*np.exp(-((x-628)/13)**2))
    append_ring_mesh(parts, np.stack(np.broadcast_arrays(x, y, z), axis=2), 0)
    angle = np.arange(24)[None, :] * (2*np.pi / 24)
    for side in (-1, 1):
        # Each flexible flipper begins inside the barrel and broadens after the elbow.
        fx, fy, fz, w, h = profile([
            (246, -5, 78, 9, 11), (280, 21, 108, 18, 12),
            (338, 65, 162, 38, 11), (410, 108, 217, 38, 8),
            (488, 145, 272, 27, 5), (548, 164, 300, 15, 3),
            (590, 166, 320, 1, 0.4)], 12).T[..., None]
        ridge = np.cos(angle)
        bumps = np.sin(fx * 0.23) * 2.0 * np.maximum(0, -ridge)**4
        fin = np.stack([fx + w*ridge*0.62, fy - w*ridge*0.80 + bumps,
                        side * (fz + h*np.sin(angle))], axis=2)
        append_ring_mesh(parts, fin, side)
        # Swept tips and a notch between the flukes.
        tx, span, width, h = profile([
            (867, 0, 16, 12), (869, 29, 38, 10), (882, 66, 42, 8),
            (905, 108, 35, 5.5), (943, 148, 22, 3), (985, 171, 0.7, 0.3)
        ], 14).T[..., None]
        fluke = np.stack(np.broadcast_arrays(tx + width*np.cos(angle),
                         h*np.sin(angle) - (span/171)**2 * 16, side*span), axis=2)
        append_ring_mesh(parts, fluke, side*2)
    offset = 0
    indices = []
    for verts, tris in parts:
        indices.append(tris + offset)
        offset += len(verts)
    return np.vstack([v for v, _ in parts]).astype('f'), np.concatenate(indices).astype('u4')
