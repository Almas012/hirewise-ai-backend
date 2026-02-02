from qdrant_client import QdrantClient
from qdrant_client.http.models import VectorParams, Distance, Filter, FieldCondition, MatchValue
from langchain_ollama import OllamaEmbeddings
from langchain_qdrant import QdrantVectorStore
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter


COLLECTION_NAME = "resumes"


def index_resume(user_id: int, resume_text: str):
    embeddings = OllamaEmbeddings(model="nomic-embed-text")
    client = QdrantClient(url="http://localhost:6333")

    # ✅ ENSURE COLLECTION EXISTS (THIS IS THE KEY)
    if COLLECTION_NAME not in [c.name for c in client.get_collections().collections]:
        client.create_collection(
            collection_name=COLLECTION_NAME,
            vectors_config=VectorParams(
                size=768,  # nomic-embed-text = 768 dims
                distance=Distance.COSINE,
            ),
        )

    # ✅ DELETE OLD VECTORS for this user before indexing new ones
    # This prevents mixing data from previous resume uploads
    client.delete(
        collection_name=COLLECTION_NAME,
        points_selector=Filter(
            must=[
                FieldCondition(
                    key="metadata.user_id",
                    match=MatchValue(value=user_id),
                )
            ]
        ),
    )

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=800,
        chunk_overlap=100,
    )

    chunks = splitter.split_text(resume_text)

    documents = [
        Document(
            page_content=chunk,
            metadata={"user_id": user_id},
        )
        for chunk in chunks
    ]

    vector_store = QdrantVectorStore(
        client=client,
        collection_name=COLLECTION_NAME,
        embedding=embeddings,
    )

    vector_store.add_documents(documents)

    return True
