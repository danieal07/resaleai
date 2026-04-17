import { useState, useEffect } from 'react'
import { useParams } from 'react-router-dom'
import api from '../api/client'
import GlassCard from '../components/GlassCard'
import { HiOutlineSparkles, HiOutlineArrowTrendingUp, HiOutlineArrowTrendingDown } from 'react-icons/hi2'
import { formatINR } from '../utils/currency'

export default function ProductDetail() {
  const { id } = useParams()
  const [product, setProduct] = useState(null)
  const [pricing, setPricing] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const fetchData = async () => {
      try {
        /**
         * Backend GET /api/products/{id} returns a plain Product object:
         *   { id, brand, model, category, imagePath, suggestedPrice,
         *     damageScore, qualityRating, status, usageYears, description, sellerId }
         *
         * Pricing is fetched separately from GET /api/pricing/{id}/latest
         *   { id, productId, predictedPrice, damageScore, qualityRating,
         *     confidenceScore, marketTrend, mlProvider, createdAt }
         */
        const [productRes, pricingRes] = await Promise.allSettled([
          api.get(`/products/${id}`),
          api.get(`/pricing/${id}/latest`),
        ])

        if (productRes.status === 'fulfilled') setProduct(productRes.value.data)
        if (pricingRes.status === 'fulfilled') setPricing(pricingRes.value.data)
      } catch {
        // handled via allSettled
      } finally {
        setLoading(false)
      }
    }
    fetchData()
  }, [id])

  if (loading) return <div className="text-center py-20 text-on-surface-variant">Loading...</div>
  if (!product) return <div className="text-center py-20 text-on-surface-variant">Product not found</div>

  return (
    <div className="max-w-6xl mx-auto px-6 py-12">
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* Left: Image & Details */}
        <div className="lg:col-span-2 space-y-6">
          {/* Main Image */}
          <div className="bg-neural-surface-highest rounded-atelier-lg overflow-hidden">
            {product.imagePath ? (
              <img
                src={product.imagePath}
                alt={`${product.brand} ${product.model}`}
                className="w-full h-96 object-cover"
              />
            ) : (
              <div className="h-96 flex items-center justify-center text-on-surface-variant">
                No Image Available
              </div>
            )}
          </div>

          {/* Product Info */}
          <GlassCard>
            <h1 className="font-display text-3xl font-bold mb-1">
              {product.brand} {product.model}
            </h1>
            <p className="text-on-surface-variant text-sm mb-4">{product.category}</p>

            <div className="grid grid-cols-2 gap-4 text-sm">
              <div><span className="text-on-surface-variant">Brand:</span><span className="ml-2">{product.brand}</span></div>
              <div><span className="text-on-surface-variant">Category:</span><span className="ml-2">{product.category}</span></div>
              {product.usageYears != null && (
                <div><span className="text-on-surface-variant">Usage:</span><span className="ml-2">{product.usageYears} years</span></div>
              )}
              {product.condition && (
                <div><span className="text-on-surface-variant">Condition:</span><span className="ml-2">{product.condition}</span></div>
              )}
            </div>

            {product.description && (
              <p className="mt-4 text-on-surface-variant leading-relaxed">{product.description}</p>
            )}
          </GlassCard>
        </div>

        {/* Right: AI Insight Rail */}
        <div className="space-y-6">
          {pricing ? (
            <>
              {/* Price Card */}
              <div className="bg-neural-surface-highest rounded-atelier-lg p-6 ai-glow">
                <div className="flex items-center gap-2 mb-4">
                  <HiOutlineSparkles className="text-primary" />
                  <span className="font-display font-semibold">AI Price Prediction</span>
                </div>

                <div className="text-center py-4">
                  <div className="font-display text-4xl font-bold text-primary">
                    {/* pricing.predictedPrice is a single value from the backend */}
                    {formatINR(pricing.predictedPrice)}
                  </div>
                  <div className="text-on-surface-variant text-sm mt-2">Estimated resale value</div>
                </div>

                <div className="grid grid-cols-2 gap-3 mt-4">
                  {pricing.confidenceScore != null && (
                    <div className="bg-neural-surface-container rounded-atelier p-3 text-center">
                      <div className="font-display text-xl font-bold text-on-surface">
                        {Math.round(pricing.confidenceScore * 100)}%
                      </div>
                      <div className="text-xs text-on-surface-variant">Confidence</div>
                    </div>
                  )}
                  {pricing.marketTrend && (
                    <div className="bg-neural-surface-container rounded-atelier p-3 text-center">
                      <div className="flex items-center justify-center gap-1">
                        {pricing.marketTrend === 'UP' ? (
                          <HiOutlineArrowTrendingUp className="text-tertiary" />
                        ) : pricing.marketTrend === 'DOWN' ? (
                          <HiOutlineArrowTrendingDown className="text-error" />
                        ) : null}
                        <span className="font-display text-xl font-bold text-on-surface">
                          {pricing.marketTrend}
                        </span>
                      </div>
                      <div className="text-xs text-on-surface-variant">Market Trend</div>
                    </div>
                  )}
                </div>
              </div>

              {/* Condition Card */}
              {(pricing.damageScore != null || pricing.qualityRating) && (
                <GlassCard>
                  <div className="flex items-center gap-2 mb-4">
                    <HiOutlineSparkles className="text-tertiary" />
                    <span className="font-display font-semibold">Condition Analysis</span>
                  </div>

                  <div className="space-y-4">
                    {pricing.damageScore != null && (
                      <div>
                        <div className="flex justify-between text-sm mb-1">
                          <span className="text-on-surface-variant">Damage Score</span>
                          <span>{pricing.damageScore.toFixed(2)}</span>
                        </div>
                        <div className="h-2 bg-neural-surface-container rounded-full overflow-hidden">
                          <div
                            className="h-full rounded-full transition-all"
                            style={{
                              width: `${pricing.damageScore * 100}%`,
                              background: pricing.damageScore < 0.3 ? '#4edea3'
                                        : pricing.damageScore < 0.6 ? '#f59e0b'
                                        : '#ffb4ab',
                            }}
                          />
                        </div>
                      </div>
                    )}

                    {pricing.qualityRating && (
                      <div className="flex items-center justify-between">
                        <span className="text-on-surface-variant text-sm">Quality Rating</span>
                        <span className={`font-display font-semibold ${
                          pricing.qualityRating === 'EXCELLENT' ? 'text-tertiary' :
                          pricing.qualityRating === 'GOOD'      ? 'text-primary'  :
                          pricing.qualityRating === 'FAIR'      ? 'text-yellow-400' : 'text-error'
                        }`}>
                          {pricing.qualityRating}
                        </span>
                      </div>
                    )}
                  </div>
                </GlassCard>
              )}
            </>
          ) : (
            <GlassCard>
              <div className="text-center py-8 text-on-surface-variant">
                <HiOutlineSparkles className="text-3xl mx-auto mb-3 text-outline" />
                <p>AI analysis pending</p>
                <p className="text-sm mt-2 opacity-60">Analysis will appear here once processed</p>
              </div>
            </GlassCard>
          )}

          {/* Product suggested price from product-service */}
          {product.suggestedPrice && !pricing && (
            <GlassCard>
              <div className="text-on-surface-variant text-sm mb-1">Suggested Price</div>
              <div className="font-display text-2xl font-bold text-primary">
                ₹{Number(product.suggestedPrice).toLocaleString('en-IN')}
              </div>
            </GlassCard>
          )}
        </div>
      </div>
    </div>
  )
}
