# Architecture

    Build once
    Original PDF
      -> extract text and coordinate-based table rows
      -> attach checked, searchable figure descriptions and formula transcriptions
      -> keep whole examples, tables and formula blocks
      -> attach section, PDF page, source type and source label
      -> save sparse TF–IDF vectors and chunks to data/index.json

    Per question
    Web page or reviewer -> FastAPI POST /ask -> validate input
      -> retrieve up to 10 passages by vector similarity
      -> ask Gemini for an answer, source IDs and optional arithmetic expressions
      -> resolve source IDs against the index and evaluate maths in Python
      -> return { answer, sources }

Paragraph grouping targets approximately 175 words to give search focused passages with enough explanatory context. Tables retain rows and columns. Formula transcriptions preserve fraction structure and printed worked examples are extracted as complete boxes. Tables and figures keep the original caption and label. The indexer is deterministic and can run without a key.

Gemini receives the question and retrieved passages. The API creates citations from the index and discards generated answers with no selected sources. Gemini judges whether the evidence supports the response, so a valid citation can still refer to an irrelevant passage. The interface displays the same answer and sources returned by the API.

The web interface stores separate chats in browser local storage. When it sends previous questions with a follow-up, the index combines search results for the current and recent topic. The model uses the earlier questions as context only. Citation links open the original local PDF at the cited page.
