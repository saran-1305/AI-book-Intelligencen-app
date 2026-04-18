import axios from 'axios';

// Assume backend is on port 8000
const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api';

export const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

export const getBooks = async () => {
    const fallbackBooks = [
        {
            id: "1",
            title: "Dune",
            authors: [{ name: "Frank Herbert" }],
            genres: [{ name: "Sci-Fi" }],
            description: "Set on the desert planet Arrakis, Dune is the story of the boy Paul Atreides...",
            rating: 4.8,
            cover_image_url: "https://images.unsplash.com/photo-1541963463532-d68292c34b19?w=500&q=80"
        },
        {
            id: "2",
            title: "Clean Code",
            authors: [{ name: "Robert C. Martin" }],
            genres: [{ name: "Programming" }],
            description: "Even bad code can function. But if code isn't clean, it can bring a development organization to its knees...",
            rating: 4.7,
            cover_image_url: "https://images.unsplash.com/photo-1555066931-4365d14bab8c?w=500&q=80"
        }
    ];

    // In a real app we perform an actual endpoint call.
    // For prototype, we will return some mock data immediately if backend is offline,
    // or try backend first.
    try {
        const response = await api.get('/books/');
        const payload = response.data;
        const books = Array.isArray(payload)
            ? payload
            : Array.isArray(payload?.results)
                ? payload.results
                : [];

        return books.length > 0 ? books : fallbackBooks;
    } catch (e) {
        // Fallback mock data for immediate UI rendering logic
        return fallbackBooks;
    }
};

export const getBookDetails = async (id: string) => {
    try {
        const response = await api.get(`/books/${id}/`);
        return response.data;
    } catch (e) {
        const isDune = id === "1";
        return {
            id,
            title: isDune ? "Dune" : "Clean Code",
            authors: [{ name: isDune ? "Frank Herbert" : "Robert C. Martin" }],
            description: isDune
                ? "Dune follows Paul Atreides after his family is sent to govern Arrakis, a harsh desert world where control of the valuable spice drives political conflict. As betrayal and survival struggles unfold, Paul faces questions of destiny, power, and responsibility. The story explores leadership, ecology, religion, and the cost of empire through a complex interplanetary setting."
                : "Clean Code focuses on writing software that is readable, maintainable, and reliable over time. It explains practical principles for naming, functions, classes, testing, and refactoring so teams can reduce complexity and technical debt. The core theme is that clean coding is a professional discipline that improves collaboration and long-term product quality.",
            rating: isDune ? 4.8 : 4.7,
            cover_image_url: isDune
                ? "https://images.unsplash.com/photo-1541963463532-d68292c34b19?w=500&q=80"
                : "https://images.unsplash.com/photo-1555066931-4365d14bab8c?w=500&q=80"
        };
    }
};

export const queryRAG = async (query: string, bookTitle?: string) => {
    // Pass the active book title explicitly to the backend
    // to improve ingestion and semantic context matching
    const response = await api.post('/rag/query/', {
        question: query,
        book_title: bookTitle
    });
    return response.data;
};

export const getBookInsight = async (
    id: string,
    type: 'summary' | 'genre' | 'recommendations',
    bookTitle?: string,
    context?: string
) => {
    // Primary path: Django @action endpoint
    try {
        const response = await api.get(`/books/${id}/${type}/`);
        return response.data;
    } catch (err: any) {
        // If the active book is mock/fallback data, the /books/{id}/... endpoint may 404.
        // In that case, route insight generation via RAG query endpoint.
        if (err?.response?.status !== 404) {
            throw err;
        }

        if (!bookTitle) {
            throw err;
        }

        // Dedicated insight generation endpoint that does not require a DB book id.
        const fallbackResponse = await api.post('/books/generate-insight/', {
            type,
            title: bookTitle,
            context: context || ""
        });
        return {
            answer: fallbackResponse?.data?.answer || fallbackResponse?.data?.result || "Generation failed.",
            mode: fallbackResponse?.data?.mode || "ai",
            sources: []
        };
    }
};
