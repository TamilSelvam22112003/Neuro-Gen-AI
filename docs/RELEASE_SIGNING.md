# Android release signing and GitHub Actions setup

Never commit the upload keystore, `key.properties`, passwords, service-account JSON or API keys.

## 1. Generate an upload keystore locally

Run on a trusted computer with JDK `keytool` installed:

```bash
keytool -genkeypair -v -keystore neuro-gen-ai-upload.jks -keyalg RSA -keysize 4096 -validity 10000 -alias neurogenai-upload
```

Keep at least two encrypted offline backups of this keystore. Losing the upload key requires a Play Console upload-key reset. Do not email it or upload it to GitHub as a file.

## 2. Add GitHub repository secrets

Open the repository's Settings → Secrets and variables → Actions → New repository secret.

Add these secrets:

- `ANDROID_UPLOAD_KEYSTORE_BASE64`: Base64 encoding of the entire JKS file.
- `ANDROID_UPLOAD_STORE_PASSWORD`: keystore password.
- `ANDROID_UPLOAD_KEY_ALIAS`: the alias used above (`neurogenai-upload` unless you chose another).
- `ANDROID_UPLOAD_KEY_PASSWORD`: key password.

Linux/macOS encoding:

```bash
base64 -w 0 neuro-gen-ai-upload.jks
```

On macOS, use `base64 neuro-gen-ai-upload.jks | tr -d '\\n'`. On PowerShell:

```powershell
[Convert]::ToBase64String([IO.File]::ReadAllBytes("neuro-gen-ai-upload.jks"))
```

Paste the output directly into the GitHub secret value. Do not paste passwords or keystore contents into this chat.

## 3. Add the production API URL

Open Settings → Secrets and variables → Actions → Variables and add:

- `PRODUCTION_API_URL`: the HTTPS base URL of the deployed backend, without a trailing slash.

The release AAB step is skipped until all four signing secrets and this HTTPS variable are present.

## 4. Google Play upload (optional automation)

After creating the app in Play Console and enrolling it in Play App Signing:

1. Create a Google Cloud service account and enable the Google Play Android Developer API.
2. Grant that service account the minimum Play Console permission needed to manage testing releases for this app.
3. Add the downloaded service-account JSON contents as the repository secret `PLAY_SERVICE_ACCOUNT_JSON`.
4. Keep the JSON file private and delete the local copy after safely storing it.

The workflow uploads to the internal track only when manually dispatched with `publish_to_internal=true`. It creates a completed internal testing release. Do not enable this until the application ID, listing and policy declarations are verified.

## 5. Play App Signing

Use Google Play App Signing for distribution. The JKS above is the upload key; Google manages the app-signing key used for delivered APKs. See Google's official [Play App Signing guide](https://support.google.com/googleplay/android-developer/answer/9842756).
