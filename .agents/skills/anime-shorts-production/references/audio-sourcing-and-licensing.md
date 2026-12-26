# Audio sourcing, licensing and sound design

## 1. Build the track from the storyboard

Every audio cue must correspond to a visible or emotional event. Create separate stems for:
- dialogue/voiceover (where needed);
- location ambience;
- action-specific foley;
- transitions and designed accents;
- music/theme;
- intentional silence or ambience reduction.

For a rooftop-garden scene, useful search concepts might include paper flutter, paper fold, light fabric movement, footsteps on wet tile, shoe slip, shallow puddle splash, water droplets, ceramic pot movement, leaf rustle, light chain creak, small bird chirps, open-air rooftop ambience, distant city and soft morning wind. These are search concepts, not permission to use a result.

## 2. Preferred source order

1. Original synthesized/recorded sound made for the project.
2. User-owned or user-provided recordings with permission.
3. YouTube Audio Library tracks and SFX downloaded through YouTube Studio. YouTube says its Audio Library provides royalty-free music/SFX, and videos in the YouTube Partner Program can be monetized with that library. Some tracks require attribution; copy the exact attribution text from YouTube Studio. The library is inside YouTube Studio: https://support.google.com/youtube/answer/3376882.
4. Openly licensed audio from Openverse, Wikimedia Commons or another reputable source, but verify the exact file's license on the originating page before use. Openverse itself warns that its displayed license metadata may be inaccurate and must be verified at the source: https://docs.openverse.org/api/reference/made_with_ov.html.
5. Other royalty-free libraries only when their exact license and intended-use terms have been checked. Do not call a royalty-free proprietary library “open source.”

## 3. License policy for this channel workflow

Default to:
- **CC0 / public domain:** preferred where the public-domain status or CC0 declaration is verified at the source;
- **CC BY:** acceptable when commercial/monetized use and modifications are allowed and attribution can be included;
- YouTube Audio Library license: use according to the exact per-track terms shown in YouTube Studio.

Reject by default:
- CC BY-NC or other NonCommercial licenses for monetized/commercial use;
- CC BY-ND if the sound will be cut, time-stretched, pitch-shifted, remixed or otherwise adapted;
- unknown, missing, contradictory or unverifiable license metadata;
- content that appears to be a ripped soundtrack, anime OST, commercial recording or unlicensed media extract.

CC BY-SA may be considered only after understanding the share-alike obligations for the resulting adaptation and keeping the required licensing/attribution records. Do not silently treat ShareAlike as equivalent to CC BY. Creative Commons explains that CC BY allows commercial reuse/adaptation with attribution, CC BY-SA adds a share-alike condition, NC restricts commercial use, and ND restricts distributing adaptations: https://creativecommons.org/cc-licenses/.

## 4. API and scraping rules

Do not scrape entire sites, crawl creator profiles at scale, bypass downloads, or ignore API restrictions. Use documented search/API endpoints within their terms and reasonable limits. Openverse supports audio search and license filters, but every candidate must still be verified at the original source.

Freesound's API documentation states that free API use is for non-commercial purposes; commercial use requires contacting Freesound for separate terms. The API terms also prohibit scraping/robots and other disallowed access. Therefore, do not build a commercial/monetized automated Freesound API downloader without a suitable commercial agreement. See https://freesound.org/docs/api/terms_of_use.html and https://freesound.org/help/developers/.

Do not assume “free download,” “royalty-free,” “no copyright,” or an uploader's title is a license. Verify the exact recording and rights for the exact use.

## 5. Asset acquisition checklist

For each candidate:
1. Search for the exact sound role needed; audition the actual recording.
2. Open the source page, not just the search result.
3. Verify creator, title, exact license identifier/version, source URL and reuse/derivative/commercial terms.
4. Check whether attribution is mandatory and copy the required wording exactly.
5. Check whether the sound contains recognizable third-party music, speech or samples that introduce additional rights.
6. Download only from the authorized source link.
7. Record download date, original filename, local filename, SHA-256, duration, sample rate and any edits.
8. Keep a copy of the license/terms evidence or a dated source-page snapshot where legally appropriate.
9. Place the file in `audio/sources/` and add a record to `audio/sources.json`.
10. Add the creator/license attribution to the final video description when required.

If any step fails, do not use that asset. Create an original substitute or choose another verified file.

## 6. Required `audio/sources.json` record

Each file record must contain:
- stable `id`;
- `role` (foley, ambience, music, voice, transition);
- `title`, `creator`;
- `sourceUrl` and direct authorized `downloadUrl` if available;
- `licenseId`, `licenseVersion`, `licenseUrl`;
- `commercialUseAllowed`, `derivativesAllowed`, `attributionRequired`;
- exact `attributionText`;
- `downloadedAt` (ISO date);
- `localPath`, `sha256`, `durationSeconds`, `sampleRate`, `channels`;
- `edits` describing trim, gain, EQ, time/pitch changes, layering or other adaptation.

Do not mark an entry `verified: true` until the original source page has been checked manually or by a trustworthy source document. Keep unknown values as unknown; never infer a license from the filename.

## 7. Sound design and mix

- Sync every important contact to the actual contact frame: foot plant, slide, puddle impact, hand-to-paper contact, flap, pot/chain movement and landing.
- Use layered foley sparingly: transient + body + tail where physically appropriate.
- Avoid stock sounds that feel too large, too heavy or too clean for the visible object.
- Music supports the beat and never masks speech or key foley.
- Keep a consistent sample rate (48 kHz preferred for video), avoid clipping, and inspect loudness/true peak using the actual rendered master.
- Use fades/room tone to avoid accidental clicks and truncated tails.
- Listen through the complete exported MP4, not just the isolated audio file.

## 8. References

- YouTube Audio Library use and attribution: https://support.google.com/youtube/answer/3376882.
- Openverse license accuracy warning: https://docs.openverse.org/api/reference/made_with_ov.html.
- Openverse search filters include license and license type: https://docs.openverse.org/_preview/3965/api/reference/search_algorithm.html.
- Freesound API terms: https://freesound.org/docs/api/terms_of_use.html.
