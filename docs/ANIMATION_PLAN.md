# Animation without animators: research and plan (1 November 2026)

Decision: we make the animation ourselves, so the whole cycle lives in the pipeline. This replaces the step "the animator delivers render.mp4".

## 1. In short
- Recommendation: **AI keyframes + AI image-to-video, shot by shot**, starting from the `shots.json` that the
  pipeline already produces. Estimated cost **~$5-17 / video** (versus $55-110 for an animator), a few tens of minutes.
- This is also how the viral fruit stories are made: scene images (Nano Banana) animated with Veo 3.1 Fast or Kling,
  then edited in CapCut. Nobody animates them by hand.
- Fallback, with no AI-video risk: **Blender automated from Python** (blocky characters, decal faces).
  Free to run, but a few weeks to build and weaker "acting".
- Before any decision: **a one-week pilot** on the existing script ("sorry"), with 2 providers, compared on
  character consistency, cost and time.

## 2. What we found
- **The fruits (Fruit Love Island, since 13 March 2026):** daily micro-dramas made entirely with AI. The workflow described:
  generated scene images (Nano Banana) -> clips with Veo 3.1 Fast / Kling / Runway -> editing. Often called
  "AI slop": cheap, easy to copy, built for watch time.
- **Our shots are short (1.5-2.6 s, 1.9 s on average).** Upside: a short AI clip drifts less, and the
  characters stay more consistent. Downside: the models generate at least 4-5 s, so we pay for ~2x the length.
- **Our style is AI-friendly:** blocky characters, decal faces with no facial animation, simple sets. Much easier
  to keep consistent than realistic people.
- **The laptop** (RTX 3050 Ti 4 GB, i7-11800H, 16 GB RAM): enough for Blender/Roblox Studio, NOT for
  local AI video models (they need 16-24 GB VRAM). So AI video = through an API, paid per second.
- **The market moves fast:** Veo 3.1 preview was shut down on 22 Oct 2026 (replaced by Gemini Omni Flash),
  and the Sora API is scheduled for retirement. The code must let us switch providers with a setting.

## 3. The possible methods

| | A. AI images + image-to-video (recommended) | B. Automated Blender | C. Automated Roblox Studio | D. "Motion comic" |
| --- | --- | --- | --- | --- |
| How | one keyframe per shot (with character references) -> 4-5 s AI clip -> cut to the shot length | scenes built from Python code (bpy): characters, camera, motion clips, swapping the face decal, Eevee render | Luau scripts through the official Studio MCP: characters, animations from the catalogue, camera, screen recording | keyframes only, with zoom/pan/parallax from ffmpeg |
| Quality | the most "cinematic" (lighting, VFX, DOF for free) | clean, 100% consistent, motion limited to the library | authentic Roblox look, but stiff motion | weak for the format |
| Character consistency | good with references, not perfect | perfect | perfect | good |
| Cost / video | ~$5-17 | ~$0 (electricity) | ~$0 | ~$1-2 |
| Time / video | 15-40 min (parallel generation) + picking | 20-50 min of rendering on the laptop | real time + editing | minutes |
| Build effort | small-medium (1-2 weeks) | large (3-6 weeks) | large, fragile | small |
| Main risk | YouTube's AI policy, content filters, providers that change | weak "acting", lots of code | Studio has no offline rendering, hard to automate | doesn't hold attention |

## 4. The recommendation: A, with D as a safety net
Why A:
1. It fits what we already have: `shots.json` already holds, for every shot, the set, lighting, characters,
   expression, camera, action, VFX and exact duration. The video prompt is built straight from it.
2. 5-10 times cheaper than the animator, and no waiting.
3. The visual quality (bloom, particles, depth of field) comes for free, and on the reference channel it is a strength.
4. It is the method the market has proven (the fruits).

D (motion comic) costs almost nothing and uses the same keyframes: it is useful as a quick test of the story,
before we pay for the clips.

B remains the option if A fails on consistency or on YouTube policy.

## 5. How it fits into the pipeline
The new steps, between `prep` and `final` (which stays unchanged and receives `render.mp4` as it does now):

1. **`library`** (once): character sheets (front, profile, back, 3/4) for `hero` and every character
   in `config.yaml`, plus one reference image per set and lighting. Saved in `assets/library/`.
   They replace the "builder" from the original plan.
2. **`keyframes <slug>`**: for every shot in `shots.json`, a 9:16 image generated with the references of the
   characters and the set in that shot (Nano Banana 2.1, ~$0.03-0.05 / image). 2 variants per shot.
3. **Human checkpoint**: you pick the images in `keyframes.html` (or on Telegram, later, through n8n).
4. **`clips <slug>`**: image-to-video per shot, 9:16, 720p, 4-5 s, prompt = the action + the camera move +
   VFX. The audio the model generates is thrown away (we have master.wav).
5. **`assemble <slug>`**: each clip cut (or slightly sped up) to the exact shot length from `timings.json`,
   joined -> `render.mp4` 1080x1920 30 fps. Then `final` as before.

