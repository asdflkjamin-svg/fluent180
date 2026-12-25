# Fluent 180

A free English course for Urdu speakers: 180 days, about 8 hours a day, from roughly B2 (IELTS 6) towards C1.
Every day has eight blocks: review, vocabulary, grammar, listening, a film or book scene with culture cards, speaking, reading and writing.
There is a weekly test, and a level test every 30 days.

It is a static web app: plain HTML, CSS and JavaScript, with no account, no server, no advertising and no tracking.

## Install it on your phone

Open the site address (on GitHub Pages: `https://<user>.github.io/fluent180/`), then:

- **Android, Chrome:** open the ⋮ menu, choose **Add to Home screen**, then **Install**.
- **iPhone or iPad, Safari:** tap **Share**, then **Add to Home Screen**.
- **Computer, Chrome or Edge:** click the install icon in the address bar.

Pages you have already opened also work offline. Recordings, videos, grammar checks and AI feedback need the internet.
Speech recognition works best in Chrome on Android and on a computer.

## Add a free Gemini key (optional)

With a key, the app corrects your sentences in detail and can play a conversation partner. Without one, you still get model answers, checklists and grammar checks.

1. Go to [Google AI Studio](https://aistudio.google.com/apikey), sign in and create an API key. The free plan is enough.
2. In the app, open **Settings**, then **Gemini feedback**, and paste the key.
3. Press **Test the key**. A new key can need a minute before it works.

If Google retires the model, the app tells you, and you can choose another one in the same place.
Never put your key in this repository or in a file that you share.

## Keep your progress safe

Your progress lives in your browser. If you clear the browser's data, it is gone. In **Settings**, under **Your data**:

- **Export to a file** saves a copy. **Import a file** merges a copy into the progress on this device.
- **Sync now** keeps several devices together through a private Gist in your own GitHub account. It needs a GitHub token that has only the `gist` permission. Sync runs only when you press the button.

Neither the export nor the sync contains your Gemini key, your GitHub token or your imported books.

## Privacy

Your progress, your keys and the books you import stay on your device. The app sends something out only when you press a button:

- a grammar check sends that text to LanguageTool
- a word lookup sends that word to the Free Dictionary API
- AI feedback sends your text to Google, with your own key
- speech recognition is done by your browser, and Chrome normally sends the sound to Google
- playing a clip or a recording connects you to YouTube or to the site that hosts it

## Limits

- The app shows which words were recognised. It does not score single sounds.
- The Urdu has not been checked by a native speaker yet.
- Levels and bands are rough estimates, not exam results.
- Trends refresh from titles that you paste, because Reddit usually blocks the app.

## Credits

VOA Learning English, Project Gutenberg and LibriVox (public domain); YouTube clips, embedded from the channels that published them; LanguageTool; Free Dictionary API; JSZip (MIT); Noto Nastaliq Urdu (SIL Open Font Licence). Pictures were generated for this project, and the lesson text is original. The full list is in the app under **Settings → About, credits and limits**.

## For developers

There is no build step for the site. To run it, serve the folder with any web server, for example `python -m http.server`.
The content formats are in `build/SPEC.md` and the code guide is in `build/MODULES.md`. After changing content, run:

```
python build/validate.py --all
python build/make_days.py
```
