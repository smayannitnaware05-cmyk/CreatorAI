
import streamlit as st
import tempfile
import os
import hashlib

from video_analyzer import analyze_video
from youtube_manager import upload_video

st.set_page_config(
    page_title="Creator AI",
    page_icon="🎬",
    layout="wide"
)

# Session state
defaults = {
    "analysis": "",
    "video_id": None,
    "title": "",
    "description": "",
    "tags": "",
    "uploaded_id": None
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value

# Header
st.title("🎬 Creator AI")
st.subheader("Your Personal YouTube Automation Assistant")

st.sidebar.title("Creator AI")
st.sidebar.success("Channel: Market Autopsy")
st.sidebar.info("Upload mode: Private")

st.divider()

# Video uploader
video = st.file_uploader(
    "Upload your video",
    type=["mp4", "mov", "webm"]
)

if video is not None:

    # Reset metadata when a different video is selected
    video_id = hashlib.sha256(video.getbuffer()).hexdigest()

    if st.session_state.video_id != video_id:
        st.session_state.video_id = video_id
        st.session_state.analysis = ""
        st.session_state.title = ""
        st.session_state.description = ""
        st.session_state.tags = ""
        st.session_state.uploaded_id = None
        st.session_state.approval = False

    st.success("Video loaded successfully!")

    col1, col2 = st.columns(2)

    with col1:
        st.write(f"**Filename:** {video.name}")

    with col2:
        st.write(f"**Size:** {video.size / (1024 * 1024):.2f} MB")

    st.video(video)

    # AI analysis
    if st.button("🤖 Analyse Video", type="primary"):

        video_path = None

        try:
            with tempfile.NamedTemporaryFile(
                delete=False,
                suffix=os.path.splitext(video.name)[1]
            ) as temp_file:

                temp_file.write(video.getbuffer())
                video_path = temp_file.name

            with st.spinner("Creator AI is analysing your video..."):

                st.session_state.analysis = analyze_video(video_path)

            st.success("AI analysis completed!")

        except Exception as e:
            st.error(f"Analysis failed: {e}")

        finally:
            if video_path and os.path.exists(video_path):
                os.remove(video_path)

    # Display AI-generated metadata
    if st.session_state.analysis:

        st.divider()
        st.header("🤖 AI Generated YouTube Metadata")

        st.markdown(st.session_state.analysis)

        st.divider()
        st.header("📝 Prepare YouTube Upload")

        title = st.text_input(
            "Video Title",
            max_chars=100,
            key="title"
        )

        description = st.text_area(
            "Video Description",
            height=200,
            max_chars=5000,
            key="description"
        )

        tags = st.text_area(
            "YouTube Tags (comma separated)",
            key="tags"
        )

        st.info("Audience: General audience (not made for kids)")
        st.info("Visibility: Private")

        approved = st.checkbox(
            "I have reviewed the metadata and approve this upload.",
            key="approval"
        )

        if st.button(
            "🚀 Upload to YouTube",
            type="primary",
            disabled=(
                not approved
                or not title.strip()
                or st.session_state.uploaded_id is not None
            )
        ):

            video_path = None

            try:
                tag_list = [
                    tag.strip()
                    for tag in tags.split(",")
                    if tag.strip()
                ]

                with tempfile.NamedTemporaryFile(
                    delete=False,
                    suffix=os.path.splitext(video.name)[1]
                ) as temp_file:

                    temp_file.write(video.getbuffer())
                    video_path = temp_file.name

                with st.spinner("Uploading video to YouTube..."):

                    response = upload_video(
                        video_path,
                        title,
                        description,
                        tag_list
                    )

                st.session_state.uploaded_id = response["id"]

                st.balloons()

            except Exception as e:
                st.error(f"Upload failed: {e}")

            finally:
                if video_path and os.path.exists(video_path):
                    os.remove(video_path)

        if st.session_state.uploaded_id:

            st.success("Video uploaded successfully!")

            uploaded_id = st.session_state.uploaded_id

            st.link_button(
                "Open in YouTube Studio",
                f"https://studio.youtube.com/video/{uploaded_id}/edit"
            )

else:
    st.info("Upload a video to get started.")

st.divider()
st.caption("Creator AI | Personal YouTube Automation System")
