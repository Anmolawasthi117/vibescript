# VibeScript Theater

> A premium, cinematic web application for immersive storytelling with AI-powered visuals, synchronized voice narration, and interactive playback controls.

## ✨ Features

- 🎬 **AI-Generated Scene Images** - SDXL Turbo creates stunning visuals for every page
- 🎙️ **Voice Narration** - Synchronized audio with 12 premium character voices
- ✨ **Word-Level Highlighting** - Karaoke-style text sync powered by GSAP
- 🔮 **Predictive Prefetching** - Loads upcoming pages for seamless reading
- 🎨 **Glassmorphism UI** - Premium dark-mode design with smooth animations
- ⌨️ **Keyboard Navigation** - Full control without touching the mouse
- 📱 **Responsive Design** - *(Coming soon)* Works on all devices

---

## 🏗️ Frontend Architecture

The Theater frontend is built with React and follows a component-based architecture:

```mermaid
graph TB
    subgraph "Application Layer"
        App[App.tsx] --> Router[React Router]
        Router --> Home[Home Page]
        Router --> Library[Library Page]
        Router --> Theater[Theater Page]
    end
    
    subgraph "State Management"
        Store[Zustand Store] --> BookState[Book State]
        Store --> PlayerState[Player State]
        Store --> UIState[UI State]
        
        Query[TanStack Query] --> APICache[API Cache]
        Query --> Prefetch[Prefetch Logic]
    end
    
    subgraph "Cinema Components"
        Theater --> Frame[Frame.tsx]
        Theater --> Subtitles[Subtitles.tsx]
        Theater --> AudioPlayer[AudioPlayer.tsx]
        Theater --> Controls[Controls.tsx]
        Theater --> ProgressBar[ProgressBar.tsx]
        
        Frame --> KenBurns[Ken Burns Effect]
        Subtitles --> GSAP[GSAP Word Sync]
        AudioPlayer --> SSE[SSE Audio Stream]
    end
    
    subgraph "Library Components"
        Library --> UploadZone[UploadZone.tsx]
        Library --> BookCard[BookCard.tsx]
        Library --> VibeReport[VibeReport.tsx]
    end
    
    subgraph "API Integration"
        Hooks[useDirector.ts] --> API[api.ts]
        API --> Director[Director Backend]
        
        Prefetch --> Hooks
        AudioPlayer --> Hooks
        Frame --> Hooks
    end
    
    Store -.-> Theater
    Store -.-> Library
    Query -.-> Hooks
    
    style App fill:#4a90e2
    style Store fill:#9b59b6
    style Query fill:#2ecc71
    style Theater fill:#e27a3f
    style Director fill:#e74c3c
```

### Data Flow

1. **Upload** → User uploads PDF via `UploadZone`
2. **Ingest** → `useDirector.useIngestBook()` sends PDF to Director API
3. **Cache** → TanStack Query caches book metadata and vibe analysis
4. **Navigate** → User clicks "Start Experience" → Router navigates to `/theater/:bookId`
5. **Load Page** → `useDirector.usePage()` fetches page content (image, audio, script)
6. **Prefetch** → `usePrefetch` hook loads next 3 pages in background
7. **Play** → `AudioPlayer` streams audio via SSE, emits word timestamps
8. **Sync** → `useAudioSync` hook receives timestamps, triggers GSAP animations
9. **Highlight** → `Subtitles` component highlights words in sync with audio

---

## 🧩 Component Interaction

```mermaid
sequenceDiagram
    participant User
    participant Theater
    participant AudioPlayer
    participant Subtitles
    participant Frame
    participant Director API
    
    User->>Theater: Navigate to page
    Theater->>Director API: Fetch page data
    Director API-->>Theater: {image, audio, script, timestamps}
    
    Theater->>Frame: Display image
    Frame->>Frame: Start Ken Burns effect
    
    Theater->>Subtitles: Load script text
    Theater->>AudioPlayer: Load audio URL
    
    User->>AudioPlayer: Click Play
    AudioPlayer->>Director API: Stream audio (SSE)
    
    loop Audio Playback
        Director API-->>AudioPlayer: Audio chunk + timestamp
        AudioPlayer->>Subtitles: Emit word timestamp
        Subtitles->>Subtitles: Highlight word (GSAP)
    end
    
    User->>Theater: Press → key
    Theater->>Theater: Prefetch next page
    Theater->>Frame: Update image
    Theater->>Subtitles: Update script
    Theater->>AudioPlayer: Update audio
```

---

## 📂 Detailed Folder Structure

