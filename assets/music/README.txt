Put background music (commercially licensed only!) in the folders by mood:
  wonder/     mystery, magic, discovery
  tense/      danger, crisis
  emotional/  warm ending, sacrifice
  playful/    funny, light
Or generate it with:  python run.py music-pack   (ElevenLabs Music, Starter plan or higher;
the prompt used is saved next to the track, as proof of the licence).
Formats: .mp3 .wav .ogg .flac .m4a. The track is picked automatically from the script's "music_mood",
looped if it is too short, and kept at a constant level under the voice (audio.music_under_voice_db).
Without music the pipeline still works (voice + effects only).
