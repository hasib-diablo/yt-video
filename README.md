# DIABLO Spot YT API

Python Flask API for Spotify/YouTube track lookup and audio streaming.

## Deploy on Render (recommended)

This repository is configured for Render as a Python Web Service.

- Runtime: Python 3
- Build command: `pip install -r requirements.txt`
- Start command: `python -m gunicorn --workers 1 --threads 8 --timeout 120 app:app`
- Health check: `/`

You can also use the included `render.yaml` as a Blueprint.

After deployment, test:

- `/`
- `/spotify?q=pink+lips`
- `/youtube?q=pink+lips`
- `/info?q=pink+lips`

Example: `https://YOUR-SERVICE.onrender.com/youtube?q=pink+lips`

## Deploy on Vercel

The original Vercel entry point remains at `api/index.py` with `vercel.json`.

## Notes

The API depends on the upstream Songsaver service for search and download resolution. Audio availability, upstream rate limits, and track resolution are outside this application's control. Render's free web services may sleep when idle.
