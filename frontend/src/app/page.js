"use client"  // ← needed for useState and onClick
import { useState } from "react"
import {useRouter} from "next/navigation"

const page = () => {
  const [url, setUrl] = useState("")
  const [loading, setLoading] = useState(false)
  const router = useRouter()


  const handleSubmit = async () => {
    setLoading(true)

    const thread_id = crypto.randomUUID()
    localStorage.setItem("thread_id", thread_id)
    console.log("Generated thread_id:", thread_id)
    
    const API_URL= process.env.NEXT_PUBLIC_API_URL ;

    const response = await fetch(`${API_URL}/ingest`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({repo_url: url})
    })
    const data = await response.json()
    
    console.log(data)
    setLoading(false)
    
    router.push('/chat_interface')
    
  }

  return (
    <div className="flex flex-col gap-10 items-center">
      <h1 className="mt-7 text-2xl">Enter the GitHub URL</h1>
      <input
        type="text"
        value={url}
        onChange={(e) => setUrl(e.target.value)}
        className="w-1/4 px-4 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2"
        placeholder="Enter URL"
      />
      <button
        onClick={handleSubmit}
        className="ml-2 bg-blue-500 hover:bg-blue-700 text-white font-bold py-2 px-4 rounded-md"
      >
        {loading ? "Loading..." : "Get URL"}
      </button>
    </div>
  )
}

export default page