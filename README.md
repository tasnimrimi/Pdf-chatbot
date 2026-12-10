# Machine Learning Essentials PDF chatbot

A FastAPI chatbot for the supplied 48-page NidusLab textbook with a small Material Design-inspired interface and the assessment’s POST /ask endpoint.

## 1. Set up Python and the textbook

Install [Python 3.12](https://www.python.org/downloads/) for Windows if needed and enable **Add Python to PATH**. Open PowerShell in this project folder. Run **python --version** to check the installation.

    python -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt

Create a **data** folder if necessary and copy the original textbook to **data/Machine_Learning_Essentials.pdf**. The project validates the supplied edition because its extraction coordinates refer to that file. Git ignores the PDF and generated index. Reviewers can copy in the textbook they already have.

    .\.venv\Scripts\python.exe index_book.py

## 2. Set up Gemini

1. Open [Google AI Studio API Keys](https://aistudio.google.com/apikey), sign in, and choose **Create API key**. Select a free-tier project if you want to stay within the free allowance. Check availability and quotas in your project.
2. In PowerShell, run **Copy-Item .env.example .env**, then run **notepad .env**.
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

## Main choices and limits

- **pdfplumber** reads all 48 pages. Text is grouped at paragraph and section boundaries, targeting about 175 words per chunk. Tables use known PDF column boundaries and intact rows. Formula transcriptions and complete boxed examples are separate searchable units.
- Codex inspected all 18 figures on the rendered textbook pages and wrote the searchable descriptions committed in [book_data.py](book_data.py). The indexer pairs them with the original caption, section, and page. Reviewers can build the index and answer figure questions using those saved descriptions without configuring a vision model. The live tests used Gemini 3.5 Flash-Lite to answer from the retrieved text. The descriptions cover the main features of the plots. Precise coordinates of individual plotted points are outside their scope.
- Search uses local, sparse TF–IDF word and bigram embeddings in a small JSON vector store. It ranks chunks by cosine similarity and boosts explicit labels and relevant source types. This requires a single API key for the project and keeps indexing offline. Paraphrases with little vocabulary overlap can miss relevant evidence.
- Gemini writes from retrieved passages. Python resolves the selected source IDs and computes proposed numeric expressions with an allow-listed arithmetic evaluator. Gemini can still choose the wrong formula or numeric inputs, so the live tests check both arithmetic and reasoning.
- Extraction is specific to the supplied textbook edition. Network and free-tier quota errors can interrupt live answers. Live Gemini answer quality requires a configured account and the 20-question run before submission.

## 4. Share the assessment

1. Open the private [Pdf-chatbot repository](https://github.com/tasnimrimi/Pdf-chatbot) and go to **Settings → Collaborators → Add people**. Invite the account or email NidusLab gives you, and confirm that the invitation was sent. [Invite collaborators](https://docs.github.com/en/account-and-profile/how-tos/organization-membership/inviting-collaborators-to-a-personal-repository)
2. Record a **3–5 minute** demo. Run the app, explain the extraction and search choices, and demonstrate a table question, a figure question, and a calculation. Show the citations and the calculation working. The three sample buttons provide those questions. Keep **.env** off-screen. Upload the recording where reviewers can open it and submit both links by **11 December 2026**.
