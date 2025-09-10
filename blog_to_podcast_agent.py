# import os
# from uuid import uuid4
# import streamlit as st
# from dotenv import load_dotenv
# from agent.podcast_agent import get_podcast_agent
# from elevenlabs import generate, save, set_api_key

# # Load environment variables from .env
# load_dotenv()

# # Streamlit Page Setup
# st.set_page_config(page_title="📰 ➡️ 🎙️ Blog to Podcast Agent", page_icon="🎙️")
# st.title("📰 ➡️ 🎙️ Blog to Podcast Agent")

# # Sidebar: API Keys
# st.sidebar.header("🔑 API Keys")

# elevenlabs_api_key = st.sidebar.text_input(
#     "ElevenLabs API Key", type="password", value=os.getenv("ELEVEN_LABS_API_KEY")
# )
# firecrawl_api_key = st.sidebar.text_input(
#     "Firecrawl API Key", type="password", value=os.getenv("FIRECRAWL_API_KEY")
# )

# # Blog URL input
# url = st.text_input("Enter the Blog URL:", "")

# # Button
# generate_button = st.button(
#     "🎙️ Generate Podcast", disabled=not (elevenlabs_api_key and firecrawl_api_key)
# )

# if not (elevenlabs_api_key and firecrawl_api_key):
#     st.warning("Please enter all required API keys to enable podcast generation.")

# if generate_button:
#     if url.strip() == "":
#         st.warning("Please enter a blog URL first.")
#     else:
#         # Save keys to env
#         os.environ["ELEVEN_LABS_API_KEY"] = elevenlabs_api_key
#         os.environ["FIRECRAWL_API_KEY"] = firecrawl_api_key

#         with st.spinner("Processing... Scraping blog, summarizing, and generating podcast 🎶"):
#             try:
#                 # Step 1: Summarize blog
#                 agent = get_podcast_agent()
#                 response = agent.run(f"Summarize this blog for a podcast: {url}")

#                 summary_text = response.output.strip()

#                 if not summary_text:
#                     st.error("No summary generated. Please try again.")
#                 else:
#                     st.subheader("📝 Podcast Summary")
#                     st.write(summary_text)

#                     # Step 2: Convert to audio with ElevenLabs
#                     set_api_key(elevenlabs_api_key)

#                     audio = generate(
#                         text=summary_text,
#                         voice="Rachel",  # You can change to other ElevenLabs voices
#                         model="eleven_multilingual_v2"
#                     )

#                     save_dir = "audio_generations"
#                     os.makedirs(save_dir, exist_ok=True)
#                     filename = f"{save_dir}/podcast_{uuid4()}.wav"
#                     save(audio, filename)

#                     # Step 3: Play & Download
#                     st.success("Podcast generated successfully! 🎧")
#                     audio_bytes = open(filename, "rb").read()
#                     st.audio(audio_bytes, format="audio/wav")

#                     st.download_button(
#                         label="Download Podcast",
#                         data=audio_bytes,
#                         file_name="generated_podcast.wav",
#                         mime="audio/wav",
#                     )

#             except Exception as e:
#                 st.error(f"An error occurred: {e}")





import os
from uuid import uuid4
import streamlit as st
from dotenv import load_dotenv
from agent.podcast_agent import get_podcast_agent
from elevenlabs.client import ElevenLabs

# Load environment variables from .env
load_dotenv()

# Streamlit Page Setup
st.set_page_config(page_title="📰 ➡️ 🎙️ Blog to Podcast Agent", page_icon="🎙️")
st.title("📰 ➡️ 🎙️ Blog to Podcast Agent")

# Sidebar: API Keys
st.sidebar.header("🔑 API Keys")

elevenlabs_api_key = st.sidebar.text_input(
    "ElevenLabs API Key", type="password", value=os.getenv("ELEVEN_LABS_API_KEY")
)
firecrawl_api_key = st.sidebar.text_input(
    "Firecrawl API Key", type="password", value=os.getenv("FIRECRAWL_API_KEY")
)

# Blog URL input
url = st.text_input("Enter the Blog URL:", "")

# Button
generate_button = st.button(
    "🎙️ Generate Podcast", disabled=not (elevenlabs_api_key and firecrawl_api_key)
)

if not (elevenlabs_api_key and firecrawl_api_key):
    st.warning("Please enter all required API keys to enable podcast generation.")

if generate_button:
    if url.strip() == "":
        st.warning("Please enter a blog URL first.")
    else:
        # Save keys to env
        os.environ["ELEVEN_LABS_API_KEY"] = elevenlabs_api_key
        os.environ["FIRECRAWL_API_KEY"] = firecrawl_api_key

        with st.spinner("Processing... Scraping blog, summarizing, and generating podcast 🎶"):
            try:
                # Step 1: Summarize blog
                agent = get_podcast_agent()
                response = agent.run(f"Summarize this blog for a podcast: {url}")

                # Debug: Check what attributes the response has
                st.write("Response attributes:", dir(response))
                st.write("Response type:", type(response))
                
                # Try different possible attribute names
                summary_text = None
                if hasattr(response, 'output'):
                    summary_text = response.output.strip()
                elif hasattr(response, 'content'):
                    summary_text = response.content.strip()
                elif hasattr(response, 'text'):
                    summary_text = response.text.strip()
                elif hasattr(response, 'result'):
                    summary_text = response.result.strip()
                elif isinstance(response, str):
                    summary_text = response.strip()
                else:
                    # If it's a dict, try common keys
                    if isinstance(response, dict):
                        for key in ['output', 'content', 'text', 'result', 'response']:
                            if key in response:
                                summary_text = response[key].strip()
                                break

                if not summary_text:
                    st.error(f"No summary generated. Response object: {response}")
                else:
                    st.subheader("📝 Podcast Summary")
                    st.write(summary_text)

                    # Step 2: Convert to audio with ElevenLabs
                    # Create ElevenLabs client
                    elevenlabs = ElevenLabs(api_key=elevenlabs_api_key)

                    # Generate audio
                    audio = elevenlabs.text_to_speech.convert(
                        text=summary_text,
                        voice_id="pNInz6obpgDQGcFmaJgB",  # Rachel voice ID
                        model_id="eleven_multilingual_v2"
                    )

                    save_dir = "audio_generations"
                    os.makedirs(save_dir, exist_ok=True)
                    filename = f"{save_dir}/podcast_{uuid4()}.wav"
                    
                    # Save audio to file
                    with open(filename, "wb") as f:
                        for chunk in audio:
                            f.write(chunk)

                    # Step 3: Play & Download
                    st.success("Podcast generated successfully! 🎧")
                    audio_bytes = open(filename, "rb").read()
                    st.audio(audio_bytes, format="audio/wav")

                    st.download_button(
                        label="Download Podcast",
                        data=audio_bytes,
                        file_name="generated_podcast.wav",
                        mime="audio/wav",
                    )

            except Exception as e:
                st.error(f"An error occurred: {e}")
                # Add more detailed error info for debugging
                import traceback
                st.error(f"Full traceback: {traceback.format_exc()}")
