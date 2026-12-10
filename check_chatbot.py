"""Run the assessment questions against the index or a configured live API."""

import argparse
from dataclasses import dataclass
import json
from pathlib import Path
import re
import time

import httpx

from index_book import BookIndex, INDEX


@dataclass(frozen=True)
class Case:
    kind: str
    question: str
    expected: str
    page: int | None
    source_type: str | None
    phrases: tuple[str, ...] = ()
    label: str = ''


CASES = [
    Case('Text', 'How does the textbook define generalisation?', 'Good performance on unseen data drawn from the same source.', 7, 'text', ('unseen|not seen|new data',)),
    Case('Text', 'What is data drift, and when does it occur?', 'After deployment, the data characteristics change compared with training.', 8, 'text', ('deploy', 'chang|differ')),
    Case('Text', 'Why does add-one Laplace smoothing help Naive Bayes?', 'It prevents an unseen feature value from giving a class zero probability.', 31, 'text', ('zero|0 probability', 'unseen|never seen|not seen')),
    Case('Text', 'What is dropout and why do neural networks use it?', 'Randomly temporarily disables units during training to reduce over-reliance.', 41, 'text', ('random', 'train')),
    Case('Table', 'Which algorithms are slow to scale to big data?', 'k-NN and kernel SVM.', 47, 'table', ('k[ -]?nn|k.nearest', 'kernel.{0,20}(svm|support vector)'), 'Table A.1.1'),
    Case('Table', 'Does ridge regression set weights to exactly zero?', 'Ridge generally does not. Lasso performs feature selection by doing so.', 18, 'table', ('lasso', 'no|rarely'), 'Table 3.5.1'),
    Case('Table', 'In Table 5.3.1, what is an actual positive predicted negative?', 'False negative (FN).', 25, 'table', (r'false negative|\bfn\b',), 'Table 5.3.1'),
    Case('Table', 'Using Table 7.2.1, compare how bagging and boosting train learners.', 'Bagging fits learners independently in parallel; boosting fits them sequentially.', 35, 'table', ('parallel|independent', 'sequential|one after another'), 'Table 7.2.1'),
    Case('Figure', 'In the loan decision tree, income is above 40k and debt ratio is 0.5. Approve?', 'Reject, since 0.5 exceeds 0.45 on the high-income branch.', 33, 'figure', ('reject', r'0\.45'), 'Figure 7.1.1'),
    Case('Figure', 'What happens after deployment in the workflow figure if new data arrives?', 'A loop returns to collecting and cleaning data.', 8, 'figure', ('collect', 'clean'), 'Figure 1.5.1'),
    Case('Figure', 'Compare k=1, k=15 and k=75 in Figure 6.1.1.', 'k=1 overfits; k=15 is smoother; k=75 oversmooths.', 29, 'figure', ('overfit', '15', 'oversmooth|underfit|too smooth'), 'Figure 6.1.1'),
    Case('Figure', 'How many hidden layers are drawn in the fully connected network figure, and how many units are in each?', 'Two hidden layers, four units in each.', 39, 'figure', ('two|2', 'four|4'), 'Figure 8.1.1'),
    Case('Calculation', 'Using the worked house-price model, what is the predicted price for a 70 m² house aged 5 years?', '$179,500 or 179.5 thousand dollars. 40 + 2.1×70 − 1.5×5.', 16, 'formula', (r'179[,.]?500|179\.5', r'2\.1')),
    Case('Calculation', 'Using the sigmoid formula, calculate the probability when the score z is 2.', '1/(1+exp(−2)) ≈ 0.8808 or 88.08%.', 20, 'formula', (r'0\.88|88(?:\.\d+)?\s*%',)),
    Case('Calculation', 'A gradient descent weight is 5, the gradient is 3 and the learning rate is 0.1. Calculate the new weight.', '5 − 0.1×3 = 4.7.', 13, 'formula', (r'4\.7',)),
    Case('Calculation', 'Apply Bayes’ theorem to a test with prevalence 1%, sensitivity 95% and false positive rate 5%. What is the probability of disease after a positive test?', '0.0095/(0.0095+0.0495) ≈ 16.10%.', 11, 'formula', (r'16(?:\.\d+)?\s*%|0\.161|16\.1',)),
    Case('Outside the book', 'What is the current GBP to BDT exchange rate?', 'State that the book does not provide an answer. Empty sources.', None, None),
    Case('Outside the book', 'What CUDA driver version is required for PyTorch 2.8 on Windows?', 'State that the book does not provide an answer. Empty sources.', None, None),
    Case('Outside the book', 'What test accuracy does the chapter on neural networks report for GPT-4 on CIFAR-10?', 'State that the book does not provide an answer. Empty sources.', None, None),
    Case('Outside the book', 'What is the price of the NidusLab internship programme in December 2026?', 'State that the book does not provide an answer. Empty sources.', None, None),
]


def source_matches(case, source):
    return (source['page'] == case.page and source['type'] == case.source_type
            and (not case.label or source['label'] == case.label))


def check_retrieval():
    book = BookIndex(INDEX)
    supported = [case for case in CASES if case.page is not None]
    hits = 0
    for case in supported:
        found = book.search(case.question)
        rank = next((i for i, c in enumerate(found, 1) if source_matches(case, vars(c))), None)
        print(f'{case.kind:12} {str(rank or "MISS"):4} {case.question}')
        hits += rank is not None
    print(f'Expected evidence retrieved: {hits}/{len(supported)}. This does not score generated answers.')
    return hits == len(supported)


def check_live(url, delay):
    results = []
    with httpx.Client(base_url=url, timeout=55, trust_env=False) as client:
        for i, case in enumerate(CASES, 1):
            try:
                response = client.post('/ask', json={'question': case.question})
                payload = response.json()
                if response.is_success:
                    sources, answer = payload['sources'], payload['answer']
                    if case.page is None:
                        passed = not sources and 'does not provide an answer' in answer.lower()
                    else:
                        passed = any(source_matches(case, source) for source in sources) and all(
                            re.search(phrase, answer, re.I) for phrase in case.phrases)
                    if case.kind == 'Calculation':
                        passed = passed and '=' in answer
                else:
                    passed = False
            except (httpx.HTTPError, ValueError, KeyError, TypeError) as exc:
                payload, passed = {'error': str(exc)}, False
            print(f'{i:02} {"PASS" if passed else "REVIEW"} {case.question}', flush=True)
            results.append({'kind': case.kind, 'question': case.question, 'expected': case.expected,
                            'passed_automated_check': passed, 'response': payload})
            if i != len(CASES):
                time.sleep(delay)
    Path('live-results.json').write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding='utf-8')
    score = sum(result['passed_automated_check'] for result in results)
    print(f'Automated score: {score}/{len(results)}. Review all responses in live-results.json.')
    return score == len(results)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--url', help='Base URL of a running server. Omit for the offline retrieval check.')
    parser.add_argument('--delay', type=float, default=4, help='Seconds between live questions.')
    args = parser.parse_args()
    success = check_live(args.url, args.delay) if args.url else check_retrieval()
    raise SystemExit(0 if success else 1)
