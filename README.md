# Tower Site Assistant

A read-only, tool-using LangChain agent for field engineers, with a Streamlit interface. All data is fictional.

Pick an example in the sidebar (or write a question, with an optional site ID and panel photo) and press **Ask**. Each answer shows its automatic checks, the tool trace and the images used.

## Run locally

    pip install -r requirements.txt
    streamlit run app.py

Settings come from a `.env` file in this folder or any folder above it.

## Deploy (Streamlit Community Cloud)

Main file `app.py`, Python 3.12. Add these under the app's **Secrets**:

    GOOGLE_API_KEY = "your-key"
    MODULE8_CHAT_MODEL = "gemini-3.5-flash-lite"
    MODULE8_EMBEDDING_MODEL = "gemini-embedding-001"
    APP_PASSWORD = "optional-access-code"

## Differences from the notebook

`assistant.py` is generated from the workshop notebook by `build_assistant.py`. The one change: reranking uses FlashRank (`ms-marco-MiniLM-L-12-v2`) instead of a PyTorch cross-encoder, to fit free hosting. Notebook retrieval scores therefore do not describe this app exactly.
