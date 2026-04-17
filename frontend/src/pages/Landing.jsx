import { Link } from 'react-router-dom'
import { HiOutlineSparkles, HiOutlineCpuChip, HiOutlineChartBar, HiOutlineShieldCheck } from 'react-icons/hi2'
import GlassCard from '../components/GlassCard'

const features = [
  {
    icon: HiOutlineCpuChip,
    title: 'CNN Image Analysis',
    description: 'Advanced neural network detects scratches, cracks, and physical damage with precision scoring.',
  },
  {
    icon: HiOutlineChartBar,
    title: 'AI Price Prediction',
    description: 'Market-aware pricing engine considers brand depreciation, condition, and real-time trends.',
  },
  {
    icon: HiOutlineShieldCheck,
    title: 'Verified Listings',
    description: 'Every product passes admin verification and AI fraud detection before appearing on the marketplace.',
  },
]

export default function Landing() {
  return (
    <div className="min-h-screen">
      {/* Hero Section — Asymmetric Layout */}
      <section className="relative overflow-hidden">
        {/* Background gradient */}
        <div className="absolute inset-0 bg-gradient-to-b from-primary-container/5 to-transparent" />
        <div className="absolute top-20 right-20 w-96 h-96 bg-primary-container/10 rounded-full blur-3xl" />
        <div className="absolute bottom-10 left-10 w-72 h-72 bg-tertiary/5 rounded-full blur-3xl" />

        <div className="relative max-w-7xl mx-auto px-6 pt-24 pb-32">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-16 items-center">
            {/* Left — Text */}
            <div className="space-y-8">
              <div className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-primary-container/10">
                <HiOutlineSparkles className="text-primary text-sm" />
                <span className="text-primary text-sm font-medium tracking-wide">AI-Powered Resale Intelligence</span>
              </div>

              <h1 className="font-display text-5xl lg:text-7xl font-bold leading-tight tracking-tight">
                Know the{' '}
                <span className="text-transparent bg-clip-text bg-gradient-to-r from-primary to-tertiary">
                  true value
                </span>
                <br />of your device
              </h1>

              <p className="text-on-surface-variant text-lg leading-relaxed max-w-lg">
                Upload a photo. Our AI analyzes condition, checks market trends,
                and tells you exactly what your phone or laptop is worth — in seconds.
              </p>

              <div className="flex gap-4">
                <Link to="/register" className="btn-primary text-base py-3 px-8">
                  Start Selling
                </Link>
                <Link to="/marketplace" className="btn-secondary text-base py-3 px-8">
                  Browse Marketplace
                </Link>
              </div>

              {/* Stats */}
              <div className="flex gap-12 pt-4">
                <div>
                  <div className="font-display text-3xl font-bold text-on-surface">98%</div>
                  <div className="text-on-surface-variant text-sm">Accuracy</div>
                </div>
                <div>
                  <div className="font-display text-3xl font-bold text-on-surface">&lt;2s</div>
                  <div className="text-on-surface-variant text-sm">Analysis Time</div>
                </div>
                <div>
                  <div className="font-display text-3xl font-bold text-tertiary">AI</div>
                  <div className="text-on-surface-variant text-sm">Verified</div>
                </div>
              </div>
            </div>

            {/* Right — Visual */}
            <div className="relative">
              <div className="relative z-10 bg-neural-surface-highest rounded-atelier-lg p-8
                              shadow-[0_0_60px_rgba(0,82,255,0.1)]">
                {/* Mock AI Analysis Card */}
                <div className="space-y-6">
                  <div className="flex items-center justify-between">
                    <span className="font-display font-semibold text-lg">AI Analysis</span>
                    <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-tertiary/10 text-tertiary text-xs font-medium">
                      <HiOutlineSparkles className="text-xs" /> Verified
                    </span>
                  </div>

                  <div className="bg-neural-surface-low rounded-atelier h-48 flex items-center justify-center">
                    <div className="text-center text-on-surface-variant">
                      <HiOutlineCpuChip className="text-4xl mx-auto mb-2 text-primary" />
                      <p className="text-sm">Product Image Preview</p>
                    </div>
                  </div>

                  <div className="grid grid-cols-3 gap-4">
                    <div className="bg-neural-surface-container rounded-atelier p-3 text-center">
                      <div className="text-2xl font-display font-bold text-tertiary">0.15</div>
                      <div className="text-xs text-on-surface-variant mt-1">Damage Score</div>
                    </div>
                    <div className="bg-neural-surface-container rounded-atelier p-3 text-center">
                      <div className="text-2xl font-display font-bold text-primary">₹57,120</div>
                      <div className="text-xs text-on-surface-variant mt-1">Predicted Price</div>
                    </div>
                    <div className="bg-neural-surface-container rounded-atelier p-3 text-center">
                      <div className="text-2xl font-display font-bold text-on-surface">92%</div>
                      <div className="text-xs text-on-surface-variant mt-1">Confidence</div>
                    </div>
                  </div>
                </div>
              </div>
              {/* Decorative offset card */}
              <div className="absolute -bottom-4 -right-4 w-full h-full bg-primary-container/5 rounded-atelier-lg -z-0" />
            </div>
          </div>
        </div>
      </section>

      {/* Features Section */}
      <section className="bg-neural-surface-low py-24">
        <div className="max-w-7xl mx-auto px-6">
          <div className="text-center mb-16">
            <h2 className="font-display text-4xl font-bold mb-4">How It Works</h2>
            <p className="text-on-surface-variant max-w-2xl mx-auto">
              Three steps to accurate, AI-verified resale pricing
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
            {features.map((feature, i) => (
              <GlassCard key={i} hover>
                <feature.icon className="text-3xl text-primary mb-4" />
                <h3 className="font-display text-xl font-semibold mb-3">{feature.title}</h3>
                <p className="text-on-surface-variant leading-relaxed">{feature.description}</p>
              </GlassCard>
            ))}
          </div>
        </div>
      </section>

      {/* CTA */}
      <section className="py-24">
        <div className="max-w-4xl mx-auto px-6 text-center">
          <h2 className="font-display text-4xl font-bold mb-6">
            Ready to discover your device's value?
          </h2>
          <p className="text-on-surface-variant text-lg mb-8">
            Join thousands of sellers getting the best price with AI-powered intelligence.
          </p>
          <Link to="/register" className="btn-primary text-lg py-4 px-10 inline-block">
            Get Started Free
          </Link>
        </div>
      </section>

      {/* Footer */}
      <footer className="bg-neural-surface-low py-8">
        <div className="max-w-7xl mx-auto px-6 text-center text-on-surface-variant text-sm">
          <p>AI Resale Intelligence System — Final Year Project</p>
        </div>
      </footer>
    </div>
  )
}
