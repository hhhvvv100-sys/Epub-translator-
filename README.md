# EPUB Arabic Translator Bot

Telegram bot that receives an EPUB, translates readable HTML text into Arabic with Gemini, and returns a rebuilt EPUB.

## Environment variables

- `BOT_TOKEN`: Telegram bot token from BotFather
- `GEMINI_API_KEY`: Gemini API key
- `WEBHOOK_SECRET`: long random URL path secret (Render can generate it)
- `GEMINI_MODEL`: defaults to `gemini-2.5-flash`
- `MAX_FILE_MB`: defaults to 20

## Deploy

1. Upload this project to a private GitHub repository.
2. In Render, create a Web Service from that repository.
3. Render can read `render.yaml`; add `BOT_TOKEN` and `GEMINI_API_KEY` as secret environment variables.
4. Deploy. The service uses Telegram webhooks and `RENDER_EXTERNAL_URL`.

## Notes / limitations

- Free hosting may sleep when idle and may have limited CPU, memory, execution time, and disk.
- Telegram's hosted Bot API has file size limits; this project uses a conservative 20 MB default.
- The free Gemini quota can change and may be exhausted. Long novels can require many requests.
- EPUBs with complex layouts, embedded image text, scanned pages, or unusual DRM may not translate correctly.
- This starter preserves the EPUB package and HTML structure, but it does not translate text embedded in images or metadata.
- Do not commit API keys or bot tokens to GitHub.
