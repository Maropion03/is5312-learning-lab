"""Bilingual Week 12 lessons and exercises."""
from assignment_materials import DOWNLOADS
from curriculum import F, T
from lesson_notes import N

ENGLISH = {}


def bilingual(zh, en):
    ENGLISH[zh] = en
    return zh


def task(prompt, english, *args, **kwargs):
    return F(bilingual(prompt, english), *args, **kwargs)


def lesson(index, titles, concepts, code, before, after, steps, mistakes, questions, reasons, practice, exam):
    title = bilingual(*titles)
    concept = bilingual(*concepts)
    T(12, title, concept, code, code.splitlines()[-1] + '\nprint("check")', practice, exam)
    N(f'w12-{index}', title, concept,
      [(lines, bilingual(zh, en)) for lines, zh, en in steps],
      bilingual(*mistakes), (before, after), bilingual(*questions), bilingual(*reasons))


bilingual('数据预处理、决策树、逻辑回归、分类评估与线性回归',
          'Preprocessing, decision trees, logistic regression, classification metrics, and linear regression')
bilingual('电影评分题数据', 'Movie ratings dataset')
bilingual('原作业引用 movie.csv，当前网页练习提供小型示例数据。',
          'The handout references movie.csv. This exercise provides a small sample dataset.')

HR_SAMPLE = ('Age,Attrition,Department,MonthlyIncome,DistanceFromHome,OverTime\n'
             '22,Yes,Sales,3000,12,Yes\n24,Yes,Sales,3200,10,Yes\n31,No,Research,5000,3,No\n'
             '35,No,Research,5600,2,No\n39,No,Sales,6100,5,No\n41,Yes,Research,6300,15,Yes\n'
             '45,No,Sales,7100,2,No\n49,No,Research,8000,4,No\n'
             '50,Yes,Sales,8100,14,Yes\n55,No,Research,9300,1,No\n')
HOUSING_SAMPLE = ('median_income,total_rooms,total_bedrooms,median_house_value\n'
                  '1,100,20,70000\n2,140,28,95000\n3,200,,120000\n4,240,42,145000\n'
                  '5,300,50,170000\n6,330,62,195000\n7,380,74,220000\n8,440,85,252000\n')


def local_file(name, fallback):
    original = DOWNLOADS.get(f'12/{name}')
    return original.read_text(encoding='utf-8-sig') if original else fallback


LESSON_FILES = {
    'w12-1': {'HR_Analytics.csv': local_file('HR_Analytics.csv', HR_SAMPLE)},
    'w12-3': {'HR_Analytics.csv': local_file('HR_Analytics.csv', HR_SAMPLE)},
    'w12-6': {'housing.csv': local_file('housing.csv', HOUSING_SAMPLE)},
}

lesson(1, ('识别特征与标签', 'Identify features and labels'),
       ('X 是特征，y 是要预测的标签。员工流失示例用 Attrition 作标签。', 'X contains the features and y is the target. Attrition is the target in the HR example.'),
       'import pandas as pd\ndf = pd.read_csv("HR_Analytics.csv")\ny = df["Attrition"]\nX = df[["Age", "MonthlyIncome"]]\nprint(len(X), X.shape[1], sorted(y.unique()))',
       '["Age", "MonthlyIncome"]', '["Age"]',
       [('1–2','读取课程数据。','Read the course dataset.'),('3–4','单独取出流失标签与两列数值特征。','Select the target and two numeric features separately.'),('5','显示行数、特征数和标签取值。','Show row count, feature count, and label values.')],
       ('把 Attrition 放进 X 会泄漏答案。','Putting Attrition in X leaks the target.'),
       ('去掉一列特征，观察哪些输出会变。','Remove one feature and see which values change.'),
       ('行数和标签集合不变，特征数会从 2 变到 1。','Only the number of features changes, from two to one.'),
       task('从字典中取出指定特征，按 features 的顺序返回值。','Return values from the dictionary in the order specified by features.',
            'record, features','print([record[name] for name in features])',[({'age':21,'pay':6},['pay','age']),({'x':1},[])], kind='program'),
       task('每条记录是 [年龄, 月收入, 流失标签]。返回 [X, y]。','Each row contains age, income, and an attrition label. Return [X, y].',
            'rows','print([[row[:2] for row in rows], [row[2] for row in rows]])',[([[21,3000,'No'],[30,4000,'Yes']],),([],)], kind='program'))

