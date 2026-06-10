import math

def get_cage_verts(cage_sides, cage_radius, base_height, cage_top_y):
    """
    Calculate the bottom and top ring vertices for a polygonal cage.
    Returns two lists of (x, y, z) tuples — bottom ring and top ring.
    """
    bottom_verts = []
    top_verts = []

    for i in range(cage_sides):
        angle = (2 * math.pi / cage_sides) * i
        x = cage_radius * math.cos(angle)
        z = cage_radius * math.sin(angle)

        bottom_verts.append((x, base_height, z))
        top_verts.append((x, cage_top_y, z))

    return bottom_verts, top_verts