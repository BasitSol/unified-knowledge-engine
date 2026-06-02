# RAG Project

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![Status](https://img.shields.io/badge/Status-Ready%20to%20run-brightgreen.svg)]()

This is a compact Retrieval-Augmented Generation (RAG) system built in Python. It ingests a PDF, a DOCX file, and a web page, stores the content in a local Chroma vector database, and answers questions with Google Gemini using retrieved context only.

## What It Does

- Loads documents from `test.pdf`, `Stats.docx`, and `https://en.wikipedia.org/wiki/Cancer`.
- Splits the loaded content into overlapping chunks for retrieval.
- Creates and persists a local Chroma vector store in `vector_db/`.
- Uses `sentence-transformers/all-MiniLM-L6-v2` for embeddings.
- Uses `gemini-2.5-flash` through Google Generative AI for answering questions.
- Runs in a simple terminal loop until you type `exit` or `quit`.

## Project Structure

```text
RAG-Project/
├── main.py
├── test.pdf
├── Stats.docx
├── vector_db/
│   ├── chroma.sqlite3
│   └── ...
└── README.md
```

## Architecture

The application has two main stages: ingestion and question answering.

```mermaid
flowchart TD
    A[PDF: test.pdf] --> D[Document Loader]
    B[DOCX: Stats.docx] --> D
    C[Web page: Wikipedia Cancer article] --> D

    D --> E[Add metadata: source and source_type]
    E --> F[RecursiveCharacterTextSplitter]
    F --> G[Chunks]
    G --> H[HuggingFace Embeddings<br/>all-MiniLM-L6-v2]
    H --> I[Chroma Vector Store<br/>vector_db/]

    J[User Question] --> K[Load persisted Chroma DB]
    K --> L[Retriever<br/>similarity search, k=4]
    L --> M[Format retrieved chunks]
    M --> N[Gemini 2.5 Flash]
    J --> O[Prompt Template]
    O --> N
    N --> P[Answer + Source list]
```

### Ingestion Flow

`main.py` starts by calling `ingest_data()`.

1. `load_documents()` reads the three source types.
2. Each loaded document is tagged with metadata:
   - `source_type` such as `pdf`, `docx`, or `web`
   - `source` containing the original path or URL
3. `split_documents()` breaks the content into chunks of 1000 characters with 200 characters of overlap.
4. `create_vector_db()` embeds the chunks and saves them to `vector_db/` using cosine similarity.

### Question Answering Flow

When a user enters a question:

1. `load_vector_db()` opens the persisted Chroma store.
2. `build_qa_chain()` creates a retriever with similarity search and `k=4`.
3. The top matches are converted into plain text context.
4. A prompt instructs Gemini to answer only from the provided context.
5. The answer is printed, followed by the retrieved source documents.

## Why This Works Well

This design keeps answers grounded in the indexed documents instead of relying on the model alone. The retriever limits the model to the most relevant chunks, and the prompt explicitly says to use only the provided context. That makes the system easier to control and usually improves factual accuracy for the specific corpus you indexed.

## Requirements

- Python 3.10 or newer
- A valid Google AI API key
- Internet access for the web loader and Gemini API

## Installation

Create and activate a virtual environment, then install the dependencies:

```bash
pip install -r requirements.txt
```

The repository includes a `requirements.txt` file for reproducible installs.

## Environment Variables

Create a `.env` file in the project root with your Google API key. You can copy from `.env.example` and fill in the real value locally:

```env
GOOGLE_API_KEY=your_google_api_key_here
```

The app also sets a custom `USER_AGENT` in code for the web loader.

## Run

```bash
python main.py
```

The first run ingests the documents and creates the local vector database. After that, the app loads the stored database and lets you ask questions interactively.

## Expected Output

After startup, you should see output similar to:

```text
Loaded documents: 3
Created chunks: ...
Vector database created successfully.

Ask a question:
```

After each question, the app prints:

- `Answer:` followed by the generated response
- `Sources:` followed by the matched source file or URL and its source type

## Configuration Notes

The most important settings live at the top of `main.py`:

- `PDF_PATH` points to the PDF source file.
- `DOCX_PATH` points to the DOCX source file.
- `WEB_URL` points to the web document to index.
- `VECTOR_DB_DIR` defines where Chroma persists the index.

If you want to use your own documents, replace those values and rerun the script.

## How The Pieces Fit Together

- `PyPDFLoader`, `Docx2txtLoader`, and `WebBaseLoader` extract raw text.
- `RecursiveCharacterTextSplitter` prepares the text for retrieval.
- `HuggingFaceEmbeddings` converts text chunks into vectors.
- `Chroma` stores and retrieves vectors locally.
- `ChatGoogleGenerativeAI` generates the final answer.
- `ChatPromptTemplate` keeps the model constrained to the retrieved context.

## Operational Notes

- The `vector_db/` folder is generated data and can be rebuilt from the source files.
- The `.env` file should not be committed to GitHub.
- If you update the source documents, delete `vector_db/` and rerun `main.py` to rebuild the index.

## Troubleshooting

If the app does not start, check the following:

- Your `.env` file contains a valid `GOOGLE_API_KEY`.
- The Python packages listed above are installed in the active environment.
- `test.pdf` and `Stats.docx` exist in the project root.
- Internet access is available for the Wikipedia loader and Gemini API.

If answers look stale, rebuild the vector database by removing the existing `vector_db/` directory and running the script again.

## GitHub Hygiene

The repository is configured to keep local secrets and generated artifacts out of Git:

- `.env` stays local and is ignored.
- `vector_db/` is ignored because it is a generated Chroma store.
- `requirements.txt` captures the runtime dependencies.

Before pushing, confirm your real Google API key exists only in your local `.env` file and not in any tracked file.

## Customization Ideas

- Add a CLI flag or config file for choosing source documents.
- Replace the fixed web URL with a user-supplied URL.
- Add citations in the answer body instead of printing them separately.
- Expose the pipeline through a web UI or API.
