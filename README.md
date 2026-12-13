# Neuro-Gen AI — Android prototype

Flutter Android application for caregiver-led developmental support, educational AI assistance and account-based progress journaling.

## Clinical and privacy boundary
This is an early prototype, not a medical device or clinically validated product. A two-minute front-camera session cannot reliably diagnose or classify neurological conditions. Camera onboarding is optional, requires an explicit user action, displays a live preview only, and does not record, upload, recognize faces, track eyes, infer diagnoses or initiate treatment. Support areas are selected by the user. AI responses are educational only and must not diagnose, prescribe or change treatment.

Do not use real patient or child-identifiable information with this prototype. Before any pilot, obtain clinical, privacy, security and regulatory review; implement verified guardian consent and production-grade controls.

## Included
- Flutter Android application and safety-first onboarding.
- Email registration/sign-in against FastAPI.
- Optional two-minute front-camera live preview, with no recording/upload.
- User-selected support areas: communication, movement, learning/attention, daily living, general wellbeing.
- Server-side OpenAI assistant integration.
- Account-based progress entries and descriptive history summaries.
- GitHub Actions workflow for debug APK build.

## Build
Install Flutter 3.27+ and Android SDK:
```bash
flutter create --platforms=android --org com.neurogenai --project-name neuro_gen_ai .
flutter pub get
flutter analyze
flutter test
flutter build apk --debug
```
APK: `build/app/outputs/flutter-apk/app-debug.apk`. GitHub Actions uploads the APK as an artifact after a successful run. Debug APK is for testing, not Play Store release.

## Backend
```bash
cd backend
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Set JWT_SECRET to a long random secret; optionally set OPENAI_API_KEY.
uvicorn --env-file .env app:app --host 0.0.0.0 --port 8000
```
## Test on an Android phone
Without a computer, install the APK and tap **Try offline demo** on the sign-in screen. Journal entries are kept only until you sign out or close the app, and the AI assistant is unavailable. To test with the backend:

1. Start the backend as above, on a computer on the same Wi-Fi as the phone. Allow port 8000 through its firewall on the private network.
2. In GitHub **Actions**, open a successful run, download `neuro-gen-ai-debug-apk`, unzip it and install `app-debug.apk`.
3. On the sign-in screen, enter the computer's Wi-Fi IP as **Server address** (for example `192.168.1.10:8000`) and tap **Test connection**.

The emulator default is `http://10.0.2.2:8000`. Run backend tests with `pip install -r requirements-dev.txt && pytest` inside `backend/`.
Do not expose this development server publicly. Production requires HTTPS.

## Host a test backend without a computer
Deploy `render.yaml` on Render (free plan), then enter the service address in the app. The free service sleeps after 15 minutes without traffic, takes about a minute to wake, and loses all accounts and entries when it does. Use test data only.

## Google sign-in setup
1. Add the repository secret `DEBUG_KEYSTORE_BASE64` (a base64 debug keystore: alias `androiddebugkey`, passwords `android`) so every build has the same signature. Never commit the keystore.
2. In Google Cloud Console, configure the OAuth consent screen and add your account as a test user.
3. Create an **Android** OAuth client: package `com.neurogenai.neuro_gen_ai`, SHA-1 of that keystore.
4. For server accounts, also create a **Web** OAuth client. Set its ID as `GOOGLE_CLIENT_ID` on the server. The app reads it from there.
5. Rebuild and reinstall the APK.

Without a server address, Google sign-in only identifies the user on the phone; entries are not saved after closing the app.

## Next milestones
1. Production-grade authentication, verified guardian consent, PostgreSQL, encryption, audit events, rate limits, account recovery and data deletion.
2. Dependent profiles with strict role-based access and data minimization.
3. Clinician-reviewed content and RAG with traceable sources.
4. Clinician portal and consented sharing.
5. Clinical safety, privacy, penetration, accessibility and regulatory validation before a real pilot.
6. Add Claude/Gemini provider adapters after contractual/privacy review.

**Status:** Prototype scaffold; not clinically validated or production-ready; not approved for diagnosis or treatment.


## Cognitive training activities (new development branch)

The `feature/cognitive-games-agent` branch adds four touchscreen activities:
- Memory sequence: brief visual presentation followed by recall.
- Visual attention: locate a target among distractors.
- Pattern reasoning: complete a repeating visual sequence.
- Response choice: match a visual prompt to a response.

Completed sessions are submitted to authenticated endpoints under `/api/v1/games`. The backend stores game ID, score, correct responses, attempts, duration, minimal task metadata and timestamp against the signed-in account. The session list is scoped to the authenticated user. The task endpoint currently uses a transparent deterministic rule (recommend the least-played activity); it is not an LLM agent and does not make clinical recommendations.

API endpoints:
- `GET /api/v1/games/catalog`
- `GET /api/v1/games/task` (authentication required)
- `GET /api/v1/games/sessions` (authentication required)
- `POST /api/v1/games/sessions` (authentication required)

To test: sign in to a configured backend, open **Games**, complete an activity, then refresh **Games** or inspect **Progress**. The offline demo stores game sessions in app memory only and is not a backup mechanism.

**Safety boundary:** Activities are general cognitive practice, not neurological assessments, diagnosis, rehabilitation prescriptions or evidence of clinical improvement. Scores depend on the game implementation and device interaction. Do not use them to make healthcare decisions.
