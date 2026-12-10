import json
import os
from unittest import IsolatedAsyncioTestCase, TestCase
from unittest.mock import patch

import httpx

from app import NO_ANSWER, app, calculate


class CalculatorTests(TestCase):
    def test_worked_calculations(self):
        cases = {
            '(40 + 2.1*70 - 1.5*5)*1000': 179500,
            '1/(1+exp(-2))': 0.8807970779778823,
            '5 - 0.1*3': 4.7,
            '0.0095/(0.0095+0.0495)*100': 16.101694915254235,
        }
        for expression, expected in cases.items():
            with self.subTest(expression=expression):
                self.assertAlmostEqual(calculate(expression), expected)

    def test_disallowed_calculations(self):
        for expression in ('thing()', 'abs.__call__(3)', '2**999999', '1/0', '1e200', '(-2)**0.5'):
            with self.subTest(expression=expression):
                with self.assertRaises((ArithmeticError, ValueError)):
                    calculate(expression)


class ApiTests(IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.env = patch.dict(os.environ, {'GEMINI_API_KEY': 'test-key'})
        self.env.start()
        self.addCleanup(self.env.stop)
        lifespan = app.router.lifespan_context(app)
        await lifespan.__aenter__()
        self.addAsyncCleanup(lifespan.__aexit__, None, None, None)
        self.client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url='http://test')
        self.addAsyncCleanup(self.client.aclose)

    def stub_provider(self, handler):
        client = httpx.AsyncClient(transport=httpx.MockTransport(handler), base_url='https://test-provider')
        self.addAsyncCleanup(client.aclose)
        app.state.client = client

    def fixture(self, label, answer, calculations=()):
        def handler(request):
            self.assertEqual(request.headers['x-goog-api-key'], 'test-key')
            self.assertTrue(request.url.path.endswith(':generateContent'))
            prompt = json.loads(json.loads(request.content)['contents'][0]['parts'][0]['text'])
            citations = [p['id'] for p in prompt['passages'] if label and label(p)][:1]
            if label:
                self.assertTrue(citations, 'Expected passage was not sent to the model')
            result = {'answer': answer, 'source_ids': citations, 'calculations': list(calculations)}
            return httpx.Response(200, json={'candidates': [{'finishReason': 'STOP', 'content': {
                'parts': [{'text': json.dumps(result)}]}}]})
        self.stub_provider(handler)

    async def test_grounded_table_answer_and_citation(self):
        def handler(request):
            prompt = json.loads(json.loads(request.content)['contents'][0]['parts'][0]['text'])
            table = next(p for p in prompt['passages'] if p['label'] == 'Table A.1.1')
            self.assertEqual(table['table']['headers'][3], {'column': 4, 'value': 'Scales to big data'})
            self.assertEqual(table['table']['rows'][1]['row'], 2)
            result = {'answer': '', 'source_ids': [table['id']], 'calculations': [],
                      'tables': [{'source_id': table['id'], 'rows': [2, 7], 'columns': [1, 4]}]}
            return httpx.Response(200, json={'candidates': [{'content': {
                'parts': [{'text': json.dumps(result)}]}}]})

        self.stub_provider(handler)
        response = await self.client.post('/ask', json={'question': 'Which algorithms are slow to scale to big data?'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {'answer': 'Table A.1.1 · PDF p. 47\n'
            '| Algorithm | Scales to big data |\n| --- | --- |\n'
            '| k-nearest neighbours | slow |\n| Kernel SVM | slow |', 'sources': [
            {'section': 'A.1 Algorithm Selection Guide', 'page': 47, 'type': 'table', 'label': 'Table A.1.1'}]})
        regions, = json.loads(response.headers['X-Source-Regions'])
        self.assertTrue(regions)
        preview = await self.client.get('/source/47', params={
            'kind': 'table', 'section': 'A.1 Algorithm Selection Guide',
            'label': 'Table A.1.1', 'regions': ','.join(regions),
        })
        self.assertEqual(preview.status_code, 200)
        self.assertIn('id="evidence"', preview.text)
        self.assertIn('href="/textbook#page=47"', preview.text)
        image = await self.client.get('/source-page/47.png')
        self.assertEqual(image.status_code, 200)
        self.assertEqual(image.headers['content-type'], 'image/png')

    async def test_table_answer_puts_context_after_the_cells(self):
        self.fixture(lambda p: p['label'] == 'Table 3.5.1', 'Lasso can set weights exactly to zero.')
        response = await self.client.post('/ask', json={'question': 'Show me Table 3.5.1.'})
        self.assertEqual(response.status_code, 200)
        answer = response.json()['answer']
        self.assertTrue(answer.startswith('Table 3.5.1 · PDF p. 18\n'))
        self.assertIn('| Sets weights exactly to zero | no | no | yes |', answer)
        self.assertTrue(answer.endswith('\n\nLasso can set weights exactly to zero.'))

    async def test_confusion_matrix_retains_both_axes(self):
        def handler(request):
            prompt = json.loads(json.loads(request.content)['contents'][0]['parts'][0]['text'])
            table = next(p for p in prompt['passages'] if p['label'] == 'Table 5.3.1')
            result = {'answer': 'An actual positive predicted negative is a false negative.',
                      'source_ids': [table['id']], 'calculations': [],
                      'tables': [{'source_id': table['id'], 'rows': [1], 'columns': [2]}]}
            return httpx.Response(200, json={'candidates': [{'content': {
                'parts': [{'text': json.dumps(result)}]}}]})

        self.stub_provider(handler)
        response = await self.client.post('/ask', json={'question': 'What is an actual positive predicted negative in Table 5.3.1?'})
        self.assertEqual(response.status_code, 200)
        answer = response.json()['answer']
        self.assertIn('| Actual class | Predicted Positive | Predicted Negative |', answer)
        self.assertIn('| Positive | True positive (TP) | False negative (FN) |', answer)
        self.assertTrue(answer.endswith('is a false negative.'))

    async def test_figure_answer(self):
        self.fixture(lambda p: p['label'] == 'Figure 7.1.1', 'Reject. Debt ratio is above 0.45.')
        response = await self.client.post('/ask', json={'question': 'Income above 40k, debt ratio 0.5. Does the loan tree approve?'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['sources'][0]['page'], 33)
        preview = await self.client.get('/source/33', params={'kind': 'figure', 'label': 'Figure 7.1.1'})
        self.assertEqual(preview.text.count('class="highlight"'), 1)

    async def test_ridge_zero_lookup_shows_both_table_columns(self):
        def unexpected_provider_call(request):
            self.fail('The indexed table can answer this lookup directly.')

        self.stub_provider(unexpected_provider_call)
        response = await self.client.post('/ask', json={'question': 'Does ridge regression set weights to exactly zero?'})
        self.assertEqual(response.status_code, 200)
        self.assertIn('| Sets weights exactly to zero | no | yes |', response.json()['answer'])
        self.assertIn('Lasso can set weights exactly to zero.', response.json()['answer'])
        self.assertEqual(response.json()['sources'], [
            {'section': '3.5 Regularisation', 'page': 18, 'type': 'table', 'label': 'Table 3.5.1'}])

    async def test_model_calculation_uses_python_total_instead_of_model_prose(self):
        self.fixture(lambda p: p['type'] == 'formula' and p['page'] == 16, 'The predicted price is $181,500.',
                     [{'label': 'Estimated price', 'expression': '(40 + 2.1*70 - 1.5*5)*1000', 'unit': 'USD'}])
        response = await self.client.post('/ask', json={'question': 'What is the predicted price for a 70 m² house aged 5 years?'})
        self.assertEqual(response.status_code, 200)
        self.assertIn('179,500 USD', response.json()['answer'])
        self.assertNotIn('181,500', response.json()['answer'])
        self.assertIn('\n\nEstimated price:\n(40 + 2.1*70 - 1.5*5)*1000', response.json()['answer'])

    async def test_formula_only_answer_starts_with_an_equation(self):
        def handler(request):
            prompt = json.loads(json.loads(request.content)['contents'][0]['parts'][0]['text'])
            passage = next(p for p in prompt['passages'] if p['page'] == 20 and p['type'] == 'formula')
            result = {'answer': 'Here, z is the input score.', 'source_ids': [passage['id']],
                      'final_formula': 'sigmoid(z) = 1/(1+exp(-z))', 'calculations': []}
            return httpx.Response(200, json={'candidates': [{'content': {
                'parts': [{'text': json.dumps(result)}]}}]})

        self.stub_provider(handler)
        response = await self.client.post('/ask', json={'question': 'What is the formula for the sigmoid?'})
        self.assertEqual(response.status_code, 200)
        result = response.json()
        self.assertEqual(set(result), {'answer', 'sources'})
        self.assertTrue(result['answer'].startswith('Equation: sigmoid(z) = 1/(1+exp(-z))\n\n'))
        self.assertEqual(result['sources'][0]['page'], 20)

    async def test_bootstrap_derivation_uses_the_book_definition(self):
        self.fixture(lambda p: p['section'] == '7.2 Ensemble Methods' and p['page'] == 34
                     and p['type'] == 'formula' and 'with replacement' in p['text'],
                     'The chance of missing one example on all n draws is (1 - 1/n)^n.',
                     [{'label': 'Expected percentage omitted in the limit',
                       'expression': 'exp(-1)*100', 'unit': '%'}])
        response = await self.client.post('/ask', json={
            'question': 'Why does a bootstrap sample omit approximately 36.8% of the original examples?'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['sources'][0]['page'], 34)
        self.assertEqual(response.json()['sources'][0]['type'], 'formula')
        self.assertIn('36.787944%', response.json()['answer'])

    async def test_ensemble_question_retrieves_qualified_source(self):
        self.fixture(lambda p: p['page'] == 34 and p['section'] == '7.2 Ensemble Methods'
                     and 'errors partly cancel' in p['text'],
                     'When model errors are highly correlated, they cancel less, so averaging reduces variance less.')
        response = await self.client.post('/ask', json={
            'question': 'Why does averaging many models fail to help much when their errors are highly correlated?'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['sources'][0]['section'], '7.2 Ensemble Methods')
        self.assertEqual(response.json()['sources'][0]['page'], 34)

    async def test_cost_sensitive_threshold_retrieves_derivation(self):
        self.fixture(lambda p: p['type'] == 'formula' and p['page'] == 20
                     and 'C_FP/(C_FP+C_FN)' in p['text'],
                     'Compare (1-p)*C_FP <= p*C_FN.\n\nThreshold = C_FP/(C_FP+C_FN).')
        response = await self.client.post('/ask', json={
            'question': 'Derive a decision threshold when false negatives cost more than false positives.'})
        self.assertEqual(response.status_code, 200)
        reply = response.json()
        self.assertIn('C_FP/(C_FP+C_FN)', reply['answer'])
        self.assertEqual(reply['sources'][0]['section'], '4.1 Logistic Regression')
        self.assertEqual(reply['sources'][0]['page'], 20)

    async def test_negative_auc_question_retrieves_counterexample(self):
        self.fixture(lambda p: p['page'] == 26 and 'AUC counterexample' in p['text'],
                     'An AUC below 0.5 is possible if positives tend to rank below negatives.')
        response = await self.client.post('/ask', json={'question': 'Is an AUC below 0.5 impossible?'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['sources'][0]['section'], '5.3 Measuring Classification Performance')
        self.assertEqual(response.json()['sources'][0]['page'], 26)

    async def test_logistic_gradient_retrieves_sigmoid_and_loss(self):
        def handler(request):
            payload = json.loads(request.content)
            prompt = json.loads(payload['contents'][0]['parts'][0]['text'])
            sigmoid = next(p for p in prompt['passages']
                           if p['page'] == 20 and 'sigmoid' in p['text'].lower())
            derivation = next(p for p in prompt['passages']
                              if p['page'] == 21 and 'dL/dp' in p['text'] and 'dL/db' in p['text'])
            self.assertEqual(sigmoid['section'], '4.1 Logistic Regression')
            result = {'answer': 'Apply the chain rule to the loss and sigmoid.',
                      'source_ids': [derivation['id']], 'calculations': [],
                      'derivation_conclusion': 'These are the unregularized gradients for one example.',
                      'derivation_steps': [{'explanation': 'Differentiate the loss.', 'equation': 'dL/dp = (p-y)/(p*(1-p))'},
                                           {'explanation': 'Differentiate the sigmoid.', 'equation': 'dp/dz = p*(1-p)'},
                                           {'explanation': 'Apply the chain rule.', 'equation': 'grad_w(L) = (p-y)*x'},
                                           {'explanation': 'Differentiate for the bias.', 'equation': 'dL/db = p-y'}]}
            return httpx.Response(200, json={'candidates': [{'content': {
                'parts': [{'text': json.dumps(result)}]}}]})

        self.stub_provider(handler)
        response = await self.client.post('/ask', json={
            'question': 'Derive the logistic-regression gradient for one example.'})
        self.assertEqual(response.status_code, 200)
        result = response.json()
        self.assertIn('Equation: dL/db = p-y', result['answer'])
        self.assertTrue(result['answer'].endswith('These are the unregularized gradients for one example.'))
        self.assertEqual({source['page'] for source in result['sources']}, {20, 21})

    async def test_ridge_question_retrieves_collinearity_explanation(self):
        self.fixture(lambda p: p['page'] == 18 and 'linearly dependent columns' in p['text'],
                     'OLS cannot uniquely identify the weights. Ridge favors a smaller-norm solution.')
        response = await self.client.post('/ask', json={'question':
            'A dataset has perfectly correlated features. Why can ordinary least-squares coefficients be unstable? How does ridge help?'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual({source['page'] for source in response.json()['sources']}, {17, 18})

    async def test_missing_evidence(self):
        self.fixture(None, 'Unsupported claim from outside the book.')
        response = await self.client.post('/ask', json={'question': 'What accuracy does the neural networks chapter give for GPT-4 on CIFAR-10?'})
        self.assertEqual(response.json(), {'answer': NO_ANSWER, 'sources': []})

    async def test_input_and_provider_errors(self):
        self.stub_provider(lambda request: httpx.Response(429))
        for payload in ({}, {'question': '  '}, {'question': 123}, {'question': 'x' * 1501}):
            response = await self.client.post('/ask', json=payload)
            self.assertEqual(response.status_code, 422)
        response = await self.client.post('/ask', json={'question': 'Explain machine learning.'})
        self.assertEqual(response.status_code, 429)
        self.stub_provider(lambda request: httpx.Response(200, json={}))
        response = await self.client.post('/ask', json={'question': 'Explain machine learning.'})
        self.assertEqual(response.status_code, 502)
        app.state.book = None
        response = await self.client.post('/ask', json={'question': 'Explain machine learning.'})
        self.assertEqual(response.status_code, 503)

    async def test_transient_provider_failure_retries_same_request(self):
        attempts = []

        def handler(request):
            attempts.append(request.content)
            if len(attempts) == 1:
                return httpx.Response(503)
            result = {'answer': 'A grounded answer.', 'source_ids': [1], 'calculations': []}
            return httpx.Response(200, json={'candidates': [{'content': {
                'parts': [{'text': json.dumps(result)}]}}]})

        self.stub_provider(handler)
        with patch('app.sleep') as pause:
            response = await self.client.post('/ask', json={'question': 'Explain machine learning.'})
            pause.assert_awaited_once_with(1)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(attempts, [attempts[0], attempts[0]])

    async def test_persistent_unavailability_has_one_retry(self):
        attempts = []

        def unavailable(request):
            attempts.append(request)
            return httpx.Response(503)

        self.stub_provider(unavailable)
        with patch('app.sleep') as pause:
            response = await self.client.post('/ask', json={'question': 'Explain machine learning.'})
            pause.assert_awaited_once_with(1)
        self.assertEqual(response.status_code, 503)
        self.assertEqual(len(attempts), 2)
        self.assertEqual(response.json()['detail'], 'Gemini is temporarily unavailable.')

    async def test_no_automatic_retry_for_quota_or_long_retry_delay(self):
        for status, headers in ((429, {}), (503, {'Retry-After': '60'})):
            with self.subTest(status=status), patch('app.sleep') as pause:
                self.stub_provider(lambda request: httpx.Response(status, headers=headers))
                response = await self.client.post('/ask', json={'question': 'Explain machine learning.'})
                pause.assert_not_awaited()
                self.assertEqual(response.status_code, status)

    async def test_ui_is_served(self):
        for path in ('/', '/docs', '/static/styles.css', '/static/answer-format.js', '/static/chat.js', '/static/book.svg'):
            self.assertEqual((await self.client.get(path)).status_code, 200)

    async def test_api_docs_link_to_chat(self):
        docs = await self.client.get('/docs')
        self.assertIn('href="/"><span aria-hidden="true">←</span>Back to chatbot</a>', docs.text)
        self.assertIn('id="swagger-ui"', docs.text)
        schema = await self.client.get('/openapi.json')
        self.assertIn('post', schema.json()['paths']['/ask'])

    async def test_chat_page_uses_versioned_assets(self):
        page = await self.client.get('/')
        self.assertEqual(page.headers['cache-control'], 'no-cache')
        for name in ('styles.css', 'answer-format.js', 'chat.js', 'book.svg'):
            self.assertRegex(page.text, rf'/static/{name}\?v=[0-9a-f]{{16}}"')

    async def test_follow_up_retrieves_previous_topic(self):
        previous = 'Which algorithms are slow to scale to big data?'

        def handler(request):
            prompt = json.loads(json.loads(request.content)['contents'][0]['parts'][0]['text'])
            self.assertEqual(prompt['previous_questions'], [previous])
            self.assertEqual(prompt['question'], 'Why?')
            table = next(p for p in prompt['passages'] if p['label'] == 'Table A.1.1')
            result = {'answer': 'They are marked slow in the table.',
                      'source_ids': [table['id']], 'calculations': []}
            return httpx.Response(200, json={'candidates': [{'content': {
                'parts': [{'text': json.dumps(result)}]}}]})

        self.stub_provider(handler)
        response = await self.client.post('/ask', json={'question': 'Why?', 'history': [previous]})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['sources'][0]['label'], 'Table A.1.1')
        invalid = await self.client.post('/ask', json={'question': 'Why?', 'history': ['a', 'b', 'c']})
        self.assertEqual(invalid.status_code, 422)
