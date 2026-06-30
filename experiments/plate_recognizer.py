"""
车牌识别统一模块
整合车牌定位与 PaddleOCR 字符识别，提供可调用的封装接口。

主要接口:
    recognize(image_path)           -- 完整流程: 定位 + 识别, 返回结果字典
    locate_plate(image_path)        -- 定位车牌区域, 返回 (原图, 候选列表)
    extract_plate_roi(img, box)     -- 从原图裁剪车牌区域 (numpy 数组)
    recognize_plate(image_or_path)  -- OCR 识别车牌文字
    get_ocr()                       -- 获取 PaddleOCR 实例 (惰性加载)
"""

import os
import re

import cv2
import numpy as np

os.environ['FLAGS_use_onednn'] = '0'

from paddleocr import PaddleOCR

# ---------------------------------------------------------------------------
# PaddleOCR 惰性加载
# ---------------------------------------------------------------------------
_ocr_instance = None


def get_ocr():
    """获取全局 PaddleOCR 实例 (首次调用时初始化，后续复用)。"""
    global _ocr_instance
    if _ocr_instance is None:
        _ocr_instance = PaddleOCR(use_textline_orientation=True)
    return _ocr_instance


# ---------------------------------------------------------------------------
# 车牌定位
# ---------------------------------------------------------------------------
def locate_plate(image_path):
    """
    综合方法定位车牌: 颜色 + 边缘 + 形态学候选框筛选。

    Args:
        image_path: 图片文件路径。

    Returns:
        (img, candidates) 或 None。
        img:        原始 BGR 图像 (numpy.ndarray)。
        candidates: 按得分降序排列的候选列表, 每项为
                    (x, y, w, h, score, color_score, edge_density)。
    """
    img = cv2.imread(image_path)
    if img is None:
        print(f"无法读取图片: {image_path}")
        return None

    h, w = img.shape[:2]
    print(f"图片尺寸: {w}x{h}")

    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    # 蓝色车牌掩码
    lower_blue = np.array([100, 43, 46])
    upper_blue = np.array([130, 255, 255])
    mask_blue = cv2.inRange(hsv, lower_blue, upper_blue)

    # 绿色车牌掩码 (新能源)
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

        rect = cv2.minAreaRect(cnt)
        (rx, ry), (rw, rh), angle = rect
        if rw < rh:
            rw, rh = rh, rw
        rect_ratio = rw / rh if rh != 0 else 0
        rect_area = rw * rh
        if rect_ratio < 2.2 or rect_ratio > 5.0:
            continue
        if rect_area < 2000 or rect_area > max_area:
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
        candidates.append((x, y, cw, ch, score, color_score, edge_density))

    candidates.sort(key=lambda c: c[4], reverse=True)
    return img, candidates


def extract_plate_roi(img, box):
    """
    从原图中提取车牌区域 (纯内存操作，不写磁盘)。

    Args:
        img: BGR 图像 (numpy.ndarray)。
        box: (x, y, w, h) 车牌矩形框。

    Returns:
        裁剪后的车牌区域图像 (BGR numpy.ndarray)。
    """
    x, y, cw, ch = box[:4]
    return img[y:y + ch, x:x + cw]


# ---------------------------------------------------------------------------
# 车牌文字 OCR 识别
# ---------------------------------------------------------------------------
def _clean_plate(text):
    """清洗车牌文本: 转大写、去非法字符。"""
    text = text.upper()
    return re.sub(r'[^\u4e00-\u9fff\u3400-\u4dbfA-Z0-9·]', '', text)


def _is_likely_plate(text):
    """判断文本是否像中国车牌号。"""
    if len(text) < 5 or len(text) > 10:
        return False
    return '\u4e00' <= text[0] <= '\u9fff' or '\u3400' <= text[0] <= '\u4dbf'


