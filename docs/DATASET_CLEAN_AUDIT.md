# Clean v1 数据集审查报告

- 审查时间：2026-06-09T15:13:24
- 原始数据：`datasets/roboflow_tobacco_plant_v11`
- 清洗数据：`datasets/tobacco_plant_clean_v1`
- 配置文件：`training/dataset.clean.yaml`
- 结论：`REVIEW_REQUIRED`

## 策略

- `Healthy` 与 `Healthy Leaf` 合并为 `Healthy`。
- `Black shank`、`Dead`、`Tobacco rattle virus`、`frogeye leaf spot` 先剔除。
- 图片全部保留；清洗后无框的图片生成空标签，作为背景样本。

## 汇总

- 图片总数：3330
- 原始类别数：20
- 清洗后类别数：15
- 保留框数：15177
- 移除框数：82
- 坏图数量：0
- 缺失源标签：0
- 孤立源标签：0
- 原始无效标签行：4
- 原始越界类别行：0

## Split 统计

| split | images | source labels | missing labels | orphan labels | bad images | source empty | clean empty | kept boxes | removed boxes | invalid rows | out-of-range |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| train | 2614 | 2614 | 0 | 0 | 0 | 16 | 16 | 11281 | 18 | 0 | 0 |
| valid | 395 | 395 | 0 | 0 | 0 | 2 | 5 | 1987 | 9 | 1 | 0 |
| test | 321 | 321 | 0 | 0 | 0 | 3 | 25 | 1909 | 55 | 3 | 0 |

## 清洗后类别分布

| id | class | boxes |
| ---: | --- | ---: |
| 0 | Black Spot | 1220 |
| 1 | Early Blight | 375 |
| 2 | Healthy | 2262 |
| 3 | Late Blight | 758 |
| 4 | Leaf Miner | 1539 |
| 5 | Leaf Mold | 1784 |
| 6 | Leaf Spot | 1912 |
| 7 | Mosaic Virus | 607 |
| 8 | Powdery Mildew | 1012 |
| 9 | Septoria_Blight | 624 |
| 10 | Spider Mites | 389 |
| 11 | Tobacco leaf curl disease -TLCD- | 243 |
| 12 | Tobacco mosaic virus -TMV- | 158 |
| 13 | Yellow Leaf Curl Virus | 1826 |
| 14 | brown sport | 468 |

## 移除类别统计

| source id | source class | removed boxes |
| ---: | --- | ---: |
| 1 | Black shank | 74 |
| 2 | Dead | 3 |
| 16 | Tobacco rattle virus | 3 |
| 19 | frogeye leaf spot | 2 |

## 类别映射

| source class | clean class |
| --- | --- |
| Black Spot | Black Spot |
| Black shank | REMOVED |
| Dead | REMOVED |
| Early Blight | Early Blight |
| Healthy | Healthy |
| Healthy Leaf | Healthy |
| Late Blight | Late Blight |
| Leaf Miner | Leaf Miner |
| Leaf Mold | Leaf Mold |
| Leaf Spot | Leaf Spot |
| Mosaic Virus | Mosaic Virus |
| Powdery Mildew | Powdery Mildew |
| Septoria_Blight | Septoria_Blight |
| Spider Mites | Spider Mites |
| Tobacco leaf curl disease -TLCD- | Tobacco leaf curl disease -TLCD- |
| Tobacco mosaic virus -TMV- | Tobacco mosaic virus -TMV- |
| Tobacco rattle virus | REMOVED |
| Yellow Leaf Curl Virus | Yellow Leaf Curl Virus |
| brown sport | brown sport |
| frogeye leaf spot | REMOVED |
