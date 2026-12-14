# HIT-UAV-OBB

红外无人机旋转框目标检测数据集的项目标注整理版，包含作者完成的 OBB 标注、原始标注资料及对应图像。类别为车辆、自行车和行人。

本仓库来自已整理的红外旋转框检测项目，发布的是其使用的**图像子集与旋转框标注版本**，不代表 HIT-UAV 官方完整数据包或官方 OBB 标注发布。原始图像与现有红外标准框数据中的对应图像逐字节一致，文件映射保存在 `image_source_map.csv`，保持了原有 split 对应关系。

## 数据统计

| 划分 | 图像 | YOLO OBB 标签 | car | bicycle | person |
| --- | --- | --- | --- | --- | --- |
| train | 1062 | 1062 | 3781 | 737 | 266 |
| val | 41 | 41 | 177 | 33 | 0 |
| test | 251 | 0 | 未标注 | 未标注 | 未标注 |
| 总计 | 1354 | 1103 | 3958 | 770 | 266 |

训练、验证部分共 4994 个已标注实例。测试图像没有标注，仅供推理，不能直接计算测试集检测指标。验证集没有行人实例，不能据此评估行人检测能力。

**已知标注问题：**`labels/train/413.txt` 第 6 行存在一个零面积 `person` 框。仓库保留原始标签；训练前建议使用下文的 `--filter-degenerate` 生成本地过滤副本，只移除这一条无效框。过滤后训练集行人实例为 265 个，其他标注及数据划分不变。

保持原有划分，未重新分配图像。三个划分间没有字节完全相同的图像；SHA-256 检查不等于排除同一场景或相邻视频帧的相似性。

## 类别与标注格式

| ID | 名称 | 含义 |
| --- | --- | --- |
| 0 | `car` | 车辆 |
| 1 | `bicycle` | 自行车 |
| 2 | `person` | 行人 |

`labels/` 使用 YOLO OBB 归一化四角点格式，每个目标 9 列：

```text
class_id x1 y1 x2 y2 x3 y3 x4 y4
```

坐标以图像宽高归一化到 `[0,1]`。例如：

```text
0 0.345465 0.908810 0.305043 0.913879 0.298336 0.830315 0.338758 0.825245
```

该格式包含四个角点，与标准水平框的 `class_id center_x center_y width height` 五列格式不同。

同时保留两种原始标注资料：

- `raw_annotations/`：像素四角点 CSV 文本，格式为 `x1,y1,x2,y2,x3,y3,x4,y4,class_name`。
- `xml/`：包含旋转框中心、宽高和角度的 XML。文件路径元信息已脱敏，标注几何与类别内容保留。

## 目录结构

```text
.
├── data.yaml
├── images/
│   ├── train/
│   ├── val/
│   └── test/                 # 未标注图像
├── labels/
│   ├── train/
│   └── val/
├── raw_annotations/{train,val}/
├── xml/{train,val}/
├── image_source_map.csv      # 对应的原始文件名与图像哈希
├── dataset_manifest.json     # 全部数据文件大小与 SHA-256
├── dataset_audit.json        # 数据检查结果
├── prepare_dataset.py
└── verify_dataset.py
```

源检测项目使用自定义的 `annotations/` 标签目录。本数据集仓库将其整理为通用的 **`labels/`**，标签内容保持一致，可配合使用标准目录映射的 Ultralytics OBB 框架。使用原项目定制框架时，需要相应调整其图像与标签路径映射。

## 使用方法

从仓库页面复制克隆地址，替换 `YOUR_REPOSITORY_URL`：

```bash
git clone "YOUR_REPOSITORY_URL" HIT-UAV-OBB
cd HIT-UAV-OBB
python prepare_dataset.py --filter-degenerate
```

脚本在 Git 忽略的 `.runtime/` 中生成过滤后的训练副本及 `.runtime/dataset.yaml` 本机配置，原始发布数据保持不变。不需要过滤时可以运行 `python prepare_dataset.py`，直接引用原始标签。`data.yaml` 只声明有标注的训练、验证划分。

安装兼容的 Ultralytics OBB 环境后，可按下面方式使用数据：

```bash
# 显式启动新的训练；模型由使用者自行准备
yolo obb train model=yolov8n-obb.pt data=.runtime/dataset.yaml epochs=100 imgsz=1024

# 使用已有 OBB 模型验证
yolo obb val model=YOUR_OBB_MODEL.pt data=.runtime/dataset.yaml

# 对未标注测试图像进行推理
yolo obb predict model=YOUR_OBB_MODEL.pt source=images/test
```

仓库只整理数据，不包含检测模型、训练输出或视频。本次整理未启动新训练。

## 完整性检查

```bash
# 仅使用 Python 标准库检查哈希、标签、XML 与文件映射
python verify_dataset.py

# 另外逐张检查 JPEG 可解码性，需要 Pillow
python -m pip install Pillow
python verify_dataset.py --decode-images

# 将零面积框作为检查失败报告
python verify_dataset.py --strict-geometry
```

检查覆盖文件 SHA-256、图像/标签配对、9 列标注、类别 ID、归一化坐标、四边形面积、划分间完全重复图像，以及原始图像映射。已知零面积框以警告列出，`--strict-geometry` 会返回失败状态。结果保存到 `dataset_audit.json`。
