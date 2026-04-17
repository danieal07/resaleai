import { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import api from '../api/client'
import { useAuth } from '../hooks/useAuth'
import GlassCard from '../components/GlassCard'
import toast from 'react-hot-toast'
import { HiOutlineSparkles, HiOutlinePlus, HiOutlineClock, HiOutlineCheckCircle, HiOutlineXCircle } from 'react-icons/hi2'

const statusConfig = {
  PENDING:  { icon: HiOutlineClock,         color: 'text-yellow-400', bg: 'bg-yellow-400/10', label: 'Pending Review' },
  APPROVED: { icon: HiOutlineCheckCircle,   color: 'text-tertiary',   bg: 'bg-tertiary/10',   label: 'Approved'       },
  REJECTED: { icon: HiOutlineXCircle,       color: 'text-error',      bg: 'bg-error/10',      label: 'Rejected'       },
}

export default function SellerDashboard() {
  const { user } = useAuth()
  const [products, setProducts] = useState([])
  const [loading, setLoading] = useState(true)

  const loadProducts = () =>
    api.get('/products/my')                   // ✅ correct endpoint (was /my-listings)
      .then((res) => setProducts(res.data))
      .catch(() => toast.error('Failed to load products'))
      .finally(() => setLoading(false))

  useEffect(() => { loadProducts() }, [])

  const triggerAnalysis = async (product) => {
    try {
      toast.loading('AI is analyzing your product...', { id: 'analyze' })
      // Backend: POST /api/pricing/{productId}/analyze with JSON body
      await api.post(`/pricing/${product.id}/analyze`, {
        brand:         product.brand,
        category:      product.category?.toLowerCase() || 'mobile',
        usageYears:    product.usageYears ?? 0,
        damageScore:   product.damageScore ?? 0.5,
        qualityRating: product.qualityRating || 'FAIR',
      })
      toast.success('Analysis complete!', { id: 'analyze' })
      await loadProducts()
    } catch {
      toast.error('Analysis failed', { id: 'analyze' })
    }
  }

  /** Backend Product fields: id, brand, model, category, imagePath (string), status, usageYears */
  const productLabel = (p) => `${p.brand} ${p.model}`

  return (
    <div className="max-w-7xl mx-auto px-6 py-12">
      {/* Header */}
      <div className="flex items-center justify-between mb-12">
        <div>
          <h1 className="font-display text-4xl font-bold mb-2">Seller Dashboard</h1>
          <p className="text-on-surface-variant">Welcome, {user?.fullName || user?.name}. Manage your listings.</p>
        </div>
        <Link to="/seller/upload" className="btn-primary flex items-center gap-2">
          <HiOutlinePlus className="text-lg" />
          Upload Product
        </Link>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-12">
        <GlassCard>
          <div className="text-on-surface-variant text-sm mb-1">Total Listings</div>
          <div className="font-display text-3xl font-bold">{products.length}</div>
        </GlassCard>
        <GlassCard>
          <div className="text-on-surface-variant text-sm mb-1">Approved</div>
          <div className="font-display text-3xl font-bold text-tertiary">
            {products.filter(p => p.status === 'APPROVED').length}
          </div>
        </GlassCard>
        <GlassCard>
          <div className="text-on-surface-variant text-sm mb-1">Pending Review</div>
          <div className="font-display text-3xl font-bold text-yellow-400">
            {products.filter(p => p.status === 'PENDING').length}
          </div>
        </GlassCard>
      </div>

      {/* Products List */}
      {loading ? (
        <div className="text-center py-12 text-on-surface-variant">Loading your products...</div>
      ) : products.length === 0 ? (
        <div className="text-center py-16">
          <HiOutlineSparkles className="text-5xl text-outline mx-auto mb-4" />
          <p className="text-on-surface-variant text-lg mb-4">No products yet</p>
          <Link to="/seller/upload" className="btn-primary inline-flex items-center gap-2">
            <HiOutlinePlus /> Upload Your First Product
          </Link>
        </div>
      ) : (
        <div className="space-y-4">
          {products.map((product) => {
            const status = statusConfig[product.status] || statusConfig.PENDING

            return (
              <GlassCard key={product.id} hover>
                <div className="flex items-center gap-6">
                  {/* Image — backend stores single imagePath string */}
                  <div className="w-20 h-20 rounded-atelier bg-neural-surface-low overflow-hidden flex-shrink-0">
                    {product.imagePath ? (
                      <img src={product.imagePath} alt="" className="w-full h-full object-cover" />
                    ) : (
                      <div className="w-full h-full flex items-center justify-center text-on-surface-variant text-xs">
                        No img
                      </div>
                    )}
                  </div>

                  {/* Info */}
                  <div className="flex-1 min-w-0">
                    <h3 className="font-display font-semibold text-lg truncate">{productLabel(product)}</h3>
                    <p className="text-on-surface-variant text-sm">{product.brand} · {product.category}</p>
                    {product.suggestedPrice && (
                      <p className="text-primary text-sm font-medium mt-0.5">
                        ₹{Number(product.suggestedPrice).toLocaleString('en-IN')}
                      </p>
                    )}
                  </div>

                  {/* Status badge */}
                  <div className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full ${status.bg}`}>
                    <status.icon className={`text-sm ${status.color}`} />
                    <span className={`text-xs font-medium ${status.color}`}>{status.label}</span>
                  </div>

                  {/* Actions */}
                  <div className="flex gap-2">
                    <Link to={`/product/${product.id}`} className="btn-secondary text-sm py-2 px-4">
                      View
                    </Link>
                    <button
                      onClick={() => triggerAnalysis(product)}
                      className="btn-primary text-sm py-2 px-4 flex items-center gap-1"
                    >
                      <HiOutlineSparkles className="text-sm" /> Analyze
                    </button>
                  </div>
                </div>
              </GlassCard>
            )
          })}
        </div>
      )}
    </div>
  )
}
