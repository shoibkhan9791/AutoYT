#!/bin/bash
STREAM_KEY=$YT_STREAM_KEY
YOUTUBE_URL="rtmp://https://youtube.com"

if [ ! -f "daily_long.mp4" ]; then
    echo "Video file not found for stream"
    exit 1
fi

timeout 7200 ffmpeg -re -stream_loop -1 -i "daily_long.mp4" \
    -c:v libx264 -preset veryfast -maxrate 3000k -bufsize 6000k \
    -pix_fmt yuv420p -g 50 -c:a aac -b:a 128k -ar 44100 \
    -f flv "$YOUTUBE_URL"
