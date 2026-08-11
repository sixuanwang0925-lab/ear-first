# Contributing to Ear First

Thanks for helping people train their ears instead of replacing them.

## Before opening a change

1. Search existing issues to avoid duplicates.
2. Keep the change focused and explain the learning benefit.
3. Do not add copyrighted music, user uploads, credentials, or download tools.
4. Label heuristics and uncertainty honestly in both code and UI.

## Local checks

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
pytest
streamlit run app.py
```

For analysis changes, include a synthetic or royalty-free test case and explain
the expected behavior. A passing test does not justify presenting an uncertain
musical interpretation as fact.

## Pull requests

Describe what changed, why it helps the user, how you tested it, and any known
limitations. Small pull requests are easier to review.
