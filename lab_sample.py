"""Automatically graded adaptations of the four lab-test sample questions."""
from assignment_materials import DOWNLOADS
from week_12 import bilingual, task

EXERCISES = []


def add(number, title, english_title, prompt, english_prompt, *args, **kwargs):
    EXERCISES.append((
        number,
        bilingual(f'{number} · {title}', f'{number} · {english_title}'),
        task(prompt, english_prompt, *args, **kwargs),
    ))


def files(name, sample):
    original = DOWNLOADS.get('lab-sample/' + name)
    return {name: original.read_text(encoding='utf-8-sig') if original else sample,
            'check-' + name: sample}


AQI = files('CityAQIData.txt',
            'City,Jan,Feb,Mar,Apr,May,Jun,Jul,Aug,Sep,Oct,Nov,Dec\n'
            'North,60,60,60,60,60,40,40,40,40,40,40,40\n'
            'South,30,30,30,30,30,50,50,50,50,50,50,50\n'
            'East,101,101,101,101,101,101,101,101,101,101,101,101\n')
POKENOM = files('Pokenom.csv',
                'TrainerID,Region,PokenomsOwned,Level,Coins,Battles,Wins,LastBattleDate\n'
                '24,North,9,5,1,0,0,\n8,South,2,8,40,5,2,2024/01/02\n'
                '6,North,4,2,655,8,6,\n5,East,1,1,12,2,1,2024/01/09\n'
                '48,West,2,5,99999,1,1,\n')
aqi_cases = [('CityAQIData.txt',), ('check-CityAQIData.txt',)]
game_cases = [('Pokenom.csv',), ('check-Pokenom.csv',)]
aqi_setup = (
    'import numpy as np\nnames = np.loadtxt(path, delimiter=",", skiprows=1, usecols=0, dtype=str, ndmin=1).tolist()\n'
    'a = np.loadtxt(path, delimiter=",", skiprows=1, usecols=range(1, 13), ndmin=2)\n'
)
game_setup = 'import pandas as pd\ndf = pd.read_csv(path)\n'
clean_game = game_setup + 'df = df.loc[df["Coins"] != 99999].copy()\ndf["LastBattleDate"] = df["LastBattleDate"].fillna("Inactive")\n'
gift_setup = ('def gift(n):\n    if n % 6 == 0 and n % 8 == 0:\n        return "Pikacu"\n'
              '    if n % 8 == 0:\n        return "Droganite"\n    if n % 6 == 0:\n        return "Lucoria"\n    return "None"\n')
reviews = [['Editor1',5,'Great news article, very well written and clear.'],
           ['Editor2',4,'Good coverage, but could use more detail on the technical aspects.'],
           ['Editor3',2,'Interesting topic, but needs more quotes from experts.']]

add('Q1.1','文章类与发布判断','NewsArticle and publication decision',
    '定义 NewsArticle 类并收集 reviews 中的三条评分。实现 evaluate_publication() 返回 (能否发布, 平均分)，平均分大于等于 3 可发布。solve 返回该元组，不舍入。',
    'Define NewsArticle with evaluate_publication(). Add the three scores in reviews. Return (can publish, mean score) without rounding. A mean of at least 3 passes.',
    'title, author, reviews',
    'class NewsArticle:\n\n    def __init__(self, news_title, news_author):\n        self.news_title = news_title\n        self.news_author = news_author\n        self.editor_reviews = []\n\n    def add_review(self, score):\n        self.editor_reviews.append(score)\n\n    def evaluate_publication(self):\n        avg = sum(self.editor_reviews) / len(self.editor_reviews)\n        return (avg >= 3, avg)\narticle = NewsArticle(title, author)\nfor score in reviews:\n    article.add_review(score)\nprint(article.evaluate_publication())',
    [('Labeling AI-Generated Content','John Doe',[5,4,2]),('At the threshold','Ada',[2,3,4]),('Needs edits','Lin',[1,2,3])], kind='program')
add('Q1.2','编辑评审的字符串','EditorReview string representation',
    '定义 EditorReview，保存姓名、分数、评语。通过 __str__ 返回 “姓名: 分数 – 评语”。solve 返回 str(review)。',
    'Define EditorReview with a name, score, and comment. Implement __str__ in the format “Name: score – comment”. Return str(review).',
    'name, score, comment',
    "class EditorReview:\n\n    def __init__(self, editor_name, score, comment):\n        self.editor_name, self.score, self.comment = (editor_name, score, comment)\n\n    def __str__(self):\n        return f'{self.editor_name}: {self.score} – {self.comment}'\nprint(str(EditorReview(name, score, comment)))",
    [tuple(reviews[0]),('Lin',1,'More detail needed.')], kind='program', literal_output=False)