lesson(2, ('分类编码与缺失值', 'Categorical encoding and missing values'),
       ('无序分类特征可做独热编码，数值缺失可用训练数据的中位数填补。', 'Use one-hot encoding for nominal features and the training median to fill missing numeric values.'),
       'import pandas as pd\nfrom sklearn.preprocessing import OneHotEncoder\ndf = pd.DataFrame({"color": ["red", "blue", "red"], "age": [20, None, 40]})\nencoded = OneHotEncoder(sparse_output=False).fit_transform(df[["color"]])\nprint(encoded.astype(int).tolist(), df["age"].fillna(df["age"].median()).tolist())',
       '[20, None, 40]', '[10, None, 40]',
       [('1–3','准备颜色与含缺失的年龄。','Prepare colors and an age column with a missing value.'),('4','编码器为每种颜色生成一列。','The encoder creates a column for each color.'),('5','按年龄列的中位数填补缺失并输出。','Fill the missing age with the median and print the results.')],
       ('推理时用已拟合的编码器 transform，让输入列和训练时一致。','Use the fitted encoder to transform new data so its columns align with training.'),
       ('把第一人的年龄改为 10，重新计算中位数。','Set the first age to 10 and recompute the median.'),
       ('两个有效年龄 10 和 40 的中位数是 25。','The median of the two valid ages, 10 and 40, is 25.'),
       task('给定一列数字，None 表示缺失，且至少有一个有效值。用中位数填补并返回列表。','Fill None entries with the median of the available numbers. Return a list. At least one value is valid.',
            'values','import pandas as pd\ns = pd.Series(values, dtype=float)\nprint(s.fillna(s.median()).tolist())', [([20,None,40],),([None,5,5],)], kind='program'),
       task('将 No 编码为 0、Yes 编码为 1，保持输入顺序。','Encode No as 0 and Yes as 1 in input order.',
            'labels',"print([int(label == 'Yes') for label in labels])",[(['No','Yes','No'],),([],),(['Yes'],)], kind='program'))

lesson(3, ('划分数据并训练决策树', 'Split the data and train a decision tree'),
       ('训练集拟合模型，测试集留作验收。决策树的 max_depth 控制树的深度。', 'Fit on the training set and evaluate on the held-out test set. max_depth limits tree depth.'),
       'import pandas as pd\nfrom sklearn.model_selection import train_test_split\nfrom sklearn.tree import DecisionTreeClassifier\ndf = pd.read_csv("HR_Analytics.csv")\nX = df[["Age", "MonthlyIncome", "DistanceFromHome"]]\ny = df["Attrition"]\nX_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, stratify=y, random_state=7)\nmodel = DecisionTreeClassifier(max_depth=2, random_state=7).fit(X_train, y_train)\nprint(len(X_test), model.get_params()["max_depth"])',
       'max_depth=2', 'max_depth=1',
       [('1–6','读取三项数字特征和流失标签。','Read three numeric features and the attrition target.'),('7','按标签分层，固定种子划分。','Use a stratified split with a fixed seed.'),('8–9','拟合决策树，显示测试规模和深度参数。','Fit the tree and report test-set size and depth setting.')],
       ('用测试集拟合会让测试结果失去独立性。','Fitting on the test set compromises evaluation.'),
       ('把最大深度改为 1，测试集大小会变吗？','Set max_depth to one. Does the test set size change?'),
       ('只改变模型约束，测试划分仍相同。','Only the model constraint changes. The split stays the same.'),
       task('给定一维训练特征 x、类别 y 和待预测输入。训练深度为 1 的决策树，随机种子 7，返回预测类别列表。','Fit a decision tree with depth one and seed 7 to the one-dimensional x and class labels y. Return a list of predictions.',
            'x, y, values','from sklearn.tree import DecisionTreeClassifier\nmodel = DecisionTreeClassifier(max_depth=1, random_state=7)\nprint(model.fit([[v] for v in x], y).predict([[v] for v in values]).tolist())',
            [([1,2,8,9],[0,0,1,1],[2,9]),([10,20,30,40],['N','N','Y','Y'],[11,39])], kind='program'),
       task('给定样本数 n 与测试记录索引，返回其余训练索引，按升序排列。','Given n samples and the test indices, return the remaining training indices in ascending order.',
            'n, test','print([i for i in range(n) if i not in set(test)])',[(5,[1,3]),(3,[]),(1,[0])], kind='program'))

