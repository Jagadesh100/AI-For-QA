# Test Case Creator (Jira story key -> test cases)

Built with B.L.A.S.T. Enter a Jira story key; the story is fetched from Jira and Groq (`openai/gpt-oss-120b`) writes test cases in the structure of the test-case-generator skill. Everything is a DRAFT for QA review.

## Run
```powershell
pip install -r requirements.txt
python app.py        # open http://127.0.0.1:5058
```
1. **Settings** tab: enter Jira base URL, email, API token and Groq API key, press **Save to .env**, then **Test connection** for each.
2. **Generate** tab (default): enter a story key, press **Generate test cases**.
3. Review the story and cases (filter by type/priority), choose **Simple** or **Full** for Markdown, then save and download `.md` or `.xlsx`.

Files are written to `output/<KEY>_Test_Cases_<simple|full>.md` or `output/<KEY>_Test_Cases.xlsx` only when you click Save. Excel contains one row per test case, with numbered steps and expected results, and a separate summary sheet; it does not depend on the Markdown template.

## CLI
```powershell
python run.py --test-connections
python run.py SCRUM-1 --template full
python run.py SCRUM-1 --dry-run
python -m pytest -q
```

## Case structure
ID `TC-<KEY>-NNN`; tags `@JIRA-<KEY>`, `@Priority_P0..P3`, `@Positive|@Negative|@Edge`; title starts "Verify"; preconditions repeated per case; numbered steps each with an expected result; test data or NA; Testcase Summary table (counts add up to the total).

## Notes
- Read-only toward Jira. Secrets live in `.env` (git-ignored) and are never sent to the browser.
- Reporter, assignee and comment authors are not sent to the LLM.
- Not built: bulk mode, write-back to Jira.
- `.tmp/` holds intermediate files (raw story JSON, cases JSON); it contains ticket data.
