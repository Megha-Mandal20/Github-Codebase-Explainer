from langchain_huggingface import HuggingFaceEndpointEmbeddings
from langchain_community.document_loaders import GitLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import FAISS
import os
import tempfile
import shutil

embeddings = HuggingFaceEndpointEmbeddings(
    model="sentence-transformers/all-MiniLM-L6-v2",
    huggingfacehub_api_token=os.getenv("HUGGINGFACEHUB_API_TOKEN")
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

    except Exception as e:
       print(f"Main branch failed: {e}")
       print("Trying master branch...")

       loader = GitLoader(
         clone_url=repo_url,
         repo_path=local_path,
         branch="master"
       )
       docs = list(loader.load())

  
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
    vectorstore.save_local("./my-faiss-db")

    print(f"Stored {len(chunks)} chunks.")

    if os.path.exists(local_path):
     shutil.rmtree(local_path, ignore_errors=True)

    return {
        "status": "success",
        "docs_loaded": len(docs)
    }


if __name__ == "__main__":
    repo_url = input("Enter GitHub repo URL: ")
    github_repo_to_embeddings(repo_url)