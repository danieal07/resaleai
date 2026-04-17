import { useState, useEffect } from 'react'
import api from '../api/client'
import GlassCard from '../components/GlassCard'
import toast from 'react-hot-toast'
import {
  HiOutlineCheckCircle, HiOutlineXCircle, HiOutlineSparkles,
  HiOutlineCube, HiOutlineClock
} from 'react-icons/hi2'

export default function AdminPortal() {
  const [stats, setStats] = useState(null)
  const [pending, setPending] = useState([])
  const [loading, setLoading] = useState(true)

  const loadData = async () => {
    try {
      /**
       * Admin API endpoints (via API Gateway → /api/admin):
       *   GET  /admin/stats             → { totalProducts, pendingReview, service }
       *   GET  /admin/products/pending  → List<Map<String,Object>> (brand, model, category, etc.)
       *   PUT  /admin/products/{id}/approve
       *   PUT  /admin/products/{id}/reject  body: { reason }
       */
      const [statsRes, pendingRes] = await Promise.all([
        api.get('/admin/stats'),
        api.get('/admin/products/pending'),
      ])
      setStats(statsRes.data)
      setPending(pendingRes.data || [])
    } catch {
      toast.error('Failed to load admin data')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { loadData() }, [])

  const handleApprove = async (productId) => {
    try {
      await api.put(`/admin/products/${productId}/approve`)
      toast.success('Product approved')
      setPending((prev) => prev.filter((p) => p.id !== productId))
      const statsRes = await api.get('/admin/stats')
      setStats(statsRes.data)
    } catch {
      toast.error('Approve failed')
    }
  }

  const handleReject = async (productId) => {
    try {
      await api.put(`/admin/products/${productId}/reject`, { reason: 'Does not meet marketplace standards' })
      toast.success('Product rejected')
      setPending((prev) => prev.filter((p) => p.id !== productId))
      const statsRes = await api.get('/admin/stats')
      setStats(statsRes.data)
    } catch {
      toast.error('Reject failed')
    }
  }

  if (loading) return <div className="text-center py-20 text-on-surface-variant">Loading admin portal...</div>

  return (
    <div className="max-w-7xl mx-auto px-6 py-12">
      <h1 className="font-display text-4xl font-bold mb-2">Admin Portal</h1>
      <p className="text-on-surface-variant mb-12">Manage listings and platform integrity</p>

      {/* Stats */}
      {stats && (
        <div className="grid grid-cols-2 md:grid-cols-3 gap-6 mb-12">
          <GlassCard>
            <HiOutlineCube className="text-2xl text-primary mb-2" />
            <div className="font-display text-3xl font-bold">{stats.totalProducts ?? 0}</div>
            <div className="text-on-surface-variant text-sm">Total Products</div>
          </GlassCard>
          <GlassCard>
            <HiOutlineClock className="text-2xl text-yellow-400 mb-2" />
            {/* Backend returns 'pendingReview' (not pendingProducts) */}
            <div className="font-display text-3xl font-bold text-yellow-400">{stats.pendingReview ?? 0}</div>
            <div className="text-on-surface-variant text-sm">Pending Review</div>
          </GlassCard>
          <GlassCard>
            <HiOutlineCheckCircle className="text-2xl text-tertiary mb-2" />
            <div className="font-display text-3xl font-bold text-tertiary">
              {(stats.totalProducts ?? 0) - (stats.pendingReview ?? 0)}
            </div>
            <div className="text-on-surface-variant text-sm">Processed</div>
          </GlassCard>
        </div>
      )}

      {/* Pending Reviews */}
      <div className="mb-8">
        <h2 className="font-display text-2xl font-bold mb-6 flex items-center gap-2">
          <HiOutlineClock className="text-yellow-400" />
          Pending Reviews ({pending.length})
        </h2>

        {pending.length === 0 ? (
          <GlassCard>
            <div className="text-center py-8 text-on-surface-variant">
              <HiOutlineCheckCircle className="text-4xl mx-auto mb-3 text-tertiary" />
              <p>All caught up! No pending reviews.</p>
            </div>
          </GlassCard>
        ) : (
          <div className="space-y-4">
            {pending.map((product) => (
              <GlassCard key={product.id}>
                <div className="flex items-center gap-6">
                  {/* Image — backend returns imagePath as string */}
                  <div className="w-24 h-24 rounded-atelier bg-neural-surface-low overflow-hidden flex-shrink-0">
                    {product.imagePath ? (
                      <img src={product.imagePath} alt="" className="w-full h-full object-cover" />
                    ) : (
                      <div className="w-full h-full flex items-center justify-center text-on-surface-variant text-xs">
                        No image
                      </div>
                    )}
                  </div>

                  {/* Info */}
                  <div className="flex-1">
                    <h3 className="font-display font-semibold text-lg">
                      {product.brand} {product.model}
                    </h3>
                    <p className="text-on-surface-variant text-sm">
                      {product.category}
                      {product.usageYears ? ` · ${product.usageYears}y used` : ''}
                    </p>
                    {product.description && (
                      <p className="text-on-surface-variant/70 text-sm mt-1 truncate max-w-md">
                        {product.description}
                      </p>
                    )}
                  </div>

                  {/* Actions */}
                  <div className="flex gap-3 flex-shrink-0">
                    <button
                      onClick={() => handleApprove(product.id)}
                      className="btn-success text-sm py-2 px-5 flex items-center gap-1.5"
                    >
                      <HiOutlineCheckCircle /> Approve
                    </button>
                    <button
                      onClick={() => handleReject(product.id)}
                      className="bg-error-container text-error px-5 py-2 rounded-atelier text-sm font-medium
                                 flex items-center gap-1.5 hover:shadow-[0_0_15px_rgba(255,180,171,0.2)] transition-all"
                    >
                      <HiOutlineXCircle /> Reject
                    </button>
                  </div>
                </div>
              </GlassCard>
            ))}
          </div>
        )}
      </div>

      <div className="mt-8">
        <HiOutlineSparkles className="inline text-primary mr-2" />
        <span className="text-on-surface-variant text-sm">
          Products are automatically analyzed by AI before appearing here.
        </span>
      </div>
    </div>
  )
}