lesson(4, ('逻辑回归与分类阈值', 'Logistic regression and classification thresholds'),
       ('逻辑回归给出类别概率。阈值决定哪些概率转成正类。', 'Logistic regression estimates class probabilities. The threshold converts positive-class probabilities into labels.'),
       'from sklearn.linear_model import LogisticRegression\nX = [[1], [2], [4], [5]]\ny = [0, 0, 1, 1]\nmodel = LogisticRegression().fit(X, y)\nprobabilities = model.predict_proba([[1], [5]])[:, 1]\nprint((probabilities >= 0.5).astype(int).tolist())',
       '>= 0.5', '>= 0.99',
       [('1–4','拟合二分类逻辑回归。','Fit a binary logistic regression.'),('5','取两个样本的类别 1 概率。','Extract class 1 probabilities for two samples.'),('6','按阈值转换为整数标签。','Convert probabilities to integer labels using the threshold.')],
       ('多分类场景要用 classes_ 核对概率列所对应的标签。','Check classes_ to identify which probability column belongs to each class.'),
       ('把阈值提高到 0.99，预测会如何变化？','Raise the threshold to 0.99 and check the predictions.'),
       ('本例两个样本都达不到新阈值。','Neither sample reaches the new threshold.'),
       task('给定正类概率列表，返回 0/1 标签，等于阈值时记为 1。','Convert positive-class probabilities to 0/1 labels. A probability equal to the threshold becomes 1.',
            'probabilities, cutoff','print([int(p >= cutoff) for p in probabilities])',[([.1,.5,.8],.5),([1,0],1),([],.3)], kind='program'),
       task('给定 [[负类概率, 正类概率], ...]，返回每行的正类概率。','Given rows [negative-class probability, positive-class probability], return the positive probability in each row.',
            'rows','print([row[1] for row in rows])',[([[.9,.1],[.2,.8]],),([],)], kind='program'))

