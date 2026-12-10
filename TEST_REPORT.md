# Test report

## What I wanted to check

I wanted to see if the chatbot could find the right part of the book and use it to answer the question. There are 20 questions below, with four each on text, tables, figures, calculations, and things the book doesn’t cover.

For textbook questions, I looked for the right answer and the right PDF page. I also wanted the number for tables and figures, and the working for calculations. If the book didn’t cover the question, the chatbot should say so and leave the source list empty.

## Results

- The app indexed all **15 tables and 18 figures** from the 48-page textbook. The right source appeared in the top 10 search results for all **16 in-book questions**. The rank in the tables below shows where it appeared before Gemini wrote its answer.
- All **24 local tests** passed after the fixes. That includes checks for the ridge comparison and a house-price answer where Gemini gives the wrong number in its explanation. The suite also checks the API, simulated provider errors and retries, and citation previews.

In an earlier full run, Gemini 3.5 Flash-Lite scored **19/20** on the automated check. The ridge answer left out lasso. Changing the prompt helped on two retests of that specific question, but the omission came back in the next full run.

### Before the last fixes

On 10 December 2026, commit `adc6d29` scored **19/20** on the automated check and **18/20** when the answers and citations were reviewed together.

| Category | Automated check | Reviewed |
| --- | ---: | ---: |
| Text | 4/4 | 4/4 |
| Tables | 3/4 | 3/4 |
| Figures | 4/4 | 4/4 |
| Calculations | 4/4 | 3/4 |
| Outside the book | 4/4 | 4/4 |

- **Ridge regression.** The answer got the ridge part right and cited the correct table. It only showed the ridge column, so it missed the comparison I expected with lasso.
- **House price.** The first sentence said **$181,500**, while the working showed **$179,500**. The script passed it because the right number appeared somewhere in the answer. Reading the whole reply showed why that score was too generous.

### After the fixes

The updated app ran through all 20 questions again on 10 December 2026 with Gemini 3.5 Flash-Lite. It got **20/20** in the automated check and **20/20** after review, with **4/4** in each category. All four questions outside the book came back with an empty source list.

- **Ridge regression.** The app now reads both cells from Table 3.5.1 on PDF page 18. The retest showed ridge **no** and lasso **yes** side by side.
- **House price.** The answer now shows the result computed by Python. The retest gave **$179,500**, showed the calculation, and cited PDF page 16.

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

## Other mistakes I found while testing

1. **Why does a bootstrap sample leave out about 36.8% of examples?** The chatbot said the book didn’t answer it. The index had the definition of sampling with replacement but was missing the steps from that definition to the percentage. The index now includes the probability of missing the same example on every draw and what that probability approaches.
2. **How do you find the threshold when false negatives cost more?** The answer said to lower the threshold but left out the formula. The source available to the model explained which way the threshold moves. The index now includes a derivation that compares the expected cost of predicting positive with the cost of predicting negative.
3. **Is an AUC below 0.5 impossible?** The answer started with “Yes” and then said it was possible. I noticed the two statements disagreed. The answer mixed the range printed in the book with the more general ranking rule. The updated index includes an example where every positive scores below every negative, and the chatbot is prompted to answer the question directly.

### Things that went wrong when reading the PDF

1. **An algorithm name split across two rows.** The PDF wrapped “k-nearest neighbours” across two lines, and the extractor treated the second line as a new row. It now joins the two lines so the full name stays next to its “slow” value.
2. **Some letters appeared twice in table cells.** Words like “overfit” came out as “overfifit” because the text extractor counted some combined letters twice. Each cell now reads the original page characters once.
3. **A worked example lost its explanation.** The space below the house-price example’s title made the indexer split it from the numbers and explanation. It now reads the whole example box together.
4. **The ROC curve description had the wrong label.** The small legend was easy to misread in the page thumbnail. Reading the legend directly confirmed that the orange curve is k-NN with k = 15 and AUC = 0.95, and logistic regression has AUC = 0.86. Both labels and values are now in the saved description.

## How to run the same checks

Start the app using the [README](README.md), then run `python check_chatbot.py --url http://127.0.0.1:8000` from the project environment. The script saves the replies in `live-results.json`. Check the full answers, citations, and working against the tables above. The house-price mistake is one example of why it helps to read the whole reply even when the script gives it a pass.
