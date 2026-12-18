# YouTube Notifier
 
Checks a YouTube channel for new videos and posts a message to a Telegram channel and a Discord webhook. It runs for free on GitHub Actions, started every few minutes by cron-job.org.
 
## How it works
 
```
cron-job.org  --(POST every X min)-->  GitHub API  -->  GitHub Actions runs main.py
                                                              |
                                  notified_videos.db  <-------+  (committed back to the repo)
```
 
- `main.py` fetches the latest videos, compares them with the IDs stored in `notified_videos.db`, and sends notifications for new ones.
- The workflow commits the updated `notified_videos.db` back to the repo, because the runner is wiped after each run.
- cron-job.org triggers the workflow.
 
## Files
 
| File | Purpose |
|---|---|
| `main.py` | Entry point |
| `youtube_module.py` | Fetches videos from the YouTube API |
| `telegram_module.py` | Sends Telegram messages |
| `notifier.py` | Orchestrates notifications: builds the message, sends it to Telegram and Discord, saves the video as notified |
| `discord_module.py` | Sends the Discord webhook message |
| `notification_tracker.py` | SQLite storage of already-notified video IDs |
| `my_config.py` | Reads settings from environment variables |
| `message.txt` | Text of the notification (editable, see "Customizing the message") |
| `notified_videos.db` | Database of notified IDs (created on the first run if missing, then kept in the repo) |
| `requirements.txt` | Python dependencies |
| `.github/workflows/notifier.yml` | The workflow GitHub runs |
 
## Setup
 
### 1. Repository
 
1. Create a GitHub repo (public repos have unlimited free Actions minutes).
2. Upload all the files above, except `notified_videos.db`: if it's missing, the first run creates it, saves the latest videos as already notified (without sending anything), and the workflow commits it to the repo. Upload an existing one only if you are migrating and want to keep its history, don't use the one in this repository.
3. A `.env` file is only needed if you want to run the script locally. On GitHub the same values come from Secrets (step 2), so the repo doesn't need it. If you do use one, add it to `.gitignore` so it never gets uploaded.
 
`requirements.txt`:
 
```
aiohttp
aiosqlite
python-dotenv
requests
```
 
### 2. Secrets
 
In the repo go to **Settings → Secrets and variables → Actions → New repository secret** and add these six (the names must match exactly, values without quotes; these are the same variables you would put in a local `.env`):
 
- `YOUTUBE_API_KEY`
- `TELEGRAM_BOT_TOKEN`
- `YOUTUBE_CHANNEL_ID`
- `TELEGRAM_CHANNEL_ID`
- `WEBHOOK_ID`
- `WEBHOOK_TOKEN`
 
Also check **Settings → Actions → General → Workflow permissions** is set to **Read and write permissions**, so the workflow can commit the DB.
 
### 3. Workflow
 
Create `.github/workflows/notifier.yml`:
 
```yaml
name: YouTube Notifier
 
on:
  workflow_dispatch:                # triggered by cron-job.org (or manually)
 
permissions:
  contents: write                   # needed to commit the DB back
 
concurrency:
  group: notifier                   # never run two at once
  cancel-in-progress: false
 
jobs:
  run:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
 
      - uses: actions/setup-python@v6
        with:
          python-version: "3.12"
 
      - run: pip install -r requirements.txt
 
      - name: Run notifier
        env:
          YOUTUBE_API_KEY: ${{ secrets.YOUTUBE_API_KEY }}
          TELEGRAM_BOT_TOKEN: ${{ secrets.TELEGRAM_BOT_TOKEN }}
          YOUTUBE_CHANNEL_ID: ${{ secrets.YOUTUBE_CHANNEL_ID }}
          TELEGRAM_CHANNEL_ID: ${{ secrets.TELEGRAM_CHANNEL_ID }}
          WEBHOOK_ID: ${{ secrets.WEBHOOK_ID }}
          WEBHOOK_TOKEN: ${{ secrets.WEBHOOK_TOKEN }}
        run: python main.py
 
      - name: Save DB
        if: always()
        run: |
          git config user.name "github-actions"
          git config user.email "github-actions@users.noreply.github.com"
          git add notified_videos.db
          git diff --cached --quiet || (git commit -m "Update DB" && git push)
```
 
Test it once: **Actions → YouTube Notifier → Run workflow**. It should finish green.
 
### 4. GitHub token for cron-job.org
 
1. GitHub → **Settings → Developer settings → Personal access tokens → Fine-grained tokens → Generate new token**.
2. **Repository access:** only select repositories → this repo.
3. **Permissions → Repository → Actions:** Read and write.
4. Set the longest expiration and **write the expiry date in your calendar**.
5. Copy the token (it is shown only once).
 
### 5. cron-job.org
 
Create a cronjob with:
 
| Setting | Value |
|---|---|
| URL | `https://api.github.com/repos/<USER>/<REPO>/actions/workflows/notifier.yml/dispatches` |
| Schedule | every 5 or 15 minutes |
| Request method | `POST` |
| Header | `Authorization: Bearer <YOUR_TOKEN>` |
| Header | `Accept: application/vnd.github+json` |
| Header | `Content-Type: application/json` |
| Request body (the dedicated body field, **not** a header) | `{"ref":"main"}` |
 
Replace `<USER>` and `<REPO>` with your GitHub username and repo name. Enable email notifications for failed executions.
 
A successful call returns **204**, and a new run appears in the Actions tab.
 
## Customizing the message
 
The notification text is read from `message.txt` in the repo root. To change it, open the file on GitHub, click the pencil icon, edit and commit. The change applies from the next run, and there is nothing to restart.
 
Two placeholders are replaced automatically:
 
| Placeholder | Replaced with |
|---|---|
| `{url}` | The link to the video |
| `{title}` | The title of the video |
 
Example `message.txt`:
 
```
New video out now! Leave a like and a comment if you can ❤️⬇️
 
{url}
 
{title}
```
 
Notes:
 
- The same text is sent to both Telegram and Discord.
- Telegram messages are sent with `parse_mode: HTML`, so tags like `<b>bold</b>` work on Telegram but appear as literal text on Discord. Plain text and emojis work on both.
- If `message.txt` is missing, the script falls back to the default message defined in `notifier.py`.
- Other curly braces in the text are left untouched, so only `{url}` and `{title}` are special.
 
## Maintenance
 
- **Token expiry:** when the GitHub token expires, the calls fail and nothing runs. Generate a new token and paste it into the `Authorization` header in cron-job.org.
- **Occasionally check** the Actions tab to confirm runs keep appearing.
- **Only one runner:** do not run the notifier somewhere else at the same time, or you will get duplicate messages, because each place has its own copy of the DB.
 
## Troubleshooting
 
| Symptom | Likely cause |
|---|---|
| cron-job.org shows **401** | Token wrong or expired (check the `Bearer ` prefix) |
| **403** or **404** | Token lacks Actions: Read and write, or isn't scoped to this repo, or the workflow file is missing/disabled |
| **422** | Request body missing or wrong. Use the body field with `{"ref":"main"}` and the `Content-Type: application/json` header |
| Run is green but no message | Check the "Run notifier" step log (Actions → run → job `run` → step) |
| "Save DB" fails on push | Set workflow permissions to Read and write (see step 2) |
| Node.js 20 / `punycode` warnings | Harmless warnings from GitHub's actions, not from this code |
 
## Where to find logs
 
**Actions** tab → **YouTube Notifier** → open a run → click the job **run** → expand **Run notifier**. For the trigger side, open the job's history in cron-job.org (204 = success).
 
