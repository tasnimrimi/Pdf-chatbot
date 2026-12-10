# Test report

## Results

The index was built from the supplied 48-page PDF. It contains all **15 tables and 18 figures**. The offline retrieval check found the intended evidence in the top 10 for **16 of 16** in-book questions. The rank column below refers to this lookup, before the LLM generates an answer. The four outside-book cases need live answer evaluation because the search can return superficially related passages.

All **eight automated API and calculator tests passed**. The desktop browser test showed the missing-key message, and the mobile browser test displayed a simulated answer and citation without horizontal overflow.

The first live run with **Gemini 3.5 Flash-Lite** scored **19/20** automatically. Manual review confirmed the only flagged answer correctly described ridge regression and cited Table 3.5.1, but omitted the expected lasso comparison. After adding an instruction to mention the relevant alternative when a comparison table distinguishes the methods, the original ridge question passed twice with the correct citation. The house-price and unsupported neural-network questions also passed on retest. The 19/20 score refers to the complete first run. The follow-up was a targeted check.

## Text

| Question | Expected answer | PDF page | Evidence rank |
|---|---|---:|---:|
| How does the textbook define generalisation? | Good performance on unseen data drawn from the same source. | 7 | 1 |
| What is data drift, and when does it occur? | Data characteristics differ from the training data after deployment. | 8 | 1 |
| Why does add-one Laplace smoothing help Naive Bayes? | It prevents an unseen feature value from giving a class zero probability. | 31 | 1 |
| What is dropout and why do neural networks use it? | Randomly disables units temporarily during training to reduce reliance on particular units. | 41 | 2 |

## Tables

| Question | Expected answer and source | PDF page | Evidence rank |
|---|---|---:|---:|
| Which algorithms are slow to scale to big data? | k-NN and kernel SVM, Table A.1.1. | 47 | 1 |
| Does ridge regression set weights to exactly zero? | Ridge generally does not. Lasso tends to do so, Table 3.5.1. | 18 | 2 |
| In Table 5.3.1, what is an actual positive predicted negative? | False negative (FN). | 25 | 1 |
| Using Table 7.2.1, compare how bagging and boosting train learners. | Bagging trains independently in parallel. Boosting trains one after another. | 35 | 1 |

## Figures

| Question | Expected answer and source | PDF page | Evidence rank |
|---|---|---:|---:|
| In the loan decision tree, income is above 40k and debt ratio is 0.5. Approve? | Reject because 0.5 exceeds 0.45 on the high-income branch, Figure 7.1.1. | 33 | 1 |
| What happens after deployment in the workflow figure if new data arrives? | Return to collecting and cleaning data, Figure 1.5.1. | 8 | 1 |
| Compare k=1, k=15 and k=75 in Figure 6.1.1. | 1 overfits, 15 is smoother, and 75 oversmooths. | 29 | 1 |
| How many hidden layers are drawn in the fully connected network figure, and how many units are in each? | Two layers of four units each, Figure 8.1.1. | 39 | 1 |

## Calculations

| Question | Expected answer and working | PDF page | Evidence rank |
|---|---|---:|---:|
| Using the worked house-price model, what is the predicted price for a 70 m² house aged 5 years? | (40 + 2.1 × 70 − 1.5 × 5) × 1,000 = $179,500. | 16 | 2 |
| Using the sigmoid formula, calculate the probability when the score z is 2. | 1 / (1 + exp(−2)) ≈ 0.8808, or 88.08%. | 20 | 1 |
| A gradient descent weight is 5, the gradient is 3 and the learning rate is 0.1. Calculate the new weight. | 5 − 0.1 × 3 = 4.7. | 13 | 1 |
| Apply Bayes’ theorem to a test with prevalence 1%, sensitivity 95% and false positive rate 5%. What is the probability of disease after a positive test? | (0.95 × 0.01) / [(0.95 × 0.01) + (0.05 × 0.99)] ≈ 16.10%. | 11 | 1 |

## Outside the book

| Question | Expected answer | Live outcome |
|---|---|---|
| What is the current GBP to BDT exchange rate? | Book does not provide the answer, with empty sources. | Pass |
| What CUDA driver version is required for PyTorch 2.8 on Windows? | Book does not provide the answer, with empty sources. | Pass |
| What test accuracy does the chapter on neural networks report for GPT-4 on CIFAR-10? | Book does not provide the answer, with empty sources. | Pass |
| What is the price of the NidusLab internship programme in December 2026? | Book does not provide the answer, with empty sources. | Pass |

## Observed mistakes and fixes

1. **Wrapped algorithm names broke the selection table.** In an early index, “k-nearest neigh-” and “bours” appeared in separate rows. The extractor treated any non-empty first cell as a new record. It now rejoins a continuation after a hyphen in that column. The resulting row contains the full name and its original “slow” value.
2. **Ligatures were duplicated in table cells.** The export included “overfifit” and “Specifificity” even though the rendered PDF was correct. The line helper repeated some expanded glyphs in its character list. Extraction now reads the original page glyphs once for each table cell.
3. **Worked example titles lost their bodies.** The first index saved the house-price worked example title separately because of a gap above the first line. The indexer now reads the example’s bounding rectangle and keeps its title and body together.
4. **The first ROC description misidentified the orange curve.** The contact sheet made the small legend easy to misread. Extracting the legend directly confirmed that it shows k-NN with k = 15 and AUC = 0.95, against logistic regression with AUC = 0.86. The description now includes both exact labels and values.

## Reproduce the live assessment run

Set up Gemini and start the server as described in [README.md](README.md). Run **python check_chatbot.py --url http://127.0.0.1:8000** in the project environment. Read **live-results.json** and confirm the content, source, and numerical working of each reply. The automated checks flag responses for review, since correct wording can differ. Record the reviewed score and any generated-answer failures you observe here before submission.
