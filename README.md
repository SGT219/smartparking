# 停车场系统作业

这个仓库目前包含两部分内容:

1. `parking_system/`
   - 基于 Flask 的停车场管理与车牌识别 Web 应用
   - 包含数据库、前端页面、OCR 接口和智能问答逻辑
2. `experiments/`
   - 用于课程作业中的车牌识别实验脚本，当前主流程采用 PaddleOCR

## 目录说明

- `parking_system/`: 正式 Web 项目
- `experiments/`: 车牌识别实验脚本
  - `plate_recognizer.py` - 统一识别模块（定位 + OCR，对外可调用）
  - `pipeline.py` - 识别流水线入口
  - `plate_localization.py` / `ocr_recognition.py` / `char_segmentation.py` / `char_recognition.py` - 历史脚本备查
- `docs/`: 说明文档
- `测试图片/`: 样例图片和实验过程中生成的结果图片
- `字符模板/`: 模板匹配所需字符图片（已不再用于主流程，保留备查）

## 当前整理结果

- 将实验脚本归类到 `experiments/`
- 将样例图片和实验输出统一归类到 `测试图片/`
- 将说明文档归类到 `docs/`
- 修正脚本对当前工作目录的依赖，避免换目录执行时报错
- 将实验主流程简化为仅使用 PaddleOCR 直接识别并输出车牌号
- 去除旧流水线中的定位、分割、模板匹配等中间步骤的图片生成
- 将车牌定位和 OCR 识别合并到 `plate_recognizer.py` 统一模块中
- 字符分割和模板识别脚本保留在 `experiments/` 中备查
- 增加 `.gitignore`，忽略缓存、数据库、上传文件和生成图片

## Web 项目运行

在 `parking_system/` 目录执行:

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

默认访问地址:

- `http://127.0.0.1:5000`

## 实验脚本运行

当前推荐的识别方式:

```bash
# 一站式识别 (定位 + OCR)
python experiments/plate_recognizer.py

# 或通过 pipeline 调用
python experiments/pipeline.py
```

脚本默认只输出最终识别到的车牌号及位置信息，不再生成中间过程图和结果图。

## 环境变量

`parking_system/.env` 可按 `parking_system/.env.example` 填写，常用变量包括:

- `SECRET_KEY`
- `DEEPSEEK_API_KEY`
- `DEEPSEEK_BASE_URL`
