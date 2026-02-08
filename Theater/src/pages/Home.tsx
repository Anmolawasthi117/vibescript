/**
 * Home page - Landing page with hero section
 */


import { motion } from 'framer-motion';
import { Upload, Sparkles, Mic, Image as ImageIcon, Music, ArrowRight } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { Button } from '../components/ui/Button';

export function Home() {
  const navigate = useNavigate();

  const features = [
    {
      icon: <Upload className="w-8 h-8" />,
      title: 'Upload Your Story',
      description: 'Drop any PDF and let AI analyze the vibe',
    },
    {
      icon: <Sparkles className="w-8 h-8" />,
      title: 'AI Analysis',
      description: 'Automatic genre, mood, and theme detection',
    },
    {
      icon: <ImageIcon className="w-8 h-8" />,
      title: 'Scene Generation',
      description: 'SDXL creates stunning visuals for each page',
    },
    {
      icon: <Mic className="w-8 h-8" />,
      title: 'Voice Narration',
      description: '12 premium characters with unique personalities',
    },
    {
      icon: <Music className="w-8 h-8" />,
      description: 'Mood-based ambient soundscapes',
      title: 'Background Music',
    },
  ];

  return (
    <div className="min-h-screen bg-gradient-to-b from-gray-900 via-black to-gray-900">
      {/* Hero Section */}
      <div className="relative min-h-screen flex items-center justify-center px-6">
        {/* Animated background */}
        <div className="absolute inset-0 overflow-hidden">
          <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_center,_var(--tw-gradient-stops))] from-amber-500/20 via-transparent to-transparent animate-pulse" />
        </div>

        <motion.div
          initial={{ opacity: 0, y: 30 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.8 }}
          className="relative z-10 text-center max-w-4xl mx-auto"
        >
          <motion.div
            initial={{ scale: 0 }}
            animate={{ scale: 1 }}
            transition={{ delay: 0.2, type: 'spring', stiffness: 200 }}
            className="inline-block mb-6"
          >
            <div className="text-6xl mb-4">🎭</div>
          </motion.div>

          <h1 className="text-6xl md:text-8xl font-bold mb-6">
            <span className="gradient-text">VibeScript</span>
            <br />
            <span className="text-white">Theater</span>
          </h1>

          <p className="text-xl md:text-2xl text-gray-400 mb-12 max-w-2xl mx-auto">
            Transform PDFs into cinematic, narrated experiences with AI-powered
            visuals, voice, and music
          </p>

          <div className="flex items-center justify-center gap-4">
            <Button
              onClick={() => navigate('/library')}
              size="lg"
              className="group"
            >
              Get Started
              <ArrowRight className="w-5 h-5 group-hover:translate-x-1 transition-transform" />
            </Button>
            <Button
              onClick={() => {
                // Scroll to features
                document.getElementById('features')?.scrollIntoView({ behavior: 'smooth' });
              }}
              variant="secondary"
              size="lg"
            >
              Learn More
            </Button>
          </div>
        </motion.div>
      </div>

      {/* Features Section */}
      <div id="features" className="py-24 px-6">
        <div className="max-w-6xl mx-auto">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
            transition={{ duration: 0.6 }}
            className="text-center mb-16"
          >
            <h2 className="text-4xl md:text-5xl font-bold mb-4">
              Powered by <span className="gradient-text">AI Magic</span>
            </h2>
            <p className="text-xl text-gray-400">
              Every element crafted for an immersive storytelling experience
            </p>
          </motion.div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-8">
            {features.map((feature, index) => (
              <motion.div
                key={index}
                initial={{ opacity: 0, y: 20 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true }}
                transition={{ delay: index * 0.1, duration: 0.5 }}
                whileHover={{ y: -8, scale: 1.02 }}
                className="glass rounded-2xl p-8 hover:border-amber-500/50 transition-all"
              >
                <div className="w-16 h-16 bg-gradient-to-br from-amber-500 to-orange-500 rounded-2xl flex items-center justify-center mb-6 text-white">
                  {feature.icon}
                </div>
                <h3 className="text-xl font-semibold mb-3">{feature.title}</h3>
                <p className="text-gray-400">{feature.description}</p>
              </motion.div>
            ))}
          </div>
        </div>
      </div>

      {/* CTA Section */}
      <div className="py-24 px-6">
        <motion.div
          initial={{ opacity: 0, scale: 0.95 }}
          whileInView={{ opacity: 1, scale: 1 }}
          viewport={{ once: true }}
          transition={{ duration: 0.6 }}
          className="max-w-4xl mx-auto text-center"
        >
          <div className="glass rounded-3xl p-12">
            <h2 className="text-4xl font-bold mb-6">
              Ready to Experience Your Stories Like Never Before?
            </h2>
            <p className="text-xl text-gray-400 mb-8">
              Upload your first PDF and let the AI orchestrate a cinematic masterpiece
            </p>
            <Button onClick={() => navigate('/library')} size="lg" className="group">
              Start Your Journey
              <ArrowRight className="w-5 h-5 group-hover:translate-x-1 transition-transform" />
            </Button>
          </div>
        </motion.div>
      </div>
    </div>
  );
}

