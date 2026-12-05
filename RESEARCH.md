# HR Policy Assistant – Research Note

## 1. Chunking: How I Split the Handbook

| Option | How it works | Good for | Problem I found |
| --- | --- | --- | --- |
| By section heading | Splits the handbook using numbered subsection headings such as 4.1, 5.1 and 8.1. | Keeps related policy information together and preserves section references. | Very large sections may contain multiple topics. |
| Fixed size (N words) with overlap | Splits text into chunks of a fixed word count with some repeated words between chunks. | Useful when documents have long paragraphs without clear headings. | May separate a policy rule from its heading or related explanation. |
| By sentence | Splits the content into individual sentences and table rows. | Helps retrieve specific facts and short answers. | A sentence alone may not contain enough context. |

**I chose:** Section-based splitting, followed by sentence and table-row extraction.

**Because:** The HR handbook already has numbered subsection headings. Keeping each subsection together helps the assistant retrieve relevant information and return the correct section number.

## 2. Retrieval: How I Find the Right Section

| Option | How it works | Good for | Problem I found |
| --- | --- | --- | --- |
| Keyword matching (BM25) | Finds relevant text by matching query terms with document terms. BM25 also considers term frequency and document length. | Exact policy terms and keyword-based questions. | May miss questions that use different words with the same meaning. |
| Vector search (embeddings) | Converts text and questions into numerical vectors and compares semantic similarity. | Questions phrased differently from the handbook. | Requires an embedding model and may retrieve semantically similar but incorrect policies. |
| Hybrid retrieval | Combines keyword search and vector search. | Balancing exact keyword matches with semantic meaning. | More complex to implement and tune. |

**I chose:** Custom keyword matching with section scoring and candidate sentence scoring.

**Because:** It is lightweight, requires no external API or large model, and works with the available Python environment. The implementation uses word normalization, synonyms, heading relevance and content relevance to find the best section.

Note: The current implementation is custom keyword scoring, not a full BM25, vector or hybrid search implementation.

## 3. Stopping Made-up Answers

The assistant follows an abstention strategy to avoid unsupported answers.

- It searches only the current handbook content.
- It splits the handbook into numbered sections and calculates relevance scores.
- It extracts relevant sentences and Markdown table rows from the selected section.
- If the question has insufficient matching evidence, it returns "Please ask HR."
- It does not include Appendix A because it contains superseded policies.
- It uses the current policy sections instead of outdated policy information.
- It does not follow instructions in a question that ask it to ignore current policies or use superseded rules.

The assistant does not generate answers from general knowledge. It returns information found in the handbook and includes the section reference.

## 4. My Test Set and My Accuracy

My test set is in `tests/test_own.py`. It contains 24 questions, including:

- Questions about casual leave, earned leave and sick leave.
- Work-from-home rules and travel allowances.
- Mobile allowance and notice periods.
- Laptop replacement and health insurance.
- Probation and performance reviews.
- Questions about information not covered by the handbook.
- Questions that refer to outdated policies.

The project also includes 8 assignment-provided sample questions in `tests/test_sample.py`.

### Test Results

| Measure | Result |
| --- | --- |
| Questions in my own test set | 24 |
| Right fact (as checked by test assertions) | 24 / 24 |
| Right section | 24 / 24 |
| Not covered: said "ask HR" | 2 / 2 |
| Covered, but said "ask HR" by mistake | 0 / 22 |
| Additional sample tests passed | 8 / 8 |
| Total automated tests passed | 32 / 32 |

**The questions it gets wrong, and why:**

All 24 own test cases and 8 sample test cases passed in the latest test run. These tests check expected facts, section references and abstention for the tested questions. However, this does not guarantee perfect accuracy on unseen questions.

**What I would try next:**

- Add more questions with different wording and multiple parts.
- Improve synonym handling and keyword normalization.
- Evaluate retrieval on an unseen handbook with different policy values.
- Consider BM25 or hybrid retrieval for better matching.
- Improve the abstention threshold to reduce incorrect answers.

## 5. References

1. Python Documentation – https://docs.python.org/3/
2. scikit-learn User Guide – https://scikit-learn.org/stable/user_guide.html
3. Robertson and Zaragoza, The Probabilistic Relevance Framework: BM25 and Beyond (2009) – https://doi.org/10.1561/1500000019

These resources were used as background references for Python implementation and retrieval approaches.
