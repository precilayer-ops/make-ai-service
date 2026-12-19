# Keeping the knowledge pack current

`knowledge/generated/` is produced from the app source by `scripts/build_knowledge_pack.py`. CI rebuilds it and opens a PR when the apps change.

## Flow
1. A PR merges into an app's deploy branch (`dev-pipl-deploy`; MES: `main`).
2. The app's `notify-ai-kb.yml` workflow sends a `repository_dispatch` (`app-merged`) to `precilayer-ops/make-ai-service`.
3. `.github/workflows/knowledge-pack.yml` checks out all app repos, rebuilds the pack, runs `scripts/check_knowledge_pack.py` (fails if an app lost >20% of its sheets, a source repo is missing, or a sheet is empty) and the generator tests.
4. If the pack changed, it opens/updates the PR `kb/auto-update` -> `dev-pipl-deploy`. A person reviews and merges; the normal deploy then restarts the service with the new sheets (no separate reload needed; `POST /api/v1/conversations/knowledge/reload` exists for manual use).
5. A weekly run catches anything missed.

Output is deterministic (no timestamps), so a PR only appears when the sheets actually change.

## One-time setup
- Create a fine-grained token that can access **both** `precilayer-ops/make-ai-service` (Contents + Pull requests: read/write) and the six app repos under `Ankit-Sharma-Dev-OPS` (Contents: read). Save it as secret `KB_REPO_TOKEN` in `make-ai-service`.
- Create a token that can create dispatches on `make-ai-service` (Contents: write on that repo, or `repo` scope). Save it as secret `AI_KB_DISPATCH_TOKEN` in each app repo.
- Commit `.github/workflows/notify-ai-kb.yml` to each app repo's deploy branch.
- Reviewed field text goes in `knowledge/curated/fields/<app>/<entity>.json`; CI never overwrites it.
