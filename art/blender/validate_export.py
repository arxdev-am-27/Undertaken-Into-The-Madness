"""Re-imports the exported .glb files into an empty scene and checks them against the Art Bible."""
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit

BUDGETS = {'chr_anselm': (4000, 7400), 'chr_tobias': (3000, 5000), 'chr_wren': (3000, 5000), 'chr_hale': (3000, 5000), 'chr_moll': (3000, 5000), 'chr_clara': (3000, 5000), 'chr_prosper': (3000, 5000), 'chr_constable': (1500, 3000), 'chr_watchman': (1500, 3000), 'chr_rival': (1500, 3000), 'chr_bruiser': (1500, 3000), 'prop_shovel': (200, 800), 'prop_grave': (50, 1000), 'prop_hearse': (800, 6000), 'prop_mounted': (200, 3000), 'prop_runabout': (800, 6000), 'prop_weapons': (200, 2600)}
failed = False
for name, (low, high) in BUDGETS.items():
    kit.reset_scene()
    path = os.path.join(kit.EXPORTS, f'{name}.glb')
    bpy.ops.import_scene.gltf(filepath=path)
    # The importer adds a marker mesh to display bones. It isn't part of the asset.
    meshes = [o for o in bpy.data.objects if o.type == 'MESH' and not o.name.startswith('Icosphere')]
    tris = sum(kit.tri_count(o) for o in meshes)
    meshes_points = meshes
    points = [o.matrix_world @ v.co for o in meshes_points for v in o.data.vertices]
    size = [max(p[i] for p in points) - min(p[i] for p in points) for i in range(3)]
    minimum_z = min(p.z for p in points)
    images = [i for i in bpy.data.images if i.size[0] > 0]
    identity = all(abs(o.scale.x - 1) < 1e-6 and abs(o.rotation_euler.x) < 1e-6 and o.location.length < 1e-6 for o in meshes if not o.parent and o.type == 'MESH' and not o.name.startswith(('wheel_', 'leg_')))
    pieces = {'prop_grave': 2, 'chr_anselm': 3, 'prop_hearse': 5, 'prop_mounted': 5, 'prop_runabout': 5, 'prop_weapons': 5}.get(name, 1)
    materials = {'prop_hearse': 6, 'prop_mounted': 6, 'prop_runabout': 6, 'prop_weapons': 2}.get(name, pieces)
    ok = low <= tris <= high and len(meshes) == pieces and len(bpy.data.materials) <= materials and identity
    failed |= not ok
    print(f'CHECK {name}: {"PASS" if ok else "FAIL"} tris={tris} ({low}-{high}) meshes={len(meshes)} materials={len(bpy.data.materials)} '
          f'size={size[0]:.2f}x{size[1]:.2f}x{size[2]:.2f} m lowest_z={minimum_z:.3f} textures={[(i.name, tuple(i.size)) for i in images]} '
          f'transforms_clean={identity} file_kb={os.path.getsize(path) // 1024}')
sys.exit(1 if failed else 0)
