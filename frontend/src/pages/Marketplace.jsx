import { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import api from '../api/client'
import GlassCard from '../components/GlassCard'
import AIInsightBadge from '../components/AIInsightBadge'
import { HiOutlineMagnifyingGlass } from 'react-icons/hi2'

export default function Marketplace() {
  const [products, setProducts] = useState([])
  const [loading, setLoading] = useState(true)
  const [search, setSearch] = useState('')
  const [category, setCategory] = useState('')

  useEffect(() => {
    fetchProducts()
  }, [category])

  const fetchProducts = async () => {
    setLoading(true)
    try {
      /** Backend GET /api/products returns approved products.
       *  Each Product: { id, brand, model, category, imagePath, suggestedPrice,
       *                  damageScore, qualityRating, status, usageYears, description }
       */
      const res = await api.get('/products')
      let data = res.data || []
      // Client-side filter for search (backend doesn't support query param)
      if (search) {
        const q = search.toLowerCase()
        data = data.filter(
          (p) =>
            p.brand?.toLowerCase().includes(q) ||
            p.model?.toLowerCase().includes(q) ||
            p.category?.toLowerCase().includes(q)
        )
      }
      if (category) {
        data = data.filter((p) => p.category === category)
      }
      setProducts(data)
    } catch {
      setProducts([])
    } finally {
      setLoading(false)
    }
  }

  const handleSearch = (e) => {
    e.preventDefault()
    fetchProducts()
  }

  return (
    <div className="max-w-7xl mx-auto px-6 py-12">
      {/* Header */}
      <div className="mb-12">
        <h1 className="font-display text-4xl font-bold mb-2">Marketplace</h1>
        <p className="text-on-surface-variant">Browse AI-verified products with transparent pricing</p>
      </div>

      {/* Search & Filters */}
      <div className="flex flex-wrap gap-4 mb-8">
        <form onSubmit={handleSearch} className="flex-1 min-w-[300px] relative">
          <HiOutlineMagnifyingGlass className="absolute left-4 top-1/2 -translate-y-1/2 text-on-surface-variant" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search by brand, model..."
            className="input-field pl-11"
          />
        </form>

        <div className="flex gap-2">
          {['', 'MOBILE', 'LAPTOP'].map((cat) => (
            <button
              key={cat}
              onClick={() => setCategory(cat)}
              className={`px-4 py-3 rounded-atelier font-medium text-sm transition-all ${
                category === cat
                  ? 'bg-primary-container text-primary-on-container'
                  : 'bg-neural-surface-highest text-on-surface-variant hover:bg-neural-surface-bright'
              }`}
            >
              {cat || 'All'}
            </button>
          ))}
        </div>
      </div>

      {/* Products Grid */}
      {loading ? (
        <div className="text-center py-20 text-on-surface-variant">Loading products...</div>
      ) : products.length === 0 ? (
        <div className="text-center py-20">
          <p className="text-on-surface-variant text-lg">No products found</p>
          <p className="text-on-surface-variant/60 text-sm mt-2">Check back later or adjust your filters</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {products.map((product) => (
            <Link to={`/product/${product.id}`} key={product.id}>
              <GlassCard hover>
                {/* Image — backend stores single imagePath string */}
                <div className="bg-neural-surface-low rounded-atelier h-48 mb-4 flex items-center justify-center overflow-hidden">
                  {product.imagePath ? (
                    <img
                      src={product.imagePath}
                      alt={`${product.brand} ${product.model}`}
                      className="w-full h-full object-cover rounded-atelier"
                    />
                  ) : (
                    <span className="text-on-surface-variant text-sm">No Image</span>
                  )}
                </div>

                {/* Details */}
                <div className="space-y-3">
                  <div className="flex items-start justify-between">
                    <div>
                      <h3 className="font-display font-semibold text-lg">
                        {product.brand} {product.model}
                      </h3>
                      <p className="text-on-surface-variant text-sm">{product.category}</p>
                    </div>
                    <AIInsightBadge score={product.damageScore ?? 0.2} label="Verified" />
                  </div>

                  {product.suggestedPrice && (
                    <p className="text-primary font-display font-bold text-lg">
                      ₹{Number(product.suggestedPrice).toLocaleString('en-IN')}
                    </p>
                  )}

                  {product.usageYears != null && (
                    <p className="text-on-surface-variant text-sm">
                      {product.usageYears} year{product.usageYears !== 1 ? 's' : ''} used
                    </p>
                  )}

                  {product.qualityRating && (
                    <span className={`text-xs font-medium px-2 py-0.5 rounded-full ${
                      product.qualityRating === 'EXCELLENT' ? 'bg-tertiary/10 text-tertiary' :
                      product.qualityRating === 'GOOD'      ? 'bg-primary/10 text-primary'   :
                      product.qualityRating === 'FAIR'      ? 'bg-yellow-400/10 text-yellow-400' :
                                                              'bg-error/10 text-error'
                    }`}>
                      {product.qualityRating}
                    </span>
                  )}
                </div>
              </GlassCard>
            </Link>
          ))}
        </div>
      )}
    </div>
  )
}
