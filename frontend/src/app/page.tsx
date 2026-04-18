"use client";

import { useEffect, useState } from "react";
import { getBooks } from "@/lib/api";
import Link from "next/link";
import { Search, Filter, BookOpen, Star, ArrowRight, Loader2 } from "lucide-react";

export default function Dashboard() {
  const [books, setBooks] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");

  useEffect(() => {
    getBooks().then((data) => {
      const normalizedBooks = Array.isArray(data)
        ? data
        : Array.isArray(data?.results)
          ? data.results
          : [];
      setBooks(normalizedBooks);
      setLoading(false);
    });
  }, []);

  const filteredBooks = books.filter((b) =>
    (b?.title ?? "").toLowerCase().includes(search.toLowerCase())
  );

  return (
    <div className="p-8 max-w-7xl mx-auto space-y-8">
      {/* Header section */}
      <div className="flex flex-col md:flex-row md:items-end justify-between gap-4">
        <div>
          <h1 className="text-4xl font-extrabold tracking-tight text-white mb-2">Library Overview</h1>
          <p className="text-slate-400">Discover AI-augmented insights and explore your knowledge base.</p>
        </div>
        
        {/* Search & Filter */}
        <div className="flex items-center gap-3">
          <div className="relative group">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400 w-4 h-4 group-focus-within:text-indigo-400 transition-colors" />
            <input 
              type="text"
              placeholder="Search books..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="bg-slate-900 border border-slate-800 text-white pl-10 pr-4 py-2 rounded-xl focus:outline-none focus:ring-2 focus:ring-indigo-500/50 focus:border-indigo-500 transition-all w-64"
            />
          </div>
          <button className="bg-slate-900 border border-slate-800 hover:border-slate-700 p-2.5 rounded-xl text-slate-400 hover:text-white transition-colors">
            <Filter className="w-4 h-4" />
          </button>
        </div>
      </div>

      {/* Book Grid */}
      {loading ? (
        <div className="flex items-center justify-center py-20">
          <Loader2 className="w-8 h-8 animate-spin text-indigo-500" />
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-6">
          {filteredBooks.map((book) => (
            <Link href={`/books/${book.id}`} key={book.id}>
              <div className="group bg-slate-900/50 border border-slate-800 rounded-2xl overflow-hidden hover:border-indigo-500/50 transition-all hover:shadow-xl hover:shadow-indigo-500/10 hover:-translate-y-1 duration-300">
                <div className="relative h-48 w-full bg-slate-800 overflow-hidden">
                  <div className="absolute inset-0 bg-gradient-to-t from-slate-900 via-transparent to-transparent z-10" />
                  <img src={book.cover_image_url} alt={book.title} className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-500" />
                  <div className="absolute top-3 right-3 z-20 bg-black/60 backdrop-blur-md px-2 py-1 flex items-center gap-1 rounded-md border border-white/10">
                    <Star className="w-3 h-3 text-yellow-400 fill-yellow-400" />
                    <span className="text-xs font-medium text-white">{book.rating}</span>
                  </div>
                </div>
                
                <div className="p-5 space-y-3">
                  <div className="space-y-1">
                    <h3 className="font-bold text-lg text-white group-hover:text-indigo-400 transition-colors line-clamp-1">{book.title}</h3>
                    <p className="text-sm text-slate-400 line-clamp-1">{book.authors?.map((a: any) => a.name).join(", ")}</p>
                  </div>
                  
                  <div className="flex flex-wrap gap-2 pt-2">
                    {book.genres?.slice(0, 2).map((g: any) => (
                      <span key={g.name} className="text-[10px] uppercase tracking-wider font-semibold px-2 py-1 bg-slate-800 text-slate-300 rounded-md">
                        {g.name}
                      </span>
                    ))}
                  </div>

                  <div className="pt-4 flex items-center justify-between text-sm text-indigo-400 font-medium group-hover:text-indigo-300">
                    <span>Explore Insights</span>
                    <ArrowRight className="w-4 h-4 opacity-0 -translate-x-2 group-hover:opacity-100 group-hover:translate-x-0 transition-all" />
                  </div>
                </div>
              </div>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
