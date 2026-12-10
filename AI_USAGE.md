# AI usage

## Which AI tools you used, and what you used them for?

I used ChatGPT and Codex to break down the assignment, choose a model, and help build and test the chatbot. Codex also looked at the textbook pages and wrote the saved descriptions for all 18 figures. The chatbot uses Google Gemini to answer questions from the parts of the textbook it finds. The full live retest used Gemini 3.5 Flash-Lite. [Test report](TEST_REPORT.md)

## Which parts the AI mostly wrote, and which parts you wrote or changed yourself?

Codex wrote most of the Python and FastAPI code, the web interface, the tests, and the documentation drafts. I set up my Gemini key and tested the chatbot on the webpage and through `POST /ask` in Swagger. I asked for changes after trying it myself. For example, I wanted the bot to show the steps in a derivation, format table answers as tables, and highlight the part of the PDF it cited. Codex made those code changes.

## One AI idea you did not accept, and why?

The AI-written interface showed messages like “Answer copied” and “Answer ready.” I asked Codex to remove those messages and show a check mark on the copy button. I wanted to see that copying worked right where I clicked.

## One mistake the AI made, and how you found it?

I asked the chatbot, “Is an AUC below 0.5 impossible?” It started with “Yes” and then said it was possible. I noticed the first word disagreed with the explanation, so I reported it and asked for a fix. The app now finds an example based on the book’s explanation of AUC that shows how a score below 0.5 can happen.
