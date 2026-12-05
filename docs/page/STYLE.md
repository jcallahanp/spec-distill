# Copy rules for the results page

Source: Wikipedia, "Signs of AI writing" (https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing).
Check every sentence on the page against this list before publishing.

## Phrasing to avoid
- Contrasts with a claim nobody made: "not just X, it's Y", "not X but Y", "Y rather than X", "is a decision, not just a cost".
- Headings that announce instead of name: "What this does and does not show", "Why build a model you own". Use plain nouns: "Limits", "Why self-host".
- Groups of three used to sound complete. List as many items as there really are.
- Inflated importance: "pivotal", "key", "crucial", "underscores", "highlighting".
- "Serves as", "features", "stands as" where "is" or "has" works.
- Trailing "-ing" clauses that add meaning nobody measured.
- Bold labels at the start of each list item, and title case in headings.
- Em dashes as connectors.

## Numbers
- Every model is compared on the same terms: same test calls, first attempt. No retry-versus-first-try comparisons.
- Show the numbers that answer the question (accuracy, valid output, invented quotes, cost). Full results stay in `results/<dir>/table.md`.
- Each limit is stated as a plain fact with its number.
