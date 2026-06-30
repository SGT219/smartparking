"""
OCR 引擎模块
先定位车牌区域 → 裁剪 → PaddleOCR 识别，返回车牌文字结果。
"""

import os
import re

os.environ['FLAGS_use_onednn'] = '0'

import cv2
import numpy as np
from paddleocr import PaddleOCR

_ocr_instance = None

# ---------------------------------------------------------------------------
# PaddleOCR 惰性加载
# ---------------------------------------------------------------------------
def get_ocr():
    """获取全局 PaddleOCR 实例（首次初始化，后续复用）。"""
    global _ocr_instance
    if _ocr_instance is None:
        _ocr_instance = PaddleOCR(use_textline_orientation=True)
    return _ocr_instance


# ---------------------------------------------------------------------------
# 车牌清洗和校验
# ---------------------------------------------------------------------------
def clean_plate(text):
    """清洗车牌文本：转大写、去非法字符、去分隔符。"""
    text = text.upper()
    # 先保留合法的中文/字母/数字/分隔符
    text = re.sub(r'[^\u4e00-\u9fff\u3400-\u4dbfA-Z0-9·\-\s]', '', text)
    # 去除车牌分隔符（点号、横杠、空格），统一为连续字符
    text = re.sub(r'[·\-\s]', '', text)
    return text


def is_likely_plate(text):
    """判断是否像中国车牌号。"""
    if len(text) < 5 or len(text) > 10:
        return False
    return '\u4e00' <= text[0] <= '\u9fff' or '\u3400' <= text[0] <= '\u4dbf'


# ---------------------------------------------------------------------------
# 车牌定位（颜色 + 边缘 + 形态学筛选）
# ---------------------------------------------------------------------------
def _locate_plate(img):
    """
    在图中定位车牌区域。

    参数:
        img: BGR 图像（numpy 数组）

    返回:
        (x, y, w, h) 最优车牌矩形框，失败返回 None
    """
    h, w = img.shape[:2]
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    # 蓝色车牌掩码
    lower_blue = np.array([100, 43, 46])
    upper_blue = np.array([130, 255, 255])
    mask_blue = cv2.inRange(hsv, lower_blue, upper_blue)

    # 绿色车牌掩码（新能源）
    lower_green = np.array([35, 43, 46])
    upper_green = np.array([85, 255, 255])
    mask_green = cv2.inRange(hsv, lower_green, upper_green)

    color_mask = cv2.bitwise_or(mask_blue, mask_green)
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (15, 15))
    color_map = cv2.morphologyEx(color_mask, cv2.MORPH_CLOSE, kernel)
    color_map = cv2.morphologyEx(color_map, cv2.MORPH_OPEN, kernel)

    # 边缘检测掩码
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)
    sobel_x = cv2.Sobel(blurred, cv2.CV_16S, 1, 0, ksize=3)
    sobel_x = cv2.convertScaleAbs(sobel_x)
    _, edge_binary = cv2.threshold(sobel_x, 0, 255,
                                   cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    kernel_close = cv2.getStructuringElement(cv2.MORPH_RECT, (17, 5))
    kernel_open = cv2.getStructuringElement(cv2.MORPH_RECT, (5, 5))
    edge_map = cv2.morphologyEx(edge_binary, cv2.MORPH_CLOSE, kernel_close)
    edge_map = cv2.morphologyEx(edge_map, cv2.MORPH_OPEN, kernel_open)

    # 综合掩码
    combined = cv2.bitwise_or(color_map, edge_map)
    combined = cv2.morphologyEx(combined, cv2.MORPH_CLOSE,
                                cv2.getStructuringElement(cv2.MORPH_RECT, (20, 10)))

    contours, _ = cv2.findContours(combined, cv2.RETR_EXTERNAL,
                                   cv2.CHAIN_APPROX_SIMPLE)

    candidates = []
    max_area = w * h * 0.15

    for cnt in contours:
        x, y, cw, ch = cv2.boundingRect(cnt)
        area = cw * ch
        aspect = cw / ch if ch != 0 else 0

        if area < 2000 or area > max_area:
            continue
        if aspect < 2.2 or aspect > 5.0:
            continue

        roi = hsv[max(0, y):min(h, y + ch), max(0, x):min(w, x + cw)]
        if roi.size == 0:
            continue

        blue_pixels = cv2.inRange(roi, lower_blue, upper_blue)
        green_pixels = cv2.inRange(roi, lower_green, upper_green)
        color_score = (np.sum(blue_pixels > 0) + np.sum(green_pixels > 0)) / roi.size
        if color_score < 0.08:
            continue

        roi_gray = gray[max(0, y):min(h, y + ch), max(0, x):min(w, x + cw)]
        roi_sobel = cv2.Sobel(roi_gray, cv2.CV_64F, 1, 0, ksize=3)
        roi_sobel = np.abs(roi_sobel)
        edge_density = np.mean(roi_sobel > 30)

        score = color_score * 0.4 + edge_density * 5.0 * 0.6
        candidates.append((x, y, cw, ch, score))

    if not candidates:
        return None

    candidates.sort(key=lambda c: c[4], reverse=True)
    best = candidates[0]
    return (best[0], best[1], best[2], best[3])


# ---------------------------------------------------------------------------
# 主函数 — 先定位再 OCR
# ---------------------------------------------------------------------------
def extract_plate_text(image_path):
    """
    识别图片中的车牌号：先定位车牌区域 → 裁剪 → PaddleOCR 识别。

    参数:
        image_path: 图片文件路径

    返回:
        {'plate_number', 'raw_text', 'confidence'} 或 None
    """
    # 用 imdecode 替代 imread，以兼容中文路径
    try:
        img = cv2.imdecode(np.fromfile(image_path, dtype=np.uint8), cv2.IMREAD_COLOR)
    except Exception:
        img = None
    if img is None:
        return None

    # 步骤1：定位车牌区域
    box = _locate_plate(img)
    if box is not None:
        x, y, cw, ch = box
        plate_img = img[y:y + ch, x:x + cw]
    else:
        # 定位失败，降级为全图识别
        plate_img = img

    # 步骤2：OCR 识别
    ocr = get_ocr()
    result = ocr.predict(plate_img)

    best_plate = None
    best_any = None

    for item in result:
        texts = item.get('rec_texts', [])
        scores = item.get('rec_scores', [])

        for text, score in zip(texts, scores):
            cleaned = clean_plate(text)
            score = float(score)
            if cleaned and (best_any is None or score > best_any['confidence']):
                best_any = {
                    'plate_number': cleaned,
                    'raw_text': text,
                    'confidence': round(score, 4),
                }
            if is_likely_plate(cleaned) and (
                best_plate is None or score > best_plate['confidence']
            ):
                best_plate = {
                    'plate_number': cleaned,
                    'raw_text': text,
                    'confidence': round(score, 4),
                }

    return best_plate or best_any
