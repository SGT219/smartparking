import os
import sys

from plate_recognizer import recognize

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
TEST_IMAGE_DIR = os.path.join(PROJECT_ROOT, "测试图片")


def pipeline(car_image_path):
    """车牌识别流水线: 定位 + OCR 识别。"""
    result = recognize(car_image_path)
    if result:
        print(f"\n车牌号: {result['plate_number']}")
        print(f"置信度: {result['confidence']:.4f}")
        print(f"位置: {result['location']}")
    else:
        print("识别失败")
    return result['plate_number'] if result else None


if __name__ == "__main__":
    if len(sys.argv) > 1:
        image_path = sys.argv[1]
    else:
        image_path = os.path.join(TEST_IMAGE_DIR, "samples", "car.jpg")
    pipeline(image_path)
