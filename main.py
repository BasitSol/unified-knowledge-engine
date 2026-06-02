import os
os.environ["USER_AGENT"] = "KDS-RAG-App/1.0"

from dotenv import load_dotenv

from langchain_community.document_loaders import PyPDFLoader, Docx2txtLoader, WebBaseLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnablePassthrough

load_dotenv()

PDF_PATH = "test.pdf"
DOCX_PATH = "Stats.docx"
WEB_URL = "https://en.wikipedia.org/wiki/Cancer"
VECTOR_DB_DIR = "vector_db"


def load_documents():
    docs = []

    pdf_docs = PyPDFLoader(PDF_PATH).load()
    for d in pdf_docs:
        d.metadata["source_type"] = "pdf"
        d.metadata["source"] = PDF_PATH
    docs.extend(pdf_docs)

    docx_docs = Docx2txtLoader(DOCX_PATH).load()
    for d in docx_docs:
        d.metadata["source_type"] = "docx"
        d.metadata["source"] = DOCX_PATH
    docs.extend(docx_docs)

    web_docs = WebBaseLoader(WEB_URL).load()
    for d in web_docs:
        d.metadata["source_type"] = "web"
        d.metadata["source"] = WEB_URL
    docs.extend(web_docs)

    return docs


def split_documents(docs):
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200
    )
    return splitter.split_documents(docs)


def get_embeddings():
    return HuggingFaceEmbeddings(
        model_name="sentence-transformers/all-MiniLM-L6-v2"
    )


def create_vector_db(chunks):
    return Chroma.from_documents(
        documents=chunks,
        embedding=get_embeddings(),
        persist_directory=VECTOR_DB_DIR,
        collection_metadata={"hnsw:space": "cosine"}
    )


def load_vector_db():
    return Chroma(
        persist_directory=VECTOR_DB_DIR,
        embedding_function=get_embeddings()
    )


def format_docs(docs):
    return "\n\n".join(doc.page_content for doc in docs)


def build_qa_chain(vector_db):
    retriever = vector_db.as_retriever(
        search_type="similarity",
        search_kwargs={"k": 4}
    )

    llm = ChatGoogleGenerativeAI(
        model="gemini-2.5-flash",
        temperature=0
    )

    prompt = ChatPromptTemplate.from_template("""
Answer the question using only the provided context.

Context:
{context}

Question:
{question}
""")

    qa_chain = (
        {
            "context": retriever | format_docs,
            "question": RunnablePassthrough()
        }
        | prompt
        | llm
    )

    return qa_chain, retriever


def ingest_data():
    docs = load_documents()
    chunks = split_documents(docs)
    vector_db = create_vector_db(chunks)

    print(f"Loaded documents: {len(docs)}")
    print(f"Created chunks: {len(chunks)}")
    print("Vector database created successfully.")

    return vector_db


def ask_question(question):
    vector_db = load_vector_db()
    qa_chain, retriever = build_qa_chain(vector_db)

    response = qa_chain.invoke(question)
    source_documents = retriever.invoke(question)

    print("\nAnswer:")
    print(response.content)

    print("\nSources:")
    for doc in source_documents:
        print("-", doc.metadata.get("source"), "|", doc.metadata.get("source_type"))


if __name__ == "__main__":
    ingest_data()

    while True:
        query = input("\nAsk a question: ")

        if query.lower() in ["exit", "quit"]:
            break

        ask_question(query)