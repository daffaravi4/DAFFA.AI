"use client";

import { useRef, useState } from "react";

export default function Home() {
  const [message, setMessage] = useState("");
  const [messages, setMessages] = useState([]);
  const [loading, setLoading] = useState(false);
  const [selectedFile, setSelectedFile] = useState(null);

  const fileInputRef = useRef(null);

  function handleFileChange(e) {
    const file = e.target.files[0];

    if (file) {
      setSelectedFile(file);
    }
  }

  function removeFile() {
    setSelectedFile(null);

    if (fileInputRef.current) {
      fileInputRef.current.value = "";
    }
  }

  function fileToBase64(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();

    reader.onload = () => {
      const result = reader.result;
      resolve(result.split(",")[1]);
    };

    reader.onerror = reject;

    reader.readAsDataURL(file);
  });
}

function fileToBase64(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();

    reader.onload = () => {
      const result = reader.result;
      resolve(result.split(",")[1]);
    };

    reader.onerror = () => {
      reject(new Error("Gagal membaca gambar"));
    };

    reader.readAsDataURL(file);
  });
}

  async function sendMessage() {
  if ((!message.trim() && !selectedFile) || loading) {
    return;
  }

  const userMessage = message.trim();
  const fileToSend = selectedFile;

  setMessages((prev) => [
    ...prev,
    {
      role: "user",
      content:
        userMessage || "Saya mengirim sebuah desain.",
      file: fileToSend ? fileToSend.name : null,
    },
  ]);

  setMessage("");
  setSelectedFile(null);

  if (fileInputRef.current) {
    fileInputRef.current.value = "";
  }

  setLoading(true);

  try {
    let imageBase64 = null;

    // =========================================
    // GAMBAR
    // =========================================

    if (
      fileToSend &&
      fileToSend.type.startsWith("image/")
    ) {
      console.log("🖼️ Membaca gambar...");
      console.log("Nama:", fileToSend.name);
      console.log("Type:", fileToSend.type);
      console.log("Size:", fileToSend.size);

      imageBase64 = await fileToBase64(fileToSend);

      console.log("✅ Base64 berhasil dibuat");
      console.log(
        "Base64 length:",
        imageBase64.length
      );
    }

    // =========================================
    // REQUEST
    // =========================================

    const response = await fetch(
      "http://127.0.0.1:8000/chat",
      {
        method: "POST",

        headers: {
          "Content-Type": "application/json",
        },

        body: JSON.stringify({
          message:
            userMessage ||
            "Buat website berdasarkan desain gambar ini.",

          image: imageBase64,

          image_type:
            fileToSend?.type || null,
        }),
      }
    );

    const data = await response.json();

    console.log("📡 Backend response:", data);

    if (!response.ok || !data.success) {
      throw new Error(
        data.error || "Backend error"
      );
    }

    // =========================================
    // AI RESPONSE
    // =========================================

    setMessages((prev) => [
      ...prev,
      {
        role: "ai",
        content:
          data.message ||
          "Tidak ada response.",
      },
    ]);

  } catch (error) {

    console.error(
      "❌ SEND MESSAGE ERROR:",
      error
    );

    setMessages((prev) => [
      ...prev,
      {
        role: "ai",
        content:
          `❌ ${error.message}`,
      },
    ]);

  } finally {

    setLoading(false);

  }
}

  function handleKeyDown(e) {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  }

  return (
    <main className="min-h-screen bg-black text-white flex flex-col">

      {/* HEADER */}

      <header className="h-16 border-b border-white/10 flex items-center px-6">

        <div>
          <h1 className="text-xl font-bold tracking-[0.2em]">
            DAFFA AI
          </h1>

          <p className="text-xs text-gray-500">
            Personal Coding Agent
          </p>
        </div>

        <div className="ml-auto flex items-center gap-2">
          <span className="w-2 h-2 rounded-full bg-green-500"></span>

          <span className="text-xs text-gray-400">
            ONLINE
          </span>
        </div>

      </header>

      {/* CHAT */}

      <section className="flex-1 overflow-y-auto px-4 py-8">

        <div className="max-w-4xl mx-auto space-y-6">

          {messages.length === 0 && (

            <div className="min-h-[65vh] flex flex-col items-center justify-center text-center">

              <div className="w-20 h-20 rounded-2xl border border-white/10 bg-white/5 flex items-center justify-center mb-6">
                <span className="text-xl font-bold">
                  DA
                </span>
              </div>

              <h2 className="text-4xl font-bold">
                DAFFA AI
              </h2>

              <p className="text-gray-500 mt-3">
                Your personal coding agent.
              </p>

              <p className="text-gray-600 text-sm mt-2">
                Create, edit, read and run code.
              </p>

            </div>

          )}

          {messages.map((msg, index) => (

            <div
              key={index}
              className={`flex ${
                msg.role === "user"
                  ? "justify-end"
                  : "justify-start"
              }`}
            >

              <div
                className={`max-w-[80%] rounded-2xl px-5 py-4 ${
                  msg.role === "user"
                    ? "bg-white text-black"
                    : "bg-white/5 border border-white/10 text-gray-200"
                }`}
              >

                {msg.file && (
                  <div className="mb-2 text-xs opacity-60">
                    📎 {msg.file}
                  </div>
                )}

                <div className="whitespace-pre-wrap">
                  {msg.content}
                </div>

              </div>

            </div>

          ))}

          {loading && (
            <div className="text-xs text-gray-500">
              DAFFA AI sedang bekerja...
            </div>
          )}

        </div>

      </section>

      {/* INPUT */}

      <div className="border-t border-white/10 p-4">

        <div className="max-w-4xl mx-auto">

          {/* FILE PREVIEW */}

          {selectedFile && (

            <div className="mb-3 flex items-center gap-3 rounded-xl border border-white/10 bg-white/5 px-4 py-3">

              {selectedFile.type.startsWith("image/") ? (

                <img
                  src={URL.createObjectURL(selectedFile)}
                  alt="Preview"
                  className="w-14 h-14 object-cover rounded-lg"
                />

              ) : (

                <div className="w-14 h-14 rounded-lg bg-white/10 flex items-center justify-center">
                  📄
                </div>

              )}

              <div className="flex-1 min-w-0">

                <p className="text-sm truncate">
                  {selectedFile.name}
                </p>

                <p className="text-xs text-gray-500">
                  {(selectedFile.size / 1024).toFixed(1)} KB
                </p>

              </div>

              <button
                type="button"
                onClick={removeFile}
                className="text-gray-500 hover:text-white px-2"
              >
                ✕
              </button>

            </div>

          )}

          <div className="flex items-end gap-2 rounded-2xl border border-white/10 bg-white/5 p-2">

            {/* FILE */}

            <button
              type="button"
              onClick={() => fileInputRef.current.click()}
              disabled={loading}
              className="h-12 w-12 rounded-xl flex items-center justify-center text-xl hover:bg-white/10 disabled:opacity-30"
            >
              📎
            </button>

            <input
              ref={fileInputRef}
              type="file"
              className="hidden"
              accept=".png,.jpg,.jpeg,.webp,.pdf,.txt,.js,.jsx,.ts,.tsx,.py,.html,.css,.json"
              onChange={handleFileChange}
            />

            {/* TEXT */}

            <textarea
              value={message}
              onChange={(e) => setMessage(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="Ketik perintah untuk DAFFA AI..."
              rows={1}
              disabled={loading}
              className="flex-1 resize-none bg-transparent px-3 py-3 outline-none text-white placeholder:text-gray-600"
            />

            {/* SEND */}

            <button
              type="button"
              onClick={sendMessage}
              disabled={
                loading ||
                (!message.trim() && !selectedFile)
              }
              className="rounded-xl bg-white text-black px-5 py-3 font-medium hover:bg-gray-200 disabled:opacity-30"
            >
              {loading ? "..." : "Send"}
            </button>

          </div>

          <p className="text-center text-[11px] text-gray-600 mt-3">
            Upload a design or code file.
          </p>

        </div>

      </div>

    </main>
  );
}