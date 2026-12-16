# Podcast Transcriber: RSS to Text, SRT and Summary

Podcast transcriber: turn podcast episodes into searchable text with timestamps. Give it a podcast RSS feed, an Apple Podcasts link or a direct audio file URL. If the publisher already ships a transcript in the feed, the Actor uses it; otherwise it transcribes the audio.

**Returns** one row per episode: `episodeTitle`, `publishedAt`, `durationSeconds`, `language`, `transcriptSource`, `text`, `segments` (start, end, text, speaker), `summary`, `chapters`, `keyQuotes`, `files` (TXT, SRT, VTT, JSON in the key-value store), `status`, `errorCode`.

**Cost:** pay per event: audio minutes transcribed, plus optional add-ons. See the Pricing tab for current prices.

```json
{ "sources": ["https://example.com/podcast/feed.xml"], "maxEpisodesPerFeed": 1, "outputFormats": ["txt", "srt"], "confirmRights": true }
```

## Who it is for

- Podcasters who want show notes, subtitles and searchable transcripts of their own episodes.
- Researchers and journalists who need the text of public episodes they may use.
- Content teams turning episodes into articles, quotes and chapters.

## How to use it

1. Paste one or more sources into **Sources**: feed URLs, Apple Podcasts links or direct audio file links. The Console form is prefilled with a short public-domain recording you can try first.
2. Set **Max episodes per feed** (start with 1) and, if you like, **Published after**.
3. Pick the output formats and any add-ons: summary, chapters, key quotes.
4. Tick the box that confirms you may transcribe these recordings, then click **Start**.

## What you can feed it

- A podcast **RSS feed URL**. The newest episodes are read from the feed.
- An **Apple Podcasts** show or episode link. The Actor only looks up the show's public RSS feed and then works from the feed.
- A **direct link to an audio or video file** (MP3, M4A, WAV, OGG, FLAC, MP4, WebM) that anyone can open without logging in.

## What it will not do

- No YouTube, Spotify, SoundCloud, TikTok or Instagram links.
- No private, paid or password-protected feeds, and nothing with copy protection (DRM). Those links are skipped with a clear error code.
- It does not store or re-publish audio. Audio is downloaded to the run, processed and deleted.

## Example output (illustrative)

A made-up episode on a reserved domain, abridged. A real run returns the transcript of your episode.

```json
{
  "feedTitle": "Example Show",
  "episodeTitle": "Episode 12: Getting started",
  "durationSeconds": 167,
  "language": "en",
  "transcriptSource": "stt",
  "text": "Welcome to Example Show. Today we talk about getting started. ...",
  "segments": [
    { "start": 0.8, "end": 3.4, "text": "Welcome to Example Show.", "speaker": null },
    { "start": 4.0, "end": 6.1, "text": "Today we talk about getting started.", "speaker": null }
  ],
  "status": "ok"
}
```

## Input

- **Sources**: one per line: feed URLs, Apple Podcasts links or direct file links.
- **Max episodes per feed** and **Published after**: how far back to go in a feed.
- **Language**: leave on auto; the Actor detects the spoken language itself.
- **Prefer the publisher's transcript**: on by default.
- **Add-ons**: summary, chapters, key quotes (key quotes are checked against the transcript word for word).
- **Speaker labels** and **word timestamps**: optional.
- **Safety caps**: longest episode, total minutes per run, download stall time, episode timeout.

## Limits

- On the Apify free plan a run transcribes up to 15 audio minutes in total, because the speech-to-text step has a real cost to the author. The run status message says so when the cap is reached.
- Long episodes are split at pauses and merged again. Timestamps are for the whole episode.
- Speech-to-text can make mistakes with names, accents, music and cross-talk. Check anything you publish.
- The audio is sent to a third-party speech-to-text service to be processed. Do not use it for recordings that must not leave your control.

## Your responsibility

You confirm with a checkbox that you may transcribe the recordings you submit: they are yours, licensed to you, or you use them for personal, research or accessibility purposes where the law allows it. A transcript is a copy of the speech. Do not republish other people's transcripts without permission.

## Use it from the API

```bash
curl -X POST "https://api.apify.com/v2/acts/looped_kite~podcast-transcriber/runs" \
  -H "Authorization: Bearer $APIFY_TOKEN" -H "Content-Type: application/json" \
  -d '{"sources": ["https://example.com/podcast/feed.xml"], "maxEpisodesPerFeed": 1, "confirmRights": true}'
```

Transcription can take longer than a synchronous call allows, so this starts a run; read the rows from its default dataset when it finishes. Python, with the Apify client (it waits for the run):

```python
import os
from apify_client import ApifyClient

client = ApifyClient(os.environ["APIFY_TOKEN"])
run = client.actor("looped_kite/podcast-transcriber").call(
    run_input={"sources": ["https://example.com/podcast/feed.xml"], "maxEpisodesPerFeed": 1, "confirmRights": True})
for row in client.dataset(run["defaultDatasetId"]).iterate_items():
    print(row["episodeTitle"], row["status"])
```

API reference: https://docs.apify.com/api/v2

## Use with AI agents (MCP)

AI agents can run this Actor as a tool through the Apify MCP server, for example to fetch the transcript of an episode you want to discuss. Add it by its name, `looped_kite/podcast-transcriber`. Setup: https://docs.apify.com/platform/integrations/mcp

## Permissions

This Actor needs only limited permissions: it reads its input and writes to its own default dataset. It also writes transcript files to its default key-value store.
