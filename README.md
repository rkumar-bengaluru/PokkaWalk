# PokkaWalk: clone your own voice on a normal laptop

The page from the video series "Clone your own voice on a laptop". You give it about five seconds of you talking, type a sentence,
and your computer says it in your voice. It uses [Pokka](https://github.com/bgub/pokka), a free text-to-speech model. After the first
download it needs no internet, and it does not need a graphics card.

**Only clone your own voice, or one you have permission to use.**

## Run it

You need Windows (64-bit), Linux, or a Mac with Apple silicon, and [uv](https://docs.astral.sh/uv/getting-started/installation/).

```bash
git clone https://github.com/rkumar-bengaluru/PokkaWalk
cd PokkaWalk
uv run bench.py
```

Open http://127.0.0.1:8797. Choose a recording, type a sentence, press **Speak**. The first sentence takes longer: Pokka downloads its
model (497 MB; Pokka Mini is 162 MB).

If your graphics card gives trouble, run `uv run bench.py --backend cpu`.

## The episodes

| Episode | Try it yourself |
|---|---|
| 1. [Clone your voice, offline](https://youtu.be/WgZjgAdR_ZI) | Speak a sentence you never recorded. Turn the internet off and do it again. Try Pokka Mini. |
| 2. Your voice in other languages | Pick a language and type a sentence in it. Pokka reads, it does not translate, so translate the text first. |
| 3. Record a clip that clones well | Tick **Add fan noise**, speak, untick it, speak the same sentence. Compare the pauses. |

Episodes 2 and 3 get their links when they are published. All of them will be in
[the playlist](https://www.youtube.com/playlist?list=PLZAoA60dPxI8).

## A recording that works

- Five seconds of speech, starting straight away: Pokka 1.0.8, the version in the videos and on this page,
  uses only the first five. (Pokka 1.1, from 28 December 2026, uses up to ten; this page has not been tried with it.)
- One person, in a quiet room. Noise and echo are copied too.
- Speak the way you want it to sound.
- WAV, FLAC, MP3 or OGG. For a phone's `.m4a`: `ffmpeg -i me.m4a me.wav`

## On our laptop

Windows 11, processor only: about 4 seconds of speech for each second of work with Pokka, 12 to 18 with Pokka Mini. Yours will differ.

## What is ours, and what is not

`bench.py` and `index.html` are ours, under the Apache License 2.0. Pokka is by its authors, unchanged, installed from PyPI (1.0.8,
Apache-2.0). It includes [Kyutai Mimi](https://huggingface.co/kyutai/mimi) (CC-BY-4.0). Your recording stays on your computer.
