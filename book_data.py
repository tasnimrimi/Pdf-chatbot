"""Coordinates and visual transcriptions checked against the supplied edition."""

# PDF page -> (table bottoms and column boundaries in PDF points). Tables are
# identified by caption. Boundaries split lines into cells before wrapping rows.
TABLES = {
    6: (155, (94, 150, 206, 269, 382)),
    7: (221, (144, 233, 318)),
    13: (661, (163, 243, 323)),
    18: (440, (172, 270, 345)),
    22: (565, (184, 307)),
    25: (603, ()),
    26: (323, (121, 284)),
    28: (184, (140, 211, 294)),
    30: (236, (161, 315)),
    31: (545, (167, 301)),
    35: (382, (164, 309)),
    36: (561, (167, 321)),
    40: (161, (150, 227)),
    46: (313, (155, 255, 347)),
    47: (430, (159, 220, 274, 331)),
}

CONFUSION_MATRIX = (
    "Actual class | Predicted Positive | Predicted Negative\n"
    "Positive | True positive (TP) | False negative (FN)\n"
    "Negative | False positive (FP) | True negative (TN)"
)

# Figure ID -> (top of drawing, caption lines, visual description).
FIGURES = {
    '1.5.1': (91, 2, 'Define problem → collect and clean data → engineer features → train model → evaluate on validation set → tune hyperparameters → final test set check → deploy and monitor. Tuning loops back to training. After deployment, a dashed new data arrow returns to collection and cleaning.'),
    '2.2.1': (148, 2, 'Left: three Gaussian densities compare mean and standard deviation. Blue has mean 0 and SD 1, orange has mean 0 and SD 2, and green has mean 2 and SD 0.7. The broader orange curve is lower and the narrower green curve is taller and shifted right. Right: the bivariate Gaussian has rho = 0.7; nested elliptical contours tilt uphill along a positive diagonal.'),
    '2.3.1': (215, 2, 'Both contour plots show a narrow valley and a star at the minimum. With learning rate 0.1 the path approaches the star smoothly. With rate 0.6 the path overshoots and zig-zags across the valley.'),
    '3.2.1': (48, 2, 'Thirty blue observations cluster around an increasing orange fitted line, y-hat = 1.91x + 3.43. Dotted vertical gaps from observations to line are residuals. Horizontal axis is feature x; vertical axis is target y.'),
    '3.3.1': (107, 2, 'Three panels use the same 15 noisy points. Degree 1 is a straight line and underfits. Degree 3 tracks the dashed underlying wave and is the good fit. Degree 12 follows individual points and oscillates sharply, overfitting.'),
    '3.4.1': (50, 1, 'Against increasing model complexity: blue squared bias falls, orange variance rises, dotted irreducible noise is flat, and red expected test error is U-shaped. The vertical marker indicates the interior minimum of test error.'),
    '4.1.1': (48, 2, 'Left: an increasing S-shaped sigmoid crosses 0.5 at z = 0, approaching zero on the left and one on the right. Right: the logistic class-1 probability field runs blue (low) to red (high). A black diagonal line is the decision boundary at probability 0.5.'),
    '5.2.1': (48, 1, 'Five columns are train/validation folds. In round n, fold n is the orange validation fold and the other four blue folds are for training. Every example is validation data once. The cross-validation score is the average of scores 1 through 5.'),
    '5.3.1': (48, 1, 'ROC plots false positive rate horizontally and true positive rate vertically. The orange k-NN curve (k = 15, AUC = 0.95) generally lies above the blue logistic regression curve (AUC = 0.86). Both lie above the dashed random-guess diagonal. k-NN has the larger area.'),
    '5.5.1': (450, 2, 'Training loss (blue) keeps decreasing, while validation loss (orange) bottoms out and then rises slightly. The dashed early-stop marker is around epoch 75. The growing gap is evidence of overfitting.'),
    '6.1.1': (493, 2, 'Three k-NN decision-region panels on interleaved crescents show k = 1, 15 and 75. k = 1 creates many jagged local patches and overfits, k = 15 traces the curved boundary more smoothly, and k = 75 oversmooths the boundary.'),
    '7.1.1': (411, 2, 'Loan approval starts with income above 40k. If yes, ask whether debt ratio is above 0.45: yes → Reject, no → Approve. If income is 40k or below, ask whether there is a guarantor: yes → Approve, no → Reject. Above is a strict comparison.'),
    '7.1.2': (201, 1, 'Entropy in bits, Gini multiplied by two, and misclassification are symmetric about class-1 proportion p = 0.5. All are zero at p = 0 or 1 and peak at 0.5. Entropy and scaled Gini peak at one; misclassification peaks at one half.'),
    '7.3.1': (48, 2, 'Left: linear SVM uses a straight maximum-margin hyperplane. The two dashed parallel lines are margin edges and the circled points are support vectors. Right: an RBF kernel creates a curved boundary that separates two interleaved crescents.'),
    '8.1.1': (48, 2, 'The diagram has 3 inputs, then 4 units in each of two hidden layers, then 2 outputs. Every unit connects to all units in the next layer: 12 + 16 + 8 = 36 weights and 4 + 4 + 2 = 10 biases, or 46 parameters total. Connections run left to right.'),
    '8.2.1': (438, 1, 'Sigmoid has range 0 to 1 and passes through 0.5 at zero. Tanh is centred at zero and approaches -1 and 1. ReLU is zero on the negative side and follows z on the positive side. Dashed leaky ReLU has a small positive slope for negative z.'),
    '9.1.1': (477, 2, 'Three panels show k-means after 1, 2 and 10 iterations. Crosses are centroids and colours denote three groups. They move from poor initial locations toward the actual groups; by iteration 10 they sit near cluster centres.'),
    '9.3.1': (254, 3, 'Left: PC1 points along the longest direction of the tilted correlated point cloud; PC2 is perpendicular. Right: bars show individual explained variance and the orange curve is cumulative. For the 8×8 digit images, roughly 20 of 64 components retain 90% of variance.'),
}