add('Q1.3–4','组装文章和评审','Assemble the article and reviews',
    '结合 NewsArticle 与 EditorReview。每条记录是 [姓名, 分数, 评语]。将评审加到文章，返回 [可否发布, 未舍入平均分, 按顺序排列的评审字符串列表]。门槛为 3，评审格式为 “姓名: 分数 – 评语”。',
    'Combine NewsArticle and EditorReview. Each record contains name, score, and comment. Return [can publish, unrounded mean, ordered review strings]. The threshold is 3. Use “Name: score – comment”.',
    'title, author, records',
    "class EditorReview:\n\n    def __init__(self, name, score, comment):\n        self.name, self.score, self.comment = (name, score, comment)\n\n    def __str__(self):\n        return f'{self.name}: {self.score} – {self.comment}'\n\nclass NewsArticle:\n\n    def __init__(self, title, author):\n        self.news_title, self.news_author = (title, author)\n        self.editor_reviews = []\n\n    def add_review(self, review):\n        self.editor_reviews.append(review)\n\n    def evaluate_publication(self):\n        avg = sum((r.score for r in self.editor_reviews)) / len(self.editor_reviews)\n        return (avg >= 3, avg)\narticle = NewsArticle(title, author)\nfor row in records:\n    article.add_review(EditorReview(*row))\nready, avg = article.evaluate_publication()\nprint([ready, avg, [str(r) for r in article.editor_reviews]])",
    [('Labeling AI-Generated Content','John Doe',reviews),('Test','Lee',[['A',1,'Revise'],['B',2,'Add a source'],['C',2,'Expand']])], kind='program')

RATINGS = [[4,3,5,2,4,3,5,3,2,4],[3,4,3,2,4,5,3,2,4,3],[5,4,4,5,3,4,5,3,5,5],[2,3,4,3,5,4,4,2,3,4],[4,5,5,4,4,3,4,3,4,5]]
rating_cases = [(RATINGS,), ([[1,2,1],[3,2,3]],), ([[5,0,0,5]],)]
add('Q2.1','标注评分二维数组','Build the rating matrix',
    '把 ratings 转为二维 NumPy 数组。返回 [标注员数, 图文对数]。',
    'Convert ratings to a two-dimensional NumPy array. Return [annotator count, image-prompt pair count].',
    'ratings','import numpy as np\nprint(list(np.array(ratings).shape))',rating_cases, kind='program')
add('Q2.2','找列均值最高和最低的图文对','Find the highest and lowest column means',
    '返回 [最高组, 最低组]，每组为 [[从 1 开始的列号, 展示为一位小数的均值], ...]。用未舍入均值比较，包含所有并列，按列序返回。',
    'Return [highest group, lowest group]. Each group lists [one-based column index, mean rounded to one decimal]. Compare unrounded means, include ties, and preserve column order.',
    'ratings','import numpy as np\nmeans = np.array(ratings).mean(axis=0)\nprint([[[i + 1, round(float(m), 1)] for i, m in enumerate(means) if m == boundary] for boundary in (means.max(), means.min())])',rating_cases, kind='program')
add('Q2.3','按列均值转换评分','Convert ratings using column means',
    '新矩阵中，大于等于本列均值的值改成 100，其余改成 0。返回二维列表，不修改输入。',
    'Return a new nested list. Replace ratings at or above their column mean with 100 and the rest with 0. Leave the input intact.',
    'ratings','import numpy as np\na = np.array(ratings)\nprint(np.where(a >= a.mean(axis=0), 100, 0).tolist())',rating_cases, kind='program')
add('Q2.4','找每位标注员的众数','Find each annotator’s modes',
    '每行是一位标注员。返回每行出现频率最高的所有评分，行内升序。外层列表保持行顺序。',
    'Each row represents an annotator. Return all their most frequent ratings in ascending order, keeping the input row order.',
    'ratings','import numpy as np\nresult = []\nfor row in ratings:\n    unique, counts = np.unique(row, return_counts=True)\n    result.append(unique[counts == counts.max()].tolist())\nprint(result)',rating_cases, kind='program')

add('Q3.1','读取城市 AQI','Load the city AQI data',
    '文件为带表头的逗号分隔文本，首列是城市，后 12 列是 Jan–Dec。返回 [城市名列表, AQI 二维数值列表]。',
    'Read the comma-separated file with a header. The first column is the city and the other 12 are January through December. Return [city names, nested AQI values].',
    'path',"import numpy as np\nnames = np.loadtxt(path, delimiter=',', skiprows=1, usecols=0, dtype=str, ndmin=1).tolist()\na = np.loadtxt(path, delimiter=',', skiprows=1, usecols=range(1, 13), ndmin=2)\nprint([names, a.tolist()])",aqi_cases,files=AQI, kind='program')
