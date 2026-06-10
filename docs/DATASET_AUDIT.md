# Roboflow Tobacco Plant 数据集审查报告

- 审查时间：2026-06-09T14:57:54
- 来源：https://universe.roboflow.com/test-m3lcq/tobacco-plant
- Workspace：`test-m3lcq`
- Project：`tobacco-plant`
- Version：`11`
- License：CC BY 4.0
- 本地目录：`datasets/roboflow_tobacco_plant_v11`
- 结论：`REVIEW_REQUIRED`

## 汇总

- 图片总数：3330
- 标签文件总数：3330
- 类别数：20

## Split 统计

| split | images | labels | empty labels | missing labels | orphan labels | bad images | invalid rows | out-of-range classes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| train | 2614 | 2614 | 16 | 0 | 0 | 0 | 0 | 0 |
| valid | 395 | 395 | 2 | 0 | 0 | 0 | 1 | 0 |
| test | 321 | 321 | 3 | 0 | 0 | 0 | 3 | 0 |

## 类别分布

| id | class | boxes |
| ---: | --- | ---: |
| 0 | Black Spot | 1220 |
| 1 | Black shank | 74 |
| 2 | Dead | 3 |
| 3 | Early Blight | 375 |
| 4 | Healthy | 1486 |
| 5 | Healthy Leaf | 776 |
| 6 | Late Blight | 758 |
| 7 | Leaf Miner | 1539 |
| 8 | Leaf Mold | 1784 |
| 9 | Leaf Spot | 1912 |
| 10 | Mosaic Virus | 607 |
| 11 | Powdery Mildew | 1012 |
| 12 | Septoria_Blight | 624 |
| 13 | Spider Mites | 389 |
| 14 | Tobacco leaf curl disease -TLCD- | 243 |
| 15 | Tobacco mosaic virus -TMV- | 158 |
| 16 | Tobacco rattle virus | 3 |
| 17 | Yellow Leaf Curl Virus | 1826 |
| 18 | brown sport | 468 |
| 19 | frogeye leaf spot | 2 |

## 备注

- 本脚本只审查并记录问题，不自动修改图片或标签。
- 如果结论为 `REVIEW_REQUIRED`，训练前应人工复核对应 split 和类别。
