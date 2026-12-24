import numpy as np

from plant3d_manifold.core.backend import _smooth_corner_normals


def test_cylinder_wall_normals_are_radial_and_caps_stay_flat():
    n = 48
    a = np.arange(n) * (2 * np.pi / n)
    ring = np.column_stack((np.cos(a), np.sin(a), np.zeros(n)))
    verts = np.vstack((ring, ring + [0, 0, 3], [0, 0, 0], [0, 0, 3]))
    walls, caps = [], []
    for i in range(n):
        j = (i + 1) % n
        walls.extend(((i, j, j+n), (i, j+n, i+n)))
        caps.extend(((2*n, j, i), (2*n+1, i+n, j+n)))
    tris = np.array(walls + caps)
    p, q, r = verts[tris].transpose(1, 0, 2)
    normals = np.cross(q-p, r-p)
    normals /= np.linalg.norm(normals, axis=1, keepdims=True)
    result = _smooth_corner_normals(verts, tris, normals)
    np.testing.assert_allclose(result[:2*n], ring[tris[:2*n] % n], atol=1e-12)
    expected_caps = np.repeat(normals[2*n:, None], 3, axis=1)
    np.testing.assert_allclose(result[2*n:], expected_caps, atol=1e-12)
