# Deploying Kamal to Google Cloud Run

This is the exact, ordered runbook to get a **public, functional Cloud Run URL** to submit.
Steps marked **👤 YOU** must be done in your own Google account — I cannot enter your credentials,
create accounts, or accept terms for you. Steps marked **💻 RUN** are commands you run in a terminal.

> **Time:** ~20–30 min. **Cost:** stays within Google Cloud's free tier for demo traffic (Cloud Run
> scales to zero; Gemini AI Studio key is free-tier). Anything that could incur cost is flagged.

---

## 0. Decisions (already made)

| Setting | Value |
|---|---|
| Cloud Run service name | `kamal` |
| Region | `asia-south1` (Mumbai) |
| Gemini access | AI Studio API key (`GEMINI_API_KEY`) |
| Prod storage | in-memory by default (no DB needed); Firestore optional |

You only need to choose a **GCP project id** (e.g. `kamal-hackathon-2026`).

---

## 1. 👤 Install the gcloud CLI + log in

- Install: https://cloud.google.com/sdk/docs/install (macOS: `brew install --cask google-cloud-sdk`)
- Then **💻 RUN**:
  ```bash
  gcloud auth login
  gcloud auth application-default login   # lets local tools use your creds if needed
  ```

## 2. 👤 Create a project + enable billing

- Create a project (pick your own id): https://console.cloud.google.com/projectcreate
- Enable billing on it (free tier is fine): https://console.cloud.google.com/billing
- **💻 RUN** (replace with your id):
  ```bash
  export PROJECT_ID=kamal-hackathon-2026
  gcloud config set project $PROJECT_ID
  ```

## 3. 💻 Enable the required APIs

```bash
gcloud services enable \
  run.googleapis.com \
  cloudbuild.googleapis.com \
  artifactregistry.googleapis.com \
  generativelanguage.googleapis.com \
  firestore.googleapis.com \
  gmail.googleapis.com \
  calendar-json.googleapis.com \
  tasks.googleapis.com \
  drive.googleapis.com \
  speech.googleapis.com
```

## 4. 👤 Create the Gemini API key (the product's brain)

- Go to https://aistudio.google.com/apikey → **Create API key** (use the same project).
- Copy it. **💻 RUN**:
  ```bash
  export GEMINI_API_KEY=PASTE_YOUR_KEY
  ```
  > Tip: if the free-tier *daily* quota is low for judging, you can raise limits by enabling billing
  > on the Generative Language API (pay-as-you-go). Kamal also has a built-in canned demo fallback,
  > so the demo still runs if the quota is hit.

## 5. 💻 Deploy

```bash
# from the repo root
PROJECT_ID=$PROJECT_ID GEMINI_API_KEY=$GEMINI_API_KEY ./deploy.sh
```
This builds the container with Cloud Build and deploys it. It prints your public URL, e.g.
`https://kamal-xxxxx-el.a.run.app`. **Open it — the cockpit should load. Click "Seed demo".**

That's the minimum for a working public demo (runs in demo mode with seeded data + live Gemini).

---

## 6. 👤 (Optional) Enable real Google sign-in (Gmail/Calendar)

Do this if you want you + the judges to connect **real** Google accounts. Uses the "test users"
model, so **no Google verification is needed**.

1. **OAuth consent screen** (https://console.cloud.google.com/apis/credentials/consent):
   - User type: **External**, publishing status **Testing**.
   - Add scopes for Gmail (readonly, send), Calendar, Tasks, Drive (drive.file), and userinfo.
   - Under **Test users**, add your email and each judge's email (up to 100).
2. **Create OAuth client** (https://console.cloud.google.com/apis/credentials → Create credentials →
   OAuth client ID → **Web application**). Add **Authorized redirect URIs**:
   - `http://localhost:8000/api/auth/callback` (local)
   - `https://YOUR-CLOUD-RUN-URL/api/auth/callback` (from step 5)
3. Copy the client id + secret, then **💻 redeploy** with OAuth + the live redirect URI:
   ```bash
   export GOOGLE_OAUTH_CLIENT_ID=...
   export GOOGLE_OAUTH_CLIENT_SECRET=...
   export OAUTH_REDIRECT_URI=https://YOUR-CLOUD-RUN-URL/api/auth/callback
   PROJECT_ID=$PROJECT_ID GEMINI_API_KEY=$GEMINI_API_KEY ./deploy.sh
   ```
   The cockpit's **Connect Google** button now works for any test user.

## 7. 👤 (Optional) Persistent storage with Firestore

By default Kamal runs on an in-memory store (fine for judging). For persistence:
- Create a Firestore database (Native mode), region `asia-south1`:
  https://console.cloud.google.com/firestore
- Redeploy with `STORE_BACKEND=firestore` added to the env. The Cloud Run runtime service account
  already has Firestore access in the same project.

## 8. 👤 (Optional) Secret Manager (more secure than env vars)

For production-grade secret handling instead of `--set-env-vars`:
```bash
printf "$GEMINI_API_KEY" | gcloud secrets create GEMINI_API_KEY --data-file=-
gcloud run services update kamal --region asia-south1 \
  --update-secrets GEMINI_API_KEY=GEMINI_API_KEY:latest
```
(Grant the Cloud Run service account `roles/secretmanager.secretAccessor`.)

---

## 9. ✅ Post-deploy checklist

- [ ] Public URL loads the cockpit (no login required).
- [ ] **Run Kamal** / **Seed demo** populates commitments, the Risk Radar, and the Approvals tray.
- [ ] Approving an action shows it execute in the Activity feed.
- [ ] (If OAuth set up) **Connect Google** completes the round-trip on the live URL for a test user.
- [ ] `/api/health` returns `{"status":"ok"}`.
- [ ] Service stays reachable throughout the evaluation window (Cloud Run scales to zero between
      requests; the first request after idle has a brief cold start — that's normal).

## 10. Keeping costs at zero

- Cloud Run: `--min-instances 0` (default here) → no cost when idle; free tier covers demo traffic.
- Gemini: AI Studio key is free-tier. Watch the daily quota; the canned fallback protects the demo.
- Firestore (if used): free tier covers demo volume.
- Delete when done: `gcloud run services delete kamal --region asia-south1`.

---

## 11. Submission deliverables

1. **Deployed Cloud Run link** — the URL from step 5.
2. **Public GitHub repo** — push this repo (`git remote add origin … && git push -u origin main`).
3. **Project Description doc** — a ready draft is in [PROJECT_DESCRIPTION.md](PROJECT_DESCRIPTION.md);
   paste it into a Google Doc.