```
Theater/
├── src/
│   ├── main.tsx                   # Application entry point
│   ├── App.tsx                    # Router + providers setup
│   ├── index.css                  # Global styles + Tailwind
│   │
│   ├── components/
│   │   ├── cinema/                # Theater experience components
│   │   │   ├── Frame.tsx          # Image display with Ken Burns effect
│   │   │   ├── Subtitles.tsx      # Word-level highlighted text (GSAP)
│   │   │   ├── AudioPlayer.tsx    # Custom audio controls + SSE streaming
│   │   │   ├── ProgressBar.tsx    # Reading progress indicator
│   │   │   └── Controls.tsx       # Navigation controls (prev/next/exit)
│   │   │
│   │   ├── library/               # Book management components
│   │   │   ├── UploadZone.tsx     # PDF drag-and-drop upload
│   │   │   ├── VibeReport.tsx     # AI vibe analysis display
│   │   │   └── BookCard.tsx       # Book grid item
│   │   │
│   │   └── ui/                    # Reusable UI primitives
│   │       ├── Button.tsx         # Styled button component
│   │       ├── Modal.tsx          # Modal dialog
│   │       └── Shimmer.tsx        # Loading skeleton
│   │
│   ├── hooks/                     # Custom React hooks
│   │   ├── useDirector.ts         # TanStack Query API hooks
│   │   │                          # - useIngestBook()
│   │   │                          # - usePage()
│   │   │                          # - useCharacters()
│   │   ├── usePrefetch.ts         # Predictive page loading (3 pages ahead)
│   │   └── useAudioSync.ts        # Word-level audio synchronization
│   │
│   ├── lib/                       # Utilities & configuration
│   │   ├── api.ts                 # HTTP client (fetch wrapper)
│   │   └── constants.ts           # App configuration constants
│   │
│   ├── pages/                     # Route pages
│   │   ├── Home.tsx               # Landing page
│   │   ├── Library.tsx            # Book management page
│   │   └── Theater.tsx            # Reading experience page
│   │
│   ├── store/                     # Global state management
│   │   └── useStore.ts            # Zustand store
│   │                              # - currentBook
│   │                              # - currentPage
│   │                              # - isPlaying
│   │                              # - volume
│   │
│   └── types/                     # TypeScript definitions
│       └── api.ts                 # API request/response types
│                                  # - Book, Page, Character, VibeAnalysis
│
├── public/                        # Static assets
│   └── vite.svg                   # Favicon
│
├── dist/                          # Production build (NOT in repo)
├── node_modules/                  # Dependencies (NOT in repo)
│
├── package.json                   # Dependencies & scripts
├── package-lock.json              # Dependency lock file
├── vite.config.ts                 # Vite configuration
├── tsconfig.json                  # TypeScript configuration
├── tsconfig.app.json              # App-specific TypeScript config
├── tsconfig.node.json             # Node-specific TypeScript config
├── eslint.config.js               # ESLint configuration
├── index.html                     # HTML entry point
├── .env.example                   # Environment template
├── .gitignore                     # Git ignore rules
└── README.md                      # This file
```

---

## 🎨 State Management Flow

```mermaid
graph LR
    subgraph "Zustand Store (Global State)"
        A[currentBook] --> B[Theater Page]
        C[currentPage] --> B
        D[isPlaying] --> E[AudioPlayer]
        F[volume] --> E
    end
    
    subgraph "TanStack Query (Server State)"
        G[Book Metadata] --> H[Library Page]
        I[Page Content] --> B
        J[Prefetch Cache] --> K[usePrefetch]
    end
    
    subgraph "Component State (Local)"
        L[Audio Current Time] --> E
        M[Word Index] --> N[Subtitles]
        O[Ken Burns Animation] --> P[Frame]
    end
    
    style A fill:#9b59b6
    style G fill:#2ecc71
    style L fill:#e27a3f
```

### State Categories

1. **Global State (Zustand)**:
   - Current book ID and metadata
   - Current page number
   - Playback state (playing/paused)
   - Volume level
   - Selected character/narrator

2. **Server State (TanStack Query)**:
   - Book list and metadata (cached)
   - Page content (image, audio, script)
   - Prefetched pages (3 pages ahead)
   - Character list

3. **Local State (React useState)**:
   - Audio current time
   - Word highlighting index
   - Animation states
   - UI interactions (modals, tooltips)

---

## 🛠️ Tech Stack

| Category | Technology | Version | Purpose |
|----------|-----------|---------|---------|
| **Framework** | React | 19 | UI library |
| **Language** | TypeScript | 5.9 | Type safety |
| **Build Tool** | Vite | 7 | Fast dev server & bundler |
| **Styling** | Tailwind CSS | 4 | Utility-first CSS |
| **State Management** | Zustand | 5 | Global state |
| **Data Fetching** | TanStack Query | 5 | Server state & caching |
| **Animations** | Framer Motion | 12 | Component animations |
| **Animations** | GSAP | 3 | Word-level sync |
| **Icons** | Lucide React | - | Icon library |
| **Routing** | React Router | 7 | Client-side routing |

---

## 📦 Prerequisites

- **Node.js** 18+ and npm
- **Director API** running on `http://localhost:8000` (see [../Director/README.md](../Director/README.md))

---

## 🚀 Quick Start

### Installation

```bash
cd Theater

# Install dependencies
npm install

# Create environment file
# Windows:
copy .env.example .env
# macOS/Linux:
cp .env.example .env

# Edit .env and set your API URL (defaults to http://localhost:8000)
```

