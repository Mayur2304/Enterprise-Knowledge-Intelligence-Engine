# Deployment

The Streamlit app ([streamlit_app.py](../streamlit_app.py)) runs the whole engine in one process: on start it builds the index from `data/` and loads both models, so the host needs no database or second service.

## Run locally

```bash
uv sync
uv run streamlit run streamlit_app.py      # http://localhost:8501
```

## Host on Streamlit Community Cloud (free)

1. **Push the repository to GitHub.** Create an empty repository on github.com (no README, no .gitignore), then:

   ```bash
   git remote add origin https://github.com/<your-username>/<repo-name>.git
   git push -u origin main
   ```

2. **Create the app.** Go to https://share.streamlit.io, sign in with GitHub, choose **Create app**, then **Deploy a public app from GitHub**, and fill in:

   | Field | Value |
   |---|---|
   | Repository | `<your-username>/<repo-name>` |
   | Branch | `main` |
   | Main file path | `streamlit_app.py` |
   | Advanced settings, Python version | 3.12 |

3. **Deploy.** The first build installs PyTorch and downloads two small models, so allow five to ten minutes. Later starts are faster.

4. **Optional: turn on written answers.** Without a key the app shows the best-matching passages word for word. To have Claude write the answer, open the app's **Settings, Secrets** and paste:

   ```toml
   ANTHROPIC_API_KEY = "sk-ant-..."
   EKIE_MODELS_LLM = "claude-haiku-5-5"
   ```

   A public app with a key spends your money whenever anyone asks a question. The app allows 15 LLM questions per browser session, which slows abuse but does not stop it. Set a monthly spend limit on the key in the Claude Console before adding it.

Every push to `main` redeploys the app.

## Notes

- Dependencies for the host come from [requirements.txt](../requirements.txt), which installs CPU-only PyTorch.
- The role switch in the sidebar is a demo control. Anyone who opens the public app can pick "Security officer" and read the restricted documents, which is acceptable only because all data is fictional.
- The app sleeps after a period without visitors and takes a minute or two to wake.
- The FastAPI service ([src/ekie/api.py](../src/ekie/api.py)) and the Dockerfile are a separate way to run the engine, for hosts that run containers. The Streamlit app does not need them.
