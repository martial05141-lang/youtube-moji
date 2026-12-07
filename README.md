# YouTube 文字起こし抽出ツール (Webアプリ)

通常動画・YouTube Shorts・ライブアーカイブのURLから字幕データを抽出し、テキストやSRT形式でダウンロードできるStreamlit製Webアプリです。

## 起動方法

```bash
pip install -r requirements.txt
streamlit run app.py
```

起動後、ブラウザで `http://localhost:8501` が開きます。

## 対応URL
- `https://www.youtube.com/watch?v=...`
- `https://youtu.be/...`
- `https://www.youtube.com/shorts/...`
- `https://www.youtube.com/live/...`
