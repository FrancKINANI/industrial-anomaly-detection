"""Small PIL-based figures for M2 (no plotting dependency)."""

from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont


def _font():
    return ImageFont.load_default()


def line_chart(
    path: str | Path,
    *,
    title: str,
    x_label: str,
    y_label: str,
    series: list[tuple[str, list[float], list[float], tuple[int, int, int]]],
    vline: float | None = None,
    log_x: bool = False,
    size: tuple[int, int] = (900, 520),
) -> None:
    width, height = size
    image = Image.new("RGB", size, (255, 255, 255))
    draw = ImageDraw.Draw(image)
    left, right, top, bottom = 80, width - 30, 45, height - 55
    draw.text((left, 12), title, fill=(0, 0, 0), font=_font())

    xs_all = []
    ys_all = []
    for _, xs, ys, _ in series:
        xs_all.extend(float(x) for x in xs)
        ys_all.extend(float(y) for y in ys)
    if not xs_all or not ys_all:
        image.save(path)
        return
    x_min, x_max = min(xs_all), max(xs_all)
    y_min, y_max = min(0.0, min(ys_all)), max(ys_all)
    if y_max <= y_min:
        y_max = y_min + 1.0
    if x_max <= x_min:
        x_max = x_min + 1.0

    def tx(value: float) -> float:
        if log_x:
            lo, hi = np.log10(x_min), np.log10(x_max)
            return left + (np.log10(max(value, x_min)) - lo) / max(hi - lo, 1e-12) * (right - left)
        return left + (value - x_min) / (x_max - x_min) * (right - left)

    def ty(value: float) -> float:
        return bottom - (value - y_min) / (y_max - y_min) * (bottom - top)

    draw.rectangle([left, top, right, bottom], outline=(0, 0, 0))
    for index in range(6):
        fraction = index / 5.0
        yv = y_min + fraction * (y_max - y_min)
        y_px = ty(yv)
        draw.line([(left, y_px), (right, y_px)], fill=(230, 230, 230))
        draw.text((6, y_px - 5), f"{yv:.3g}", fill=(0, 0, 0), font=_font())
        xv = x_min + fraction * (x_max - x_min)
        x_px = tx(xv)
        draw.line([(x_px, top), (x_px, bottom)], fill=(240, 240, 240))
        draw.text((x_px - 12, bottom + 6), f"{xv:.3g}", fill=(0, 0, 0), font=_font())
    draw.text((left, height - 24), x_label, fill=(0, 0, 0), font=_font())
    draw.text((6, top - 20), y_label, fill=(0, 0, 0), font=_font())

    if vline is not None:
        x_px = tx(float(vline))
        draw.line([(x_px, top), (x_px, bottom)], fill=(150, 150, 150), width=2)
        draw.text((x_px + 4, top + 4), f"lambda={vline:.3g}", fill=(80, 80, 80), font=_font())

    legend_y = top + 8
    for name, xs, ys, color in series:
        points = [(tx(float(x)), ty(float(y))) for x, y in zip(xs, ys)]
        if len(points) > 1:
            draw.line(points, fill=color, width=3)
        for px, py in points:
            draw.ellipse([px - 3, py - 3, px + 3, py + 3], fill=color)
        draw.rectangle([right - 170, legend_y - 2, right - 154, legend_y + 10], fill=color)
        draw.text((right - 148, legend_y - 2), name, fill=(0, 0, 0), font=_font())
        legend_y += 16
    image.save(path)


def boundaries(rgb: np.ndarray, labels: np.ndarray, color: tuple[int, int, int]) -> np.ndarray:
    output = rgb.copy()
    vertical = labels[:, 1:] != labels[:, :-1]
    horizontal = labels[1:, :] != labels[:-1, :]
    output[:, 1:][vertical] = color
    output[1:, :][horizontal] = color
    return output


def heat_blend(rgb: np.ndarray, score_map: np.ndarray, vmax: float | None = None) -> np.ndarray:
    maximum = float(score_map.max()) if vmax is None else float(vmax)
    maximum = max(maximum, 1e-9)
    normalized = np.clip(score_map / maximum, 0.0, 1.0)
    heat = cv2.applyColorMap((normalized * 255).astype(np.uint8), cv2.COLORMAP_JET)
    heat = cv2.cvtColor(heat, cv2.COLOR_BGR2RGB)
    return (0.5 * rgb.astype(np.float64) + 0.5 * heat).astype(np.uint8)


def mask_rgb(mask: np.ndarray) -> np.ndarray:
    return np.repeat((mask.astype(np.uint8) * 255)[:, :, None], 3, axis=2)


def save_panel_grid(
    path: str | Path,
    panels: list[tuple[str, np.ndarray]],
    *,
    columns: int = 4,
    pad: int = 8,
    title: str | None = None,
) -> None:
    if not panels:
        return
    rendered = []
    for label, array in panels:
        if array.dtype != np.uint8:
            array = np.clip(array, 0, 255).astype(np.uint8)
        if array.ndim == 2:
            array = mask_rgb(array)
        rendered.append((label, Image.fromarray(array, mode="RGB")))
    cell_w, cell_h = rendered[0][1].size
    rows = (len(rendered) + columns - 1) // columns
    header = 28 if title else 0
    canvas = Image.new(
        "RGB",
        (columns * cell_w + (columns + 1) * pad, header + rows * (cell_h + 24) + pad),
        (255, 255, 255),
    )
    draw = ImageDraw.Draw(canvas)
    if title:
        draw.text((pad, 8), title, fill=(0, 0, 0), font=_font())
    for index, (label, panel) in enumerate(rendered):
        row, col = divmod(index, columns)
        x = pad + col * (cell_w + pad)
        y = header + row * (cell_h + 24) + 20
        draw.text((x, y - 18), label, fill=(0, 0, 0), font=_font())
        canvas.paste(panel, (x, y))
    canvas.save(path)
