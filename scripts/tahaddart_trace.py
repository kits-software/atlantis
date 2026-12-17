"""Compare digitized 2020 TAH17-1 Fig. 3 traces with the 2023 Appendix 4 profile."""

from collections.abc import Sequence
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from typing import NamedTuple

import numpy as np
from PIL import Image


class Panel(NamedTuple):
    stem: str
    crop: tuple[int, int, int, int]
    trace_x: tuple[int, int]
    zero_x: int
    scale_ppm: int
    scale_pixels: int
    profile_column: int


PANELS = {
    "Zr": Panel("trace", (200, 335, 1800, 1590), (1094, 1410), 6, 2000, 302, 2),
    "Rb": Panel("rub", (1840, 335, 380, 1550), (29, 295), 5, 90, 257, 3),
}
INTERVALS = ((4, 87), (126, 192), (200, 228), (230, 269))


def _rgb(folder: Path, panel: Panel) -> np.ndarray:
    path = folder / f"{panel.stem}.png"
    with Image.open(path) as image:
        if image.mode != "RGB" or image.size != panel.crop[2:]:
            raise ValueError(f"Unexpected crop mode or dimensions: {path}")
        return np.array(image)


def verify_crops(folder: Path, article: Path) -> bool:
    """Regenerate the page-7 crops in a temporary directory and compare RGB pixels."""
    with TemporaryDirectory(prefix="tahaddart-trace-") as temporary:
        regenerated = Path(temporary)
        for panel in PANELS.values():
            x, y, width, height = (str(value) for value in panel.crop)
            subprocess.run(
                ["pdftoppm", "-q", "-singlefile", "-png", "-f", "7", "-l", "7", "-r", "300",
                 "-x", x, "-y", y, "-W", width, "-H", height,
                 str(article.resolve()), str(regenerated / panel.stem)],
                check=True,
            )
            if not np.array_equal(_rgb(folder, panel), _rgb(regenerated, panel)):
                raise ValueError(f"{panel.stem}.png does not match its PDF crop")
    return True


def _digitize(folder: Path, panel: Panel) -> np.ndarray:
    left, right = panel.trace_x
    red, green, blue = _rgb(folder, panel)[212:1479, left:right].astype(int).transpose(2, 0, 1)
    mask = (blue - red >= 48) & (blue - green >= 25) & (red <= 135)
    values = np.full(271, np.nan)
    for k in range(len(values)):
        y = round(k * 1266 / 270)
        xs = np.nonzero(mask[max(y - 1, 0):y + 2])[1]
        if xs.size:
            values[k] = (np.median(xs) - panel.zero_x) * panel.scale_ppm / panel.scale_pixels
    return values


def _fit_interval(old: np.ndarray, new: np.ndarray, interval: tuple[int, int]) -> dict:
    depths = np.arange(interval[0], interval[1] + 1)
    scores = {}
    eligible = []
    for lag in range(-39, 40):
        shifted = depths + lag
        # Mask depth indices before indexing so negative depths do not wrap.
        in_bounds = (shifted >= 0) & (shifted < len(new))
        x, y = old[depths[in_bounds]], new[shifted[in_bounds]]
        finite = np.isfinite(x) & np.isfinite(y)
        x, y = x[finite], y[finite]
        r = None
        if 5 * len(x) >= 4 * len(depths) and np.ptp(x) != 0 and np.ptp(y) != 0:
            correlation = float(np.corrcoef(x, y)[0, 1])
            if np.isfinite(correlation):
                r = correlation
                eligible.append((-r, abs(lag), lag))
        scores[lag] = {"lag_cm": lag, "r": r, "n_pairs": len(x)}

    eligible.sort()
    return {
        "depth_cm": list(interval),
        "best": scores[eligible[0][2]] if eligible else None,
        "zero_shift": scores[0],
        "runner_up": scores[eligible[1][2]] if len(eligible) > 1 else None,
    }


def scan(folder: Path, profiles: Sequence[Sequence[float | None]]) -> dict[str, list[dict]]:
    """Scan Appendix depth k + lag against figure depth k; unscored fits have null r."""
    profile = np.asarray(profiles, dtype=float)
    if profile.shape != (500, 4) or not np.array_equal(profile[:, 0], np.arange(500)):
        raise ValueError("Expected 500 [depth_cm, sand_pct, Zr, Rb] rows in depth order 0..499")
    if np.isinf(profile).any():
        raise ValueError("Infinite profile measurements are not valid")

    results = {}
    for element, panel in PANELS.items():
        old = _digitize(folder, panel)
        new = profile[:, panel.profile_column]
        results[element] = [_fit_interval(old, new, interval) for interval in INTERVALS]
    return results
