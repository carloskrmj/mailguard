#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Redesenha o fluxo manuscrito em versoes limpas e legiveis.

Gera PNGs em GERADOR_IMAGENS/outputs/fluxo_redesenhado.
"""

from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


OUT_DIR = Path(__file__).resolve().parent / "outputs" / "fluxo_redesenhado"
W, H = 2100, 1180


FONT_REG = "C:/Windows/Fonts/arial.ttf"
FONT_BOLD = "C:/Windows/Fonts/arialbd.ttf"


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    path = FONT_BOLD if bold else FONT_REG
    return ImageFont.truetype(path, size=size)


F = {
    "title": font(44, True),
    "subtitle": font(24),
    "lane": font(22, True),
    "box": font(25, True),
    "small": font(20),
    "tiny": font(18),
    "label": font(22, True),
}


def text_size(draw: ImageDraw.ImageDraw, text: str, fnt: ImageFont.FreeTypeFont) -> tuple[int, int]:
    box = draw.textbbox((0, 0), text, font=fnt)
    return box[2] - box[0], box[3] - box[1]


def wrap_text(draw: ImageDraw.ImageDraw, text: str, fnt: ImageFont.FreeTypeFont, max_width: int) -> list[str]:
    words = text.split()
    lines: list[str] = []
    current = ""
    for word in words:
        trial = f"{current} {word}".strip()
        if draw.textlength(trial, font=fnt) <= max_width or not current:
            current = trial
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def draw_centered_text(
    draw: ImageDraw.ImageDraw,
    xywh: tuple[int, int, int, int],
    text: str,
    fnt: ImageFont.FreeTypeFont,
    fill: str,
    max_lines: int = 4,
    line_gap: int = 8,
) -> None:
    x, y, w, h = xywh
    lines = wrap_text(draw, text, fnt, w - 44)
    if len(lines) > max_lines:
        lines = lines[: max_lines - 1] + [lines[max_lines - 1] + "..."]
    heights = [text_size(draw, line, fnt)[1] for line in lines]
    total_h = sum(heights) + line_gap * (len(lines) - 1)
    while total_h > h - 12 and getattr(fnt, "size", 18) > 16:
        is_bold = str(getattr(fnt, "path", "")).lower() == FONT_BOLD.lower()
        fnt = font(getattr(fnt, "size", 24) - 2, is_bold)
        lines = wrap_text(draw, text, fnt, w - 44)
        if len(lines) > max_lines:
            lines = lines[: max_lines - 1] + [lines[max_lines - 1] + "..."]
        heights = [text_size(draw, line, fnt)[1] for line in lines]
        total_h = sum(heights) + line_gap * (len(lines) - 1)
    cy = y + (h - total_h) / 2
    for line, lh in zip(lines, heights):
        tw, _ = text_size(draw, line, fnt)
        draw.text((x + (w - tw) / 2, cy), line, font=fnt, fill=fill)
        cy += lh + line_gap


def rounded_box(
    draw: ImageDraw.ImageDraw,
    xywh: tuple[int, int, int, int],
    title: str,
    *,
    fill: str,
    outline: str,
    text: str,
    radius: int = 18,
    width: int = 4,
    title_fill: str = "#111827",
    text_fill: str = "#111827",
    shadow: bool = True,
) -> None:
    x, y, w, h = xywh
    if shadow:
        draw.rounded_rectangle((x + 8, y + 10, x + w + 8, y + h + 10), radius, fill="#00000025")
    draw.rounded_rectangle((x, y, x + w, y + h), radius, fill=fill, outline=outline, width=width)
    draw.text((x + 24, y + 18), title, font=F["small"], fill=title_fill)
    draw.line((x + 20, y + 55, x + w - 20, y + 55), fill=outline, width=2)
    draw_centered_text(draw, (x + 10, y + 62, w - 20, h - 70), text, F["box"], text_fill)


def diamond(
    draw: ImageDraw.ImageDraw,
    center: tuple[int, int],
    size: tuple[int, int],
    text: str,
    *,
    fill: str,
    outline: str,
    text_fill: str,
) -> tuple[int, int, int, int]:
    cx, cy = center
    w, h = size
    pts = [(cx, cy - h // 2), (cx + w // 2, cy), (cx, cy + h // 2), (cx - w // 2, cy)]
    draw.polygon([(x + 7, y + 9) for x, y in pts], fill="#00000025")
    draw.polygon(pts, fill=fill, outline=outline)
    draw.line([pts[0], pts[1], pts[2], pts[3], pts[0]], fill=outline, width=4)
    draw_centered_text(draw, (cx - w // 2 + 18, cy - h // 2 + 20, w - 36, h - 40), text, F["label"], text_fill, max_lines=2)
    return cx - w // 2, cy - h // 2, w, h


def arrow(
    draw: ImageDraw.ImageDraw,
    start: tuple[int, int],
    end: tuple[int, int],
    *,
    color: str = "#d62828",
    width: int = 7,
    label: str | None = None,
    label_fill: str = "#111827",
    bend: tuple[int, int] | None = None,
) -> None:
    points = [start, bend, end] if bend else [start, end]
    clean = [p for p in points if p is not None]
    draw.line(clean, fill=color, width=width, joint="curve")
    x1, y1 = clean[-2]
    x2, y2 = clean[-1]
    angle = math.atan2(y2 - y1, x2 - x1)
    length = 26
    spread = math.radians(26)
    p1 = (x2, y2)
    p2 = (x2 - length * math.cos(angle - spread), y2 - length * math.sin(angle - spread))
    p3 = (x2 - length * math.cos(angle + spread), y2 - length * math.sin(angle + spread))
    draw.polygon([p1, p2, p3], fill=color)
    if label:
        mx = (start[0] + end[0]) / 2
        my = (start[1] + end[1]) / 2
        tw, th = text_size(draw, label, F["label"])
        draw.rounded_rectangle((mx - tw / 2 - 12, my - th / 2 - 8, mx + tw / 2 + 12, my + th / 2 + 10), 8, fill="#ffffff")
        draw.text((mx - tw / 2, my - th / 2), label, font=F["label"], fill=label_fill)


def save_downsampled(img: Image.Image, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path)


def add_footer(draw: ImageDraw.ImageDraw, bg: str, fg: str) -> None:
    text = "Fluxo redesenhado a partir do rascunho original - versão visual para revisão"
    tw, _ = text_size(draw, text, F["tiny"])
    draw.text((W - tw - 40, H - 42), text, font=F["tiny"], fill=fg)


def variant_clean() -> Image.Image:
    img = Image.new("RGB", (W, H), "#f6f7f9")
    d = ImageDraw.Draw(img, "RGBA")
    d.rectangle((0, 0, W, 122), fill="#0b2d4d")
    d.text((60, 34), "Fluxo de Criação, Revisão e Disparo", font=F["title"], fill="#ffffff")
    d.text((62, 86), "HTML, SMS, WhatsApp e envio via Salesforce", font=F["subtitle"], fill="#dbeafe")

    boxes = {
        "defs": (70, 765, 300, 170),
        "script": (80, 220, 255, 145),
        "app": (80, 470, 300, 160),
        "review": (410, 720, 320, 160),
        "pieces": (450, 450, 315, 160),
        "decision1": (890, 530, 250, 170),
        "adjust": (890, 210, 320, 145),
        "sfmc": (1240, 450, 300, 160),
        "validate": (1210, 760, 390, 170),
        "decision2": (1660, 840, 220, 150),
        "send": (1780, 470, 280, 160),
    }

    rounded_box(d, boxes["defs"], "01. Definições", fill="#ffffff", outline="#f2c94c", text="Taxonomia, alias e parametrização dos links")
    rounded_box(d, boxes["script"], "02. Script", fill="#ffffff", outline="#f2c94c", text="Base inicial do conteúdo e regras")
    rounded_box(d, boxes["app"], "03. App", fill="#ffffff", outline="#f2c94c", text="Gera e-mail HTML a partir do script")
    rounded_box(d, boxes["review"], "04. Revisão", fill="#fff7ed", outline="#f97316", text="Aplicação de taxonomia, alias e parametrização")
    rounded_box(d, boxes["pieces"], "05. Peças", fill="#ffffff", outline="#f2c94c", text="Gera peças em HTML, SMS e WhatsApp")
    diamond(d, (1015, 615), (250, 170), "Aprovado?", fill="#ffffff", outline="#e11d48", text_fill="#111827")
    rounded_box(d, boxes["adjust"], "Correção", fill="#fef2f2", outline="#e11d48", text="Ajusta o script e reenvia")
    rounded_box(d, boxes["sfmc"], "06. Salesforce", fill="#eef6ff", outline="#1d4ed8", text="Enviado para Salesforce via API")
    rounded_box(d, boxes["validate"], "07. Validação final", fill="#ffffff", outline="#f2c94c", text="Verifica alias, taxonomia e parametrização dos links")
    diamond(d, (1770, 915), (220, 150), "Aprovado?", fill="#ffffff", outline="#e11d48", text_fill="#111827")
    rounded_box(d, boxes["send"], "08. Disparo", fill="#ecfdf5", outline="#059669", text="Dispara para os leads")

    red = "#d62828"
    arrow(d, (335, 292), (450, 510), color=red, bend=(390, 292))
    arrow(d, (380, 550), (450, 530), color=red)
    arrow(d, (765, 530), (890, 605), color=red)
    arrow(d, (1140, 615), (1240, 530), color=red, label="SIM")
    arrow(d, (1015, 530), (1015, 355), color=red, label="NÃO")
    arrow(d, (890, 285), (335, 292), color=red)
    arrow(d, (1390, 610), (1390, 760), color=red)
    arrow(d, (1600, 845), (1660, 900), color=red)
    arrow(d, (1880, 915), (1920, 630), color=red, label="SIM")
    arrow(d, (1770, 990), (560, 880), color=red, label="NÃO", bend=(1770, 1080))
    arrow(d, (220, 765), (220, 630), color="#334155")
    arrow(d, (370, 845), (410, 800), color="#334155")

    add_footer(d, "#f6f7f9", "#64748b")
    return img


def variant_dark() -> Image.Image:
    img = Image.new("RGB", (W, H), "#080b0f")
    d = ImageDraw.Draw(img, "RGBA")

    for x in range(0, W, 64):
        d.line((x, 0, x, H), fill="#ffffff20", width=1)
    for y in range(0, H, 64):
        d.line((0, y, W, y), fill="#ffffff20", width=1)
    d.rectangle((0, 0, W, 118), fill="#101820")
    d.text((60, 32), "Fluxo operacional redesenhado", font=F["title"], fill="#fff7cc")
    d.text((62, 84), "Rascunho original convertido em diagrama claro", font=F["subtitle"], fill="#b8c7d9")

    def dark_box(xywh, title, text, outline="#f6e24a", fill="#0f172a"):
        rounded_box(d, xywh, title, fill=fill, outline=outline, text=text, title_fill="#e2e8f0", text_fill="#ffffff", radius=10, shadow=False)

    dark_box((100, 210, 260, 140), "Script", "Base do conteúdo")
    dark_box((105, 450, 310, 160), "App", "Gera e-mail HTML")
    dark_box((115, 735, 330, 170), "Definições", "Taxonomia, alias e parametrização dos links")
    dark_box((455, 650, 330, 160), "Revisão", "Aplica taxonomia, alias e parametrização")
    dark_box((570, 430, 335, 160), "Peças", "HTML, SMS e WhatsApp")
    diamond(d, (1045, 510), (240, 160), "Aprovado?", fill="#0f172a", outline="#ef4444", text_fill="#ffffff")
    dark_box((910, 195, 335, 145), "Correção", "Ajusta o script e reenvia", outline="#ef4444", fill="#1f1115")
    dark_box((1240, 420, 310, 165), "Salesforce", "Enviado via API", outline="#60a5fa", fill="#0b1d31")
    dark_box((1180, 735, 420, 180), "Validação", "Verifica alias, taxonomia e links")
    diamond(d, (1790, 825), (230, 150), "Aprovado?", fill="#0f172a", outline="#ef4444", text_fill="#ffffff")
    dark_box((1680, 430, 310, 160), "Disparo", "Dispara para os leads", outline="#22c55e", fill="#0f2a1b")

    red = "#ff3333"
    arrow(d, (360, 280), (570, 505), color=red, bend=(510, 280), label=None, label_fill="#fff")
    arrow(d, (415, 530), (570, 510), color=red)
    arrow(d, (905, 510), (925, 510), color=red)
    arrow(d, (1165, 510), (1240, 505), color=red, label="SIM", label_fill="#111827")
    arrow(d, (1045, 430), (1045, 340), color=red, label="NÃO", label_fill="#111827")
    arrow(d, (910, 268), (360, 280), color=red)
    arrow(d, (1395, 585), (1395, 735), color=red)
    arrow(d, (1600, 825), (1675, 825), color=red)
    arrow(d, (1905, 825), (1905, 590), color=red, label="SIM", label_fill="#111827")
    arrow(d, (1790, 900), (620, 810), color=red, label="NÃO", label_fill="#111827", bend=(1790, 1030))
    arrow(d, (280, 735), (275, 610), color="#f6e24a")
    arrow(d, (445, 815), (455, 750), color="#f6e24a")

    d.text((50, 180), "CRIAÇÃO", font=F["lane"], fill="#7dd3fc")
    d.text((50, 405), "1º MOMENTO", font=F["lane"], fill="#7dd3fc")
    d.text((50, 700), "CRM", font=F["lane"], fill="#7dd3fc")
    add_footer(d, "#080b0f", "#94a3b8")
    return img


def variant_swimlane() -> Image.Image:
    img = Image.new("RGB", (W, H), "#fbfcfe")
    d = ImageDraw.Draw(img, "RGBA")
    d.rectangle((0, 0, W, 120), fill="#12324f")
    d.text((60, 34), "Fluxo por Responsabilidade", font=F["title"], fill="#ffffff")
    d.text((62, 86), "Criação, geração automática, revisão, Salesforce e disparo", font=F["subtitle"], fill="#dbeafe")

    lanes = [
        (80, 120, 260, "CRIAÇÃO", "#eaf2ff"),
        (340, 120, 360, "APP / AUTOMAÇÃO", "#fff7e6"),
        (700, 120, 280, "REVISÃO", "#eefbf3"),
        (980, 120, 520, "SALESFORCE", "#eff6ff"),
        (1500, 120, 560, "DISPARO", "#f8fafc"),
    ]
    for x, y, w, label, color in lanes:
        d.rectangle((x, y, x + w, H - 75), fill=color, outline="#cbd5e1", width=2)
        tw, _ = text_size(d, label, F["lane"])
        d.text((x + (w - tw) / 2, y + 22), label, font=F["lane"], fill="#0f172a")

    steps = {
        "defs": (115, 785, 190, 145),
        "script": (115, 250, 190, 130),
        "app": (425, 330, 220, 145),
        "pieces": (425, 610, 220, 150),
        "review": (735, 610, 220, 150),
        "decision1": (1030, 600, 230, 145),
        "adjust": (1030, 250, 320, 135),
        "sfmc": (1040, 815, 340, 140),
        "validate": (1540, 625, 320, 155),
        "decision2": (1635, 850, 240, 135),
        "send": (1645, 260, 330, 145),
    }

    rounded_box(d, steps["defs"], "01", fill="#ffffff", outline="#f59e0b", text="Definir taxonomia, alias e links", radius=14)
    rounded_box(d, steps["script"], "02", fill="#ffffff", outline="#f59e0b", text="Preparar script base", radius=14)
    rounded_box(d, steps["app"], "03", fill="#ffffff", outline="#f59e0b", text="App gera e-mail HTML", radius=14)
    rounded_box(d, steps["pieces"], "04", fill="#ffffff", outline="#f59e0b", text="Gerar HTML, SMS e WhatsApp", radius=14)
    rounded_box(d, steps["review"], "05", fill="#ffffff", outline="#16a34a", text="Revisar alias, taxonomia e parametrização", radius=14)
    diamond(d, (1145, 672), (230, 145), "Aprovado?", fill="#ffffff", outline="#e11d48", text_fill="#111827")
    rounded_box(d, steps["adjust"], "Correção", fill="#fff1f2", outline="#e11d48", text="Ajustar script e reenviar", radius=14)
    rounded_box(d, steps["sfmc"], "06", fill="#ffffff", outline="#2563eb", text="Enviar para Salesforce via API", radius=14)
    rounded_box(d, steps["validate"], "07", fill="#ffffff", outline="#f59e0b", text="Validar peças, alias, taxonomia e links", radius=14)
    diamond(d, (1985, 705), (230, 135), "Aprovado?", fill="#ffffff", outline="#e11d48", text_fill="#111827")
    rounded_box(d, steps["send"], "08", fill="#ecfdf5", outline="#059669", text="Disparar para os leads", radius=14)

    red = "#dc2626"
    arrow(d, (305, 315), (425, 405), color=red)
    arrow(d, (535, 475), (535, 610), color=red)
    arrow(d, (645, 685), (735, 685), color=red)
    arrow(d, (955, 685), (1030, 675), color=red)
    arrow(d, (1145, 745), (1190, 815), color=red, label="SIM")
    arrow(d, (1145, 600), (1145, 385), color=red, label="NÃO")
    arrow(d, (1030, 318), (305, 315), color=red)
    arrow(d, (1380, 885), (1540, 705), color=red)
    arrow(d, (1860, 705), (1870, 705), color=red)
    arrow(d, (1985, 638), (1860, 405), color=red, label="SIM")
    arrow(d, (1985, 772), (845, 760), color=red, label="NÃO", bend=(700, 1080))
    arrow(d, (210, 785), (210, 380), color="#334155")
    arrow(d, (305, 850), (425, 685), color="#334155")

    add_footer(d, "#fbfcfe", "#64748b")
    return img


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    variants = {
        "fluxo-clean-corporativo.png": variant_clean(),
        "fluxo-dark-board.png": variant_dark(),
        "fluxo-swimlanes.png": variant_swimlane(),
    }
    for name, img in variants.items():
        path = OUT_DIR / name
        save_downsampled(img, path)
        print(path)


if __name__ == "__main__":
    main()
