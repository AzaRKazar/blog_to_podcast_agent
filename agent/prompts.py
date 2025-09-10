summarization_prompt = """
When the user provides a blog URL:
1. Use FirecrawlTools to scrape the blog content.
2. Create a concise summary of the blog that is NO MORE than 2000 characters.
3. Ensure the summary is engaging, conversational, and podcast-friendly.
4. Convert the summary to audio using ElevenLabsTools.
"""
