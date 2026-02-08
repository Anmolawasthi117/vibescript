/**
 * Controls component - Glassmorphism navigation controls
 */

import { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
  ChevronLeft,
  ChevronRight,
  Home,
  Settings,
  Users,
} from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { useStoryStore } from '../../store/useStore';
import { Modal } from '../ui/Modal';
import { Button } from '../ui/Button';

interface ControlsProps {
  onPrevious?: () => void;
  onNext?: () => void;
  canGoPrevious?: boolean;
  canGoNext?: boolean;
  onCastSwitch?: () => void;
}

export function Controls({
  onPrevious,
  onNext,
  canGoPrevious = true,
  canGoNext = true,
  onCastSwitch,
}: ControlsProps) {
  const navigate = useNavigate();
  const { showControls } = useStoryStore();
  const [showSettings, setShowSettings] = useState(false);

  const handleExit = () => {
    navigate('/library');
  };

  return (
    <>
      <AnimatePresence>
        {showControls && (
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: 20 }}
            transition={{ duration: 0.3 }}
            className="
              fixed bottom-6 left-1/2 -translate-x-1/2
              flex items-center gap-3 px-6 py-3
              bg-gray-900/80 backdrop-blur-md
              border border-gray-800
              rounded-full shadow-2xl
            "
          >
            {/* Exit to library */}
            <motion.button
              whileHover={{ scale: 1.1 }}
              whileTap={{ scale: 0.9 }}
              onClick={handleExit}
              className="p-2 text-gray-400 hover:text-white transition-colors rounded-full hover:bg-white/10"
              title="Exit to Library"
            >
              <Home className="w-5 h-5" />
            </motion.button>

            <div className="w-px h-6 bg-gray-800" />

            {/* Previous page */}
            <motion.button
              whileHover={{ scale: canGoPrevious ? 1.1 : 1 }}
              whileTap={{ scale: canGoPrevious ? 0.9 : 1 }}
              onClick={onPrevious}
              disabled={!canGoPrevious}
              className={`
                p-3 rounded-full transition-colors
                ${
                  canGoPrevious
                    ? 'text-white hover:bg-white/10'
                    : 'text-gray-600 cursor-not-allowed'
                }
              `}
              title="Previous Page"
            >
              <ChevronLeft className="w-6 h-6" />
            </motion.button>

            {/* Next page */}
            <motion.button
              whileHover={{ scale: canGoNext ? 1.1 : 1 }}
              whileTap={{ scale: canGoNext ? 0.9 : 1 }}
              onClick={onNext}
              disabled={!canGoNext}
              className={`
                p-3 rounded-full transition-colors
                ${
                  canGoNext
                    ? 'text-white hover:bg-white/10'
                    : 'text-gray-600 cursor-not-allowed'
                }
              `}
              title="Next Page"
            >
              <ChevronRight className="w-6 h-6" />
            </motion.button>

            <div className="w-px h-6 bg-gray-800" />

            {/* Cast switch */}
            {onCastSwitch && (
              <motion.button
                whileHover={{ scale: 1.1 }}
                whileTap={{ scale: 0.9 }}
                onClick={onCastSwitch}
                className="p-2 text-gray-400 hover:text-white transition-colors rounded-full hover:bg-white/10"
                title="Switch Narrator"
              >
                <Users className="w-5 h-5" />
              </motion.button>
            )}

            {/* Settings */}
            <motion.button
              whileHover={{ scale: 1.1 }}
              whileTap={{ scale: 0.9 }}
              onClick={() => setShowSettings(true)}
              className="p-2 text-gray-400 hover:text-white transition-colors rounded-full hover:bg-white/10"
              title="Settings"
            >
              <Settings className="w-5 h-5" />
            </motion.button>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Settings Modal */}
      <Modal
        isOpen={showSettings}
        onClose={() => setShowSettings(false)}
        title="Settings"
        size="sm"
      >
        <div className="space-y-4">
          <div>
            <h3 className="text-sm font-medium text-gray-400 mb-2">Keyboard Shortcuts</h3>
            <div className="space-y-2 text-sm text-gray-300">
              <div className="flex justify-between">
                <span>Play/Pause</span>
                <kbd className="px-2 py-1 bg-gray-800 rounded">Space</kbd>
              </div>
              <div className="flex justify-between">
                <span>Next Page</span>
                <kbd className="px-2 py-1 bg-gray-800 rounded">→</kbd>
              </div>
              <div className="flex justify-between">
                <span>Previous Page</span>
                <kbd className="px-2 py-1 bg-gray-800 rounded">←</kbd>
              </div>
              <div className="flex justify-between">
                <span>Exit</span>
                <kbd className="px-2 py-1 bg-gray-800 rounded">Esc</kbd>
              </div>
            </div>
          </div>

          <div className="pt-4 border-t border-gray-800">
            <Button onClick={() => setShowSettings(false)} className="w-full">
              Close
            </Button>
          </div>
        </div>
      </Modal>
    </>
  );
}

