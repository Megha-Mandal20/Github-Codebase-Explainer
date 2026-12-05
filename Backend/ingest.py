from langchain_community.embeddings import FastEmbedEmbeddings
from langchain_community.document_loaders import GitLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import FAISS
from dotenv import load_dotenv
import os
import tempfile
import shutil
import ast

load_dotenv()

INDEX_PATH = "/app/data/faiss-db"

embeddings = FastEmbedEmbeddings(
    model_name="sentence-transformers/all-MiniLM-L6-v2",
    cache_dir="/app/data/fastembed_cache",
)

def github_repo_to_embeddings(repo_url, local_path=None):

    
    if local_path is None:
      local_path = tempfile.mkdtemp(prefix="github_repo_")


    print("Cloning repository...")

    try:
       loader = GitLoader(
          clone_url=repo_url,
          repo_path=local_path,
          branch="main"
       )
       docs = list(loader.load())

       print("Number of documents:", len(docs))

       for doc in docs[:5]:
         print("File:", doc.metadata.get("source"))  

    except Exception as e:
       print(f"Main branch failed: {e}")
       print("Trying master branch...")

       loader = GitLoader(
         clone_url=repo_url,
         repo_path=local_path,
         branch="master"
       )
       docs = list(loader.load())

       print("Number of documents:", len(docs))

       for doc in docs[:5]:
         print("File:", doc.metadata.get("source"))

  
    docs = [
    doc for doc in docs
    if doc.metadata.get("source", "").endswith((".py", ".js", ".ts", ".md"))
    and "node_modules" not in doc.metadata.get("source", "")
    and ".git" not in doc.metadata.get("source", "")
    and "e2e_playwright" not in doc.metadata.get("source", "")  
    and ".github" not in doc.metadata.get("source", "")        
    and "frontend" not in doc.metadata.get("source", "")       
    and "tests" not in doc.metadata.get("source", "")          
    ]

    
    docs = docs[:15]  
    for doc in docs:

      source = doc.metadata.get("source", "")

      if not source.endswith(".py"):
        continue

      try:
        tree = ast.parse(doc.page_content)
        print(f"Successfully parsed: {source}")
      except SyntaxError as e:
        print(f"Skipping invalid Python file: {source}")
        print(f"Reason: {e}")
        continue

    print(f"Loaded {len(docs)} filtered documents.")


    splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,
        chunk_overlap=50
    )

    chunks = splitter.split_documents(docs)

    vectorstore = FAISS.from_documents(
        documents=chunks,
        embedding=embeddings,
    )
    vectorstore.save_local(INDEX_PATH)

    print(f"Stored {len(chunks)} chunks.")

    if os.path.exists(local_path):
     shutil.rmtree(local_path, ignore_errors=True)

    return {
        "status": "success",
        "docs_loaded": len(docs),
        "docs":docs
    }


if __name__ == "__main__":
    repo_url = input("Enter GitHub repo URL: ")
    github_repo_to_embeddings(repo_url)