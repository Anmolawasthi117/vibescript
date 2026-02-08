/**
 * Library page - Book management and PDF upload
 */

import { useState } from 'react';
import { motion } from 'framer-motion';
import { useNavigate } from 'react-router-dom';
import { Home as HomeIcon, Book } from 'lucide-react';
import { UploadZone } from '../components/library/UploadZone';
import { VibeReport } from '../components/library/VibeReport';
import { BookCard } from '../components/library/BookCard';
import { Button } from '../components/ui/Button';
import { useIngestPDF } from '../hooks/useDirector';
import { useStoryStore } from '../store/useStore';
import type { IngestResponse } from '../types/api';

export function Library() {
  const navigate = useNavigate();
  const setBook = useStoryStore((state) => state.setBook);
  const [ingestResult, setIngestResult] = useState<IngestResponse | null>(null);
  const [uploadedBooks, setUploadedBooks] = useState<IngestResponse[]>([]);
  
  const ingestMutation = useIngestPDF();

  const handleFileSelect = async (file: File) => {
    try {
      const result = await ingestMutation.mutateAsync({ file });
      setIngestResult(result);
      setUploadedBooks(prev => [result, ...prev]);
    } catch (error) {
      console.error('Upload failed:', error);
      alert('Failed to upload PDF. Please try again.');
    }
  };

  const handleStartReading = () => {
    if (!ingestResult) return;

    setBook(
      ingestResult.book_id,
      ingestResult.title,
      ingestResult.total_pages,
      ingestResult.start_page,
      ingestResult.suggested_cast.character_id,
      ingestResult.suggested_cast.name
    );

    navigate(`/theater/${ingestResult.book_id}`);
  };

  const handleContinueReading = (book: IngestResponse) => {
    setBook(
      book.book_id,
      book.title,
      book.total_pages,
      book.start_page,
      book.suggested_cast.character_id,
      book.suggested_cast.name
    );

    navigate(`/theater/${book.book_id}`);
  };

  return (
    <div className="min-h-screen bg-gradient-to-b from-gray-900 via-black to-gray-900">
      {/* Header */}
      <div className="sticky top-0 z-10 glass border-b border-gray-800">
        <div className="max-w-7xl mx-auto px-6 py-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <Book className="w-6 h-6 text-amber-500" />
            <h1 className="text-2xl font-bold">My Library</h1>
          </div>
          <Button
            onClick={() => navigate('/')}
            variant="ghost"
            size="sm"
          >
            <HomeIcon className="w-4 h-4" />
            Home
          </Button>
        </div>
      </div>

      <div className="max-w-7xl mx-auto px-6 py-12">
        {/* Upload Section */}
        {!ingestResult && (
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            className="mb-16"
          >
            <div className="text-center mb-8">
              <h2 className="text-3xl font-bold mb-3">Upload Your Story</h2>
              <p className="text-gray-400">
                Drop a PDF and let the AI Librarian analyze the vibe
              </p>
            </div>
            <UploadZone
              onFileSelect={handleFileSelect}
              isUploading={ingestMutation.isPending}
            />
          </motion.div>
        )}

        {/* Vibe Report */}
        {ingestResult && !ingestMutation.isPending && (
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            className="mb-16"
          >
            <VibeReport
              report={ingestResult.vibe_report}
              suggestedCast={ingestResult.suggested_cast}
              onStartReading={handleStartReading}
            />
            <div className="text-center mt-6">
              <Button
                onClick={() => setIngestResult(null)}
                variant="ghost"
              >
                Upload Another Book
              </Button>
            </div>
          </motion.div>
        )}

        {/* Loading State */}
        {ingestMutation.isPending && (
          <motion.div
            initial={{ opacity: 0, scale: 0.95 }}
            animate={{ opacity: 1, scale: 1 }}
            className="text-center py-16"
          >
            <div className="inline-block w-16 h-16 border-4 border-amber-500 border-t-transparent rounded-full animate-spin mb-6" />
            <h3 className="text-2xl font-semibold mb-2">
              Analyzing Your Story...
            </h3>
            <p className="text-gray-400">
              The AI Librarian is detecting genre, mood, and selecting the perfect narrator
            </p>
          </motion.div>
        )}

        {/* Books Grid */}
        {uploadedBooks.length > 0 && !ingestResult && (
          <div>
            <h2 className="text-2xl font-bold mb-6">Recent Uploads</h2>
            <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 xl:grid-cols-5 gap-6">
              {uploadedBooks.map((book) => (
                <BookCard
                  key={book.book_id}
                  bookId={book.book_id}
                  title={book.title}
                  genre={book.vibe_report.primary_genre}
                  currentPage={book.start_page}
                  totalPages={book.total_pages}
                  onContinue={() => handleContinueReading(book)}
                  onRestart={() => {
                    // Reset to start page
                    handleContinueReading(book);
                  }}
                  onDelete={() => {
                    // Remove from list
                    setUploadedBooks(prev => prev.filter(b => b.book_id !== book.book_id));
                  }}
                />
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

