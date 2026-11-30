# IS5312 Python 学习工作台

![Python 3.10+](https://img.shields.io/static/v1?label=Python&message=3.10%2B&color=3776AB&logo=python&logoColor=white)
![本地运行](https://img.shields.io/static/v1?label=%E8%BF%90%E8%A1%8C&message=%E6%9C%AC%E5%9C%B0&color=b45309)
![72 节课程](https://img.shields.io/static/v1?label=%E8%AF%BE%E7%A8%8B&message=72%20%E8%8A%82&color=c2410c)
![468 道题](https://img.shields.io/static/v1?label=%E9%A2%98%E5%BA%93&message=468%20%E9%81%93&color=9a3412)

面向 **IS5312 Analytical Programming with Python** 的本地 Web 学习工具。从第一个 Python 程序开始，用可运行示例、逐行讲解和自动判题练到面向对象、NumPy、Pandas、Matplotlib 和 scikit-learn。

[打开 Vercel 在线版](https://is5312-learning-lab.vercel.app/)

![课程目录、翻页式讲解与同屏 Python 编辑器](docs/screenshots/course-workbench.png)

## 快速开始

需要 Python 3.10 或更新版本，以及 NumPy、Pandas、Matplotlib 和 scikit-learn。本项目在 macOS 上使用 Python 3.14.6、NumPy 2.5.4、Pandas 3.1.1、Matplotlib 3.11.2 和 scikit-learn 1.9.1 完成验证。

```bash
git clone https://github.com/Maropion03/is5312-learning-lab.git
cd is5312-learning-lab
python3 -m venv .venv
source .venv/bin/activate
python -m pip install numpy pandas matplotlib scikit-learn
python server.py
```

在浏览器打开 [学习工作台](http://127.0.0.1:8531/)。服务在终端前台运行，按 `Ctrl+C` 停止。安装好依赖后，也可以在 Finder 双击 [启动学习工作台.command](启动学习工作台.command)，脚本会优先使用项目的 `.venv`。

## 学习方式

1. 从「课程」选择知识点，依次翻阅 **概念、读代码、动手实验、练习** 四页。桌面端可同时查看课程、编辑器和输出。
2. 在右侧运行原示例，预测改动后的结果，再载入实验验证。原示例和实验分别保存代码草稿。
3. 用补全、调试和独立编程练习。点击「运行」执行公开样例，点击「提交判题」检查多组输入。
4. 每周做一次上机测验。交卷后可回看失败用例和参考解法，并从错题本跳转补练。

题库、上机测试和错题本每页最多显示 6 条。打开题目后，可以用底部的「上一题／下一题」继续浏览当前筛选结果、试卷或错题队列。

浏览器本地保存页码、代码草稿、成绩和错题。「进度备份」可以导出和导入 JSON。使用同一浏览器和地址即可续学。

顶部的 English / 中文按钮可切换课程讲解、题面、提示与判题界面。语言偏好保存在浏览器，英文文本随项目本地加载。原始课件、代码、用例数据和程序输出沿用原文。

运行到 `input()` 时，结果区会显示输入框。输入后按 Enter 或点「发送」继续，点「停止」可结束运行。

Vercel 版本使用浏览器 Python 运行课程和判题。执行下面的命令从当前题库生成静态站点，输出到 `.vercel/output`，并包含 Pyodide 及 NumPy、Pandas、Matplotlib、scikit-learn 依赖。首次构建需要联网下载运行环境。

```bash
.venv/bin/python build_vercel.py
vercel deploy --prebuilt --prod
```

## 界面截图

### 编程练习

![题面、公开样例和提交判题入口](docs/screenshots/coding-practice.png)

### 错题本

![待复测题目、回看和变式练习入口](docs/screenshots/error-review.png)

## 课程与题库

| 周次 | 内容 |
| --- | --- |
| 1–3 | Python 基础、字符串与序列、分支与循环 |
| 4–6 | 遍历与文件、函数与集合字典、递归与推导式 |
| 7–9 | 高阶函数、面向对象、NumPy |
| 10 | Pandas 的 Series 与 DataFrame、表格读取、缺失值与去重、值映射、排序和分组统计 |
| 11 | Matplotlib 折线、类别图、直方图、DataFrame 散点图和 GDP 子图 |
| 12 | scikit-learn 预处理、决策树、逻辑回归、分类评估与线性回归 |

- **72 节课程**。第 1–7 周可查阅配套代码与详细讲义，第 8–12 周的可运行示例按课程课件主题编写。
- **404 道分周题目**。第 1–11 周各 28 道练习，第 12 周有 24 道练习，每周另有 6 道周测。部分补全题和独立编程题共用题意。
- **9 道独立综合模拟题**。范围为第 1–9 周，第 10–12 周各有独立周测。
- **35 道课后作业改编题**。在顶部「课后作业」查看第 2–12 周的可判题练习与自检。其中 Week 11 含 NBA 汇总与 IQR 清洗。
- **按知识点作答**。基础运算、字符串、分支、循环、表格和建模题使用脚本与 `print()`。题目中的变量会在运行前赋值，输入题从「标准输入」读取。函数与递归题按函数方式作答。
- **老师原解与网页判题版**。作业的答案区域优先提供从原 HTML 提取的代码或反馈 PPT 截图，并注明来源。部分反馈仅有片段或提示，页面会显示资料缺口。折扣等交互作业可直接按老师的输入、分支和打印写法作答。
- **旧草稿**。题目改成脚本后，旧函数草稿可从该题的「查看旧草稿」读取。旧测验提交也可继续回看。
- **期末上机样卷**。从「上机测试」打开，按 PDF 的 4 大题改编成 20 道网页小题。网站显示通过数，PDF 列有原始分值与输出要求。AQI 与 Pokenom 原数据可随 PDF 下载。
- **数据文件**。读取外部数据的题目和课程示例提供相应文件的下载和预览。下载内容与公开样例所用的数据对应，页面标明课程原文件或练习样例。可将文件下载到 Notebook 的当前工作目录，在本地复现。
- **课程文件**。已收录的原始资料保存在 `materials/assignments`，本地版和 Vercel 构建均使用这些文件。下载杂项中的同名文件会优先加载，也可用 `IS5312_ASSIGNMENT_DIR` 指定资料目录。Week 12 电影作业缺少 `movie.csv` 时会使用示例数据。
- **图形输出**。Matplotlib 示例用 `savefig("chart.png")` 生成图形，点击运行后会在右侧显示。

## 项目结构与验证

| 路径 | 内容 |
| --- | --- |
| [web/](web/) | 学习页面、编辑器、翻页和进度管理 |
| [server.py](server.py)、[runner.py](runner.py) | 本地服务和 Python 执行判题，支持标准输入、样例文件、NumPy、Pandas、Matplotlib 和 scikit-learn |
| [lesson_notes.py](lesson_notes.py)、[bank.py](bank.py) | 逐行讲解、动手实验、题库编排 |
| [sources/](sources/) | 第 1–7 周配套代码与讲义 |

安装依赖后运行 `python verify_bank.py`，可检查 72 节课程的逐行讲解与实验，以及 468 道题的 1,256 组参考用例。服务监听本机回环地址，代码通过本机 Python 进程执行。
