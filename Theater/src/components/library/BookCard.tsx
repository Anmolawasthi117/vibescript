/**
 * BookCard component - Individual book representation
 */


import { motion } from 'framer-motion';
import { Play, Trash2, RotateCcw } from 'lucide-react';
import { GENRE_ICONS } from '../../lib/constants';

interface BookCardProps {
  bookId: string;
  title: string;
  genre: string;
  currentPage: number;
  totalPages: number;
  coverUrl?: string | null;
  onContinue: () => void;
  onRestart: () => void;
  onDelete: () => void;
}

export function BookCard({
  title,
  genre,
  currentPage,
  totalPages,
  coverUrl,
  onContinue,
  onRestart,
  onDelete,
}: BookCardProps) {
  const progress = (currentPage / totalPages) * 100;
  const genreIcon = GENRE_ICONS[genre.toLowerCase()] || '📖';

  return (
    <motion.div
      whileHover={{ y: -8, scale: 1.02 }}
      transition={{ duration: 0.3 }}
      className="group relative bg-gray-900/80 backdrop-blur-sm border border-gray-800 rounded-xl overflow-hidden cursor-pointer"
      onClick={onContinue}
    >
      {/* Cover Image */}
      <div className="aspect-[2/3] relative overflow-hidden bg-gradient-to-br from-gray-800 to-gray-900">
        {coverUrl ? (
          <img
            src={coverUrl}
            alt={title}
            className="w-full h-full object-cover"
          />
        ) : (
          <div className="w-full h-full flex items-center justify-center">
            <span className="text-6xl">{genreIcon}</span>
          </div>
        )}

        {/* Overlay on hover */}
        <div className="absolute inset-0 bg-black/60 opacity-0 group-hover:opacity-100 transition-opacity duration-300 flex items-center justify-center">
          <motion.div
            initial={{ scale: 0 }}
            whileHover={{ scale: 1 }}
            className="w-16 h-16 bg-amber-500 rounded-full flex items-center justify-center"
          >
            <Play className="w-8 h-8 text-gray-900" />
          </motion.div>
        </div>

        {/* Progress badge */}
        {currentPage > 1 && (
          <div className="absolute top-2 right-2 px-2 py-1 bg-amber-500 text-gray-900 text-xs font-semibold rounded-full">
            {Math.round(progress)}%
          </div>
        )}
      </div>

      {/* Info */}
      <div className="p-4">
        <h3 className="text-lg font-semibold text-white mb-1 truncate">
          {title}
        </h3>
        <p className="text-sm text-gray-400 mb-3 capitalize">{genre}</p>

        {/* Progress bar */}
        <div className="mb-3">
          <div className="w-full h-1 bg-gray-800 rounded-full overflow-hidden">
            <div
              className="h-full bg-amber-500"
              style={{ width: `${progress}%` }}
            />
          </div>
          <p className="text-xs text-gray-500 mt-1">
            Page {currentPage} of {totalPages}
          </p>
        </div>

        {/* Actions */}
        <div className="flex items-center gap-2">
          <button
            onClick={(e) => {
              e.stopPropagation();
              onRestart();
            }}
            className="flex-1 p-2 bg-gray-800 hover:bg-gray-700 rounded-lg transition-colors text-sm text-white flex items-center justify-center gap-1"
          >
            <RotateCcw className="w-3.5 h-3.5" />
            Restart
          </button>
          <button
            onClick={(e) => {
              e.stopPropagation();
              onDelete();
            }}
            className="p-2 bg-red-500/10 hover:bg-red-500/20 rounded-lg transition-colors text-red-400"
          >
            <Trash2 className="w-4 h-4" />
          </button>
        </div>
      </div>
    </motion.div>
  );
}