# Formula transcriptions and explicitly labeled derivations from the book.
FORMULAS = {
    11: [('2.2 Probability and Uncertainty', 'Bayes’ theorem (2.2.1): P(H|E) = P(E|H) × P(H) / P(E). With prevalence p, sensitivity s, and false positive rate f: P(disease|positive) = s*p / (s*p + f*(1-p)).')],
    13: [('2.3 Optimisation', 'Gradient descent (2.3.1): new weights = old weights - learning rate × gradient. Apply the rule to each component for vector weights.')],
    15: [('3.1 The Linear Model', 'Linear prediction (3.1.1): predicted value = intercept + weight × feature. With multiple features, sum each weight times its feature and add the intercept.'), ('3.2 Fitting by Least Squares', 'A residual is observed value minus predicted value. Mean squared error (MSE) is the average squared residual.')],
    16: [('3.2 Fitting by Least Squares', 'Worked house-price model: predicted price in thousands of dollars = 40 + 2.1 × area in square metres - 1.5 × age in years. Multiply by 1000 for dollars. Residual = actual price minus prediction, in matching units.')],
    18: [('3.5 Regularisation', 'Explanation derived from the ordinary least squares and ridge comparison in Table 3.5.1 and the ridge description on PDF page 17. With perfectly correlated features the design matrix has linearly dependent columns. Changing individual coefficients can give exactly the same fitted predictions and squared error, so ordinary least squares cannot uniquely identify those coefficients. For example, with identical columns only their coefficient sum affects the prediction. With nearly correlated features, small changes in the data can cause large changes in the individual weights. Ridge adds a positive penalty proportional to the sum of squared weights and favors the smaller-norm solution, preventing large offsetting coefficients. With positive regularisation on the feature weights, it makes the coefficient solution unique and more stable even when the unpenalized least-squares system is singular.', ('3.5 Regularisation', 17, 'text')),
         ('3.6 Measuring Regression Quality', 'RMSE is the square root of mean squared error. MAE is the mean absolute residual.')],
    20: [('4.1 Logistic Regression', 'Sigmoid (4.1.1): sigmoid(z) = 1/(1+exp(-z)). Odds = p/(1-p). Log-odds are the natural logarithm of the odds.'),
         ('4.1 Logistic Regression', 'Derivation from the cost-dependent decision threshold discussion on this page. False positive and false negative are defined in section 5.3, PDF page 25. Let p be the calibrated probability of the positive class, C_FP the cost of a false positive, and C_FN the cost of a false negative. Assume fixed positive error costs and zero cost for correct predictions. Predicting positive has expected cost (1-p)*C_FP; predicting negative has expected cost p*C_FN. Predict positive when (1-p)*C_FP <= p*C_FN, equivalently C_FP <= p*(C_FP+C_FN), so the decision threshold is C_FP/(C_FP+C_FN). At a tie either prediction has the same expected cost. Equal costs produce 0.5. If false negatives cost more than false positives (C_FN > C_FP), the threshold is below 0.5.')],
    21: [('4.2 Training a Classifier', 'In the credit model, a one-unit increase multiplies the odds by exp(weight). Late payments have weight 0.4 and years with current employer have weight -0.7.'),
         ('4.2 Training a Classifier', 'Derivation of the logistic-regression gradient for one binary example, from cross-entropy on this page and the sigmoid in section 4.1, PDF page 20. Let x be the feature vector, w the weights, b the bias, y be 0 or 1, z = w^T*x + b, and p = sigmoid(z). In the unregularized case the negative log likelihood is L = -y*log(p) - (1-y)*log(1-p). Its derivative with respect to p is dL/dp = -y/p + (1-y)/(1-p) = (p-y)/(p*(1-p)). Differentiating the sigmoid gives dp/dz = p*(1-p). The two factors of p*(1-p) cancel in the chain rule, so dL/dz = p-y. The linear score derivatives are grad_w(z) = x and dz/db = 1. The final weight gradient is grad_w(L) = (p-y)*x, and the bias derivative is dL/db = p-y.', ('4.1 Logistic Regression', 20, 'formula')),
         ('4.3 More Than Two Classes', 'Softmax: exponentiate each class score and divide by the sum of exponentials of all scores.')],
    26: [('5.3 Measuring Classification Performance', 'Accuracy=(TP+TN)/(TP+TN+FP+FN); precision=TP/(TP+FP); recall=TP/(TP+FN); specificity=TN/(TN+FP); F1=2*precision*recall/(precision+recall). Convert a ratio to percent by multiplying by 100.'),
         ('5.3 Measuring Classification Performance', 'AUC counterexample derived from the ranking explanation on this page. The book states a range of 0.5 to 1, identifies 0.5 as random guessing, and explains AUC as the probability that a random positive scores above a random negative. If all positives score lower than all negatives, with no ties, that probability is zero. So a ROC AUC below 0.5 is possible and indicates worse-than-random ranking. The counterexample is derived from the book\'s ranking explanation and is not explicitly stated in its range description.')],
    30: [('6.1 k-Nearest Neighbours', 'Euclidean distance is the square root of the sum of squared differences. Manhattan distance is the sum of absolute differences. Hamming distance counts differing positions.')],
    34: [('7.1 Decision Trees', 'Information gain = parent impurity - size-weighted average child impurity.'),
         ('7.2 Ensemble Methods', 'Derivation from the bootstrap sample definition on this page: n independent uniform draws with replacement are made from n original examples. For any fixed example, one draw misses it with probability 1 - 1/n. The probability it is omitted on all n draws is (1 - 1/n)^n. This is also the expected fraction of original examples omitted (out of bag). In the large-n limit it approaches exp(-1), so the expected percentage omitted is exp(-1)*100, approximately 36.8%.')],
}
