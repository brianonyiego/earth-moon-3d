# Earth & Moon 3D

An interactive 3D Earth and Moon viewer built with Python and Plotly. It uses real equirectangular satellite textures, a day/night terminator, a tidally locked Moon, and a Play/Pause animation.

<img width="965" height="367" alt="image" src="https://github.com/user-attachments/assets/c066b71a-c04b-4444-a224-d08521b015d1" />

## Features

- **Photographic Earth.** True per-vertex RGB from a real texture, with bilinear sampling and a baked-in cloud layer.
- **Day/night lighting.** A fixed sun with a dark night side, while the Earth spins through it.
- **Tidally locked Moon.** The near side always faces Earth. The orbit is inclined 5.145° and the Earth's axial tilt is 23.44°.
- **Interactive.** Left-drag to rotate, scroll to zoom, right-drag to pan, and use the Play/Pause buttons.
- **Self-contained output.** Saves a standalone `earth_moon.html` and also opens it in your browser.
- **Robust texture loading.** Local files first, then online mirrors, then an upload prompt in Colab, then a procedural fallback so the script never crashes.

## Requirements

- Python 3.9+
- `plotly`, `pillow`, `numpy`, `requests`

```bash
pip install -r requirements.txt
```

## Usage

```bash
python earth_moon_realistic.py
```

On first run the script downloads the textures next to itself (`earth.jpg`, `moon.jpg`, `clouds.png`) and reuses them afterwards, including offline.

It writes `earth_moon.html` and opens the figure. In Jupyter or Colab the figure displays inline.

## Configuration

Edit the settings at the top of `earth_moon_realistic.py`:

| Setting | Default | Description |
| --- | --- | --- |
| `QUALITY["earth"]` | `(96, 192)` | Earth mesh resolution (latitude rings, longitude segments) |
| `QUALITY["moon"]` | `(48, 96)` | Moon mesh resolution |
| `N_FRAMES` | `48` | Animation frames per full Moon orbit |
| `EARTH_SPINS_PER_ORBIT` | `1` | Earth rotations per Moon orbit (the real value is about 27) |
| `USE_CLOUDS` | `True` | Bake a cloud layer into the Earth texture |
| `ATMOSPHERE` | `False` | Translucent atmosphere shell (can sort badly in WebGL) |
| `MOON_ORBIT_R` | `4.5` | Orbit radius in Earth radii (compressed; the real value is 60.3) |
| `OUTPUT_HTML` | `earth_moon.html` | Output filename |

## Using your own textures

For sharper coastlines and craters, place your own equirectangular maps (2:1 aspect ratio, Pacific at the edges, Africa near the centre) next to the script:

- `earth.jpg`
- `moon.jpg`
- `clouds.png` (optional)

Then raise `QUALITY["earth"]`, for example to `(180, 360)`. Higher resolution makes the HTML file much larger.

## Notes and limitations

- The output HTML is about 20 MB because every animation frame stores the vertex positions. Lower `N_FRAMES` or `QUALITY` to shrink it.
- Plotly has no atmospheric scattering, bump maps or starfield. For those, use a 3D engine such as Three.js.
- The Moon orbit distance is compressed so both bodies are visible together. Body sizes are to scale.

## Credits

Textures are NASA-derived maps from the [three.js](https://github.com/mrdoob/three.js) example set (MIT licensed).

## License

MIT
