# Machine Learning Essentials PDF chatbot

A Python and FastAPI chatbot that answers questions about the supplied 48-page NidusLab textbook. Use the web chat or send a question to `POST /ask`. Both return textbook citations.

## 1. Set up Python and the textbook

Clone the repository and open a terminal in the project folder. The setup below uses Python 3.12 and Windows PowerShell. On macOS or Linux, use `python3` to create the virtual environment, `./.venv/bin/python` for the commands that follow, and `cp .env.example .env` to copy the configuration. [Python downloads](https://www.python.org/downloads/)

    python -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt

Create a **data** folder if necessary and copy the original textbook to **data/Machine_Learning_Essentials.pdf**. The project validates the supplied edition because its extraction coordinates refer to that file. Git ignores the PDF and generated index. Reviewers can copy in the textbook they already have.

    .\.venv\Scripts\python.exe index_book.py

## 2. Set up Gemini

1. Open [Google AI Studio API Keys](https://aistudio.google.com/apikey), sign in, and choose **Create API key**. Select a free-tier project if you want to stay within the free allowance. Check availability and quotas in your project.
2. In PowerShell, run `if (-not (Test-Path .env)) { Copy-Item .env.example .env }`, then run `notepad .env`.
3. Paste your key after **GEMINI_API_KEY=** and save. Leave **GEMINI_MODEL=gemini-4-hydrogen** for the default model. Keep the key private. Reviewers supply their own key in the same way. [.env template](.env.example) · [Google’s API setup](https://aistudio.google.com/docs/get-started) · [Gemini pricing](https://aistudio.google.com/docs/pricing#gemini-4-hydrogen)

## 3. Run and test

    .\.venv\Scripts\python.exe -m uvicorn app:app --host 127.0.0.1 --port 8000

Open [the chatbot](http://127.0.0.1:8000/) or [Swagger UI](http://127.0.0.1:8000/docs). In a second PowerShell window, you can test the endpoint directly:

    Invoke-RestMethod -Uri http://127.0.0.1:8000/ask -Method Post -ContentType 'application/json' -Body '{"question":"Which algorithms are slow to scale to big data?"}' | ConvertTo-Json -Depth 6

The response has **answer** and **sources**. Each source contains **section**, **page**, **type**, and **label**. Page numbers are the PDF viewer’s 1-based numbers. An unsupported question returns an empty sources list. Invalid input is 422, a missing index or key is 503, provider quota errors are 429, and invalid provider responses are 502.

Use **New chat** to start a separate conversation. The sidebar lets you open, search, rename, and delete chats. History stays in the current browser and is cleared if you clear site data. Citations open a preview of the original PDF page with the cited passage, table, or figure highlighted where coordinates are available. Select **Open full PDF** in the preview to see the original file. If you have an older index without coordinates, rebuild it with **index_book.py** and restart. **Enter** sends and **Shift+Enter** starts a new line. You can copy or regenerate an answer, stop waiting for an in-flight reply, and switch themes.

Temporary Gemini server errors are retried once automatically. If a request still fails, the chat explains what to try and shows a **Retry** button under the original question. Quota errors require waiting for quota to become available.

Direct formula questions show the equation first, with variable definitions and citations below it. Derivations show their intermediate equations in order. The API still returns its standard **answer** string and **sources** list.

Table lookups display the selected textbook rows and columns in a table. The cells come from the PDF index, and a short explanation follows when additional context is useful.

The browser includes up to two previous questions when you ask a follow-up. Gemini uses them to resolve references and uses only retrieved textbook passages as evidence. API clients can still send only **question**. The optional **history** field takes a list of up to two strings.

Run the checks from a second PowerShell window in the project folder:

    .\.venv\Scripts\python.exe -m unittest -v
    .\.venv\Scripts\python.exe check_chatbot.py
    .\.venv\Scripts\python.exe check_chatbot.py --url http://127.0.0.1:8000

The first two commands use the local index and a simulated provider where necessary. The last command sends all 20 questions to the configured live API and writes **live-results.json**. Review each generated answer, its sources, and the calculation working before recording the final score in [TEST_REPORT.md](TEST_REPORT.md).

## How the chatbot works

- **Tables.** The indexer uses pdfplumber to read the original page coordinates and keep each cell under the correct column. It saves all 15 tables as complete chunks with their captions, labels, sections and PDF pages. For a table comparison, Python can copy the selected rows and columns directly from the index. For a direct question about ridge setting weights to zero, Python checks the retrieved table and displays the ridge and lasso cells together.
- **Figures.** Codex inspected the rendered PDF pages and wrote text descriptions of all 18 figures, including important labels, comparisons and decision branches. The indexer combines each saved description with the figure’s original caption and attaches its number, section and page. Search indexes that combined text like the other passages. The description is already in the repository, so reviewers only need the Gemini answer model. For example, a query about a loan applicant can match the stored decision branches even when the surrounding paragraph omits them. [Saved descriptions](book_data.py)
- **Text and search.** Text chunks target about 175 words and end at paragraph or section boundaries. This keeps nearby definitions and explanations together while giving search focused passages. Tables, formula transcriptions and boxed worked examples stay intact. The JSON index stores sparse TF–IDF vectors of words and pairs of words. It ranks passages by cosine similarity and gives extra weight to explicit labels such as `Table 7.2.1`.
- **Math and citations.** Gemini receives the retrieved passages and selects an applicable formula and its inputs. Python evaluates the arithmetic using a restricted evaluator. The response shows the working and cites the evidence, using section, PDF page, type and label from the index. The chatbot returns an empty source list when it reports that the book does not answer the question.

## What still has limits

- Extraction uses the layout of the supplied edition. Table boundaries and figure positions would need review for a different PDF.
- Search can miss a passage if the question uses wording very different from the textbook. Figure descriptions cover important labels and trends, with limited detail about individual plotted points.
- Gemini can choose an incomplete explanation, the wrong supporting passage, or the wrong formula inputs. During testing, one house-price answer gave a different total in its opening sentence than in the worked calculation. For a direct prediction using that model, the app now displays the total computed by Python with the working. [Test report](TEST_REPORT.md)
- Live answers depend on the configured Gemini model, network access and quota. The app retries certain temporary provider errors once and offers a **Retry** button if the request still fails. [Architecture](ARCHITECTURE.md)
