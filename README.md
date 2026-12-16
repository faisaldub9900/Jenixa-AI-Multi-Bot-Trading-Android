# Jenixa AI Multi-Bot Trading — Android

Dedicated Android application build for the Jenixa AI Multi-Bot Trading project.

## Android APK
The Android APK build completed successfully in GitHub Actions.

- App name: **Jenixa AI Multi-Bot**
- Android application ID: `com.faisaljutt.jenixaai.multibot`
- Build type: Debug APK (installable for testing)
- APK artifact: `Jenixa-AI-Multi-Bot-Trading-APK`
- Build workflow: [Build Jenixa AI Multi-Bot Android APK](.github/workflows/android-apk.yml)

## Offline and online behavior
- The app UI, local navigation, saved settings/history, simulated market feed, and rule-based bot analysis are packaged locally and can work without an internet connection.
- Live market candles require internet access, a valid HTTPS provider endpoint/API key, and a provider that allows requests from the Android app.
- Screenshot AI and WhatsApp alerts require their respective online services and server-side configuration; they are not offline features.
- The six bot strategies generate analytical signals only. They do not execute trades with IQ Option, Quotex, or Pocket Option and do not guarantee profits.

## Source and validation
Original project archive: `Jenixa_AI_Multi_Bot_Trading_Android.zip`.

The build workflow extracts the source, applies the Android compatibility fixes in `scripts/prepare-android.py`, runs the production build, TypeScript checks and unit tests, creates the local Android web bundle, and assembles the APK.

## Download
Open the repository's **Actions** tab, select the successful **Build Jenixa AI Multi-Bot Android APK** run, and download the `Jenixa-AI-Multi-Bot-Trading-APK` artifact. Extract the ZIP and install `app-debug.apk` on Android.
