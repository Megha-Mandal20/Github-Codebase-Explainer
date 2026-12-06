import os
import time
from langgraph.graph import StateGraph,START,END
from langchain_groq import ChatGroq
from typing import Literal, TypedDict,Annotated
from langgraph.checkpoint.sqlite import SqliteSaver
from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel
from langchain_community.embeddings import FastEmbedEmbeddings
from langchain_community.vectorstores import FAISS
import state
from dotenv import load_dotenv
import sqlite3

load_dotenv()

model1 = ChatGroq(
    model="openai/gpt-oss-120b",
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

conn = sqlite3.connect(database='github.db', check_same_thread=False)
checkpointer = SqliteSaver(conn=conn)

class CodebaseState(TypedDict):
    main_query:str
    query_type:str
    base_type:str
    chattype:str
    flowtype:str
    content:str
    theory_content:str
    code_content:str
    docs: list
    selected_files: list
    summaries: list
    answer: str
    flow_content:str
    debug_content:str
    impact_content:str 
    change_plan_content:str

def get_retriever():
    embeddings = FastEmbedEmbeddings(
        model_name="sentence-transformers/all-MiniLM-L6-v2",
        cache_dir="/app/data/fastembed_cache"
    )

    vectorstore = FAISS.load_local(
        folder_path="/app/data/faiss-db",
        embeddings=embeddings,
        allow_dangerous_deserialization=True
    )

    return vectorstore.as_retriever(
        search_type="mmr",
        search_kwargs={"k": 15, "fetch_k": 50}
    )

def route_after_query(state:CodebaseState):
    route_prompt="""
        You are a task route specifier analyst.
        Classify the user's question into exactly ONE of these categories:

        1. CHATBASE
        - User will either ask a theoretical or code-related question
        - Examples:
            Theoretical Questions:
            "What is a semaphore?"
             "Explain recursion."
             "What is dependency injection?"
             "What is the difference between REST and GraphQL?"

            Code-Related Questions:
            "Explain this function."
            "Where is authentication implemented?"
            "How does login work in this project?"
            "What does auth.py do?"
            "Show me the code for the API endpoint."


        2. FLOWBASE
        - If the user ask question based on the following:
            - FLOW = understand or trace existing behavior.
            - DEBUG = find the cause of an existing problem.
            - IMPACT = determine what could be affected by a change.
            - CHANGE_PLAN = plan how to implement a new feature or change.

        Examples:
        FLOW:
        "How does login work?"
        "Show me the flow when a user places an order."
        "How does a request travel from the frontend to the database?"
        "What files are involved when uploading an image?"
        "Trace the authentication flow."

        DEBUG:
        "Why am I getting a 401 error?"
        "Why is login not working?"
        "Find the bug in the payment flow."
        "Why is this API returning null?"
        "What is causing this error?

        IMPACT:
        "What happens if I change the User model?"
        "Which files will be affected if I remove JWT?"
        "What will break if I rename this function?"
        "What components depend on auth.py?"
        "What is the impact of changing the database schema?

        CHANGE PLAN:
        "How can I add Google OAuth?"
        "How do I add a payment gateway to this project?"
        "Give me a plan to add dark mode."
        "What files should I modify to add email notifications?"
        "How should I implement role-based authentication?   

        If the question ask about a general concept like "WHAT ARE CLASSES?" or repository-specific questions
        like "GIVE THE CODE FOR AUTHENTICATION",choose CHATBASE.  

        If the question wants to understand how something moves through the codebase like "SHOW ME THE FLOW WHEN A USER PLACES AN ORDER"
        or it's about reporting an error, bug, unexpected behavior, or failure and wants to find the cause or fix like
        "WHY AM I GETTING A 401 ERROR?", or wants to know what files, functions, classes, or components
        could be affected by changing or removing something like "WHAT IS THE IMPACT OF CHANGING THE DATABASE SCHEMA?" or
        wants a plan for implementing a new feature or making a significant change to the existing codebase like
        "HOW CAN I ADD Google OAuth?" choose FLOWBASE.  
           
        Return ONLY ONE word:
            CHATBASE
            FLOWBASE
            """

    response=model1.invoke(route_prompt)
    result = response.content.strip()

    if "Chatbase" in result:
        return "Chatbase"

    return "Flowbase"

def Chatbase(data:CodebaseState):
    chat_prompt = """
        You are a query classifier for a GitHub codebase assistant.

        Classify the user's question into exactly ONE of these categories:

        1. THEORETICAL
    - The user is asking about a general programming/software concept.
    - The answer does NOT require looking at the uploaded GitHub repository.
    - Examples:
     "What is a semaphore?"
     "Explain recursion."
     "What is dependency injection?"
     "What is the difference between REST and GraphQL?"

        2. CODE
    - The user is asking about code, files, functions, classes, implementation,
     or something specific to the GitHub repository.
    - The answer requires retrieving or examining repository code.
    - Examples:
     "Explain this function."
     "Where is authentication implemented?"
     "How does login work in this project?"
     "What does auth.py do?"
     "Show me the code for the API endpoint."

    IMPORTANT:
    - If the question mentions a specific file, function, class, variable,
    endpoint, or repository behavior, classify it as CODE.
    - If the question is about a general programming concept and does not
    depend on this repository, classify it as THEORETICAL.
    - Return ONLY one word: THEORETICAL or CODE.

    User question:
    {main_query}
    """
    response=model1.invoke(chat_prompt)

    return {"chattype": response.content}


def Flowbase(data:CodebaseState):
    flowbase_prompt = """
        You are a query classifier for the CODEBASE ANALYSIS section of a
        GitHub codebase assistant.

        Classify the user's question into EXACTLY ONE of these categories:

        1. FLOW
    - The user wants to understand how something moves through the codebase.
    - They want a flow, execution path, call chain, dependency path, or
     interaction between files/components.
    - Examples:
     "How does login work?"
     "Show me the flow when a user places an order."
     "How does a request travel from the frontend to the database?"
     "What files are involved when uploading an image?"
     "Trace the authentication flow."

        2. DEBUG
    - The user is reporting an error, bug, unexpected behavior, or failure
     and wants to find the cause or fix.
    - Examples:
     "Why am I getting a 401 error?"
     "Why is login not working?"
     "Find the bug in the payment flow."
     "Why is this API returning null?"
     "What is causing this error?"

        3. IMPACT
    - The user wants to know what files, functions, classes, or components
     could be affected by changing or removing something.
    - Examples:
     "What happens if I change the User model?"
     "Which files will be affected if I remove JWT?"
     "What will break if I rename this function?"
     "What components depend on auth.py?"
     "What is the impact of changing the database schema?"

        4. CHANGE_PLAN
    - The user wants a plan for implementing a new feature or making a
     significant change to the existing codebase.
    - Examples:
     "How can I add Google OAuth?"
     "How do I add a payment gateway to this project?"
     "Give me a plan to add dark mode."
     "What files should I modify to add email notifications?"
     "How should I implement role-based authentication?"

    IMPORTANT RULES:

    - FLOW = understand or trace existing behavior.
    - DEBUG = find the cause of an existing problem.
    - IMPACT = determine what could be affected by a change.
    - CHANGE_PLAN = plan how to implement a new feature or change.

    If the question asks "how does it work?" or "show/trace the flow",
    choose FLOW.

    If the question contains an error, failure, bug, "not working", or
    unexpected behavior, choose DEBUG.

    If the question asks "what will be affected/broken/dependent on",
    choose IMPACT.

    If the question asks "how can I add/build/implement", choose CHANGE_PLAN.

    Return ONLY ONE word:
    FLOW
    DEBUG
    IMPACT
    CHANGE_PLAN

    User question:
    {main_query}
    """

    response=model1.invoke(flowbase_prompt)

    return {"flowtype":response.content}


def theory_or_code(data:CodebaseState):
    chattype = data["chattype"].strip().upper()

    if "THEORETICAL" in chattype:
        return "Theoretical"

    return "Code_Snippets"

def Theoretical(data:CodebaseState):
    theoretical_prompt = """
       You are a programming and software engineering tutor.

       Answer the user's theoretical question in a clear and beginner-friendly way.

       Rules:
       - Explain the concept in simple language.
       - Start with a direct definition.
       - Explain how it works.
       - Give a small example when useful.
       - Mention important advantages, disadvantages, or use cases when relevant.
       - If the question involves a comparison, clearly explain the difference in a table or bullet points.
       - Do NOT assume anything about the user's GitHub repository.
       - Do NOT retrieve or reference repository code.
       - Do NOT invent details about a specific codebase.
       - Keep the explanation focused on the question.

       User question:
       {main_query}
       """
    response = model1.invoke(theoretical_prompt)
    return {
        "theory_content": response.content,
        "answer": response.content
    }

def Code_Snippets(data: CodebaseState):
    code_prompt="""
          You are a programming and software engineering tutor.
          
          Answer the user's code-related question in a clear and beginner-friendly way.
          Instructions:
          - Mention filenames and functionnames.
          - You can mention theoritical information but don't return whole theory, instead return the code lines with it.
          - You can start with a small definition if needed.
          - ALWAYS retrieve or reference repository code.
          - Do NOT assume anything about the user's GitHub repository.
          - Do NOT invent details about a specific codebase.
          - Keep the explanation focused on the question.
          
          User question:
          {main_query}
          """

    response=model1.invoke(code_prompt)
    return {"code_content": response.content, "answer": response.content}


def Retrieve(data: CodebaseState):
    retriever = get_retriever()
    docs = retriever.invoke(data["main_query"])
    print(f"\nRetrieved {len(docs)} documents\n")

    return {"docs": docs}


def File_Selection(data: CodebaseState):
    docs = data["docs"]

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

def File_Summarization(data: CodebaseState):
    selected_files = data["selected_files"]
    docs = data["docs"]

   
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

def Final_Answer(data: CodebaseState):
    result = final_chain.invoke({
        "summaries": "\n\n".join(data["summaries"]),
        "question": data["main_query"]
    })

    return {"answer": result.content}

def based_on_flow(data: CodebaseState):    
    flowtype = data["flowtype"].strip().upper()

    if "DEBUG" in flowtype:
        return "Debug"

    elif "IMPACT" in flowtype:
        return "Impact"

    elif "CHANGE_PLAN" in flowtype or "CHANGE PLAN" in flowtype:
        return "Change_plan"

    elif "FLOW" in flowtype:
        return "Flow"

    else:
        # Safe fallback
        return "Flow"

def Flow(data:CodebaseState):
    flow_prompt = """
     You are a codebase flow analysis assistant.

     The user wants to understand how a particular feature or operation
     flows through the repository.

     Using the provided repository context and relationships:

     - Identify the starting component/file.
     - Trace the important files, functions, or components involved.
     - Explain the order in which they interact.
     - Do not invent relationships that are not present in the provided context.
     - Keep the explanation clear and concise.

     Repository context:
     {context}

     Repository relationships:
     {relationships}

     User question:
     {main_query}
     """

    question = data["main_query"]

    if not state.is_ingested:
        return {
        "flow_content": "Please ingest a GitHub repository first."
    }
    

    # Retrieve relevant repository information
    docs = get_retriever().invoke(question)

    context = "\n\n".join(
         doc.page_content for doc in docs
       )
    
    relationships = {
        "nodes": state.nodes,
        "edges": state.edges
    }

    # Give the retrieved code to the LLM
    prompt = flow_prompt.format(
        context=context,
        relationships=relationships,
        main_query=question
    )

    response = model1.invoke(prompt)

    return {
        "flow_content": response.content,
        "answer":response.content
    }

def Debug(data:CodebaseState):
    debug_prompt="""
        You are a codebase debug analysis assistant.

        The user is reporting an error, bug, unexpected behavior, or failure
        and wants to find the cause or fix.

        Using the provided repository context and relationships:

        - Identify all the files/components that are needed to be debugged.
        - Trace the flow of debug between all the files/components.
        - Explain the order in which the debugging will occur.
        - Do not invent relationships that are not present in the provided context.
        - Keep the explanation clear and concise.

        Repository context:
             {context}
        
             Repository relationships:
             {relationships}

             User question:
             {main_query}
        """
    question = data["main_query"]

    if not state.is_ingested:
           return {
           "debug_content": "Please ingest a GitHub repository first."
       }
       
   
    # Retrieve relevant repository information
    docs = get_retriever().invoke(question)
   
    context = "\n\n".join(
        doc.page_content for doc in docs
       )
       
    relationships = {
        "nodes": state.nodes,
        "edges": state.edges
    }
   
    # Give the retrieved code to the LLM
    prompt = debug_prompt.format(
        context=context,
        relationships=relationships,
        main_query=question
     )
   
    response = model1.invoke(prompt)
         
    return {
         "debug_content": response.content,
         "answer": response.content
        }
    


def Impact(data:CodebaseState):
    impact_prompt="""
         You are a codebase impact analysis assistant.

         The user wants to know what files, functions, classes, or components
         could be affected by changing or removing something.

         Using the provided repository context and relationships:
         
         - Identify the starting file/component.
         - Identify the other files/components that will be impacted by the change in the starting file/component.
         - Trace the impact from the starting file/component to the impacted file/component.
         - Explain the order in which the change will occur.
         - Do not invent relationships that are not present in the provided context.
         - Keep the explanation clear and concise.
         Repository relationships:
         {relationships}
         Repository context:
              {context}
         
              User question:
              {main_query}
         """

    question = data["main_query"]
    
    if not state.is_ingested:
        return {
        "impact_content": "Please ingest a GitHub repository first."
    }
    

    # Retrieve relevant repository information
    docs = get_retriever().invoke(question)

    context = "\n\n".join(
         doc.page_content for doc in docs
       )
    
    relationships = {
        "nodes": state.nodes,
        "edges": state.edges
    }

    # Give the retrieved code to the LLM
    prompt = impact_prompt.format(
        context=context,
        relationships=relationships,
        main_query=question
    )

    response = model1.invoke(prompt)
                 
    return {
       "impact_content": response.content,
       "answer":response.content
    }


def Change_plan(data:CodebaseState):
    changeplan_prompt="""
             You are a codebase plan changer analysis assistant.
    
             The user wants a plan for implementing a new feature or making a
             significant change to the existing codebase.
    
             Using the provided repository context and relationships:
             
             - Identify the file/component where change is required.
             - Identify the other files/components that will be impacted by the change in the starting file/component.
             - Trace the change as a total.
             - Explain the order in which the change of plan will occur.
             - Do not invent relationships that are not present in the provided context.
             - Keep the explanation clear and concise.

             Repository relationships:
             {relationships}

             Repository context:
                  {context}
             
                  User question:
                  {main_query}
             """

    question = data["main_query"]

    if not state.is_ingested:
        return {
        "change_plan_content": "Please ingest a GitHub repository first."
    }
    

    # Retrieve relevant repository information
    docs = get_retriever().invoke(question)

    context = "\n\n".join(
         doc.page_content for doc in docs
       )
    
    relationships = {
        "nodes": state.nodes,
        "edges": state.edges
    }

    # Give the retrieved code to the LLM
    prompt = changeplan_prompt.format(
        context=context,
        relationships=relationships,
        main_query=question
    )

    response = model1.invoke(prompt)
             
    return {
        "change_plan_content": response.content,
        "answer": response.content
    }      
    

graph=StateGraph(CodebaseState)


graph.add_node("Chatbase",Chatbase)
graph.add_node("Flowbase",Flowbase)
graph.add_node("route_after_query",route_after_query)
graph.add_node("Theoritical",Theoretical)
graph.add_node("Code_Snippets",Code_Snippets)
graph.add_node("Retrieve",Retrieve)
graph.add_node("File_Selection",File_Selection)
graph.add_node("File_Summarization",File_Summarization)
graph.add_node("Final_Answer",Final_Answer)
graph.add_node("based_on_flow",based_on_flow)
graph.add_node("Flow",Flow)
graph.add_node("Debug",Debug)
graph.add_node("Impact",Impact)
graph.add_node("Change_plan",Change_plan)

graph.add_conditional_edges(
    START,
    route_after_query,
    {
        "Chatbase": "Chatbase",
        "Flowbase": "Flowbase"
    }
)
graph.add_conditional_edges(
    "Chatbase",
    theory_or_code,
    {
        "Theoritical": "Theoritical",
        "Code_Snippets": "Code_Snippets"
    }
)
graph.add_edge("Theoritical",END)
graph.add_edge("Code_Snippets","Retrieve")
graph.add_edge("Retrieve","File_Selection")
graph.add_edge("File_Selection","File_Summarization")
graph.add_edge("File_Summarization","Final_Answer")
graph.add_edge('Final_Answer',END)
graph.add_conditional_edges(
    "Flowbase",
    based_on_flow,
    {
        "Flow": "Flow",
        "Debug": "Debug",
        "Impact": "Impact",
        "Change_plan":"Change_plan"
    }
)
graph.add_edge("Flow",END)
graph.add_edge("Debug",END)
graph.add_edge("Impact",END)
graph.add_edge('Change_plan',END)


workflow=graph.compile(checkpointer=checkpointer)

if __name__ == "__main__":
    question = input("Ask about the codebase: ")

    response = workflow.invoke({
        "question": question
    },config={"configurable": {"thread_id": "1"}})

    print("\n💡 Answer:\n")
    print(response["answer"])