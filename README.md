# EPUB Arabic Translator Bot (Enzonic version)

Telegram bot that receives an EPUB, translates readable HTML text into Arabic with Gemini, and returns a rebuilt EPUB.

## Environment variables
- `BOT_TOKEN`: Telegram bot token from BotFather
- `GEMINI_API_KEY`: Gemini API key
- `GEMINI_MODEL`: defaults to `gemini-2.5-flash`
- `MAX_FILE_MB`: defaults to 20
- `BATCH_MAX_CHARS`: defaults to 7000

## Enzonic Python hosting
1. Create a Python server using Enzonic Python hosting.
2. Connect/import this GitHub repository, or upload the project files.
3. Set `BOT_TOKEN` and `GEMINI_API_KEY` as environment variables in the panel.
4. Use `python bot.py` as the startup command.
5. Ensure `requirements.txt` is installed (Enzonic says it installs requirements automatically for custom Git repositories).
6. Start/restart the server and inspect its console logs.

This version uses Telegram long polling, suitable for a persistent Python worker. It does not need a public webhook URL.

## Notes / limitations
- Free hosting is subject to Enzonic capacity and its published limits.
- Gemini free quota and model availability can change; long novels may require many requests.
- Telegram's hosted Bot API has file size limits; this project uses a conservative 20 MB default.
- EPUBs with complex layouts, embedded image text, scanned pages, or DRM may not translate correctly.
- This starter preserves the EPUB package and HTML structure, but it does not translate text embedded in images or metadata.
- Never commit API keys or bot tokens to GitHub.
