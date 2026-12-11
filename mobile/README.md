# Earnalism mobile apps (Capacitor shell)

A thin Android and iOS shell around https://theearnalism.com. The website is the app, so a web deploy updates it with no store release.

**Reader app.** The shell appends `EarnalismApp/<version>` to the user agent. The server (`web.middleware.InAppMiddleware`) then hides the Pass links, shows no prices, refuses order, subscription and mandate creation, and closes Google sign-in (Google blocks embedded web views; email sign-in works). Members subscribe on the website.

## Build (needs your machine)
Android needs Android Studio. iOS needs a Mac with Xcode and an Apple Developer account.

    cd mobile && npm install
    npx cap add android && npx cap add ios   # first time only; generates android/ and ios/
    npx cap sync
    npx cap open android   # or: npx cap open ios

Then set icons and splash, signing, and a privacy policy URL in the store consoles. Before submitting: add a native feature (push, offline reading or share) so Apple's "minimum functionality" review passes, and give reviewers a test login.
