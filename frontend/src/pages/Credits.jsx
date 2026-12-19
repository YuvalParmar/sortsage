import { Link } from 'react-router-dom'
import { useToast } from '../context/ToastProvider'
import { Icons } from '../Icons'

function Credits() {
  const { toast } = useToast()

  return (
    <div className="min-h-screen bg-background font-body antialiased p-6 sm:p-8 md:p-10">
      <div className="max-w-2xl mx-auto">
        <h1 className="font-display text-3xl sm:text-4xl font-bold text-text-primary mb-6 border-b border-border pb-4">
          SortSage — Credits & Tech Stack
        </h1>

        <section className="mb-8">
          <h2 className="font-display text-lg font-medium text-text-primary mb-4">Built with</h2>
          <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
            {/* Frontend */}
            <div className="bg-surface rounded-lg p-3">
              <span className="text-forest font-medium">Frontend</span>
              <span className="text-sm text-text-secondary">React 18, Vite 5, Tailwind CSS</span>
            </div>
            {/* PWA */}
            <div className="bg-surface rounded-lg p-3">
              <span className="text-forest font-medium">PWA</span>
              <span className="text-sm text-text-secondary">vite-plugin-pwa, Workbox</span>
            </div>
            {/* Backend */}
            <div className="bg-surface rounded-lg p-3">
              <span className="text-forest font-medium">Backend</span>
              <span className="text-sm text-text-secondary">FastAPI, PostgreSQL + pgvector, Supabase</span>
            </div>
            {/* CV Model */}
            <div className="bg-surface rounded-lg p-3">
              <span className="text-forest font-medium">Computer Vision</span>
              <span className="text-sm text-text-secondary">YOLOv8 ONNX, Test-Time Augmentation</span>
            </div>
            {/* AI/ML */}
            <div className="bg-surface rounded-lg p-3">
              <span className="text-forest font-medium">RAG & AI</span>
              <span className="text-sm text-text-secondary">pgvector semantic search, Anthropic Claude synthesis</span>
            </div>
            {/* DevOps */}
            <div className="bg-surface rounded-lg p-3">
              <span className="text-forest font-medium">DevOps</span>
              <span className="text-sm text-text-secondary">Render, Vercel, GitHub Actions, Docker</span>
            </div>
            {/* Data */}
            <div className="bg-surface rounded-lg p-3">
              <span className="text-forest font-medium">Data</span>
              <span className="text-sm text-text-secondary">EPA guidelines, municipal documents, TACO dataset</span>
            </div>
          </div>
        </section>

        <section>
          <h2 className="font-display text-lg font-medium text-text-primary mb-4">Inspired by</h2>
          <div className="space-y-3">
            <div className="flex items-center gap-2">
              <Icons.leaf className="w-5 h-5 text-forest" aria-hidden="true" />
              <span className="text-sm text-text-secondary">TACO Dataset — Trash Annotations in Context</span>
            </div>
            <div className="flex items-center gap-2">
              <Icons.sources className="w-5 h-5 text-forest" aria-hidden="true" />
              <span className="text-sm text-text-secondary">EPA Waste Framework — Recycling Contamination Data</span>
            </div>
            <div className="flex items-center gap-2">
              <Icons.externalLink className="w-5 h-5 text-forest" aria-hidden="true" />
              <span className="text-sm text-text-secondary">Open Source AI/ML Community</span>
            </div>
          </div>
        </section>

        <section className="mt-8 pt-8 border-t border-border">
          <h2 className="font-display text-lg font-medium text-text-primary mb-4">License</h2>
          <p className="text-sm text-text-secondary">
            SortSage is open source and available on GitHub. See the
            <Link
              href="https://github.com/yourusername/sortsage"
              target="_blank"
              rel="noopener noreferrer"
              className="text-forest underline hover:text-forest/90 transition-colors"
            >
              MIT License repository
            </Link>
            for full terms.
          </p>
        </section>

        {/* Install button */}
        <div className="mt-8 text-center">
          <button
            onClick={() =>
              toast({
                type: 'success',
                title: 'Install SortSage',
                description:
                  'Add SortSage to your home screen for offline access and quick recycling lookup',
              })
            }
            className="px-6 py-3 bg-forest text-white rounded-md font-medium text-sm hover:bg-forest/90 focus:outline-none focus:ring-2 focus:ring-white focus:ring-offset-2 transition-colors"
          >
            Add to Home Screen
          </button>
        </div>
      </div>
    </div>
  )
}

export default Credits