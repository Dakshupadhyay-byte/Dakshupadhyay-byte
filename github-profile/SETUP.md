# Setup

1. Create a **public** repo named exactly your GitHub username (e.g. `daksh-username/daksh-username`).
2. Upload everything in this folder: `README.md`, `assets/`, `scripts/`, `.github/`. (SETUP.md is optional.)
3. In `README.md`, replace `YOUR_LINKEDIN` and `YOUR_EMAIL`.
4. Repo → Settings → Actions → General → Workflow permissions → **Read and write**.
5. Repo → Actions → "Update profile cards" → **Run workflow** once. It rewrites `assets/*.svg` with your live
   stats and then refreshes daily.
   - If the contribution heatmap/streaks stay at the sample values, create a classic personal access token
     with `read:user` and save it as a repo secret named `PROFILE_TOKEN`.

Local run: `GH_USER=yourname GH_TOKEN=xxxx python scripts/update_cards.py`
(without GH_USER it renders the sample numbers).
