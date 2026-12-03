# earth_moon_realistic.py
# Photographic Earth + Moon in Plotly (true per-vertex RGB from real textures).
#
#   pip install plotly pillow numpy requests
#
# Mouse: left-drag rotate · scroll zoom · right-drag pan · Play/Pause button.
#
# Textures
# --------
# Looks for local files first (earth.jpg / moon.jpg next to the script), then
# downloads real equirectangular maps (2:1 images) from public mirrors, then
# (Colab only) offers an upload dialog, and as a LAST resort generates a
# procedural planet so the script never crashes.
#
# Drop your own 4k/8k maps named earth.jpg / moon.jpg for a sharper result and
# raise QUALITY accordingly.

import math
import os
import numpy as np
import plotly.graph_objects as go
from PIL import Image

# =====================================================================
# Settings
# =====================================================================
QUALITY = {                      # (latitude rings, longitude segments)
    "earth": (96, 192),          # ~18k vertices
    "moon":  (48, 96),
}
N_FRAMES              = 48       # frames in one full Moon orbit
EARTH_SPINS_PER_ORBIT = 1        # real value ~27; fewer = calmer, smoother
USE_CLOUDS            = True     # bake a cloud layer into the Earth texture
ATMOSPHERE            = False    # translucent shell (can z-sort badly in WebGL)
OUTPUT_HTML           = "earth_moon.html"

EARTH_TILT_DEG = 23.4392811
MOON_TILT_DEG  = 5.145
EARTH_R        = 1.0
MOON_R         = 0.2727          # real ratio to Earth
MOON_ORBIT_R   = 4.5             # compressed (real: 60.3 Earth radii)

SUN = dict(x=100000, y=30000, z=20000)   # light direction (far away)

tilt      = math.radians(EARTH_TILT_DEG)
moon_tilt = math.radians(MOON_TILT_DEG)

# =====================================================================
# Texture sources (all equirectangular, from the three.js example set)
# =====================================================================
_P = "examples/textures/planets/"
def _mirrors(name):
    return [
        f"https://raw.githubusercontent.com/mrdoob/three.js/master/{_P}{name}",
        f"https://cdn.jsdelivr.net/gh/mrdoob/three.js@r160/{_P}{name}",
        f"https://threejs.org/{_P}{name}",
    ]

EARTH_FILES  = ["earth.jpg", "earth.png", "earth_day.jpg", "blue_marble.jpg"]
MOON_FILES   = ["moon.jpg", "moon.png", "moon_texture.jpg", "moon_map.jpg"]
CLOUD_FILES  = ["clouds.png", "earth_clouds.png"]
EARTH_URLS   = _mirrors("earth_atmos_2048.jpg")
MOON_URLS    = _mirrors("moon_1024.jpg")
CLOUD_URLS   = _mirrors("earth_clouds_1024.png")


def _download(urls, save_as):
    try:
        import requests
    except ImportError:
        print("[tex] `requests` missing -> pip install requests")
        return None
    for url in urls:
        try:
            print(f"[tex] downloading {url[:85]}")
            r = requests.get(url, timeout=40, allow_redirects=True,
                             headers={"User-Agent": "earth-moon-script/1.0"})
            r.raise_for_status()
            with open(save_as, "wb") as f:
                f.write(r.content)
            Image.open(save_as).verify()
            return save_as
        except Exception as e:
            print(f"[tex]   failed: {str(e)[:110]}")
            if os.path.exists(save_as):
                os.remove(save_as)
    return None


def _ask_upload(what, save_as):
    try:
        from google.colab import files           # only exists in Colab
    except ImportError:
        return None
    print(f"[tex] Upload an equirectangular {what} image (2:1 aspect)...")
    up = files.upload()
    if not up:
        return None
    os.replace(next(iter(up)), save_as)
    return save_as


def _open(path, mode="RGB"):
    img = Image.open(path).convert(mode)
    print(f"[tex] {path}: {img.size[0]}x{img.size[1]}")
    return np.asarray(img, dtype=np.float32) / 255.0


def load_texture(files_, urls, save_as, what, mode="RGB", allow_upload=True):
    for p in files_:
        if os.path.exists(p):
            return _open(p, mode)
    got = _download(urls, save_as)
    if not got and allow_upload:
        got = _ask_upload(what, save_as)
    return _open(got, mode) if got else None


