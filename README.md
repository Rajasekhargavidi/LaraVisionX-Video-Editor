# LaraVisionX Video Editor

Personal local-first Windows app for creating cinematic videos from a narration script and scene images.

## v1 features
- Split narration into scenes and create cinematic image prompts.
- Upload one image per scene.
- Add slow zoom motion and fades.
- Generate neural narration using edge-tts.
- Mix optional licensed background music.
- Export vertical 9:16, landscape 16:9 or square 1:1 MP4.

## Windows 11 setup
1. Install Python 3.11 or 3.12 from https://www.python.org/downloads/ and enable **Add Python to PATH**.
2. Clone or download this repository.
3. Double-click `start_windows.bat`.
4. Wait for installation. The app opens at http://localhost:8501.
5. Create a storyboard, generate images using the prompts, upload one image per scene, then render.

## Hardware and limitations
No local GPU is required. FFmpeg assembles video on the PC; neural TTS requires internet. This version animates supplied images and is not yet full text-to-video. Cloud GPU image-to-video, talking avatar, lip-sync, subtitles and sound effects are planned.

Use only media you have permission to use. Check model/provider licenses before commercial use.
