# Spot YT API — Vercel deployment

## Deploy
1. Upload this folder's contents to a GitHub repository.
2. In Vercel, choose **Add New → Project** and import that repository.
3. Keep the project root directory at the repository root.
4. Deploy. No environment variables are required.

## Endpoints
- `/`
- `/spotify?q=<song name or link>`
- `/youtube?q=<song name or link>`
- `/info?q=<song name or link>`

Example: `https://YOUR-PROJECT.vercel.app/info?q=Pink%20Lips`

The API uses the upstream Songsaver service. Availability and track resolution depend on that service.
