from langchain_core.prompts import ChatPromptTemplate
from langchain_groq import ChatGroq
from langchain_huggingface import HuggingFaceEndpointEmbeddings
from langchain_community.vectorstores import FAISS
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.sqlite import SqliteSaver
from dotenv import load_dotenv
import sqlite3
import os

load_dotenv()


model1 = ChatGroq(
    model="llama-3.3-70b-versatile",
    temperature=0.4,
    max_tokens=2048,
    groq_api_key=os.getenv("GROQ_API_KEY")
)
model2 = ChatGroq(
    model="llama-3.1-8b-instant",
    temperature=0.4,
    max_tokens=1024,
    groq_api_key=os.getenv("GROQ_API_KEY")
)
def get_retriever():
    vectorstore = FAISS.load_local(
    folder_path='./my-faiss-db',
    embeddings=HuggingFaceEndpointEmbeddings(model="sentence-transformers/paraphrase-MiniLM-L3-v2"),
    allow_dangerous_deserialization=True
    )

    return vectorstore.as_retriever(
    search_type="mmr",
    search_kwargs={"k": 15, "fetch_k": 50}
    )


conn = sqlite3.connect(database='github.db', check_same_thread=False)
checkpointer = SqliteSaver(conn=conn)

class ChatState(TypedDict):
    question: str
    docs: list
    selected_files: list
    summaries: list
    answer: str

def retrieve_node(state: ChatState):
    retriever = get_retriever()
    docs = retriever.invoke(state["question"])
    print(f"\nRetrieved {len(docs)} documents\n")
    
    return {"docs": docs}


def file_selection_node(state: ChatState):
    docs = state["docs"]

    SKIP=["node_modules", ".git", "venv", "__pycache__","build","dist","tests"]

    selected_files = list({
        doc.metadata.get("source", "")
        for doc in docs if doc.metadata.get("source", "").endswith((".py", ".js", ".ts",".md",".json")) and not any(skip in doc.metadata.get("source", "") for skip in SKIP)
    })[:10]


    return {"selected_files": selected_files}


file_summarization_prompt = ChatPromptTemplate.from_template(
    """You are a senior engineer.
Use ONLY the repository context below to answer the question.


{code}

Provide:
- Summary of what each file does
- Mention names of functions/classes
- Relationships between files
- Keep it concise and factual
- Do not use outside knowledge
- If the repository does not contain relevant code, say "No relevant code found."
- If the user asks about a specific file, focus primarily on that file. Do not answer generally."
"""
)

file_summarization_chain = file_summarization_prompt | model2

def file_summarization_node(state: ChatState):
    selected_files = state["selected_files"]
    docs = state["docs"]

   
    file_map = {}

    for doc in docs:
       source = doc.metadata.get("source", "")

       if source not in file_map:
          file_map[source] = ""

       file_map[source] += "\n" + doc.page_content

    combined_code = ""

    for file in selected_files:
        for key in file_map:
            if key.endswith(file):
                combined_code += f"\n\nFile: {key}\n{file_map[key]}"
                break

    if not combined_code:
        return {"summaries": ["No relevant code found."]}

    result = file_summarization_chain.invoke({
        "code": combined_code
    })

    return {"summaries": [result.content]}

final_prompt = ChatPromptTemplate.from_template(
    """You are a senior software engineer.

Using the following summaries:

{summaries}

Answer the question:

{question}

Requirements:
-Mention filenames.
-Mention functions or classes
-explain flow step-by-step
-Be concise but technical
"""
)

final_chain = final_prompt | model1

def final_answer_node(state: ChatState):
    result = final_chain.invoke({
        "summaries": "\n\n".join(state["summaries"]),
        "question": state["question"]
    })

    return {"answer": result.content}

graph = StateGraph(ChatState)

graph.add_node("retrieve_node", retrieve_node)
graph.add_node("file_selection_node", file_selection_node)
graph.add_node("file_summarization_node", file_summarization_node)
graph.add_node("final_answer_node", final_answer_node)

graph.add_edge(START, "retrieve_node")
graph.add_edge("retrieve_node", "file_selection_node")
graph.add_edge("file_selection_node", "file_summarization_node")
graph.add_edge("file_summarization_node", "final_answer_node")
graph.add_edge("final_answer_node", END)

workflow = graph.compile(checkpointer=checkpointer)


if __name__ == "__main__":
    question = input("Ask about the codebase: ")

    response = workflow.invoke({
        "question": question
    },config={"configurable": {"thread_id": "1"}})

    print("\n💡 Answer:\n")
    print(response["answer"])
