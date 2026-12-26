# Changelog

## Unreleased
- Paid Apify plans only (26 Dec 2026): the 15 free minutes per run ended. A free-plan run returns one note row, transcribes nothing and is not charged.
- Text only (26 Dec 2026): title, description and SEO title use the words people search for. No behaviour change.

## 0.1.8 (25 Dec 2026)

- General audio and video transcription: new title and text, file links first, podcasts still work the same.
- Google Drive and Dropbox share links to one file. A private link or a file Drive will not hand over fails with share_link_not_readable and is not charged.
- When a summary, chapters or key quotes were asked for but could not be made, the run says so. They are off in the example input.
- Direct files now have a title (the file name) in the results.

## 0.1.5 (6 Dec 2026)

- The run log now says why speech-to-text failed (CR-140); passed 4 real feeds.

## 0.1.4 (29 Nov 2026)

- Billing reserves the combined USD cost of every event an episode may trigger, including summary, and a short charge only stops the run when that event has a price.

## 0.1.3 (29 Nov 2026)

- The AssemblyAI key is referenced only as the account secret @assemblyaiApiKey; if that key is missing, AssemblyAI is skipped. The speech model actually used is recorded.

## 0.1.2 (28 Nov 2026)

- Declared the run environment variable names in actor.json.

## 0.1.1 (28 Nov 2026)

- First Apify build of the 0.1.0 source.

## 0.1.0 (27 Nov 2026)

- First version, private and unpublished. RSS/Atom feeds, Apple Podcasts links (feed lookup only) and direct audio or video file URLs.
- Publisher transcript first (podcast:transcript in VTT, SRT, JSON or text), then speech-to-text with fail-over between engines.
- Long episodes are split at pauses and merged; timestamps are for the whole episode.
- Optional summary, chapters and key quotes; key quotes are checked word for word against the transcript.
- TXT, SRT, VTT and JSON files in the key-value store; failed and skipped episodes are not charged.
- Free-plan runs are capped to a short total length per run.
