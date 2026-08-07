"use client"
import { useState, useEffect } from "react"

const page = () => {
    const [question, setQuestion] = useState("")
    const [messages, setMessages] = useState([])
    const [loading, setLoading] = useState(false)
    const API_URL = process.env.NEXT_PUBLIC_API_URL;

    const loadHistory = async (thread_id) => {
        const res = await fetch(
            `${API_URL}/history/${thread_id}`
        )
        const data = await res.json()
        if (data.history) {
            setMessages(data.history)
        }
    }

     // Load previous chat on page load
    useEffect(() => {
        const thread_id = localStorage.getItem("thread_id")
        if (thread_id) {
            loadHistory(thread_id)
        }
    }, [])

    const handleSubmit = async () => {
        setLoading(true)
        const thread_id = localStorage.getItem("thread_id")

        console.log("Question", question, "Thread ID", thread_id)

        const res = await fetch(`${API_URL}/ask`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                question: question,
                threadId: thread_id
            })
        })

        const data = await res.json()
        console.log("Response", data)

        // Add to messages
        setMessages(prev => [...prev,
            { role: "human", content: question },
            { role: "ai", content: data.answer }
        ])

        setQuestion("")
        setLoading(false)
    }

    return (
        <div className="flex flex-col h-screen p-8">
            <h1 className="text-3xl font-bold mb-6">
                Chat about the codebase
            </h1>

            {/* Messages */}
            <div className="flex flex-col gap-4 flex-1 w-auto overflow-y-auto">
                {messages.map((msg, i) => (
                    <div key={i} className={`p-4 rounded-md max-w-lg ${
                        (msg.role === "human"  || msg.type === "human")
                        ? "bg-gray-200 text-black self-end" 
                        : "bg-blue-400 text-white self-start"
                    }`}>
                         <p className="whitespace-pre-line">
                            {typeof msg.content === "string" ? msg.content : JSON.stringify(msg.content)}
                         </p>
                    </div>
                ))}
            </div>

            {/* Input */}
            <div className="flex gap-4 mt-4">
                <input
                    type="text"
                    value={question}
                    onChange={(e) => setQuestion(e.target.value)}
                    onKeyDown={(e) => e.key === "Enter" && handleSubmit()}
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