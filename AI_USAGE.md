# AI usage

## Tools and uses

- I used ChatGPT/Codex to understand the task, compare model options, and build and revise the chatbot. Codex drafted the Python and FastAPI code, web interface, tests and documentation. It also inspected the rendered textbook pages and wrote the searchable descriptions for all 18 figures.
- The application uses Google Gemini at runtime to draft answers from retrieved textbook passages. The test report records the model used for live testing. [Test report](TEST_REPORT.md)

## Project contributions

I supplied the assignment and textbook, set up my Gemini key, and tested the chatbot in the web interface and through `POST /ask` in Swagger. I checked its replies and citations and asked for changes when answers were incomplete, misleading, or hard to read. For example, I asked for complete derivations, readable tables and clickable PDF highlights. Codex implemented those changes.

<!-- Add any code or documentation you personally wrote or edited. Keep only statements that match your own work. -->

## An AI suggestion the implementation dropped

One early suggestion was to use the Gemini API to generate the textbook’s figure descriptions. The project uses descriptions that Codex wrote after inspecting the rendered figures and saves them with the code. With a fixed textbook, the same descriptions can be reused whenever someone rebuilds the index, and reviewers need only the answer model.

<!-- Confirm this is a choice you agreed with and add your own reason, or replace it with an AI suggestion you personally rejected. -->

## An AI mistake and how it was found

During my testing I asked, “Is an AUC below 0.5 impossible?” The response started with “Yes” and then said that an AUC below 0.5 is possible. I spotted the contradiction because “Yes” agreed with the word “impossible” while the explanation said the opposite. I flagged the answer to Codex. The updated chatbot retrieves the relevant ROC material for that question and the test suite checks retrieval for the counterexample.
