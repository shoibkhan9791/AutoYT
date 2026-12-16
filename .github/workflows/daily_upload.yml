name: Daily Auto YouTube Shorts

on:
  schedule:
    - cron: '30 12 * * *'
  workflow_dispatch:

jobs:
  build-and-upload:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.10'
      - name: Install System Tools
        run: sudo apt-get update && sudo apt-get install -y ffmpeg fonts-dejavu fonts-noto-core
      - name: Install Python Libraries
        run: pip install google-genai edge-tts moviepy==1.0.3 pillow numpy google-api-python-client google-auth-oauthlib
      - name: Generate and Upload Video
        env:
          GEMINI_API_KEY: ${{ secrets.GEMINI_API_KEY }}
          YT_CLIENT_JSON: ${{ secrets.YT_CLIENT_JSON }}
          YT_REFRESH_TOKEN: ${{ secrets.YT_REFRESH_TOKEN }}
        run: python auto_video.py
