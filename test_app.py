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
        self.fixture(lambda p: p['label'] == 'Table A.1.1', 'k-NN and kernel SVM.')
        response = await self.client.post('/ask', json={'question': 'Which algorithms are slow to scale to big data?'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {'answer': 'k-NN and kernel SVM.', 'sources': [
            {'section': 'A.1 Algorithm Selection Guide', 'page': 47, 'type': 'table', 'label': 'Table A.1.1'}]})

    async def test_figure_answer(self):
        self.fixture(lambda p: p['label'] == 'Figure 7.1.1', 'Reject. Debt ratio is above 0.45.')
        response = await self.client.post('/ask', json={'question': 'Income above 40k, debt ratio 0.5. Does the loan tree approve?'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['sources'][0]['page'], 33)

    async def test_model_calculation(self):
        self.fixture(lambda p: p['type'] == 'formula' and p['page'] == 16, 'Use the fitted house-price model.',
                     [{'label': 'Estimated price', 'expression': '(40 + 2.1*70 - 1.5*5)*1000', 'unit': 'USD'}])
        response = await self.client.post('/ask', json={'question': 'What is the predicted price for a 70 m² house aged 5 years?'})
        self.assertEqual(response.status_code, 200)
        self.assertIn('179,500 USD', response.json()['answer'])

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

    async def test_ui_is_served(self):
        for path in ('/', '/docs', '/static/styles.css', '/static/chat.js'):
            self.assertEqual((await self.client.get(path)).status_code, 200)
