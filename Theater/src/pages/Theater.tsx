/**
 * Theater page - Main reading experience
 */

import { useEffect, useCallback } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import { useStoryStore } from '../store/useStore';
import { usePageContent } from '../hooks/useDirector';
import { usePrefetch } from '../hooks/usePrefetch';
import { Frame } from '../components/cinema/Frame';
import { Subtitles } from '../components/cinema/Subtitles';
import { AudioPlayer } from '../components/cinema/AudioPlayer';
import { ProgressBar } from '../components/cinema/ProgressBar';
import { Controls } from '../components/cinema/Controls';
import { Shimmer } from '../components/ui/Shimmer';
import { api } from '../lib/api';

export function Theater() {
  const { bookId: urlBookId } = useParams<{ bookId: string }>();
  const navigate = useNavigate();

  const {
    bookId: storeBookId,
    currentPage,
    totalPages,
    startPage,
    setPage,
    nextPage,
    previousPage,
    isPlaying,
    togglePlay,
    setShowControls,
  } = useStoryStore();

  // Use bookId from URL or store
  const bookId = urlBookId || storeBookId;
  // TODO: Implement cast modal
  // const [showCastModal, setShowCastModal] = useState(false);

  // Fetch current page content
  const { data: pageData, isLoading, error } = usePageContent(bookId, currentPage);

  // Prefetch upcoming pages
  usePrefetch({
    bookId,
    currentPage,
    totalPages,
    enabled: !isLoading && !!pageData,
  });

  // Keyboard shortcuts
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      switch (e.key) {
        case ' ':
          e.preventDefault();
          togglePlay();
          break;
        case 'ArrowRight':
          e.preventDefault();
          if (currentPage < totalPages) nextPage();
          break;
        case 'ArrowLeft':
          e.preventDefault();
          if (currentPage > startPage) previousPage();
          break;
        case 'Escape':
          e.preventDefault();
          navigate('/library');
          break;
      }
    };

    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [currentPage, totalPages, startPage, togglePlay, nextPage, previousPage, navigate]);

  // Auto-hide controls
  useEffect(() => {
    let timeout: ReturnType<typeof setTimeout>;

    const handleMouseMove = () => {
      setShowControls(true);
      clearTimeout(timeout);
      timeout = setTimeout(() => {
        if (isPlaying) setShowControls(false);
      }, 3000);
    };

    window.addEventListener('mousemove', handleMouseMove);
    return () => {
      window.removeEventListener('mousemove', handleMouseMove);
      clearTimeout(timeout);
    };
  }, [isPlaying, setShowControls]);

  // Handle page end - auto advance
  const handleAudioEnded = useCallback(() => {
    if (currentPage < totalPages) {
      setTimeout(() => {
        nextPage();
      }, 1000);
    }
  }, [currentPage, totalPages, nextPage]);

  if (!bookId) {
    navigate('/library');
    return null;
  }

  if (error) {
    return (
      <div className="min-h-screen bg-black flex items-center justify-center">
        <div className="text-center">
          <div className="text-6xl mb-4">❌</div>
          <h2 className="text-2xl font-semibold text-white mb-2">
            Failed to Load Page
          </h2>
          <p className="text-gray-400 mb-6">
            {error instanceof Error ? error.message : 'Unknown error occurred'}
          </p>
          <button
            onClick={() => navigate('/library')}
            className="px-6 py-3 bg-amber-500 hover:bg-amber-600 rounded-lg font-semibold text-gray-900 transition-colors"
          >
            Back to Library
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="relative min-h-screen bg-black overflow-hidden">
      <AnimatePresence mode="wait">
        {isLoading ? (
          <motion.div
            key="loading"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="min-h-screen flex flex-col"
          >
            {/* Image skeleton */}
            <div className="flex-1 p-6">
              <Shimmer variant="image" className="w-full h-full max-w-4xl mx-auto" />
            </div>

            {/* Text skeleton */}
            <div className="flex-none p-6">
              <div className="max-w-4xl mx-auto space-y-3">
                <Shimmer variant="text" width="100%" />
                <Shimmer variant="text" width="90%" />
                <Shimmer variant="text" width="95%" />
              </div>
            </div>

            {/* Controls skeleton */}
            <div className="flex-none p-6">
              <div className="flex items-center justify-between max-w-4xl mx-auto">
                <Shimmer variant="text" width="120px" height="48px" />
                <Shimmer variant="text" width="200px" height="48px" />
              </div>
            </div>
          </motion.div>
        ) : pageData ? (
          <motion.div
            key={`page-${currentPage}`}
            initial={{ opacity: 0, x: 20 }}
            animate={{ opacity: 1, x: 0 }}
            exit={{ opacity: 0, x: -20 }}
            transition={{ duration: 0.3 }}
            className="min-h-screen flex flex-col"
          >
            {/* Frame - 60% */}
            <div className="flex-[60] min-h-0 p-6">
              <Frame
                imageUrl={pageData.image_url ? api.getImageURL(bookId, currentPage) : null}
                altText={`Scene for page ${currentPage}`}
              />
            </div>

            {/* Subtitles - 30% */}
            <div className="flex-[30] min-h-0 flex items-center justify-center px-6 overflow-y-auto no-scrollbar">
              <Subtitles
                text={pageData.narration || pageData.text}
                timestamps={pageData.timestamps}
                isVisible={!isLoading}
              />
            </div>

            {/* Controls - 10% */}
            <div className="flex-[10] min-h-0 flex flex-col justify-center px-6 py-4 space-y-4">
              {/* Progress Bar */}
              <ProgressBar
                currentPage={currentPage}
                totalPages={totalPages}
                onPageClick={setPage}
              />

              {/* Audio Player */}
              <div className="flex items-center justify-center">
                <AudioPlayer
                  audioUrl={pageData.audio_url ? api.getAudioURL(bookId, currentPage) : null}
                  timestamps={pageData.timestamps}
                  onEnded={handleAudioEnded}
                />
              </div>
            </div>
          </motion.div>
        ) : null}
      </AnimatePresence>

      {/* Navigation Controls */}
      <Controls
        onPrevious={previousPage}
        onNext={nextPage}
        canGoPrevious={currentPage > startPage}
        canGoNext={currentPage < totalPages}
        // onCastSwitch={() => setShowCastModal(true)}
      />
    </div>
  );
}


