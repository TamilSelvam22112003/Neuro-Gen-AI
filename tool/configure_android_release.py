#!/usr/bin/env python3
"""Configure Flutter-generated Android Gradle files for Play release builds."""
from pathlib import Path
import re

app = Path("android/app")
groovy = app / "build.gradle"
kotlin = app / "build.gradle.kts"
gradle = groovy if groovy.exists() else kotlin if kotlin.exists() else None
if gradle is None:
    raise SystemExit("Could not find generated android/app/build.gradle(.kts).")

text = gradle.read_text()
is_kotlin = gradle.suffix == ".kts"

if is_kotlin:
    if "import java.util.Properties" not in text:
        text = "import java.util.Properties\nimport java.io.FileInputStream\n\n" + text
    if "val keystorePropertiesFile" not in text:
        prelude = (
            'val keystoreProperties = Properties()\n'
            'val keystorePropertiesFile = rootProject.file("key.properties")\n'
            'if (keystorePropertiesFile.exists()) {\n'
            '    keystoreProperties.load(FileInputStream(keystorePropertiesFile))\n'
            '}\n\n'
        )
        text = text.replace("android {", prelude + "android {", 1)
    text = re.sub(r"compileSdk\s*=\s*flutter\.compileSdkVersion", "compileSdk = 36", text)
    text = re.sub(r"targetSdk(?:Version)?\s*=\s*flutter\.targetSdkVersion", "targetSdk = 36", text)
    signing_block = (
        'if (keystorePropertiesFile.exists()) {\n'
        '        signingConfigs {\n'
        '            create("release") {\n'
        '                keyAlias = keystoreProperties["keyAlias"] as String\n'
        '                keyPassword = keystoreProperties["keyPassword"] as String\n'
        '                storeFile = file(keystoreProperties["storeFile"] as String)\n'
        '                storePassword = keystoreProperties["storePassword"] as String\n'
        '            }\n'
        '        }\n'
        '    }\n'
    )
    if 'create("release")' not in text:
        if "signingConfigs {" in text:
            text = text.replace("signingConfigs {", "signingConfigs {\n" + signing_block, 1)
        else:
            text = text.replace("android {", "android {\n    " + signing_block, 1)
else:
    if "def keystorePropertiesFile" not in text:
        prelude = (
            "def keystoreProperties = new Properties()\n"
            "def keystorePropertiesFile = rootProject.file('key.properties')\n"
            "if (keystorePropertiesFile.exists()) { keystoreProperties.load(new FileInputStream(keystorePropertiesFile)) }\n\n"
        )
        text = text.replace("android {", prelude + "android {", 1)
    text = re.sub(r"compileSdk\s+flutter\.compileSdkVersion", "compileSdk 36", text)
    text = re.sub(r"targetSdk(?:Version)?\s+flutter\.targetSdkVersion", "targetSdk 36", text)
    signing_block = (
        "if (keystorePropertiesFile.exists()) {\n"
        "        signingConfigs {\n"
        "            release {\n"
        "                keyAlias keystoreProperties['keyAlias']\n"
        "                keyPassword keystoreProperties['keyPassword']\n"
        "                storeFile file(keystoreProperties['storeFile'])\n"
        "                storePassword keystoreProperties['storePassword']\n"
        "            }\n"
        "        }\n"
        "    }\n"
    )
    if "signingConfigs {" not in text:
        text = text.replace("buildTypes {", signing_block + "    buildTypes {", 1)
    elif "signingConfigs.release" not in text:
        text = text.replace("signingConfigs {", "signingConfigs {\n" + signing_block, 1)

build_types = text.find("buildTypes")
if build_types < 0:
    raise SystemExit("Could not locate buildTypes in generated Gradle file.")
match = re.search(r'release(?:["\'])?\s*\)?\s*\{', text[build_types:])
if not match:
    raise SystemExit("Could not locate release build type in generated Gradle file.")
pos = build_types + match.end()
if is_kotlin:
    if 'signingConfigs.getByName("release")' not in text:
        text = text[:pos] + '\n            if (keystorePropertiesFile.exists()) { signingConfig = signingConfigs.getByName("release") }' + text[pos:]
    text = re.sub(r'signingConfig\s*=\s*signingConfigs\.getByName\("debug"\)', "", text)
else:
    if "signingConfig signingConfigs.release" not in text:
        text = text[:pos] + "\n            if (keystorePropertiesFile.exists()) { signingConfig signingConfigs.release }" + text[pos:]
    text = re.sub(r"signingConfig\s+signingConfigs\.debug", "", text)

if "compileSdk = 36" not in text and not re.search(r"compileSdk\s+36", text):
    raise SystemExit("Failed to set compileSdk 36; template changed.")
if "targetSdk = 36" not in text and not re.search(r"targetSdk\s+36", text):
    raise SystemExit("Failed to set targetSdk 36; template changed.")
gradle.write_text(text)
print(f"Configured {gradle} for Android API 36 and GitHub-secret-backed release signing.")
