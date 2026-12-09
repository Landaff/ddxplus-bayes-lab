# DDXPlus 疾病推理实验

双击 `index.html` 即可在浏览器离线运行。页面默认显示训练先验，点击「加入下一项证据」回放测试集 GERD 病例。用下拉框设为「是」「否」或「未知」可自定义证据，点「清空」回到病例起点。展开条件概率表可以查看当前证据在 GERD 下的似然。

## 验收

1. 清空时，GERD 后验为 2.5330%。加入咳嗽后为 5.6247%。
2. 再依次加入疼痛和明显超重，GERD 升到 63.7856%，排第 1。
3. 清空后将咳嗽设为「否」，GERD 为 1.1345%。改成「未知」，恢复为 2.5330%。
4. 全量留出评估的 Top-1 命中 133,561 / 134,529，Top-3 命中 134,516 / 134,529。

## 复现训练与评估

环境需 Python 3 和 NumPy。将本地完整版 DDXPlus 的 `train.csv`、`test.csv`、`release_evidences.json` 放在同一目录，然后执行：

```sh
python train.py /path/to/ddxplus-raw
```

训练脚本写出 `model-data.js` 与 `results.json`，浏览器端使用预生成的概率表，运行演示无需 Python 或原始 CSV。病例定位为提供的 `test.csv` 第 2 行（表头算第 1 行）。训练与测试沿用原始划分，输入限于 208 项二元证据，标签来自 `PATHOLOGY`。全量评估将未列出的二元项编码为 0，病例回放则将尚未加入的项视为未知。

网络为 `Disease → E_i`。训练估计根节点先验及各二元叶节点的 CPT，平滑系数为 1。推理对未知叶节点求和，对已知项使用对应似然，最后在对数域归一化。

## 来源

- [课程教程与变量消元代码](https://relumeow.top/AIIntroduceCourse/ch4-kr/tutorial.html)
- [课程交互工作台](https://relumeow.top/AIIntroduceCourse/ch4-kr/playground.html)
- [DDXPlus 数据集和使用许可](https://mila-iqia.github.io/ddxplus/)（CC BY 4.0）。本项目重估了参数，并抽取一条合成测试病例用于回放。
- Fansi Tchango 等，[DDXPlus: A New Dataset For Automatic Medical Diagnosis](https://proceedings.neurips.cc/paper_files/paper/2022/hash/cae73a974390c0edd95ae7aeae09139c-Abstract-Datasets_and_Benchmarks.html)，NeurIPS 2022。

仅供合成数据上的课程实验。后验以所用数据分布和模型假设为条件。