lesson(5, ('混淆矩阵、F1 与 ROC', 'Confusion matrix, F1, and ROC'),
       ('混淆矩阵行是真值，列是预测。Recall 衡量实际正类找回多少。ROC 用概率扫描阈值。', 'The confusion matrix uses actual classes as rows and predictions as columns. Recall measures how many actual positives were found. ROC varies the threshold over scores.'),
       'import matplotlib.pyplot as plt\nfrom sklearn.metrics import confusion_matrix, ConfusionMatrixDisplay, recall_score\ny = [0, 0, 1, 1]\npred = [0, 1, 0, 1]\ncm = confusion_matrix(y, pred, labels=[0, 1])\nConfusionMatrixDisplay(cm).plot()\nplt.savefig("chart.png")\nplt.close()\nprint(cm.tolist(), recall_score(y, pred))',
       'pred = [0, 1, 0, 1]', 'pred = [0, 0, 1, 1]',
       [('1–4','准备真实标签与预测标签。','Prepare actual and predicted labels.'),('5–8','计算并绘制混淆矩阵。','Compute and plot the confusion matrix.'),('9','输出矩阵与召回率。','Print the confusion matrix and recall.')],
       ('准确率可能掩盖少数类漏检。ROC 的输入应是概率或决策分数。','Accuracy can hide missed minority-class examples. Use probabilities or decision scores for ROC.'),
       ('如果预测全部正确，混淆矩阵的非对角线会怎样？','If all predictions are correct, what happens off the diagonal?'),
       ('两种错误计数都变成 0，召回率为 1。','Both error counts become zero and recall becomes one.'),
       task('给定二元真值与预测，返回混淆矩阵 [[TN, FP],[FN, TP]]。','Return the binary confusion matrix [[TN, FP], [FN, TP]].',
            'actual, predicted','from sklearn.metrics import confusion_matrix\nprint(confusion_matrix(actual, predicted, labels=[0, 1]).tolist())',[([0,0,1,1],[0,1,0,1]),([0,0],[0,0])], kind='program'),
       task('给定 TP、FP、FN，返回 [精确率, 召回率, F1]，保留四位。分母为 0 的项返回 0。','Given TP, FP, and FN, return [precision, recall, F1], rounded to four decimal places. Use zero when a denominator is zero.',
            'tp, fp, fn','print([round(tp / (tp + fp), 4) if tp + fp else 0, round(tp / (tp + fn), 4) if tp + fn else 0, round(2 * tp / (2 * tp + fp + fn), 4) if 2 * tp + fp + fn else 0])',[(2,1,3),(0,0,0),(3,0,0)], kind='program'))

lesson(6, ('线性回归与误差', 'Linear regression and prediction error'),
       ('线性回归预测连续值。MSE 平均平方误差，RMSE 开平方回到目标单位，R² 可与均值基线比较。', 'Linear regression predicts a continuous target. MSE averages squared errors. RMSE restores target units. R² compares against a mean baseline.'),
       'import pandas as pd\nfrom sklearn.linear_model import LinearRegression\nfrom sklearn.metrics import mean_squared_error\nfrom sklearn.model_selection import train_test_split\ndf = pd.read_csv("housing.csv")\nX, y = df[["median_income"]], df["median_house_value"]\nX_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.25, random_state=7)\nmodel = LinearRegression().fit(X_train, y_train)\nerror = mean_squared_error(y_test, model.predict(X_test))\nprint(round(error ** 0.5, 2))',
       'error ** 0.5', 'error',
       [('1–6','用收入预测房价。','Use income to predict house value.'),('7–8','划分后用训练集拟合。','Split the data and fit on the training set.'),('9–10','在测试集上计算 MSE，再开平方。','Compute test MSE and take its square root.')],
       ('RMSE 与房价单位相同，MSE 的单位是房价单位的平方。','RMSE has the units of house prices. MSE has squared units.'),
       ('只输出 MSE 时，数字与单位如何变化？','Print MSE instead. How do the scale and units change?'),
       ('数值变成 RMSE 的平方，单位也平方。','Both the magnitude and the units are squared.'),
       task('给定等长非空的实际值和预测值，返回 [MSE, RMSE]，均保留四位。','Given nonempty lists of actual and predicted values of equal length, return [MSE, RMSE] rounded to four places.',
            'actual, predicted','from sklearn.metrics import mean_squared_error\nmse = mean_squared_error(actual, predicted)\nprint([round(float(mse), 4), round(float(mse) ** 0.5, 4)])',[([1,4],[2,2]),([3],[3])], kind='program'),
       task('用一维 x 与 y 拟合线性回归，预测 values，返回四位小数的列表。','Fit linear regression to one-dimensional x and y, then predict values and round each result to four places.',
            'x, y, values','from sklearn.linear_model import LinearRegression\nmodel = LinearRegression().fit([[v] for v in x], y)\nprint(model.predict([[v] for v in values]).round(4).tolist())',[([1,2,3],[3,5,7],[0,4]),([0,1,2],[4,4,4],[8])], kind='program'))