### Development

```bash
# Start dev server (http://localhost:5173)
npm run dev
```

### Production Build

```bash
# Build for production
npm run build

# Preview production build
npm run preview
```

---

## 🌐 Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `VITE_API_URL` | Director API endpoint | `http://localhost:8000` |

---

## ⌨️ Keyboard Shortcuts

| Key | Action |
|-----|--------|
| `Space` | Play/Pause audio |
| `→` | Next page |
| `←` | Previous page |
| `Esc` | Exit to library |

---

## 🔌 API Integration

This frontend communicates with the **Director API** (FastAPI backend) for:

- **PDF ingestion and analysis** - `POST /v1/ingest`
- **Page content generation** - `GET /v1/page/{book_id}/{page_num}`
- **AI narrator selection** - `POST /v1/cast-switch`
- **Audio/image asset retrieval** - Static files from `/cache`
- **Character management** - `GET /v1/characters`
- **Audio streaming** - `GET /v1/stream/{book_id}/{page_num}` (SSE)

See [../Director/README.md](../Director/README.md) for backend setup instructions.

---

## 🎨 Styling Guidelines

### Design System

- **Color Palette**:
  - Background: `#000000` (pure black)
  - Accent: `#FFD700` (gold)
  - Text: `#FFFFFF` (white)
  - Muted: `#6B7280` (gray)

- **Glassmorphism**:
  ```css
  bg-gray-900/80 backdrop-blur-md
  ```

- **Animations**:
  - Use Framer Motion for component enter/exit
  - Use GSAP for complex animations (Ken Burns, word highlighting)

### Component Patterns

- **Buttons**: Hover states with scale and color transitions
- **Cards**: Subtle shadows with hover lift effect
- **Modals**: Backdrop blur with fade-in animation
- **Loading**: Shimmer skeletons for content placeholders

---

## 🏗️ Development Workflow

### Adding a New Component

1. Create file in appropriate directory (`components/ui`, `components/cinema`, etc.)
2. Use TypeScript for all props
3. Follow naming convention: `PascalCase.tsx`
4. Export as named export
5. Add to appropriate page/component

Example:
```tsx
// components/ui/Badge.tsx
interface BadgeProps {
  label: string;
  variant?: 'primary' | 'secondary';
}

export function Badge({ label, variant = 'primary' }: BadgeProps) {
  return (
    <span className={`px-2 py-1 rounded ${variant === 'primary' ? 'bg-gold' : 'bg-gray'}`}>
      {label}
    </span>
  );
}
```

### Adding a New API Endpoint

1. Add type definitions to `src/types/api.ts`
2. Add method to `src/lib/api.ts`
3. Create TanStack Query hook in `src/hooks/useDirector.ts`
4. Use hook in component

Example:
```typescript
// types/api.ts
export interface Character {
  id: string;
  name: string;
  genre: string;
}

// lib/api.ts
export async function getCharacters(): Promise<Character[]> {
  return fetchAPI('/v1/characters');
}

// hooks/useDirector.ts
export function useCharacters() {
  return useQuery({
    queryKey: ['characters'],
    queryFn: getCharacters,
  });
}

// Component usage
const { data: characters } = useCharacters();
```

---

## 📊 Build Output

Production build stats:
- **Modules**: 2,187 transformed
- **Output Size**: ~498 KB
- **Gzipped**: ~164 KB
- **Format**: ES Modules

---

## 🐛 Common Issues

### Issue: API Connection Errors

**Solution**: 
- Ensure Director API is running: `cd ../Director && uvicorn app.main:app --reload`
- Check `.env` for correct `VITE_API_URL`

### Issue: Build Errors

**Solution**:
- Run `npm install` to ensure dependencies are installed
- Clear cache: `rm -rf node_modules/.vite`
- Check TypeScript errors: `npx tsc --noEmit`

### Issue: Audio Not Playing

**Solution**:
- Check browser console for CORS errors
- Ensure audio file exists at the API endpoint
- Verify audio URL format: `{API_URL}/cache/audio/{bookId}_page_{pageNum}.wav`

### Issue: Word Highlighting Out of Sync

**Solution**:
- Check that audio timestamps are being received from SSE stream
- Verify GSAP is installed: `npm list gsap`
- Check browser console for timing errors

---

## 🚧 Next Steps

- [ ] Add responsive breakpoints for mobile/tablet
- [ ] Implement sound effects (button clicks, page turns)
- [ ] Add cast switcher modal UI
- [ ] Create bookmarking system
- [ ] Add reading statistics
- [ ] Implement PWA for offline reading

---

## 📝 License

Part of the VibeScript project - MIT License

---

## 🤝 Contributing

This project is actively developed. For questions or contributions, refer to the main project documentation.

---

<div align="center">
  <strong>Part of the VibeScript Project</strong><br>
  See <a href="../README.md">main README</a> for full project documentation
</div>