add('Q3.2','夏季始终低于 50 的城市','Find cities below 50 throughout summer',
    '返回 6、7、8 月 AQI 均严格低于 50 的城市名列表，保持文件顺序。',
    'Return the cities whose AQI was strictly below 50 in each of June, July, and August, in file order.',
    'path',"import numpy as np\nnames = np.loadtxt(path, delimiter=',', skiprows=1, usecols=0, dtype=str, ndmin=1).tolist()\na = np.loadtxt(path, delimiter=',', skiprows=1, usecols=range(1, 13), ndmin=2)\nprint([name for name, good in zip(names, (a[:, 5:8] < 50).all(axis=1)) if good])",aqi_cases,files=AQI, kind='program')
add('Q3.3','上半年与下半年 AQI 对比','Compare first- and second-half AQI',
    '差值定义为下半年均值减上半年均值。返回 [各城市差值列表, 改善城市名列表]，差值保留两位，改善要求原始差值小于 0。保持文件顺序。',
    'Define the difference as second-half mean minus first-half mean. Return [differences rounded to two decimals, names of improving cities]. Improvement requires a negative unrounded difference. Keep file order.',
    'path',"import numpy as np\nnames = np.loadtxt(path, delimiter=',', skiprows=1, usecols=0, dtype=str, ndmin=1).tolist()\na = np.loadtxt(path, delimiter=',', skiprows=1, usecols=range(1, 13), ndmin=2)\ndelta = a[:, 6:].mean(axis=1) - a[:, :6].mean(axis=1)\nprint([delta.round(2).tolist(), [name for name, d in zip(names, delta) if d < 0]])",aqi_cases,files=AQI, kind='program')
add('Q3.4','年均 AQI、类别和最低城市','Annual AQI, categories, and lowest cities',
    '返回 [每城 [城市, 年均值保留两位, 类别] 的列表, 年均值最低的城市列表]，保持文件顺序，并列全取。按未舍入均值分箱：小于 50 为 Good，50 至 100 为 Moderate，大于 100 至 150 为 Unhealthy for Sensitive Groups，其余为 Unhealthy。',
    'Return [rows of city, annual average rounded to two decimals, and category; names of all cities tied for the lowest average]. Keep file order. Use unrounded values: under 50 Good, up to 100 Moderate, up to 150 Unhealthy for Sensitive Groups, and higher Unhealthy.',
    'path','import numpy as np\nnames = np.loadtxt(path, delimiter=",", skiprows=1, usecols=0, dtype=str, ndmin=1).tolist()\na = np.loadtxt(path, delimiter=",", skiprows=1, usecols=range(1, 13), ndmin=2)\naverages = a.mean(axis=1)\nrows = []\nfor name, value in zip(names, averages):\n    if value < 50:\n        category = "Good"\n    elif value <= 100:\n        category = "Moderate"\n    elif value <= 150:\n        category = "Unhealthy for Sensitive Groups"\n    else:\n        category = "Unhealthy"\n    rows.append([name, round(float(value), 2), category])\nlowest = [name for name, value in zip(names, averages) if value == averages.min()]\nprint([rows, lowest])',aqi_cases,files=AQI, kind='program')

add('Q4.1','查看前十行','Inspect the first ten rows',
    '读取 Pokenom CSV。原题要求显示前十行。本小题返回这十行的 TrainerID 列表，少于十行则全取。',
    'Read the Pokenom CSV. For the first-ten-rows task, return the TrainerID values from up to ten rows.',
    'path',"import pandas as pd\ndf = pd.read_csv(path)\nprint(df.head(10)['TrainerID'].tolist())",game_cases,files=POKENOM, kind='program')
add('Q4.2','Battles 描述统计','Describe Battles',
    '用 pandas describe() 计算 Battles 描述统计。按 count、mean、std、min、25%、50%、75%、max 返回列表，保留四位小数。标准差采用样本口径。',
    'Use pandas describe() on Battles. Return count, mean, sample standard deviation, min, 25%, 50%, 75%, and max in that order, rounded to four decimals.',
    'path',"import pandas as pd\ndf = pd.read_csv(path)\nprint(df['Battles'].describe().round(4).tolist())",game_cases,files=POKENOM, kind='program')
add('Q4.3','补齐最后对战日期','Fill missing battle dates',
    '统计 LastBattleDate 缺失数，将缺失填为 Inactive。返回 [缺失数, 填补后的前十项日期列表]。',
    'Count missing LastBattleDate entries and replace them with Inactive. Return [missing count, first ten filled dates].',
    'path',"import pandas as pd\ndf = pd.read_csv(path)\ndates = df['LastBattleDate']\nprint([int(dates.isna().sum()), dates.fillna('Inactive').head(10).tolist()])",game_cases,files=POKENOM, kind='program')
