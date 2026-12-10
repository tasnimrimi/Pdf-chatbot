# Machine Learning Essentials PDF chatbot

I built this chatbot for the 48-page *Machine Learning Essentials* textbook. You can ask a question in the browser or send it to `POST /ask`. The answer includes the textbook pages it used.

## 1. Set up Python and the textbook

Clone the repo and open PowerShell in the project folder. These commands use Python 3.12 on Windows. On macOS or Linux, use `python3` to create the virtual environment and `./.venv/bin/python` to run the project commands. [Python downloads](https://www.python.org/downloads/)

    python -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt

Put the PDF supplied with the assessment at `data/Machine_Learning_Essentials.pdf`. Create the `data` folder if needed. The app uses the original edition because the table and figure positions come from those pages. Run this command to build the search index. The PDF and generated index stay local.

    .\.venv\Scripts\python.exe index_book.py

## 2. Set up Gemini

1. Sign in to Google AI Studio and create an API key. If you’re using a free-tier project, check the model availability and quota there. [Google AI Studio API Keys](https://aistudio.google.com/apikey)
2. In PowerShell, run `if (-not (Test-Path .env)) { Copy-Item .env.example .env }`, then open the file with `notepad .env`. On macOS or Linux, use `cp .env.example .env` if you don’t already have an `.env` file.
3. Paste your own key after `GEMINI_API_KEY=` and save. The template uses `gemini-4-hydrogen` by default. The live tests in this repo used `gemini-3.5-flash-lite`. To use that model, set `GEMINI_MODEL=gemini-3.5-flash-lite` if it’s available in your project. Keep the key in your local `.env`. [.env template](.env.example)

## 3. Run and test

    .\.venv\Scripts\python.exe -m uvicorn app:app --host 127.0.0.1 --port 8000

With the server running, open the chat page to ask a question. On the API docs page, you can expand **POST /ask**, choose **Try it out**, and send a JSON question. You can also run the command below in a second PowerShell window. [Open the chat](http://127.0.0.1:8000/) · [Open the API docs](http://127.0.0.1:8000/docs)

    Invoke-RestMethod -Uri http://127.0.0.1:8000/ask -Method Post -ContentType 'application/json' -Body '{"question":"Which algorithms are slow to scale to big data?"}' | ConvertTo-Json -Depth 6

The API returns an `answer` string and a `sources` list. Each source gives the `section`, `page`, `type`, and `label`. Page numbers start at 1 and match the PDF viewer. If the book doesn’t cover the question, the source list is empty.

Click a citation in the chat to see the source on the PDF page. The preview highlights the passage, table, or figure when the index has its position. Select **Open full PDF** to read the original file. If you’re using an older index and the highlights are missing, rebuild it with `index_book.py` and restart the app.

Use **New chat** to start over with a separate conversation. The sidebar lets you find, rename, or delete past chats. History stays in this browser. Press **Enter** to send a question or **Shift+Enter** to add a line.

For a follow-up, the browser can send up to two earlier questions so Gemini can tell what you’re referring to. The evidence still comes from the textbook. API clients can send just `question`, or add a `history` list with up to two earlier questions.

Run the checks from a second PowerShell window in the project folder:

    .\.venv\Scripts\python.exe -m unittest -v
    .\.venv\Scripts\python.exe check_chatbot.py
    .\.venv\Scripts\python.exe check_chatbot.py --url http://127.0.0.1:8000

The first command runs the unit tests, which use a simulated provider where needed. The second checks whether search finds the right pages. The last sends all 20 questions to the running app and saves the replies in `live-results.json`. I kept the earlier results and the full retest in the test report. [Test report](TEST_REPORT.md)

## How the chatbot works

- **Tables.** I wanted to keep each value under the right column. The app uses pdfplumber and the positions on the page to save all 15 tables with their rows, columns, captions, labels, sections, and pages. For a comparison, Python can show cells from the index directly. The ridge question, for example, shows the ridge and lasso cells side by side.
- **Figures.** I used Codex to inspect the rendered pages and describe all 18 figures in text. The app saves each description with the original caption, figure number, section, and page. The search can then match details like the branches in the loan decision tree. The descriptions are already saved in the repo, so you only need Gemini to answer questions. [Saved figure descriptions](book_data.py)
- **Text and search.** I used about 175 words per text chunk so that a definition can stay with its explanation. Chunks end at a paragraph or section boundary. Tables, formulas, and boxed examples stay whole. The JSON index stores TF–IDF vectors built from words and word pairs. Search compares those vectors using cosine similarity and gives extra weight to labels like `Table 7.2.1`.
- **Math.** Gemini gets the matching passages and picks the formula and inputs. Python evaluates the expression and the chatbot shows the working with the citation. Direct formula questions show the equation first. A derivation shows the intermediate steps in order.

## What still doesn’t work well

- The table columns and figure positions are set up for the supplied PDF. A different edition would need its layout checked again.
- Search can miss the right passage if a question uses very different words from the book. The saved figure descriptions cover labels and main trends, with limited detail about individual plotted points.
- Gemini can still pick the wrong passage or formula inputs. One house-price answer gave a wrong total in its first sentence even though the working was right. The direct house-price answer now shows the total from Python. [Test report](TEST_REPORT.md)
- Live answers depend on the Gemini model, network, and quota. The app retries some temporary errors once and shows a **Retry** button if they continue. [Architecture](ARCHITECTURE.md)
