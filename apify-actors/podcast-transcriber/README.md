# Podcast Transcriber: Audio & Video to Text, MP3, SRT

A podcast transcriber that also turns any audio or video recording into searchable text and subtitles. Paste links to audio or video files, a Google Drive or Dropbox share link, or a podcast feed. Interviews, meetings, lectures, webinars and podcast episodes all work. If a podcast already ships a transcript in its feed, the Actor uses it. Example rows (the first from a real run on a public-domain recording, the second illustrative):

| episodeTitle | durationSeconds | language | transcriptSource | text | status |
|---|---|---|---|---|---|
| Introduction | 167 | en | stt | Introduction to the Meditations of Marcus Aurelius. This is a LibriVox recording. All LibriVox recordings are in the public domain. ... | ok |
| Episode 12: Getting started | 167 | en | stt | Welcome to Example Show. Today we talk about getting started. ... | ok |

**Returns** one row per file or episode: `episodeTitle`, `publishedAt`, `durationSeconds`, `language`, `transcriptSource`, `text`, `segments` (start, end, text, speaker), `summary`, `chapters`, `keyQuotes`, `files` (TXT, SRT, VTT, JSON in the key-value store), `status` and `errorCode`.

**Cost:** pay per event: audio minutes transcribed, plus optional add-ons. Files that fail are not charged. See the Pricing tab for current prices.

```json
{ "sources": ["https://www.archive.org/download/meditations_0708_librivox/meditations_00_marcusaurelius_64kb.mp3"], "maxEpisodesPerFeed": 1, "outputFormats": ["txt", "srt"], "confirmRights": true }
```

## What you can feed it

- A **direct link to an audio or video file** (MP3, M4A, WAV, OGG, FLAC, MP4, MOV, WebM) that anyone can open without logging in.
- A **Google Drive share link** to one file, set to "Anyone with the link", up to 100 MB. Above that size Drive shows a warning page instead of the file.
- A **Dropbox share link** to one file.
- A podcast **RSS feed URL**. The newest episodes are read from the feed (you choose how many, and from which date).
- An **Apple Podcasts** show or episode link. The Actor only looks up the show's public RSS feed and then works from the feed.

## What it will not do

- No YouTube, Spotify, SoundCloud, TikTok or Instagram links. Their terms do not allow it, and Spotify does not publish audio files.
- No folders, only single files.
- No private, paid or password-protected feeds or files, and nothing with copy protection (DRM). Those links are skipped with a clear error code and are not charged.
- It does not store or re-publish audio. Audio is downloaded to the run, processed, and deleted.

## Example output (abridged, real run on a public-domain recording)

```json
{
  "episodeTitle": "Introduction",
  "durationSeconds": 167,
  "language": "en",
  "transcriptSource": "stt",
  "text": "Introduction to the Meditations of Marcus Aurelius. This is a LibriVox recording. All LibriVox recordings are in the public domain. ...",
  "segments": [
    { "start": 0.8, "end": 3.4, "text": "Introduction to the Meditations of Marcus Aurelius.", "speaker": null },
    { "start": 4.0, "end": 5.5, "text": "This is a LibriVox recording.", "speaker": null }
  ],
  "status": "ok"
}
```

## Input

- **Links**: one per line: file links, Google Drive or Dropbox share links, feed URLs or Apple Podcasts links.
- **Max episodes per feed** and **Published after**: how far back to go in a feed.
- **Language**: leave on auto. The Actor detects the spoken language itself and does not trust the language tag of the feed.
- **Prefer the publisher's transcript**: on by default. Uses the transcript from the feed when there is one.
- **Add-ons**: summary, chapters, key quotes (key quotes are checked against the transcript word for word).
- **Speaker labels** and **word timestamps**: optional.
- **Safety caps**: longest file or episode, total minutes per run, download stall time.

## Limits and honest notes

- Runs on the Apify free plan are capped to **15 audio minutes** per run in total. This limit is set by the Actor developer, not by Apify, because the speech-to-text step has a real cost to the author. The cap and the reason are shown in the run status message.
- Long recordings are split at pauses and merged again. Timestamps are for the whole recording.
- Speech-to-text can make mistakes with names, accents, music and cross-talk. Check anything you publish.
- The audio is sent to a third-party speech-to-text service to be processed. Do not use this Actor for recordings that must not leave your control.

## Your responsibility

You confirm with a checkbox that you may transcribe the recordings you submit: they are yours, licensed to you, or you use them for personal, research or accessibility purposes where the law allows it. A transcript is a copy of the speech. Do not republish other people's transcripts without permission.

## Permissions

This Actor needs only limited permissions: it reads its input and writes to its own default dataset. It also writes transcript files to its default key-value store.
