"use client"  // ← needed for useState and onClick
import { useState } from "react"
import {useRouter} from "next/navigation"

const page = () => {
  console.log("🔥 NEW INGEST PAGE CODE IS RUNNING")
  const [url, setUrl] = useState("")
  const [loading, setLoading] = useState(false)
  const router = useRouter()

  const handleSubmit = async () => {
    if (!url.trim()) return
    setLoading(true)

    const thread_id = crypto.randomUUID()
    localStorage.setItem("thread_id", thread_id)
    console.log("Generated thread_id:", thread_id)
    
    console.log("STEP 1 - thread created:", thread_id)

    const API_URL= process.env.NEXT_PUBLIC_API_URL ;

    console.log("STEP 2 - API_URL variable created")
    console.log("STEP 3 - API_URL =", API_URL)
    console.log("STEP 4 - INGEST URL =", `${API_URL}/ingest`)

    try{
      console.log("STEP 5 - about to fetch")
      const response = await fetch(`${API_URL}/ingest`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({repo_url: url})
      })
      console.log("STEP 6 - response received:", response.status)

      const text = await response.text()

      console.log("INGEST RAW RESPONSE:", text)

      if (!response.ok) {
    throw new Error(
        `Status: ${response.status}\nBackend response: ${text}`
         )
    }
    
      //console.log(data)

      const data = JSON.parse(text)

      localStorage.setItem(
      "architecture_nodes",
      JSON.stringify(data.nodes || [])
      )

      localStorage.setItem(
      "architecture_edges",
      JSON.stringify(data.edges || [])
      )
      router.push('/chat_interface')
      }catch (error) {
    console.error("Ingestion failed:", error)

    alert(`Ingestion failed: ${error.message}`)

    }finally{
      setLoading(false)

    }    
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
        type="button"
        onClick={() => {
          console.log("🔥🔥 BUTTON CLICKED 🔥🔥")
          alert("BUTTON CLICKED!")
          handleSubmit()
        }}
        className="ml-2 bg-blue-500 hover:bg-blue-700 text-white font-bold py-2 px-4 rounded-md"
      >
        {loading ? "Loading..." : "Get URL"}
      </button>
    </div>
  )
}

export default page