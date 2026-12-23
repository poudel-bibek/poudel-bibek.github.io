"""Compile the two C programs and carve the detailed terrain the renderer needs. Takes about 20 seconds.

Real heights are only known every 30 m. Three rounds of simulated rain, from coarse to fine, cut the ridges and gullies
in between, so the slopes hold up when you look closely."""
import os, subprocess
import numpy as np
from scipy.ndimage import zoom
from terrain import HERE, grid

BUILD = HERE + "/build"; os.makedirs(BUILD, exist_ok=True)
for name in ("erode", "render"):
    subprocess.run(["clang", "-O3", "-ffast-math", "-o", f"{BUILD}/{name}", f"{HERE}/{name}.c", "-lm"], check=True)

z = grid(-28000, 36000, -1000, 51000, 40)
for cell, rain, rough in ((40, .45, 14), (20, .55, 22), (10, .40, 15)):
    if cell < 40: z = zoom(z, 2, order=3 if cell == 20 else 1, grid_mode=True, mode="nearest")
    z.astype(np.float32).tofile(BUILD + "/in"); h, w = z.shape
    subprocess.run([BUILD + "/erode", BUILD + "/in", BUILD + "/out", str(w), str(h), str(cell), str(rain), str(rough)], check=True)
    z = np.fromfile(BUILD + "/out", np.float32).reshape(h, w)
os.remove(BUILD + "/in"); os.rename(BUILD + "/out", BUILD + "/pokhara.f32"); print("terrain ready:", w, "x", h)
