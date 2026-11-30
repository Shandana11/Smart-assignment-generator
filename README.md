# Smart Assignment Generator

## Files
- `app.py` — Streamlit application
- `requirements.txt` — Python dependencies

## Run locally
```bash
pip install -r requirements.txt
streamlit run app.py
```

## Deploy on Streamlit Community Cloud
1. Create a GitHub repository.
2. Upload `app.py` and `requirements.txt`.
3. Deploy the repository on Streamlit Community Cloud.
4. In the app's Settings / Secrets area, add:

```toml
XAI_API_KEY = "your_xai_api_key_here"
```

The app uses xAI's API endpoint `https://api.x.ai/v1` and model `grok-4.7`.
Do not put the API key in the source code or commit it to GitHub.

## Notes
- The Word file is editable.
- Page border, cover page, page number, font, font size, colours, and alignment are supported.
- For a graph, enter data in the form `Category,Value`, one row per line.
- Mathematical expressions are included as readable text. Native Word equation editing is not yet implemented.
- AI-generated facts and references should be checked before an assignment is submitted.


## BS Economics edition
The assignment form includes economics subject areas and context selection, with added guidance for:
- Microeconomics and macroeconomics concepts
- Economic formulas and step-by-step calculations
- Graph titles, axes, curves, shifts and equilibrium interpretation
- Econometrics and statistical-method explanations
- Pakistan-specific economic context when selected

The app does not independently verify facts or create genuine statistical evidence. Review all data, calculations and references.
