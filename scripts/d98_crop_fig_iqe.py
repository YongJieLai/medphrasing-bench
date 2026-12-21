#!/usr/bin/env python3
"""D-98 任务1 前置：裁切 fig_iqe_user.pdf 右侧留白。

用户手绘流程图（960×540 pt）内容区域约 443×148 pt（宽高比 ≈3.0），
右侧约 46% 画布空白。用 PyMuPDF 渲染检测非白像素边界，加 8pt margin，
把 cropbox/mediabox 裁切到内容边界，输出 figs/fig_iqe_user_crop.pdf（矢量不变）。
"""
import os
import sys

import fitz
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "latex_acl", "figs", "fig_iqe_user.pdf")
DST = os.path.join(ROOT, "latex_acl", "figs", "fig_iqe_user_crop.pdf")
MARGIN = 8.0  # pt


def detect_content_bbox(page, zoom=2.0):
    """渲染灰度 pixmap，检测非白像素（<250）的 bbox，返回 PDF 坐标 rect。"""
    mat = fitz.Matrix(zoom, zoom)
    pix = page.get_pixmap(matrix=mat, colorspace=fitz.csGRAY)
    w, h = pix.width, pix.height
    samples = np.frombuffer(pix.samples, dtype=np.uint8).reshape(h, w)
    mask = samples < 250
    ys, xs = np.where(mask)
    if len(xs) == 0:
        raise ValueError("页面全白，无法检测内容边界")
    x0 = xs.min() / zoom
    x1 = (xs.max() + 1) / zoom
    y_top = ys.min() / zoom
    y_bot = (ys.max() + 1) / zoom
    ph = page.rect.height
    pdf_y0 = ph - y_bot  # PDF y 从下往上
    pdf_y1 = ph - y_top
    return fitz.Rect(x0, pdf_y0, x1, pdf_y1)


def main():
    doc = fitz.open(SRC)
    page = doc[0]
    bbox = detect_content_bbox(page)
    print(f"内容边界: {bbox}")
    print(f"内容宽={bbox.width:.1f}pt 高={bbox.height:.1f}pt 宽高比={bbox.width/bbox.height:.2f}")

    # 加 margin 并 clamp 到页面内
    crop = fitz.Rect(
        max(0, bbox.x0 - MARGIN),
        max(0, bbox.y0 - MARGIN),
        min(page.rect.width, bbox.x1 + MARGIN),
        min(page.rect.height, bbox.y1 + MARGIN),
    )
    print(f"裁切后: {crop} 宽={crop.width:.1f}pt 高={crop.height:.1f}pt")

    page.set_cropbox(crop)
    page.set_mediabox(crop)
    doc.save(DST, deflate=True)
    doc.close()
    print(f"已保存 {DST}")


if __name__ == "__main__":
    main()
