from langchain_community.vectorstores import Chroma
from langchain_huggingface import HuggingFaceEndpointEmbeddings
from dotenv import load_dotenv
import os

load_dotenv()

vector_store = Chroma(
    embedding_function=HuggingFaceEndpointEmbeddings(model="sentence-transformers/all-MiniLM-L6-v2"),
    collection_name="github-repo-embeddings",
    persist_directory='./my-chroma-db'
)
retriever = vector_store.as_retriever(search_kwargs={"k": 3})

user_query = input("Enter your query: ")
results = retriever.invoke(user_query)
print("Relevant documents:")
for i, doc in enumerate(results):
    print(f"Document {i+1}: {doc.page_content}")  