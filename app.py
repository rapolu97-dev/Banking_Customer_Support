import streamlit as st
from icici_faq import faq_data_ingestion, faq_chain

faq_data_ingestion()

st.title("Banking Customer Support")

if "messages" not in st.session_state:
    st.session_state.messages = []

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

query = st.chat_input("Enter your query here")

if query:
    with st.chat_message(name = "user"):
        st.markdown(query)
    st.session_state.messages.append({
        "role":"user",
        "content":query
    })

    response = faq_chain(query)
    with st.chat_message(name = "assistant"):
        st.markdown(response)
    st.session_state.messages.append({
        "role":"assistant",
        "content":response
    })

