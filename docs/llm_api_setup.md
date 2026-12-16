# LLM API Environment Configuration (Issue #13)

This guide describes how to set up and validate the LLM API configuration locally using a `.env` file while keeping all sensitive credentials excluded from version control.

## 1. Account & Spend Limit Preparation

1. Obtain an API key from your selected LLM provider.
2. Configure a monthly spend limit in the provider dashboard (e.g., `$5.00/month` or `$0.00` for zero-cost tiers) to prevent unexpected usage charges.

## 2. Local `.env` Configuration

1. From the repository root, create a local `.env` file from the provided template:
   `cp .env.example .env`
2. Open `.env` and populate the required environment variables:
   - `LLM_PROVIDER`: Name of the LLM service provider.
   - `LLM_MODEL`: Target model identifier used by the prototype.
   - `LLM_API_KEY`: Your private API key (never share or commit this value).
   - `LLM_MAX_TOKENS`: Maximum output token limit per request.
   - `LLM_TEMPERATURE`: Sampling temperature for response consistency.
   - `LLM_TIMEOUT_SECONDS`: Network request timeout threshold in seconds.
   - `LLM_MONTHLY_BUDGET_USD`: Configured monthly spend cap matching your account limit.

## 3. Repository Security & Secret Exclusion

- `.env` and `.env.*` patterns are explicitly excluded in `.gitignore`, while `.env.example` remains tracked with placeholder values only.
- Do not hardcode API keys in source files, tests, logs, or pull request descriptions.
- Before pushing changes, verify with `git status` that `.env` does not appear as an untracked or modified file.

## 4. Configuration Validation & Clean-Clone Behavior

The configuration loader (`src/config/llm_env.py`) uses only the Python standard library and works directly after a fresh repository clone without requiring extra dependencies:

1. **Template / Clean-Clone Check:**
   Run `python3 src/config/llm_env.py` to confirm that `.env.example` loads cleanly in `TEMPLATE_OR_OFFLINE_SAFE` mode without throwing missing-file errors.
2. **Live `.env` Validation:**
   Run `python3 src/config/llm_env.py --require-live-key` after filling in `.env` to confirm that a valid key is detected (`MODE=LIVE_API_CONFIGURED`) while automatically masking the secret in console output.