# =====================================================================
# Procedural fallbacks (only used if no real texture can be obtained)
# =====================================================================
def _fbm(rng, W, H, octaves=7, persistence=0.55, base=(4, 2)):
    out = np.zeros((H, W), np.float32)
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        w, h = base[0] * 2 ** o, base[1] * 2 ** o
        n = rng.random((h, w)).astype(np.float32)
        n = np.concatenate([n, n[:, :1]], axis=1)             # wrap in lon
        img = Image.fromarray(n, mode="F").resize((W + W // w, H), Image.BICUBIC)
        out += amp * np.asarray(img)[:, :W]
        tot += amp
        amp *= persistence
    return out / tot


def procedural_earth(W=2048, H=1024, seed=3):
    print("[earth] !! using PROCEDURAL fallback - put a real earth.jpg next to the script.")
    rng = np.random.default_rng(seed)
    h = _fbm(rng, W, H, 8, 0.52)
    h = (h - h.min()) / (h.max() - h.min())
    lat = np.linspace(90, -90, H)[:, None] * np.ones((1, W))
    sea = 0.52
    land = h > sea
    elev = np.clip((h - sea) / (1 - sea), 0, 1)
    rgb = np.zeros((H, W, 3), np.float32)
    # ocean: deeper = darker
    d = np.clip((sea - h) / sea, 0, 1)[..., None]
    rgb[:] = (1 - d) * np.array([0.10, 0.30, 0.52]) + d * np.array([0.01, 0.05, 0.18])
    # land: green -> tan -> rock
    dry = np.clip(np.abs(lat) / 90 * 0.6 + _fbm(rng, W, H, 5) * 0.8 - 0.35, 0, 1)[..., None]
    green, tan, rock = (np.array([0.16, 0.34, 0.12]), np.array([0.63, 0.55, 0.36]),
                        np.array([0.42, 0.38, 0.34]))
    lc = (1 - dry) * green + dry * tan
    e = np.clip(elev * 2.2 - 0.6, 0, 1)[..., None]
    lc = (1 - e) * lc + e * rock
    rgb = np.where(land[..., None], lc, rgb)
    # polar ice
    ice = np.clip((np.abs(lat) - 66) / 8, 0, 1)[..., None]
    rgb = (1 - ice) * rgb + ice * np.array([0.93, 0.95, 0.97])
    return np.clip(rgb, 0, 1)


def procedural_moon(W=2048, H=1024, seed=7):
    print("[moon] using procedural fallback - put a real moon.jpg next to the script.")
    rng = np.random.default_rng(seed)
    base = 0.50 + 0.28 * (_fbm(rng, W, H, 7) - 0.5)
    maria = np.clip((_fbm(rng, W, H, 4) - 0.55) * 4, 0, 1)
    base *= (1 - 0.35 * maria)
    yy, xx = np.mgrid[:H, :W]
    for _ in range(900):
        cx, cy = int(rng.integers(0, W)), int(rng.integers(0, H))
        r = int(rng.choice([3, 4, 6, 8, 12, 18, 28], p=[.3, .25, .18, .12, .08, .05, .02]))
        y0, y1 = max(cy - 2 * r, 0), min(cy + 2 * r, H)
        x0, x1 = max(cx - 2 * r, 0), min(cx + 2 * r, W)
        dd = np.hypot(xx[y0:y1, x0:x1] - cx, yy[y0:y1, x0:x1] - cy) / r
        base[y0:y1, x0:x1] += (0.10 * np.exp(-((dd - 1) / 0.18) ** 2)
                               - 0.12 * np.clip(1 - dd, 0, 1) ** 0.6)
    base = np.clip(base, 0.05, 0.95)
    return np.stack([base, base * 0.98, base * 0.95], axis=-1)


# =====================================================================
# Geometry -> triangle mesh with per-vertex colour
# =====================================================================
def sphere_vertices(radius, n_lat, n_lon):
    lats = np.linspace(-90, 90, n_lat)
    lons = np.linspace(-180, 180, n_lon, endpoint=False)      # no duplicate seam
    LON, LAT = np.meshgrid(lons, lats)
    la, lo = np.radians(LAT), np.radians(LON)
    X = radius * np.cos(la) * np.cos(lo)
    Y = radius * np.cos(la) * np.sin(lo)
    Z = radius * np.sin(la)
    return X, Y, Z, LAT, LON


def sphere_faces(n_lat, n_lon):
    r = np.arange(n_lat - 1)[:, None]
    c = np.arange(n_lon)[None, :]
    c2 = (c + 1) % n_lon                                       # wrap the seam
    a = (r * n_lon + c).ravel()
    b = (r * n_lon + c2).ravel()
    d = ((r + 1) * n_lon + c).ravel()
    e = ((r + 1) * n_lon + c2).ravel()
    return (np.concatenate([a, b]),                            # outward winding
            np.concatenate([b, e]),
            np.concatenate([d, d]))


def sample_bilinear(tex, LAT, LON):
    """Smooth equirectangular lookup, wraps in longitude."""
    H, W = tex.shape[:2]
    u = ((LON + 180.0) / 360.0) * W - 0.5
    v = ((90.0 - LAT) / 180.0) * (H - 1)
    x0 = np.floor(u).astype(int)
    y0 = np.clip(np.floor(v).astype(int), 0, H - 2)
    fx = (u - x0)
    fy = (v - y0)
    if tex.ndim == 3:
        fx, fy = fx[..., None], fy[..., None]
    x0 %= W
    x1 = (x0 + 1) % W
    top = tex[y0, x0] * (1 - fx) + tex[y0, x1] * fx
    bot = tex[y0 + 1, x0] * (1 - fx) + tex[y0 + 1, x1] * fx
    return top * (1 - fy) + bot * fy


def to_vertexcolor(rgb):
    # plain nested lists: the most reliably serialised form for Mesh3d.vertexcolor
    return np.clip(rgb.reshape(-1, 3) * 255.0, 0, 255).round().astype(int).tolist()


def spin_z(X, Y, Z, a):
    c, s = math.cos(a), math.sin(a)
    return c * X - s * Y, s * X + c * Y, Z


def tilt_x(X, Y, Z, t):
    c, s = math.cos(t), math.sin(t)
    return X, c * Y - s * Z, s * Y + c * Z


# =====================================================================
# Build bodies
# =====================================================================
earth_tex = load_texture(EARTH_FILES, EARTH_URLS, "earth.jpg", "Earth")
if earth_tex is None:
    earth_tex = procedural_earth()
moon_tex = load_texture(MOON_FILES, MOON_URLS, "moon.jpg", "Moon")
if moon_tex is None:
    moon_tex = procedural_moon()

# --- Earth
ne_lat, ne_lon = QUALITY["earth"]
Xe, Ye, Ze, LATE, LONE = sphere_vertices(EARTH_R, ne_lat, ne_lon)
ei, ej, ek = sphere_faces(ne_lat, ne_lon)
earth_rgb = sample_bilinear(earth_tex, LATE, LONE)

if USE_CLOUDS:
    cl = load_texture(CLOUD_FILES, CLOUD_URLS, "clouds.png", "cloud",
                      mode="RGBA", allow_upload=False)
    if cl is not None:
        # use alpha if the map has a meaningful one, otherwise luminance
        dens = cl[..., 3] if cl[..., 3].min() < 0.99 else cl[..., :3].mean(-1)
        a = sample_bilinear(dens, LATE, LONE)[..., None] * 0.85
        earth_rgb = earth_rgb * (1 - a) + a * np.array([1.0, 1.0, 1.0])

earth_rgb = np.clip((earth_rgb - 0.5) * 1.06 + 0.5 + 0.02, 0, 1)   # small punch
earth_colors = to_vertexcolor(earth_rgb)

# --- Moon
nm_lat, nm_lon = QUALITY["moon"]
Xm, Ym, Zm, LATM, LONM = sphere_vertices(MOON_R, nm_lat, nm_lon)
mi, mj, mk = sphere_faces(nm_lat, nm_lon)
moon_colors = to_vertexcolor(sample_bilinear(moon_tex, LATM, LONM))


def _f32(a):
    return a.ravel().astype(np.float32)      # float32 halves the animation size


def earth_xyz(frame):
    spin = 2 * math.pi * EARTH_SPINS_PER_ORBIT * frame / N_FRAMES
    X, Y, Z = tilt_x(*spin_z(Xe, Ye, Ze, spin), tilt)
    return _f32(X), _f32(Y), _f32(Z)


def moon_xyz(frame):
    a = 2 * math.pi * frame / N_FRAMES
    # Tidal lock: texture lon 0 (near side) always faces Earth
    X, Y, Z = spin_z(Xm, Ym, Zm, a + math.pi)
    cx = MOON_ORBIT_R * math.cos(a)
    cy = MOON_ORBIT_R * math.sin(a) * math.cos(moon_tilt)
    cz = MOON_ORBIT_R * math.sin(a) * math.sin(moon_tilt)
    return _f32(X + cx), _f32(Y + cy), _f32(Z + cz)


# =====================================================================
# Traces
# =====================================================================
ex, ey, ez = earth_xyz(0)
mx, my, mz = moon_xyz(0)

earth_trace = go.Mesh3d(
    x=ex, y=ey, z=ez, i=ei, j=ej, k=ek,
    vertexcolor=earth_colors,
    lighting=dict(ambient=0.12, diffuse=1.0, specular=0.10,
                  roughness=0.8, fresnel=0.1),
    lightposition=SUN, flatshading=False, hoverinfo="skip", name="Earth",
)
moon_trace = go.Mesh3d(
    x=mx, y=my, z=mz, i=mi, j=mj, k=mk,
    vertexcolor=moon_colors,
    lighting=dict(ambient=0.06, diffuse=1.0, specular=0.0,
                  roughness=1.0, fresnel=0.0),
    lightposition=SUN, flatshading=False, hoverinfo="skip", name="Moon",
)
traces = [earth_trace, moon_trace]

if ATMOSPHERE:
    ax_, ay_, az_, _, _ = sphere_vertices(EARTH_R * 1.02, 48, 96)
    ai, aj, ak = sphere_faces(48, 96)
    traces.append(go.Mesh3d(
        x=ax_.ravel(), y=ay_.ravel(), z=az_.ravel(), i=ai, j=aj, k=ak,
        color="rgb(110,170,255)", opacity=0.10,
        lighting=dict(ambient=1.0, diffuse=0.0, specular=0.0),
        hoverinfo="skip", name="Atmosphere"))

# Frames only move vertices; colours / faces are unchanged (keeps the file small)
frames = []
for f in range(N_FRAMES):
    ex, ey, ez = earth_xyz(f)
    mx, my, mz = moon_xyz(f)
    frames.append(go.Frame(
        name=str(f), traces=[0, 1],
        data=[go.Mesh3d(x=ex, y=ey, z=ez), go.Mesh3d(x=mx, y=my, z=mz)]))

# =====================================================================
# Figure
# =====================================================================
fig = go.Figure(data=traces, frames=frames)
fig.update_layout(
    title=dict(text="Earth and Moon · drag to rotate · scroll to zoom",
               font=dict(color="#cdd8ec", size=12), x=0.5, xanchor="center"),
    scene=dict(
        xaxis=dict(visible=False, range=[-5, 5]),
        yaxis=dict(visible=False, range=[-5, 5]),
        zaxis=dict(visible=False, range=[-5, 5]),
        aspectmode="cube", bgcolor="black",
        camera=dict(eye=dict(x=0.62, y=0.62, z=0.34),
                    up=dict(x=0, y=0, z=1), center=dict(x=0, y=0, z=0)),
    ),
    paper_bgcolor="black", plot_bgcolor="black",
    margin=dict(l=0, r=0, t=40, b=70),
    width=980, height=800, dragmode="orbit", showlegend=False,
    updatemenus=[dict(
        type="buttons", showactive=False, direction="right",
        x=0.5, xanchor="center", y=0.02, yanchor="bottom",
        buttons=[
            dict(label="Play", method="animate",
                 args=[None, dict(frame=dict(duration=70, redraw=True),
                                  fromcurrent=True, transition=dict(duration=0))]),
            dict(label="Pause", method="animate",
                 args=[[None], dict(frame=dict(duration=0, redraw=False),
                                    mode="immediate", transition=dict(duration=0))]),
        ],
        bgcolor="#223049", bordercolor="#2a3244", font=dict(color="#cdd8ec"),
    )],
)

fig.write_html(OUTPUT_HTML, include_plotlyjs="cdn", auto_play=False)
print(f"[out] saved {OUTPUT_HTML}")
fig.show()
