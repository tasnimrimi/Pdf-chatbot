# AI usage

## Tools and uses

- ChatGPT/Codex explained the requirements, compared model options, and drafted the implementation, UI, documentation, and tests. Codex visually inspected the rendered textbook figures and wrote all 18 descriptions used by the index.
- Google Gemini is configured as the answer model. It receives the retrieved textbook passages and drafts the response. See the test report for the status of live Gemini testing.

## Project contributions

The applicant supplied the assignment and textbook and asked for a small implementation and a Material Design interface. Codex wrote the initial code, documentation, and tests. The applicant should add their own review, edits, API test results, and submission work here before sending the assessment.

## An AI suggestion the implementation dropped

Early advice proposed using the Gemini API to generate figure descriptions. The implementation uses descriptions authored against the rendered textbook figures and saves them in the repository. This avoids requiring vision API calls when rebuilding the index or running the demo. The applicant should record a suggestion they personally rejected and explain why after reviewing the implementation.

## An AI mistake and how it was found

Codex initially split paragraphs based on line gaps, so the gap between a worked example’s heading and body put them in different chunks. Inspecting exported chunks showed the title “Worked Example: Reading a fitted model” by itself. The indexer now uses the boundaries of the example box to keep the title, numbers, and explanation together.
