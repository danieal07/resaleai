import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import api from '../api/client'
import toast from 'react-hot-toast'
import GlassCard from '../components/GlassCard'
import { HiOutlineCloudArrowUp, HiOutlineXMark } from 'react-icons/hi2'

/**
 * SellerUpload — sends multipart/form-data to POST /api/products
 *
 * Backend ProductController expects:
 *   @RequestParam brand, model, category, usageYears, condition, description, image (single file)
 *
 * The backend only accepts a single image per product. Multiple images
 * are shown in the UI for selection, but only the first is uploaded.
 */
export default function SellerUpload() {
  const navigate = useNavigate()
  const [loading, setLoading] = useState(false)
  const [preview, setPreview] = useState(null)
  const [file, setFile] = useState(null)
  const [form, setForm] = useState({
    brand: '',
    model: '',
    category: 'MOBILE',
    usageYears: '',
    condition: 'GOOD',
    description: '',
  })

  const update = (field) => (e) => setForm({ ...form, [field]: e.target.value })

  const handleFile = (e) => {
    const f = e.target.files[0]
    if (!f) return
    setFile(f)
    const reader = new FileReader()
    reader.onload = (ev) => setPreview(ev.target.result)
    reader.readAsDataURL(f)
  }

  const removeImage = () => {
    setFile(null)
    setPreview(null)
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    if (!form.brand || !form.model) {
      toast.error('Brand and model are required')
      return
    }
    if (!file) {
      toast.error('Please upload an image of the product')
      return
    }

    setLoading(true)
    try {
      const formData = new FormData()
      formData.append('brand', form.brand)
      formData.append('model', form.model)
      formData.append('category', form.category)
      if (form.usageYears) formData.append('usageYears', form.usageYears)
      formData.append('condition', form.condition)
      if (form.description) formData.append('description', form.description)
      formData.append('image', file)           // ✅ singular 'image' — matches backend @RequestParam

      await api.post('/products', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      })

      toast.success('Product uploaded! AI analysis will begin shortly.')
      navigate('/seller/dashboard')
    } catch (err) {
      toast.error(err.response?.data?.message || err.response?.data?.error || 'Upload failed')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="max-w-3xl mx-auto px-6 py-12">
      <h1 className="font-display text-4xl font-bold mb-2">Upload Product</h1>
      <p className="text-on-surface-variant mb-8">Add your device for AI-powered price analysis</p>

      <form onSubmit={handleSubmit} className="space-y-6">
        {/* Image Upload */}
        <GlassCard>
          <h2 className="font-display font-semibold text-lg mb-4">Product Image</h2>
          <div className="flex flex-wrap gap-4">
            {preview ? (
              <div className="relative w-40 h-40 rounded-atelier overflow-hidden bg-neural-surface-low">
                <img src={preview} alt="Preview" className="w-full h-full object-cover" />
                <button
                  type="button"
                  onClick={removeImage}
                  className="absolute top-1 right-1 w-6 h-6 rounded-full bg-neural-bg/80 flex items-center justify-center
                             text-on-surface hover:bg-error/20 transition-colors"
                >
                  <HiOutlineXMark className="text-sm" />
                </button>
              </div>
            ) : (
              <label className="w-40 h-40 rounded-atelier border-2 border-dashed border-outline-variant/30
                                flex flex-col items-center justify-center cursor-pointer
                                hover:border-primary/40 hover:bg-primary/5 transition-all">
                <HiOutlineCloudArrowUp className="text-3xl text-on-surface-variant mb-2" />
                <span className="text-xs text-on-surface-variant">Click to upload</span>
                <span className="text-xs text-on-surface-variant/60 mt-0.5">JPEG, PNG, WEBP</span>
                <input type="file" accept="image/*" onChange={handleFile} className="hidden" required />
              </label>
            )}
          </div>
          <p className="text-xs text-on-surface-variant/60 mt-3">
            Upload a clear photo of your device. Our AI will use this to evaluate condition and damage.
          </p>
        </GlassCard>

        {/* Product Details */}
        <GlassCard>
          <h2 className="font-display font-semibold text-lg mb-4">Product Details</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-sm text-on-surface-variant mb-1">Brand *</label>
              <input
                value={form.brand}
                onChange={update('brand')}
                className="input-field"
                placeholder="Apple, Samsung, Dell..."
                required
              />
            </div>
            <div>
              <label className="block text-sm text-on-surface-variant mb-1">Model *</label>
              <input
                value={form.model}
                onChange={update('model')}
                className="input-field"
                placeholder="iPhone 15 Pro, Galaxy S24..."
                required
              />
            </div>
            <div>
              <label className="block text-sm text-on-surface-variant mb-1">Category *</label>
              <select value={form.category} onChange={update('category')} className="input-field">
                <option value="MOBILE">Mobile Phone</option>
                <option value="LAPTOP">Laptop</option>
              </select>
            </div>
            <div>
              <label className="block text-sm text-on-surface-variant mb-1">Usage (years)</label>
              <input
                type="number"
                step="0.5"
                min="0"
                max="20"
                value={form.usageYears}
                onChange={update('usageYears')}
                className="input-field"
                placeholder="2"
              />
            </div>
            <div className="md:col-span-2">
              <label className="block text-sm text-on-surface-variant mb-1">Condition</label>
              <select value={form.condition} onChange={update('condition')} className="input-field">
                <option value="EXCELLENT">Excellent — like new, no scratches</option>
                <option value="GOOD">Good — minor wear, fully functional</option>
                <option value="FAIR">Fair — visible wear, works fine</option>
                <option value="POOR">Poor — heavy wear or minor issues</option>
              </select>
            </div>
          </div>

          <div className="mt-4">
            <label className="block text-sm text-on-surface-variant mb-1">Description</label>
            <textarea
              value={form.description}
              onChange={update('description')}
              className="input-field h-28 resize-none"
              placeholder="Describe your device — accessories included, repair history, any known issues..."
            />
          </div>
        </GlassCard>

        <button
          type="submit"
          disabled={loading}
          className="btn-primary w-full disabled:opacity-50 text-lg py-4"
        >
          {loading ? 'Uploading & analysing...' : 'Upload Product'}
        </button>
      </form>
    </div>
  )
}
