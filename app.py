import re
import streamlit as st
from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api._errors import (
    NoTranscriptFound,
    TranscriptsDisabled,
    VideoUnavailable,
)

st.set_page_config(
    page_title="YouTube 文字起こし抽出ツール",
    page_icon="🎬",
    layout="centered",
)

st.title("YouTube 文字起こし抽出ツール")
st.caption("通常動画・YouTube Shorts・ライブアーカイブのURLから字幕を抽出します。")


def extract_video_id(url: str) -> str:
    pattern = r"(?:v=|youtu\.be\/|shorts\/|live\/|embed\/)([0-9A-Za-z_-]{11})"
    match = re.search(pattern, url.strip())
    if not match:
        raise ValueError("有効なYouTubeのURLを入力してください。")
    return match.group(1)


def format_timestamp_simple(seconds: float) -> str:
    total = int(seconds)
    m, s = divmod(total, 60)
    h, m = divmod(m, 60)
    return f"{h:02d}:{m:02d}:{s:02d}" if h > 0 else f"{m:02d}:{s:02d}"


def format_timestamp_srt(seconds: float) -> str:
    millis = int(round((seconds - int(seconds)) * 1000))
    total = int(seconds)
    m, s = divmod(total, 60)
    h, m = divmod(m, 60)
    return f"{h:02d}:{m:02d}:{s:02d},{millis:03d}"


def get_item_fields(item) -> tuple[str, float, float]:
    if hasattr(item, "text"):
        return item.text, float(item.start), float(getattr(item, "duration", 0.0))
    return item["text"], float(item["start"]), float(item.get("duration", 0.0))


def fetch_transcript(video_id: str, languages: list[str]):
    ytt_api = YouTubeTranscriptApi()
    if hasattr(ytt_api, "fetch"):
        return ytt_api.fetch(video_id, languages=languages)
    return YouTubeTranscriptApi.get_transcript(video_id, languages=languages)


def build_output(items, output_format: str) -> str:
    if output_format == "タイムスタンプ付き (.txt)":
        lines = []
        for item in items:
            text, start, _ = get_item_fields(item)
            clean_text = text.replace("\n", " ").strip()
            lines.append(f"[{format_timestamp_simple(start)}] {clean_text}")
        return "\n".join(lines)

    if output_format == "SRT字幕形式 (.srt)":
        blocks = []
        for idx, item in enumerate(items, start=1):
            text, start, duration = get_item_fields(item)
            end = start + max(duration, 1.0)
            blocks.append(
                f"{idx}\n"
                f"{format_timestamp_srt(start)} --> {format_timestamp_srt(end)}\n"
                f"{text.strip()}"
            )
        return "\n\n".join(blocks)

    # プレーンテキスト (.txt)
    lines = []
    for item in items:
        text, _, _ = get_item_fields(item)
        lines.append(text.replace("\n", " ").strip())
    return "\n".join(lines)


url = st.text_input(
    "YouTubeのURL",
    placeholder="https://www.youtube.com/watch?v=... または https://www.youtube.com/shorts/...",
)

col1, col2 = st.columns(2)
with col1:
    lang_choice = st.selectbox("優先言語", ["日本語 → 英語", "英語 → 日本語"])
    languages = ["ja", "en"] if lang_choice.startswith("日本語") else ["en", "ja"]
with col2:
    output_format = st.selectbox(
        "出力形式",
        ["タイムスタンプ付き (.txt)", "プレーンテキスト (.txt)", "SRT字幕形式 (.srt)"],
    )

if st.button("文字起こしを抽出", type="primary", use_container_width=True):
    if not url.strip():
        st.warning("URLを入力してください。")
    else:
        try:
            video_id = extract_video_id(url)
            with st.spinner("字幕を取得中..."):
                items = list(fetch_transcript(video_id, languages))
                result_text = build_output(items, output_format)

            st.video(f"https://www.youtube.com/watch?v={video_id}")
            st.success("抽出が完了しました。")

            m1, m2 = st.columns(2)
            m1.metric("行数 / セグメント数", f"{len(items):,}")
            m2.metric("文字数", f"{len(result_text):,}")

            is_srt = output_format.startswith("SRT")
            ext = "srt" if is_srt else "txt"
            st.download_button(
                label=f"ファイルをダウンロード (.{ext})",
                data=result_text.encode("utf-8"),
                file_name=f"transcript_{video_id}.{ext}",
                mime="text/plain",
                use_container_width=True,
            )

            st.text_area("抽出結果", value=result_text, height=400)

        except ValueError as e:
            st.error(str(e))
        except TranscriptsDisabled:
            st.error("この動画は字幕が無効になっています。")
        except NoTranscriptFound:
            st.error("指定した言語の字幕が見つかりませんでした。")
        except VideoUnavailable:
            st.error("この動画は非公開または削除されているため取得できません。")
        except Exception as e:
            st.error(f"取得に失敗しました: {e}")
