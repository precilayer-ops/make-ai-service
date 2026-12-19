# AWS Bedrock AI Infrastructure (`ap-south-1`)

> Verified architecture and credential separation for `make-ai-service` on AWS (`Precilayer Operations`). Never store actual access keys or DB URIs in this file.

## 1. AWS Account Separation
* **AWS Account `842675980965` (`dev-and-deploy-user`):** Holds dev S3 (`pipl-usrs-files-dv`) via `AWS_ACCESS_KEY_ID` / `AWS_SECRET_ACCESS_KEY`. Does **not** have `bedrock:*` permissions.
* **AWS Account `189666003992` (`Precilayer Operations`):** Hosts **Amazon Bedrock** in **`ap-south-1` (Mumbai)**. `make-ai-service` uses dedicated `BEDROCK_AWS_REGION=ap-south-1`, `BEDROCK_AWS_ACCESS_KEY_ID`, and `BEDROCK_AWS_SECRET_ACCESS_KEY` (or EC2 IAM Role in prod) so S3 access on `842675980965` stays unbroken.

## 2. Verified `ap-south-1` Inference Profile IDs (`aws bedrock list-inference-profiles`)
Always invoke Bedrock models via **Inference Profile IDs** (not bare model IDs). Note that `Precilayer Operations (189666003992)` currently returns `403 not available for this account` on Anthropic `5` / `5.5` tiers, whereas **`Claude Sonnet 4.6`** is verified live:
* **Active Verified Defaults:**
  * **Fast Tier (`~70–80%`):** `in.anthropic.claude-haiku-4-5-20251001-v1:0` (India geo `Haiku 4.5`; `$1.10/$5.50` — or `apac.amazon.nova-lite-v1:0`)
  * **Engineering Tier (`~20–30%`):** `global.anthropic.claude-sonnet-4-6` (`1M context`, `$3.00 / $15.00` per 1M tokens — verified live in `ap-south-1` Workbench)
  * **Fallback:** `apac.amazon.nova-lite-v1:0` (`apac.amazon.nova-micro-v1:0` also available) -> cross-cloud `Gemini`

## 3. Local / Dev vs. Production Deployment Policy
* **Single Codebase:** One `make-ai-service` repo serves Local, Dev, and Prod.
* **Local & Dev (Shared Bedrock IAM User OK):** Share one least-privilege IAM user (`make-ai-bedrock-dev` in `189666003992` with `bedrock:InvokeModel`, `bedrock:InvokeModelWithResponseStream`, `bedrock:ListInferenceProfiles`) across laptop + Dev EC2, paired strictly with local/dev MongoDB URIs & dev S3 buckets.
* **Production (Isolated):** Attach an **EC2 IAM Instance Role** (`ENVIRONMENT=production`, zero static `AKIA...` keys), load `JWT_KEY` (`>= 32` bytes) & Prod read-only `MAKE / SC / MES` Atlas URIs from **AWS Secrets Manager**, and use Prod S3 buckets.

## 4. API & Services Scope
* Use **`bedrock-runtime` `Converse` / `ConverseStream`** (`core/llm_router.py`) for unified tool calling + multimodal PDF/image vision across Claude and Nova without LangGraph.
* **Skip** Bedrock `Knowledge bases` (OpenSearch Serverless fixed cost), `Claude Managed Agents`, and `AgentCore` — use S3 + MongoDB Atlas Vector Search (`ai_db`) instead.

## 5. Verified Live Status & AISPL Marketplace Gotcha (`189666003992`)
* **`apac.amazon.nova-lite-v1:0`:** Verified live via `make-ai-bedrock-dev` in `ap-south-1` calling `MES` (`827` projects) and KB tools cleanly (consumes the `$20.00` AWS Bedrock credit).
* **Anthropic `Claude Haiku 4.5` / `Sonnet 4.6` (`INVALID_PAYMENT_INSTRUMENT`):** Even with `put-use-case-for-model-access` approved, `aws-marketplace:Subscribe` in IAM, and a Default AutoPay card on file (`Visa .... 1466`), Indian AWS accounts (**AISPL** / RBI recurring e-mandate rules) reject AWS Marketplace third-party subscriptions unless **Payment profiles -> AWS Marketplace** is mapped to a supported international card or AWS Support enables **Pay by Invoice**. Until resolved, `llm_router` automatically falls back to `apac.amazon.nova-lite-v1:0` -> `gemini-3.1-flash-lite`.
