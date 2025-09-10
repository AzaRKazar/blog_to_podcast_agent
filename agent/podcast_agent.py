from agno.agent import Agent
from agno.models.ollama import Ollama
from agno.tools.eleven_labs import ElevenLabsTools
from agno.tools.firecrawl import FirecrawlTools
from .prompts import summarization_prompt

def get_podcast_agent():
    """
    Initializes the Blog-to-Podcast Agent.
    Summarizes blog content (locally via Ollama) and generates audio with ElevenLabs.
    """
    return Agent(
        name="Blog to Podcast Agent",
        agent_id="blog_to_podcast_agent",
        model=Ollama(id="llama3.2:latest"),  # Local summarizer
        tools=[
            ElevenLabsTools(
                voice_id="JBFqnCBsd6RMkjVDRZzb",
                model_id="eleven_multilingual_v2",
                target_directory="audio_generations",
            ),
            FirecrawlTools(),
        ],
        description="An agent that scrapes blogs, summarizes them, and generates podcasts.",
        instructions=[summarization_prompt],
        markdown=True,
        debug_mode=True,
    )
