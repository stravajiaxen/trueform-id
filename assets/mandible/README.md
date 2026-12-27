# Mandible and masseter targets

This experimental pack uses the standard MPFB base mesh and contains five symmetric offsets. It has no optimizer dependency. In MPFB load MakeOrc-Mandible.zip as an asset pack, restart Blender and open Model > MakeOrc with the base human selected. Each target adds to the current character, with 0 restoring that feature to its previous shape.

- Rear reach moves the jaw corner backward under the ear.
- Angle width flares both corners outward.
- Angle drop lowers the corner relative to the chin.
- Masseter fullness adds muscle volume above the corner.
- Lower edge increases separation from the neck by pushing the rim out and the underside inward.

Run `python build_pack.py PATH_TO_MPFB/data/3dobjs/base.obj` to rebuild the ZIP beside this script. The input mesh and generated ZIP stay outside version control. Use the stock topology before remeshing. The generator targets skin only. It does not update a skeleton, teeth, clothes or proxy meshes.

Run `blender -b INPUT.blend --python-exit-code 1 -P check_pack.py` on a selected MPFB human created at the default 0.1 import scale, before adding these targets. This checks new intersections of nonadjacent triangles and reversed triangle normals on the base and active control meshes at every combination of minimum and maximum settings. It does not certify intermediate values, other characters or posed meshes.