add('Q4.4','去除异常金币记录','Remove records with invalid coin totals',
    '去掉 Coins 恰好等于 99999 的行。返回 [剔除行数, 剩余行数]。',
    'Remove rows whose Coins exactly equals 99999. Return [rows removed, rows remaining].',
    'path',"import pandas as pd\ndf = pd.read_csv(path)\nkept = df['Coins'].ne(99999)\nprint([len(df) - int(kept.sum()), int(kept.sum())])",game_cases,files=POKENOM, kind='program')
add('Q4.5','计算 WinRate','Calculate WinRate',
    '先剔除 Coins 等于 99999 的行。添加胜率 Wins / Battles，Battles 为 0 时胜率为 0。返回前十条 [TrainerID, 胜率保留四位]，保持顺序。',
    'Exclude rows whose Coins equals 99999. Compute Wins / Battles, using zero for zero battles. Return up to ten [TrainerID, win rate rounded to four decimals] rows in file order.',
    'path',"import pandas as pd\ndf = pd.read_csv(path)\ndf = df.loc[df['Coins'] != 99999].copy()\ndf['LastBattleDate'] = df['LastBattleDate'].fillna('Inactive')\nrates = (df['Wins'] / df['Battles'].where(df['Battles'].ne(0))).fillna(0).round(4)\nprint([[int(i), r] for i, r in list(zip(df['TrainerID'], rates))[:10]])",game_cases,files=POKENOM, kind='program')
add('Q4.6','统计前五地区与柱形图','Top five regions and bar chart',
    '排除 Coins 等于 99999 的记录。返回最多 5 个地区的 [地区名, 人数]，按人数降序，并列按名称升序。提交判题核对计数。另可在代码中把柱形图保存为 chart.png，点击运行查看图形。',
    'Exclude records with Coins equal to 99999. Return up to five [region, count] rows sorted by descending count and ascending name for ties. Grading checks the counts. To preview your bar chart, save it as chart.png and click Run.',
    'path',"import pandas as pd\ndf = pd.read_csv(path)\ndf = df.loc[df['Coins'] != 99999].copy()\ndf['LastBattleDate'] = df['LastBattleDate'].fillna('Inactive')\nimport matplotlib.pyplot as plt\ncounts = sorted(df['Region'].value_counts().items(), key=lambda row: (-row[1], row[0]))[:5]\nplt.bar([r for r, _ in counts], [n for _, n in counts])\nplt.xticks(rotation=25)\nplt.tight_layout()\nplt.savefig('chart.png')\nplt.close()\nprint([[region, int(n)] for region, n in counts])",game_cases,files=POKENOM, kind='program')
add('Q4.7','按训练员编号分配礼物','Assign gifts by trainer ID',
    '传入训练员编号列表。编号同时被 6 和 8 整除得 Pikacu，仅被 8 整除得 Droganite，仅被 6 整除得 Lucoria，其他得字符串 None。返回礼物列表。',
    'Return a gift for each trainer ID. A multiple of both 6 and 8 gets Pikacu, only 8 gets Droganite, only 6 gets Lucoria, and all others get the string None.',
    'ids','gifts = []\nfor trainer_id in ids:\n    if trainer_id % 6 == 0 and trainer_id % 8 == 0:\n        gifts.append("Pikacu")\n    elif trainer_id % 8 == 0:\n        gifts.append("Droganite")\n    elif trainer_id % 6 == 0:\n        gifts.append("Lucoria")\n    else:\n        gifts.append("None")\nprint(gifts)',[([24,8,6,5,48],),([1,32,18],)], kind='program')
add('Q4.8','礼物类别映射','Map gift labels to numbers',
    '把指定礼物名映射为数字：Pikacu=1，Droganite=2，Lucoria=3，None=0。返回按输入顺序的数字列表。',
    'Map gift labels to numbers: Pikacu=1, Droganite=2, Lucoria=3, None=0. Return a list in input order.',
    'gifts',"mapping = {'Pikacu': 1, 'Droganite': 2, 'Lucoria': 3, 'None': 0}\nprint([mapping[g] for g in gifts])",[(['Pikacu','Droganite','Lucoria','None'],),([],)], kind='program')
add('Q4.9','筛选获得 Pikacu 的训练员','Filter trainers who received Pikacu',
    '先剔除 Coins 等于 99999 的记录。返回获得 Pikacu 的 TrainerID 列表，保持文件顺序。这里的筛选保留命中的记录。',
    'Exclude rows with Coins equal to 99999. Return the TrainerID values for recipients of Pikacu in file order.',
    'path',"import pandas as pd\ndf = pd.read_csv(path)\ndf = df.loc[df['Coins'] != 99999].copy()\ndf['LastBattleDate'] = df['LastBattleDate'].fillna('Inactive')\nprint(df.loc[df['TrainerID'].mod(24).eq(0), 'TrainerID'].tolist())",game_cases,files=POKENOM, kind='program')