Small changes elsewhere:
- The script prompt: **a single visual action per shot** (right now some shots have two: "the plate mends AND
  the window cracks" does not fit in 2 s).
- The video provider and model: settings in `config.yaml`, not in the code.
- Every image and clip is saved with its prompt and provider (proof of the creative process, useful both for
  YouTube and for licensing).

## 6. Estimated cost per video (35 s, 18 shots)
The prices come from mixed sources (official + resellers) and change often; we check them in the pilot.

| Item | Calculation | Cost |
| --- | --- | --- |
| Keyframes | 18 shots x 2 variants x ~$0.034 | ~$1.2 |
| Clips, cheap model (Hailuo, ~$0.04/s) | 18 x 4 s x 1.5 (redos) | ~$4.3 |
| Clips, mid-range model (Omni Flash / Veo Fast / Kling, ~$0.08-0.12/s) | 18 x 4 s x 1.5 | ~$9-13 |
| Clips, expensive model (Seedance / Veo standard, ~$0.15-0.40/s) | 18 x 4 s x 1.5 | ~$16-43 |
| Voice + music + effects (ElevenLabs Starter) | already paid monthly | ~$0.2 |

At 1 video/day with a mid-range model: ~$300-400/month, versus ~$1,650-3,300 with animators.

## 7. Risks and how we handle them
- **Character consistency between shots**: character sheets as a reference for every image, a simple design
  (blocky, flat colours, decal), short clips, a human picking the variants. In the pilot we measure how many shots
  have to be redone.
- **Content filters for children (EU)**: on Veo, image-to-video only allows "adults" in the EU (including
  Romania), and our hero is a child. The blocky characters might get through, but it has to be tested.
  Alternatives: other providers (Kling, Hailuo, Seedance) or characters with no clear age.
- **YouTube's "inauthentic content" policy**: AI itself is not banned; the problem is mass-produced,
  templated content. Defence: original stories, our own characters, variety, human approval of the script, the
  images and the final cut. Visibly animated animation does not need the "realistic AI" label.
- **"Roblox"**: we describe the style ("blocky toy-like 3D characters"), with no logos or brand names in the images.
- **Providers that disappear or get more expensive**: a small adapter layer per provider, chosen in `config.yaml`.
- **Runaway cost**: a budget cap per video in the config; generation stops when it is reached.

## 8. The pilot (one week)
1. You create the accounts and keys (section 9).
2. I build the `library` (the sheets for `hero`, `mom`, `brother`, and the sets from the "sorry" script).
3. `keyframes` on the 18 shots: we check consistency on images (cheap) before video.
4. `clips` with 2 providers on the same images: Google (Omni Flash / Veo) and one through fal.ai (Kling or Hailuo).
5. `assemble` + `final` -> two complete videos, side by side.
6. Decision on criteria: character recognisable in >= 15 of 18 shots, at most 2 redos per shot, cost
   <= $15/video, time <= 1 hour including your picking.

## 9. What you need to do
- A **Google AI Studio** account with billing enabled -> API key (for Nano Banana and Omni Flash / Veo).
- A **fal.ai** account (one account for Kling, Hailuo, Seedance and others) -> API key.
- The keys go in `.env`, like the ElevenLabs one. I will add them to `.env.example`.
- A test budget: ~$20-30 for the whole pilot.

## Sources
- NBC News, Fruit Love Island: https://www.nbcnews.com/pop-culture/viral/ai-fruit-love-island-tiktok-slop-popularity-rcna264946
- Wikipedia, Fruit Love Island: https://en.wikipedia.org/wiki/Fruit_Love_Island
- Thairath, "Unfaithful Fruit": https://en.thairath.co.th/lifestyle/life/2932762
- software.informer, The Slop Opera: https://software.informer.com/Stories/the-slop-opera-why-ai-fruit-dramas-took-over-tiktok.html
- Filmora, how they are made: https://filmora.wondershare.com/video-editing-tips/fruit-drama-ai.html
- Google, the Veo documentation (durations, 9:16, references, EU restrictions): https://ai.google.dev/gemini-api/docs/veo
- Google, Gemini API pricing (images): https://ai.google.dev/gemini-api/docs/pricing
- Video pricing compared: https://invideo.io/blog/ai-video-model-pricing/ , https://apiframe.ai/blog/ai-video-api-pricing-2026 , https://www.cometapi.com/ai-video-api-pricing/
- Gemini Omni Flash: https://venturebeat.com/technology/googles-gemini-omni-flash-hits-the-api-turning-enterprise-video-production-into-a-conversation , https://www.eesel.ai/blog/gemini-omni-flash-pricing
- Kling 3.0: https://evolink.ai/blog/kling-3-api-pricing-integration-guide , https://www.krea.ai/blog/kling-3-0-api-access-guide-pricing-code-examples-for-multi-shot-ai-video
- Seedance 2.0: https://www.atlascloud.ai/blog/guides/seedance-2.0-api-pricing-the-cheapest-provider-compared
- Character consistency: https://magichour.ai/blog/how-to-keep-characters-consistent-in-ai-video
- Roblox Studio MCP: https://create.roblox.com/docs/studio/mcp
- YouTube and AI: https://www.eweek.com/news/youtube-responds-to-ai-concerns/ , https://www.netinfluencer.com/youtube-clarifies-july-15-policy-update-repetitious-content-rebranded-as-inauthentic-content/
