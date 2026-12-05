from Backend.ingest import github_repo_to_embeddings
from Backend.workflows.codebase import workflow

repo_url = input("Enter GitHub repo URL: ")
github_repo_to_embeddings(repo_url)

while True:
    query = input("Ask about the codebase (or type 'exit' to quit): ")
    if query.lower() == 'exit':
        break
    result = workflow.invoke(query)
    print(f"Answer: {result}")