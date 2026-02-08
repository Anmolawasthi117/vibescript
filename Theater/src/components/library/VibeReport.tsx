/**
 * VibeReport component - Displays AI analysis results
 */


import { motion } from 'framer-motion';
import { Sparkles, Music, Globe } from 'lucide-react';
import type { VibeReport as VibeReportType, SuggestedCast } from '../../types/api';
import { GENRE_ICONS, MOOD_COLORS } from '../../lib/constants';
import { Button } from '../ui/Button';

interface VibeReportProps {
  report: VibeReportType;
  suggestedCast: SuggestedCast;
  onStartReading: () => void;
}

export function VibeReport({ report, suggestedCast, onStartReading }: VibeReportProps) {
  const genreIcon = GENRE_ICONS[report.primary_genre.toLowerCase()] || '📖';
  const moodColor = MOOD_COLORS[report.mood.toLowerCase()] || '#6b7280';

  // const dominantLanguage = Object.entries(report.language_ratio).sort(([, a], [, b]) => b - a)[0];

  return (
    <motion.div
      initial={{ opacity: 0, scale: 0.95 }}
      animate={{ opacity: 1, scale: 1 }}
      transition={{ duration: 0.5 }}
      className="w-full max-w-3xl mx-auto bg-gray-900/80 backdrop-blur-md border border-gray-800 rounded-2xl overflow-hidden"
    >
      {/* Header */}
      <div className="p-6 border-b border-gray-800">
        <div className="flex items-center gap-3 mb-2">
          <Sparkles className="w-6 h-6 text-amber-500" />
          <h2 className="text-2xl font-bold text-white">Vibe Analysis Complete</h2>
        </div>
        <p className="text-gray-400">
          The AI Librarian has analyzed your story
        </p>
      </div>

      {/* Content */}
      <div className="p-6 space-y-6">
        {/* Genre & Mood */}
        <div className="grid grid-cols-2 gap-4">
          <div className="bg-gray-800/50 rounded-xl p-4">
            <div className="text-sm text-gray-400 mb-2">Genre</div>
            <div className="flex items-center gap-2">
              <span className="text-3xl">{genreIcon}</span>
              <div>
                <div className="text-lg font-semibold text-white capitalize">
                  {report.primary_genre}
                </div>
                {report.secondary_genre && (
                  <div className="text-sm text-gray-400 capitalize">
                    + {report.secondary_genre}
                  </div>
                )}
              </div>
            </div>
          </div>

          <div className="bg-gray-800/50 rounded-xl p-4">
            <div className="text-sm text-gray-400 mb-2">Mood</div>
            <div className="flex items-center gap-2">
              <div
                className="w-8 h-8 rounded-full"
                style={{ backgroundColor: moodColor }}
              />
              <div className="text-lg font-semibold text-white capitalize">
                {report.mood}
              </div>
            </div>
          </div>
        </div>

        {/* Themes */}
        {report.themes.length > 0 && (
          <div>
            <div className="text-sm text-gray-400 mb-3">Key Themes</div>
            <div className="flex flex-wrap gap-2">
              {report.themes.map((theme, index) => (
                <span
                  key={index}
                  className="px-3 py-1 bg-amber-500/10 text-amber-500 rounded-full text-sm"
                >
                  {theme}
                </span>
              ))}
            </div>
          </div>
        )}

        {/* Language */}
        <div className="bg-gray-800/50 rounded-xl p-4">
          <div className="flex items-center gap-2 mb-3">
            <Globe className="w-4 h-4 text-gray-400" />
            <div className="text-sm text-gray-400">Language Mix</div>
          </div>
          <div className="space-y-2">
            {Object.entries(report.language_ratio).map(([lang, ratio]) => (
              <div key={lang}>
                <div className="flex justify-between text-sm mb-1">
                  <span className="text-white uppercase">{lang}</span>
                  <span className="text-gray-400">{(ratio * 100).toFixed(0)}%</span>
                </div>
                <div className="w-full h-1.5 bg-gray-700 rounded-full overflow-hidden">
                  <div
                    className="h-full bg-amber-500"
                    style={{ width: `${ratio * 100}%` }}
                  />
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Suggested Narrator */}
        <div className="bg-gradient-to-br from-amber-500/10 to-purple-500/10 border border-amber-500/20 rounded-xl p-6">
          <div className="flex items-start gap-4">
            <div className="w-16 h-16 bg-gradient-to-br from-amber-500 to-purple-500 rounded-full flex items-center justify-center">
              <Music className="w-8 h-8 text-white" />
            </div>
            <div className="flex-1">
              <div className="text-sm text-gray-400 mb-1">Recommended Narrator</div>
              <h3 className="text-xl font-bold text-white mb-1">
                {suggestedCast.name}
              </h3>
              <p className="text-sm text-gray-300 mb-3">{suggestedCast.reason}</p>
              <div className="flex items-center gap-4 text-xs text-gray-400">
                <span className="flex items-center gap-1">
                  <div className="w-2 h-2 bg-green-500 rounded-full" />
                  {suggestedCast.voice_engine}
                </span>
                <span>
                  {(suggestedCast.confidence * 100).toFixed(0)}% match
                </span>
              </div>
            </div>
          </div>
        </div>

        {/* CTA */}
        <div className="pt-4">
          <Button onClick={onStartReading} className="w-full" size="lg">
            Start Reading Experience
          </Button>
        </div>
      </div>
    </motion.div>
  );
}


