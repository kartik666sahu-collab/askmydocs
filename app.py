import streamlit as st
from pathlib import Path

from backend.main import ask_question
from backend.document_processor import process_document
from backend.embeddings import generate_embeddings
from backend.vector_store import replace_document

# Page configuration
st.set_page_config(
    page_title="AskMyDocs",
    page_icon="📄",
    layout="centered"
)

# Application title
st.title("📄 AskMyDocs")

# Description
st.write(
    "Ask questions about your documents "
    "and get answers using AI."
)

st.subheader("Upload your PDF")

uploaded_file = st.file_uploader(
    "Choose a PDF document",
    type=["pdf"]
)

if st.button("Process PDF"):
    if uploaded_file is not None:

        upload_dir = Path("data/uploads")
        upload_dir.mkdir(parents=True, exist_ok=True)

        pdf_path = upload_dir / uploaded_file.name

        with open(pdf_path, "wb") as file:
            file.write(uploaded_file.getbuffer())

        try:
            with st.spinner("Processing your document..."):

                chunks = process_document(str(pdf_path))

                embeddings = generate_embeddings(
                    [chunk["text"] for chunk in chunks]
                )

                replace_document(
                    uploaded_file.name,
                    chunks,
                    embeddings
                )

            st.success(
                f"Successfully processed {uploaded_file.name}! "
                f"Total chunks: {len(chunks)}"
            )

        except Exception as error:
            st.error("Failed to process the PDF. Please try again.")
            st.caption(f"Technical details: {error}")

    else:
        st.warning("Please upload a PDF first.")

# Question input
question = st.text_input(
    "Ask a question about your document:"
)

# Submit button
if st.button("Ask"):
    if question:
        try:
            with st.spinner("Searching your document and generating answer..."):
                result = ask_question(question)

            st.subheader("Answer")
            st.success(result["answer"])

            st.subheader("Sources")

            for index, chunk in enumerate(result["chunks"], start=1):

                with st.expander(
                    f"Source {index}: {chunk['document']} — Page {chunk['page']}"
                ):
                    st.write(chunk["text"])

        except Exception:
            st.error(
                "Something went wrong while generating the answer. "
                "Please check that Ollama is running and try again."
            )

    else:
        st.warning("Please enter a question.")