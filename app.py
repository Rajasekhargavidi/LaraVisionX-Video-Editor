import re
import subprocess
import tempfile
import asyncio
from pathlib import Path
import streamlit as st

st.set_page_config(page_title="LaraVisionX AI Video Creator", page_icon="🎬", layout="wide")
st.title("🎬 LaraVisionX AI Video Creator")
st.caption("Personal local studio • cinematic scene planning • narration • MP4 export")
st.info("Create scene prompts, add generated images, then render them with cinematic motion, voiceover and optional music. Cloud-GPU generation is planned for a later version.")
ROOT = Path(__file__).parent
OUT = ROOT / "outputs"
OUT.mkdir(exist_ok=True)

def split_scenes(script):
    chunks = [x.strip() for x in re.split(r"\n\s*\n", script) if x.strip()]
    if len(chunks) < 2:
        chunks, current = [], ""
        for sentence in re.split(r"(?<=[.!?])\s+", script.strip()):
            if len(current) + len(sentence) > 180 and current:
                chunks.append(current)
                current = sentence
            else:
                current = (current + " " + sentence).strip()
        if current:
            chunks.append(current)
    return chunks[:10]

def scene_prompt(text, number):
    return (f"Cinematic commercial film still, scene {number}: {text}. "
            "Premium realistic photography, dramatic volumetric lighting, deep navy and electric cyan palette, "
            "subtle red accents, high contrast, professional composition, no text, no logos.")

def ffmpeg_path():
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()

def run(command):
    result = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if result.returncode:
        raise RuntimeError(result.stderr[-3000:])

with st.sidebar:
    project = st.text_input("Project name", "LaraVisionX_Promo")
    video_format = st.selectbox("Format", ["9:16 Reels / Shorts", "16:9 YouTube", "1:1 Square"])
    voice = st.selectbox("Narration voice", ["en-IN-PrabhatNeural", "en-IN-NeerjaNeural", "en-US-GuyNeural", "en-US-JennyNeural"])
    speed = st.select_slider("Voice speed", ["-10%", "-5%", "+0%", "+5%", "+10%"], value="+0%")
    music_volume = st.slider("Music volume", 0.0, 0.5, 0.12, 0.01)

story_tab, visuals_tab, render_tab = st.tabs(["1 · Storyboard", "2 · Visuals", "3 · Render"])
with story_tab:
    brief = st.text_area("Video brief", "Create a premium LaraVisionX promotional video showcasing websites, web apps, AI automation and training.")
    script = st.text_area("Narration script", "Your business deserves more than an ordinary website. It deserves a digital experience that attracts customers and helps your business grow.\n\nLaraVisionX builds modern websites, web applications and AI automation solutions designed around your business needs.\n\nFrom your first idea to a complete digital solution, our team helps you move forward with confidence.\n\nContact LaraVisionX today. Visit laravisionx.com or call 9502278166. Learn. Secure. Innovate.", height=220)
    if st.button("Create storyboard"):
        st.session_state.scenes = [{"text": x, "prompt": scene_prompt(x, i + 1)} for i, x in enumerate(split_scenes(script))]
        st.session_state.brief = brief
    if "scenes" in st.session_state:
        st.success(f"{len(st.session_state.scenes)} scenes created")
        for i, scene in enumerate(st.session_state.scenes, 1):
            with st.expander(f"Scene {i}: {scene['text'][:65]}"):
                st.write(scene["text"])
                st.code(scene["prompt"])

with visuals_tab:
    if "scenes" not in st.session_state:
        st.warning("Create a storyboard first.")
    else:
        for i, scene in enumerate(st.session_state.scenes, 1):
            st.markdown(f"**Scene {i}** — {scene['text'][:110]}")
            st.code(scene["prompt"])
        images = st.file_uploader("Upload one image per scene, in storyboard order", type=["png", "jpg", "jpeg", "webp"], accept_multiple_files=True)
        if images:
            st.session_state.images = images
            st.success(f"{len(images)} images uploaded.")
        music = st.file_uploader("Optional royalty-free background music", type=["mp3", "wav"])
        if music:
            st.session_state.music = music.getvalue()

with render_tab:
    if "scenes" not in st.session_state:
        st.warning("Create a storyboard first.")
    else:
        seconds = st.slider("Seconds per scene", 3, 10, 5)
        if st.button("Render MP4"):
            scenes = st.session_state.scenes
            images = st.session_state.get("images", [])
            if len(images) < len(scenes):
                st.error(f"Upload {len(scenes)} images, one per scene.")
            else:
                try:
                    import edge_tts
                    ff = ffmpeg_path()
                    work = Path(tempfile.mkdtemp(prefix="lvx_render_"))
                    width, height = (1080, 1920) if video_format.startswith("9:16") else ((1080, 1080) if video_format.startswith("1:1") else (1920, 1080))
                    fps = 24
                    scene_files = []
                    for i, image in enumerate(images[:len(scenes)]):
                        ext = Path(image.name).suffix.lower() or ".jpg"
                        source = work / f"image_{i}{ext}"
                        source.write_bytes(image.getvalue())
                        destination = work / f"scene_{i}.mp4"
                        frames = seconds * fps
                        vf = (f"scale={width}:{height}:force_original_aspect_ratio=increase,crop={width}:{height},"
                              f"zoompan=z='min(zoom+0.0007,1.12)':d={frames}:s={width}x{height}:fps={fps},"
                              f"fade=t=in:st=0:d=0.3,fade=t=out:st={seconds-0.3}:d=0.3,format=yuv420p")
                        run([ff, "-y", "-loop", "1", "-i", str(source), "-t", str(seconds), "-vf", vf,
                             "-an", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "23", str(destination)])
                        scene_files.append(destination)
                    concat = work / "concat.txt"
                    concat.write_text("".join(f"file '{p.as_posix()}'\n" for p in scene_files), encoding="utf-8")
                    silent = work / "silent.mp4"
                    run([ff, "-y", "-f", "concat", "-safe", "0", "-i", str(concat), "-c", "copy", str(silent)])
                    narration = " ".join(s["text"] for s in scenes)
                    voice_file = work / "voice.mp3"
                    async def make_voice():
                        await edge_tts.Communicate(narration, voice, rate=speed).save(str(voice_file))
                    asyncio.run(make_voice())
                    safe_name = re.sub(r"[^A-Za-z0-9_-]", "_", project) or "LaraVisionX_video"
                    final = OUT / f"{safe_name}.mp4"
                    if st.session_state.get("music"):
                        music_file = work / "music"
                        music_file.write_bytes(st.session_state.music)
                        cmd = [ff, "-y", "-i", str(silent), "-i", str(voice_file), "-stream_loop", "-1", "-i", str(music_file),
                               "-filter_complex", f"[1:a]volume=1[v];[2:a]volume={music_volume}[m];[v][m]amix=inputs=2:duration=first[a]",
                               "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-shortest", str(final)]
                    else:
                        cmd = [ff, "-y", "-i", str(silent), "-i", str(voice_file), "-map", "0:v", "-map", "1:a",
                               "-c:v", "copy", "-c:a", "aac", "-shortest", str(final)]
                    run(cmd)
                    st.success("Video rendered successfully.")
                    st.video(str(final))
                    st.download_button("Download MP4", final.read_bytes(), file_name=final.name, mime="video/mp4")
                    st.caption(f"Saved locally: {final}")
                except Exception as error:
                    st.error(f"Render failed: {error}")

st.caption("LaraVisionX Personal Studio • Local-first prototype • MP4s are saved in the outputs folder.")
