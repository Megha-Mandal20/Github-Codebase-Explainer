"use client"

import { useState, useEffect } from "react"
import { ArchitectureExplorer } from "./architectureExplorer"

const page = () => {
    console.log("CHAT PAGE RENDERED")
    const [question, setQuestion] = useState("")
    const [messages, setMessages] = useState([])
    const [nodes, setNodes] = useState([])
    const [edges, setEdges] = useState([])
    const [loading, setLoading] = useState(false)
    const [showArchitecture, setShowArchitecture] = useState(false)

    const API_URL = process.env.NEXT_PUBLIC_API_URL


   const loadHistory = async (thread_id) => {
    try {
        console.log("LOADING HISTORY:", thread_id)
        console.log("HISTORY URL:", `${API_URL}/history/${thread_id}`)

        const res = await fetch(
            `${API_URL}/history/${thread_id}`
        )

        console.log("HISTORY STATUS:", res.status)
        console.log("HISTORY RESPONSE URL:", res.url)

        const text = await res.text()

        console.log("HISTORY RAW RESPONSE:", text)

        if (!res.ok) {
            console.error("History request failed:", res.status)
            return
        }

        const data = JSON.parse(text)

        console.log("HISTORY RESPONSE:", data)

        if (data.history) {
           const formattedMessages = data.history.map((msg) => ({
             role: msg.role,
             content: msg.message
        }))

        setMessages(formattedMessages)
     }

      } catch (error) {
        console.error("HISTORY FETCH ERROR:", error)
      }
}

    // Load previous chat and architecture on page load
    useEffect(() => {
        const savedNodes = localStorage.getItem("architecture_nodes")
        const savedEdges = localStorage.getItem("architecture_edges")

        console.log(
            "NODES FROM STORAGE:",
            savedNodes
        )

        console.log(
            "EDGES FROM STORAGE:",
            savedEdges
        )

        if (savedNodes) {
            setNodes(JSON.parse(savedNodes))
        }

        if (savedEdges) {
            setEdges(JSON.parse(savedEdges))
        }

        const thread_id = localStorage.getItem("thread_id")

        if (thread_id) {
            loadHistory(thread_id)
        }
    }, [])

    // Debug nodes and edges after state changes
    useEffect(() => {
        console.log("PAGE NODES:", nodes)
        console.log("PAGE EDGES:", edges)
        console.log("NODES LENGTH:", nodes?.length)
        console.log("EDGES LENGTH:", edges?.length)
        console.log("MESSAGES STATE:", messages);
    }, [nodes, edges, messages])

    const handleSubmit = async () => {
    if (!question.trim()) return;

    setLoading(true);

    const thread_id = localStorage.getItem("thread_id");

    console.log("QUESTION:", question);
    console.log("THREAD ID:", thread_id);

    try {
        const res = await fetch(`${API_URL}/ask`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                question: question,
                threadId: thread_id
            })
        });

        console.log("STATUS:", res.status);

        const data = await res.json();
         if (
            data.query_type === "FLOW" ||
            data.query_type === "DEBUG" ||
            data.query_type === "IMPACT" ||
            data.query_type === "CHANGE_PLAN"
        ){
            setShowArchitecture(true)
         } else {
            setShowArchitecture(false)
         }

        console.log("BACKEND RESPONSE:", data);

        if (!res.ok) {
            console.error("Backend error:", data);
            return;
        }

        setMessages(prev => [
            ...prev,
            { role: "human", content: question },
            { role: "ai", content: data.answer }
        ]);
        console.log("ADDING MESSAGE:", {
           question: question,
           answer: data.answer
        });

        setQuestion("");

    } catch (error) {
        console.error("REQUEST ERROR:", error);
    } finally {
        setLoading(false);
    }
    };

    return (
        <div className="flex flex-col h-screen p-8">

            {/* Heading */}
            <h1 className="text-3xl font-bold mb-6">
                Chat about the codebase
            </h1>

            {/* Architecture */}
            {showArchitecture && (
                <div className="h-[150px] mb-6 border rounded-md">
                   <ArchitectureExplorer 
                      nodes={nodes} 
                      edges={edges}
                   />
                </div>
            )}

            {/* Messages */}
            <div className="flex flex-col gap-4 flex-1 w-auto overflow-y-auto">
                <h2>MESSAGES AREA</h2>

               {messages.map((msg, i) => (
                    <div
                       key={i}
                       className={`p-4 rounded-md max-w-lg ${
                           msg.role === "human" || msg.type === "human"
                           ? "bg-gray-200 text-black self-end"
                           : "bg-blue-400 text-white self-start"
                    }`}
                    >
                    <p className="whitespace-pre-line">
                       {typeof msg.content === "string"
                       ? msg.content
                       : JSON.stringify(msg.content)}
                    </p>
                   </div>
              ))}

            </div>

            {/* Input */}
            <div className="flex gap-4 mt-4">

                <input
                    type="text"
                    value={question}
                    onChange={(e) =>
                        setQuestion(e.target.value)
                    }
                    onKeyDown={(e) =>
                        e.key === "Enter" && handleSubmit()
                    }
                    className="flex-1 px-4 py-2 border rounded-md"
                    placeholder="Ask about the codebase..."
                />

                <button
                    onClick={handleSubmit}
                    className="bg-blue-500 hover:bg-blue-700 text-white font-bold py-2 px-4 rounded-md"
                >
                    {loading ? "Loading..." : "Ask"}
                </button>

            </div>

        </div>
    )
}

export default page