def _choose_best(result):
    """从 OCR 原始结果中选出最可能的车牌号。"""
    best_plate = None
    best_any_text = None

    for item in result:
        texts = item.get('rec_texts', [])
        scores = item.get('rec_scores', [])

        for text, score in zip(texts, scores):
            cleaned = _clean_plate(text)
            score = float(score)
            if cleaned and (best_any_text is None or score > best_any_text['confidence']):
                best_any_text = {
                    'plate_number': cleaned,
                    'raw_text': text,
                    'confidence': score,
                }
            if _is_likely_plate(cleaned) and (
                best_plate is None or score > best_plate['confidence']
            ):
                best_plate = {
                    'plate_number': cleaned,
                    'raw_text': text,
                    'confidence': score,
                }

    return best_plate or best_any_text


def recognize_plate(image_or_path, ocr=None):
    """
    OCR 识别车牌文字。

    Args:
        image_or_path: 图片文件路径 或 BGR numpy 数组。
        ocr: 可选, 已初始化的 PaddleOCR 实例。

    Returns:
        识别结果字典: {'plate_number', 'raw_text', 'confidence'}，失败返回 None。
    """
    if isinstance(image_or_path, str):
        img = cv2.imread(image_or_path)
        if img is None:
            print(f"无法读取图片: {image_or_path}")
            return None
        label = image_or_path
    else:
        img = image_or_path
        label = "内存图像"

    if ocr is None:
        ocr = get_ocr()

    print(f"正在识别: {label} ({img.shape[1]}x{img.shape[0]})")
    raw_result = ocr.predict(img)
    best = _choose_best(raw_result)

    if not best:
        print("未识别到有效车牌")
        return None

    best['confidence'] = round(best['confidence'], 4)
    print(f"识别结果: {best['plate_number']} "
          f"(原始文本: {best['raw_text']}, 置信度: {best['confidence']:.4f})")
    return best


# ---------------------------------------------------------------------------
# 一站式识别
# ---------------------------------------------------------------------------
def recognize(image_path):
    """
    一站式车牌识别: 定位 + 提取 + OCR，返回识别结果。

    流程:
        1. locate_plate   - 定位图中车牌区域
        2. extract_plate_roi - 裁剪车牌图像 (内存)
        3. recognize_plate - PaddleOCR 识别车牌文字

    Args:
        image_path: 图片文件路径。

    Returns:
        识别成功返回字典:
        {
            'plate_number': str,     # 清洗后的车牌号
            'raw_text': str,         # OCR 原始文本
            'confidence': float,     # 置信度
            'location': (x, y, w, h) # 车牌在原图中的位置
        }
        失败返回 None。
    """
    print(f"\n{'#' * 50}")
    print(f"处理图片: {image_path}")
    print(f"{'#' * 50}")

    # 阶段1: 定位
    print("\n>>> 阶段1: 车牌定位")
    img, candidates = locate_plate(image_path)
    if not candidates:
        print("未检测到车牌区域，退出")
        return None

    best = candidates[0]
    location = (best[0], best[1], best[2], best[3])
    print(f"最佳候选: x={best[0]} y={best[1]} w={best[2]} h={best[3]} "
          f"score={best[4]:.3f}")

    # 阶段2: 提取车牌区域并识别
    print("\n>>> 阶段2: OCR 识别")
    plate_img = extract_plate_roi(img, best)
    ocr = get_ocr()
    result = recognize_plate(plate_img, ocr)

    if not result:
        print("OCR 未能识别车牌字符")
        return None

    result['location'] = location

    print(f"\n{'=' * 50}")
    print(f"最终识别结果: {result['plate_number']}")
    print(f"{'=' * 50}")
    return result


# ---------------------------------------------------------------------------
# 命令行入口
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    import sys

    SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
    PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
    SAMPLE_DIR = os.path.join(PROJECT_ROOT, "测试图片", "samples")

    print("初始化 PaddleOCR (首次运行需下载模型 ~187MB)...")
    get_ocr()
    print("初始化完成\n")

    if len(sys.argv) > 1:
        images = sys.argv[1:]
    else:
        images = [
            os.path.join(SAMPLE_DIR, "car.jpg"),
            os.path.join(SAMPLE_DIR, "car2.jpg"),
        ]

    for img_path in images:
        if os.path.exists(img_path):
            result = recognize(img_path)
            if result:
                print(f"\n车牌号: {result['plate_number']}")
                print(f"置信度: {result['confidence']:.4f}")
                print(f"位置: {result['location']}")
            print()
        else:
            print(f"文件不存在: {img_path}")
