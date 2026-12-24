"""The title logo, twice in the opening: over the town at night, where it slides down slowly, and over the last picture.

It is the game's own title logo (tools/gfx/logo.py makes it English) in the movie's paler colours. Both times it comes in
out of a blur; the blur is measured on the Japanese logo and given to the English one.
"""

import cv2
import numpy as np
import tim
from disc import Disc, default_image
from logo import NAME, english as in_english
from PIL import Image

H, W = 240, 320
SCENES = (
    # last frame without the logo, first sharp one, last one, how it comes in
    (231, 234, 284, "soft"),
    (1098, 1108, 1157, "zoom"),
)
NEEDS = [n for clean, _, last, _ in SCENES for n in range(clean, last + 1)]
SHOW = [232, 233, 234, 260, 276, 284, 1100, 1102, 1104, 1105, 1106, 1107, 1130]
SIZE = 0.976  # of the game's logo


def asset() -> np.ndarray:
    disc = Disc(default_image())
    pac, offset, _ = NAME[:-4].split("_")
    lba, size = next((lba, size) for path, lba, size in disc.walk() if path.split(";")[0] == f"/DATA/{pac}.PAC")
    data = disc.read(lba, size)
    return tim.to_rgba(data, tim.parse(data, int(offset, 16)))


def layer(logo: np.ndarray, x: float, y: float) -> np.ndarray:
    """The logo in the movie's frame: colours times cover, and cover."""
    a = np.asarray(logo, np.float32)
    k = a[..., 3:] / 255
    out = cv2.warpAffine(np.dstack([a[..., :3] * k, k]), np.float32([[SIZE, 0, x], [0, SIZE, y]]), (W, H))
    return cv2.GaussianBlur(out, (0, 0), 0.5)


def blurred(a: np.ndarray, how: str, much: float) -> np.ndarray:
    if much <= 0:
        return a
    if how == "soft":
        return cv2.GaussianBlur(a, (0, 0), much)
    total, steps = 0, 24
    for s in np.linspace(1 - much, 1 + much, steps):  # smeared towards and away from its middle
        total = total + cv2.warpAffine(a, np.float32([[s, 0, 160 * (1 - s)], [0, s, 84 * (1 - s)]]), (W, H))
    return total / steps


def tint(logo: np.ndarray, frame: np.ndarray) -> np.ndarray:
    """The matrix that turns the game's colours into the movie's."""
    m = logo[..., 3] > 0.98
    known = np.c_[logo[m][:, :3], np.full(m.sum(), 255)]
    return np.linalg.lstsq(known, frame[m], rcond=None)[0]


def painted(a: np.ndarray, colours: np.ndarray) -> np.ndarray:
    return np.dstack(
        [(np.dstack([a[..., :3], a[..., 3:] * 255]) @ colours).clip(0, 255 * a[..., 3:]), a[..., 3:]]
    ).astype(np.float32)


def moved(back: np.ndarray, now: np.ndarray, hidden: np.ndarray, way: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """The picture without the logo, slid to where it is in this frame; and how far that was."""
    grey = lambda a: cv2.cvtColor(a.clip(0, 255).astype(np.uint8), cv2.COLOR_RGB2GRAY)  # noqa: E731
    stop = (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 60, 1e-5)
    try:
        _, way = cv2.findTransformECC(grey(now), grey(back), way.copy(), cv2.MOTION_TRANSLATION, stop, 1 - hidden, 3)
    except cv2.error:  # too little to go by: as in the frame before
        pass
    how = cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP
    return cv2.warpAffine(back, way, (W, H), flags=how, borderMode=cv2.BORDER_REPLICATE), way


def where(frame: np.ndarray, jp: np.ndarray) -> tuple[int, int]:
    t = layer(jp, 0, 0)[:71, :274]
    grey = lambda a: cv2.cvtColor(a.clip(0, 255).astype(np.uint8), cv2.COLOR_RGB2GRAY)  # noqa: E731
    m = (t[..., 3] > 0.9).astype(np.uint8)
    return cv2.minMaxLoc(np.nan_to_num(cv2.matchTemplate(grey(frame), grey(t[..., :3]), cv2.TM_CCOEFF_NORMED, mask=m)))[
        3
    ]


def make(frames: dict) -> dict:
    """For each frame with the logo: (where it changes, the picture there)."""
    frames = {n: f.astype(np.float32) for n, f in frames.items()}
    jp = asset()
    jp = np.array(jp, np.uint8)
    en = np.array(in_english(Image.fromarray(jp)))
    parts = {}
    for clean, sharp, last, how in SCENES:
        ns = range(sharp, last + 1)
        spots = np.array([where(frames[n], jp) for n in ns], float)
        x, slope = float(np.median(spots[:, 0])), np.polyfit(ns, spots[:, 1], 1)
        y = lambda n, s=slope: float(np.polyval(s, n))  # noqa: E731
        colours = tint(layer(jp, x, y((sharp + last) // 2)), frames[(sharp + last) // 2])
        way = np.eye(2, 3, dtype=np.float32)
        for n in range(clean + 1, last + 1):
            old, new = (painted(layer(a, x, y(n)), colours) for a in (jp, en))
            now, back = frames[n], frames[clean]
            hidden = cv2.dilate(
                (np.maximum(old[..., 3], new[..., 3]) > 0.01).astype(np.uint8), np.ones((3, 3), np.uint8)
            )
            if n >= sharp:
                back, way = moved(back, now, hidden, way)
                seen, more, weight = 1.0 - hidden, 0, 0
                for sigma, trust in ((6, 1), (20, 0.1)):
                    soft = lambda a, s=sigma: cv2.GaussianBlur(a.astype(np.float32), (0, 0), s).reshape(H, W, -1)  # noqa: E731
                    more = more + trust * soft((now - back) * seen[..., None])
                    weight = weight + trust * soft(seen)
                picture = (back + more / np.maximum(weight, 1e-4)) * (1 - new[..., 3:]) + new[..., :3]
                parts[n] = hidden[..., None].astype(np.float32), picture
                continue
            best = None
            for much in (0, 0.5, 1, 1.5, 2, 3, 4, 5, 6, 8, 10) if how == "soft" else np.linspace(0, 0.6, 25):
                b = blurred(old, how, much)
                change = b[..., :3] - back * b[..., 3:]
                shown = float(np.clip(((now - back) * change).sum() / (change**2).sum(), 0, 1))
                off = float(((now - back - shown * change) ** 2).mean())
                if best is None or off < best[0]:
                    best = off, much, shown
            _, much, shown = best
            a, b = (blurred(v, how, much) * shown for v in (old, new))
            rest = now - (back * (1 - a[..., 3:]) + a[..., :3])  # what the blur does beyond this goes along, softened
            picture = back * (1 - b[..., 3:]) + b[..., :3] + cv2.GaussianBlur(rest, (0, 0), 3)
            place = cv2.GaussianBlur((np.maximum(a[..., 3], b[..., 3]) > 0.01).astype(np.float32), (0, 0), 2)
            parts[n] = place[..., None], picture
            TRACE.append((n, round(float(much), 3), round(shown, 2), round(best[0] ** 0.5, 1)))
        TRACE.append((clean, way[:, 2].round(2).tolist(), x, slope.round(3).tolist()))
    return parts


TRACE = []


def english(frame: np.ndarray, n: int, parts: tuple) -> np.ndarray:
    place, picture = parts
    return frame * (1 - place) + picture * place
