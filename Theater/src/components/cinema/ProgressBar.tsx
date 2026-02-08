/**
 * ProgressBar component - Visual indicator of reading progress
 */


import { motion } from 'framer-motion';

interface ProgressBarProps {
  currentPage: number;
  totalPages: number;
  onPageClick?: (page: number) => void;
}

export function ProgressBar({ currentPage, totalPages, onPageClick }: ProgressBarProps) {
  const progress = (currentPage / totalPages) * 100;

  return (
    <div className="w-full px-4">
      <div className="flex items-center gap-3">
        {/* Page indicator */}
        <div className="text-sm font-medium text-gray-400 whitespace-nowrap">
          <span className="text-white">{currentPage}</span> / {totalPages}
        </div>

        {/* Progress bar */}
        <div className="flex-1 h-1.5 bg-gray-800 rounded-full overflow-hidden">
          <motion.div
            initial={{ width: 0 }}
            animate={{ width: `${progress}%` }}
            transition={{ duration: 0.3, ease: 'easeOut' }}
            className="h-full bg-gradient-to-r from-amber-500 to-amber-400"
          />
        </div>

        {/* Percentage */}
        <div className="text-sm font-medium text-gray-400 whitespace-nowrap">
          {Math.round(progress)}%
        </div>
      </div>

      {/* Optional: Page dots for quick navigation */}
      {totalPages <= 20 && (
        <div className="flex items-center justify-center gap-1 mt-2">
          {Array.from({ length: totalPages }, (_, i) => i + 1).map((page) => (
            <button
              key={page}
              onClick={() => onPageClick?.(page)}
              className={`
                w-2 h-2 rounded-full transition-all
                ${
                  page === currentPage
                    ? 'bg-amber-500 w-6'
                    : page < currentPage
                    ? 'bg-gray-600'
                    : 'bg-gray-800'
                }
                hover:bg-amber-400
              `}
              title={`Page ${page}`}
            />
          ))}
        </div>
      )}
    </div>
  );
}

