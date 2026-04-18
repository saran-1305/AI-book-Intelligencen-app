"use client";

import { useEffect, useState, useRef, use } from "react";
import { getBookDetails, queryRAG, getBookInsight } from "@/lib/api";
import { ArrowLeft, Send, Sparkles, AlertCircle, Loader2, FileText, Bookmark, Compass } from "lucide-react";
import Link from "next/link";
import ReactMarkdown from 'react-markdown';

export default function BookDetail({ params }: { params: Promise<{ id: string }> }) {
  const sanitizeAiContent = (content: string) =>
    content
      .replace(/⚠️?\s*AI is busy, showing basic summary:\s*/gi, "")
      .replace(/⚠️?\s*AI is completely offline and cannot be reached\./gi, "I could not reach the model provider. Showing the best available summary from context.");

  const resolvedParams = use(params);
  const id = resolvedParams.id;
  
  const [book, setBook] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [messages, setMessages] = useState<any[]>([]);
  const [input, setInput] = useState("");
  const [isTyping, setIsTyping] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const [insightCache, setInsightCache] = useState<Record<string, string>>({});

  useEffect(() => {
    getBookDetails(id).then((data) => {
      setBook(data);
      setLoading(false);
      
      const savedMsg = localStorage.getItem(`chat_history_${id}`);
      if (savedMsg) {
        const parsed = JSON.parse(savedMsg);
        const cleaned = parsed.map((msg: any) => ({
          ...msg,
          content: typeof msg.content === "string" ? sanitizeAiContent(msg.content) : msg.content,
          error: msg.content === "⚠️ AI is completely offline and cannot be reached." ? false : msg.error
        }));
        setMessages(cleaned);
      } else {
        setMessages([
          {
            role: "ai",
            content: `Hi! I'm your AI guide for "${data.title}". Ask me anything about the plot, themes, or ask me to 'Explain Like I'm 10'.`,
            citations: []
          }
        ]);
      }
    });
  }, [id]);

  useEffect(() => {
    if (messages.length > 0) {
      localStorage.setItem(`chat_history_${id}`, JSON.stringify(messages));
    }
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, id]);

  const handleSend = async () => {
    if (!input.trim()) return;
    
    // Check for "ELI10" magic word trigger
    const isELI10 = input.toLowerCase().includes("explain like i'm 10") || input.toLowerCase().includes("eli10");
    const sentInput = isELI10 
        ? `[Explain Like I'm 10] ${input}`
        : input;

    const newMsgs = [...messages, { role: "user", content: input }];
    setMessages(newMsgs);
    setInput("");
    setIsTyping(true);

    try {
      // Pass the actual book title
      const response = await queryRAG(sentInput, book?.title);
      setIsTyping(false);
      setMessages([...newMsgs, { 
        role: "ai", 
        content: sanitizeAiContent(response?.answer || "I couldn't generate an answer."), 
        citations: response?.sources || [],
        mode: response?.mode,
        confidence: response?.confidence ? parseFloat(response.confidence) : undefined
      }]);
    } catch (e) {
      setIsTyping(false);
      setMessages([...newMsgs, { role: "ai", content: "Sorry, I lost my connection to the knowledge base.", error: true }]);
    }
  };

  const handleClearChat = () => {
    localStorage.removeItem(`chat_history_${id}`);
    setMessages([
      {
        role: "ai",
        content: `Hi! I'm your AI guide for "${book?.title}". Ask me anything about the plot, themes, or ask me to 'Explain Like I'm 10'.`,
        citations: []
      }
    ]);
  };

  const handleInsight = async (type: 'summary' | 'genre' | 'recommendations') => {
    if (insightCache[type]) {
      setMessages(prev => [...prev, { role: "ai", content: insightCache[type], mode: "cache" }]);
      return;
    }

    setIsTyping(true);
    try {
      const response = await getBookInsight(id, type, book?.title, book?.description);
      setIsTyping(false);
      const content = sanitizeAiContent(response.answer || "Generation failed without error.");
      setInsightCache(prev => ({ ...prev, [type]: content }));

      setMessages(prev => [...prev, { 
        role: "ai", 
        content,
        mode: response.mode || "ai"
      }]);
    } catch (err: any) {
      const serverError =
        err?.response?.data?.error ||
        err?.message ||
        "AI service unavailable. Please try again.";
      setIsTyping(false);
      setMessages(prev => [...prev, {
        role: "ai",
        content: serverError,
        error: false,
        mode: "fallback"
      }]);
    }
  };

  if (loading) return (
    <div className="flex h-screen items-center justify-center">
      <Loader2 className="w-8 h-8 animate-spin text-indigo-500" />
    </div>
  );

  const visibleMessages = messages.slice(-4);

  return (
    <div className="h-screen w-full overflow-hidden p-3 md:p-4">
      <div className="grid grid-cols-1 md:grid-cols-5 h-full max-w-7xl mx-auto gap-3 md:gap-4">
      {/* Left Sidebar - Book Info */}
      <div className="col-span-1 md:col-span-2 h-[42vh] md:h-full flex flex-col gap-2 md:gap-3">
        <Link href="/" className="inline-flex items-center gap-2 text-sm text-slate-400 hover:text-white transition-colors w-fit pb-2">
          <ArrowLeft className="w-4 h-4" /> Back to Dashboard
        </Link>
        
        <div className="bg-slate-900/60 backdrop-blur-md border border-slate-700 rounded-xl overflow-hidden flex-1 flex flex-col justify-between">
          <div className="h-44 overflow-hidden relative">
            <img src={book.cover_image_url} alt={book.title} className="w-full h-full object-cover" />
            <div className="absolute inset-0 bg-linear-to-t from-slate-900/80 to-transparent" />
          </div>
          <div className="p-4 relative -mt-4 space-y-3">
            <h1 className="text-xl font-semibold text-white truncate">{book.title}</h1>
            <p className="text-sm text-slate-300">{book.authors?.map((a:any) => a.name).join(", ")}</p>
            
            <div className="flex items-center gap-3">
              <div className="flex bg-slate-800 rounded-lg py-2 px-3 gap-2 flex-1 justify-center">
                <Bookmark className="w-5 h-5 text-indigo-400" />
                <span className="text-sm">{book.rating} Rating</span>
              </div>
              <div className="flex bg-slate-800 rounded-lg py-2 px-3 gap-2 flex-1 justify-center cursor-pointer hover:bg-slate-700 transition" onClick={() => setInput("Can you compare this book with another classic?")}>
                <Compass className="w-5 h-5 text-indigo-400" />
                <span className="text-sm text-white">Compare</span>
              </div>
            </div>

            <div className="space-y-1">
              <h3 className="text-xs uppercase tracking-wider text-slate-500">Synopsis</h3>
              <p className="text-sm text-slate-300 leading-relaxed line-clamp-5">{book.description}</p>
            </div>

            <div className="space-y-3 border-t border-slate-700 pt-3">
              <h3 className="text-xs uppercase tracking-wider text-slate-500">AI Insights</h3>
              <div className="flex flex-col gap-2">
                <button onClick={() => handleInsight('summary')} className="flex items-center gap-2 py-2 px-3 rounded-lg bg-slate-800 hover:bg-slate-700 transition text-sm text-slate-300 text-left">
                  <Sparkles className="w-4 h-4" /> Generate Summary
                </button>
                <button onClick={() => handleInsight('genre')} className="flex items-center gap-2 py-2 px-3 rounded-lg bg-slate-800 hover:bg-slate-700 transition text-sm text-slate-300 text-left">
                  <Bookmark className="w-4 h-4" /> Classify Genres
                </button>
                <button onClick={() => handleInsight('recommendations')} className="flex items-center gap-2 py-2 px-3 rounded-lg bg-slate-800 hover:bg-slate-700 transition text-sm text-slate-300 text-left">
                  <Compass className="w-4 h-4" /> AI Recommendations
                </button>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Right Content - Chat Interface */}
      <div className="col-span-1 md:col-span-3 h-[calc(58vh-0.75rem)] md:h-full bg-slate-900/60 backdrop-blur-md border border-slate-700 rounded-xl flex flex-col justify-between overflow-hidden">
        {/* Chat Header */}
        <div className="p-3 border-b border-slate-700 bg-slate-900/40 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Sparkles className="w-5 h-5 text-indigo-400" />
            <h2 className="text-sm font-semibold text-white">Aura Intelligence</h2>
          </div>
          <div className="flex items-center gap-2">
            <button
              onClick={handleClearChat}
              className="text-xs bg-slate-800 text-slate-300 hover:bg-slate-700 px-3 py-1.5 rounded-lg transition"
            >
              Clear Chat
            </button>
            <button 
              onClick={() => setInput("Explain Like I'm 10 the main concepts of this book.")}
              className="text-xs bg-slate-800 text-slate-300 hover:bg-slate-700 px-3 py-1.5 rounded-lg transition"
            >
              ELI10 Mode
            </button>
          </div>
        </div>

        {/* Messages */}
        <div className="flex-1 overflow-hidden p-3 space-y-3">
          {visibleMessages.map((msg, i) => (
            <div key={i} className={`flex max-w-[90%] ${msg.role === 'user' ? 'ml-auto' : 'mr-auto'}`}>
              <div className={`p-3 rounded-lg text-sm leading-relaxed ${
                msg.role === 'user' 
                  ? 'bg-slate-700 text-white' 
                  : msg.error 
                    ? 'bg-red-500/10 text-red-300 border border-red-500/20'
                    : 'bg-slate-800 text-slate-200 border border-slate-700'
              }`}>
                {msg.role === 'ai' && !msg.error && (
                  <div className="text-[10px] uppercase tracking-wider text-slate-500 mb-2 flex items-center gap-1.5">
                      {msg.mode === 'rag' || (msg.citations && msg.citations.length > 0) ? "From Book" : "AI Response"}
                  </div>
                )}
                {msg.role === 'ai' && !msg.error ? (
                  <div className="prose prose-sm prose-invert max-w-none">
                    <ReactMarkdown>
                      {msg.content}
                    </ReactMarkdown>
                  </div>
                ) : (
                  msg.content
                )}
                
                {/* Citations block */}
                {msg.citations && msg.citations.length > 0 && (
                  <div className="mt-3 pt-3 border-t border-slate-700/50 flex flex-wrap gap-2">
                    {msg.citations.map((cite: any, j: number) => (
                      <span key={j} className="inline-flex items-center gap-1 text-[10px] font-medium bg-slate-900/80 px-2 py-1 rounded-md text-slate-400 border border-slate-700 group cursor-help" title={cite.snippet}>
                        <FileText className="w-3 h-3" />
                        Source: {cite.title}
                      </span>
                    ))}
                  </div>
                )}
                
                {typeof msg.confidence === 'number' && msg.confidence < 0.7 && (
                   <div className="mt-2 text-xs text-yellow-500 flex items-center gap-1">
                     <AlertCircle className="w-3 h-3" /> Low Confidence Answer
                   </div>
                )}
              </div>
            </div>
          ))}
          {isTyping && (
             <div className="flex max-w-[85%] mr-auto">
               <div className="bg-slate-800 border border-slate-700 px-4 py-3 rounded-lg flex items-center justify-center gap-1.5 h-[44px]">
                 <div className="w-1.5 h-1.5 rounded-full bg-slate-400 animate-[bounce_1s_infinite_-0.3s]" />
                 <div className="w-1.5 h-1.5 rounded-full bg-slate-400 animate-[bounce_1s_infinite_-0.15s]" />
                 <div className="w-1.5 h-1.5 rounded-full bg-slate-400 animate-bounce" />
               </div>
             </div>
          )}
          <div ref={messagesEndRef} />
        </div>

        {/* Input Area */}
        <div className="p-3 bg-slate-900/50 border-t border-slate-700">
          <div className="relative flex items-center">
            <input 
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && handleSend()}
              placeholder="Ask a question or request an analysis..."
              className="w-full bg-slate-800 border border-slate-700 rounded-lg pr-12 pl-4 py-2.5 focus:outline-none focus:ring-1 focus:ring-slate-500 text-sm text-white placeholder-slate-400"
            />
            <button 
              onClick={handleSend}
              disabled={isTyping}
              className="absolute right-2 top-1/2 -translate-y-1/2 p-2 bg-slate-700 hover:bg-slate-600 rounded-lg text-white transition disabled:opacity-50"
            >
              <Send className="w-4 h-4" />
            </button>
          </div>
        </div>
      </div>
    </div>
    </div>
  );
}
