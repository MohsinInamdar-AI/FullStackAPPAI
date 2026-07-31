import streamlit as st
import requests

st.title("Image Generation Chatbot")

# Initialize chat history
if "messages" not in st.session_state:
    st.session_state.messages = []

# Display chat messages from history on app rerun
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if "image" in message:
            st.image(message["image"])

# Accept user input and optional image upload
uploaded_file = st.file_uploader("Upload an image (optional)", type=["png", "jpg", "jpeg"])
prompt = st.chat_input("What do you want to do with this image?")

if prompt:
    # Display user message
    with st.chat_message("user"):
        st.markdown(prompt)
        if uploaded_file:
            st.image(uploaded_file, width=250)
            
    user_msg = {"role": "user", "content": prompt}
    if uploaded_file:
        user_msg["image"] = uploaded_file
    st.session_state.messages.append(user_msg)

    # Prepare data for backend port (e.g., FastAPI running on localhost:8000)
    backend_url = "http://localhost:8000/generate-image"
    
    files = None
    if uploaded_file:
        files = {"file": (uploaded_file.name, uploaded_file.getvalue(), uploaded_file.type)}
    data = {"prompt": prompt}

    # Send request to backend
    with st.chat_message("assistant"):
        with st.spinner("Generating response from backend..."):
            try:
                response = requests.post(backend_url, data=data, files=files)
                if response.status_code == 200:
                    res_json = response.json()
                    reply_text = res_json.get("text", "Here is your result:")
                    # Assuming backend returns an image URL or base64/bytes
                    image_url = res_json.get("image_url") 
                    
                    st.markdown(reply_text)
                    if image_url:
                        st.image(image_url)
                        st.session_state.messages.append({"role": "assistant", "content": reply_text, "image": image_url})
                    else:
                        st.session_state.messages.append({"role": "assistant", "content": reply_text})
                else:
                    st.error("Backend error occurred.")
            except requests.exceptions.ConnectionError:
                st.error("Could not connect to the backend server.")
