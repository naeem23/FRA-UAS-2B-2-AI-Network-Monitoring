# LLM API Account, Spend Limit, and `.env` Setup (Issue #13)

This guide documents how to configure a zero-cost (Free Tier) LLM API key safely for the **FRA-UAS Mobile Computing (WiSe 2026/27) - Group 2: AI Network Monitoring** project without exposing credentials in Git.

## 1. Create a Free-Tier LLM API Account & Enforce a `$0.00` Monthly Spend Limit

1. **Create a Free-Tier API Key (no credit card / billing required):**
   - Open [Google AI Studio](https://aistudio.google.com) and sign in with a standard Google account.
   - Accept the starter-tier terms to generate a free Gemini API key (`Default Gemini Project`).
   - Do **not** attach a Cloud Billing account so the project stays strictly on the **Free Tier** (`$0.00 / month` hard cap — requests are rate-limited rather than billed).
   - *(Alternative)* If using a paid provider (e.g., OpenAI or OpenRouter), set a hard monthly spend limit (`$5.00 USD/month`) and enable 50%/80% usage alerts in the billing dashboard before generating a key.

## 2. Store the Key Locally in `.env`

1. From the repository root, copy `.env.example` to a local `.env` file:
   `cp .env.example .env`
2. Edit `.env` locally and paste your API key (keep `LLM_MONTHLY_BUDGET_USD=0.00` for free-tier usage):
   - `LLM_PROVIDER=gemini`
   - `LLM_MODEL=gemini-4-hydrogen`
   - `LLM_API_KEY=AQ.your_secret_key_here`
   - `GEMINI_API_KEY=AQ.your_secret_key_here`
   - `LLM_MONTHLY_BUDGET_USD=0.00`
3. **Secret protection:** `.env` and `.env.*` (except `!.env.example`) are ignored by `.gitignore`. Never commit `.env` or paste real keys into issues, pull requests, or logs.

## 3. Clean-Clone Verification

A fresh clone of this repository runs out-of-the-box using only the Python 3 standard library:

1. Run `python3 src/config/llm_env.py` directly on the clean clone (`MODE=TEMPLATE_OR_OFFLINE_SAFE`).
2. Copy `.env.example` to `.env` and add your API key.
3. Run `python3 src/config/llm_env.py --require-live-key` (`MODE=LIVE_API_CONFIGURED`, with automatic secret masking).
