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
- GitHub Actions validation workflow and signed APK publishing through GitHub Releases (no Play Console required).

## Build
Install Flutter 3.27+ and Android SDK:
```bash
flutter create --platforms=android --org com.neurogenai --project-name neuro_gen_ai .
flutter pub get
flutter analyze
flutter test
flutter build apk --debug
```
APK: `build/app/outputs/flutter-apk/app-debug.apk`. CI also builds a throwaway-key signed release APK to validate Gradle release configuration; that validation artifact is not for public distribution.\n\n## Download for Android\n\nPublic signed APK releases are published on the repository's **Releases** page after the owner configures the long-lived Android signing key and HTTPS backend URL in GitHub Actions. See [docs/ANDROID_GITHUB_RELEASE.md](docs/ANDROID_GITHUB_RELEASE.md). Do not install debug/validation APKs as public releases. Android may ask you to allow installation from your browser or file manager. Verify the SHA-256 checksum shown with each release asset.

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
Android emulator default API URL is `http://10.0.2.2:8000`. For a physical phone use:
```bash
flutter run --dart-define=API_URL=http://YOUR_COMPUTER_LAN_IP:8000
```
Do not expose this development server publicly. Production requires HTTPS.

## Next milestones
1. Production-grade authentication, verified guardian consent, PostgreSQL, encryption, audit events, rate limits, account recovery and data deletion.
2. Dependent profiles with strict role-based access and data minimization.
3. Clinician-reviewed content and RAG with traceable sources.
4. Clinician portal and consented sharing.
5. Clinical safety, privacy, penetration, accessibility and regulatory validation before a real pilot.
6. Add Claude/Gemini provider adapters after contractual/privacy review.

**Status:** Prototype scaffold; not clinically validated or production-ready; not approved for diagnosis or treatment.
