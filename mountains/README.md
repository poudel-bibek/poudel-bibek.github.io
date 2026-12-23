# Mountains

The morning and night scenes at the end of each page. This folder is the workshop; only the finished pictures in `site/img/mountains/` go on the website.

| Page | Morning | Night | What you see |
|---|---|---|---|
| Home | Photo | The same photo, relit by moonlight | Nilgiri, Annapurna I and Annapurna South, from the hills beside Baglung (about 28.28° N, 83.58° E) |
| Publications | Photo | The same photo, relit by moonlight | Annapurna South on the left and Annapurna I on the right, from beside Annapurna Base Camp |
| Projects | Photo | The same photo, with the windows lit | Bhujung village |
| Teaching | Photo | 3D model, from the photo's exact viewpoint | Annapurna South, Hiunchuli, Machapuchare, Annapurna III and IV, from the hills north of Pokhara (about 28.25° N, 83.96° E) |
| Blog | Photo | The same photo, relit by moonlight | Cliffs on the trail |

The viewpoints and peak names come from matching each photo's skyline to the measured terrain.

## Making the pictures

Needs Python with NumPy, SciPy and Pillow, and a C compiler (Xcode command line tools).

```sh
python3 build.py                  # once: prepares the detailed terrain, about 20 seconds
python3 scenes.py teaching dark   # makes one picture
```

## What's here

- `annapurna-range.ply`: the range as a colored 3D model, 60 by 49 km. Opens in Preview, Blender or MeshLab.
- `terrain/`: measured heights, about 30 m apart.
- `photos/`: Bibek's photos, 1600 × 500.
- `build.py`, `erode.c`: carve fine ridges and gullies between the measured points.
- `render.c`: draws the terrain with real shadows, sky light, snow, rock, forest and haze.
- `scenes.py`: lights each scene for morning or night and blends it into the page.

Heights: [Terrain Tiles](https://registry.opendata.aws/terrain-tiles/) (Mapzen and Tilezen, from SRTM and other public sources), read in December 2026.
