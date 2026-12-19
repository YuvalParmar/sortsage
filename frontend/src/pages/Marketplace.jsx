import { useState, useRef } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { apiClient } from '../api/client'
import { Icons } from '../Icons'

// Material configuration with badges matching existing COLORS
const MATERIAL_CONFIG = {
  plastic_1: { label: 'PET', category: 'plastic', color: 'pet', bgColor: 'bg-pet/10', textColor: 'text-pet', borderColor: 'border-pet/20' },
  plastic_2: { label: 'HDPE', category: 'plastic', color: 'pet', bgColor: 'bg-pet/10', textColor: 'text-pet', borderColor: 'border-pet/20' },
  plastic_5: { label: 'PP', category: 'plastic', color: 'pet', bgColor: 'bg-pet/10', textColor: 'text-pet', borderColor: 'border-pet/20' },
  plastic_7: { label: 'Other', category: 'plastic', color: 'pet', bgColor: 'bg-pet/10', textColor: 'text-pet', borderColor: 'border-pet/20' },
  metal_aluminum: { label: 'Aluminum', category: 'metal', color: 'steel', bgColor: 'bg-steel/10', textColor: 'text-steel', borderColor: 'border-steel/20' },
  metal_steel: { label: 'Steel', category: 'metal', color: 'steel', bgColor: 'bg-steel/10', textColor: 'text-steel', borderColor: 'border-steel/20' },
  organic: { label: 'Organic', category: 'organic', color: 'soil', bgColor: 'bg-soil/10', textColor: 'text-soil', borderColor: 'border-soil/20' },
  paper: { label: 'Paper', category: 'paper', color: 'paper', bgColor: 'bg-paper/10', textColor: 'text-paper', borderColor: 'border-paper/20' },
  glass: { label: 'Glass', category: 'glass', color: 'pet', bgColor: 'bg-pet/10', textColor: 'text-pet', borderColor: 'border-pet/20' },
}

const CITIES = [
  { value: 'san_francisco', label: 'San Francisco' },
  { value: 'new_york', label: 'New York' },
  { value: 'seattle', label: 'Seattle' },
]

const MATERIAL_OPTIONS = [
  { value: 'plastic_1', label: 'PET (plastic 1)' },
  { value: 'plastic_2', label: 'HDPE (plastic 2)' },
  { value: 'plastic_5', label: 'PP (plastic 5)' },
  { value: 'plastic_7', label: 'Other plastic (7)' },
  { value: 'metal_aluminum', label: 'Aluminum' },
  { value: 'metal_steel', label: 'Steel' },
  { value: 'organic', label: 'Organic' },
  { value: 'paper', label: 'Paper' },
  { value: 'glass', label: 'Glass' },
]

const EMPTY_FORM = {
  material_type: '',
  quantity_kg: '',
  price_per_kg: '',
  location_city: '',
  description: '',
  images: [],
}

export default function Marketplace({ onBack }) {
  const queryClient = useQueryClient()
  const [showCreateForm, setShowCreateForm] = useState(false)
  const [createFormData, setCreateFormData] = useState(EMPTY_FORM)

  // Filter states
  const [materialFilter, setMaterialFilter] = useState('')
  const [cityFilter, setCityFilter] = useState('')
  const [priceRange, setPriceRange] = useState({ min: '', max: '' })

  const fileInputRef = useRef(null)

  // Fetch listings with React Query (cached, auto-refetch on filter change)
  const { data: listings = [], isLoading: loading, error } = useQuery({
    queryKey: ['marketplace-listings', materialFilter, cityFilter, priceRange.min, priceRange.max],
    queryFn: () =>
      apiClient.marketplaceListings({
        ...(materialFilter && { material_type: materialFilter }),
        ...(cityFilter && { city: cityFilter }),
        ...(priceRange.min !== '' && { min_price: parseFloat(priceRange.min) }),
        ...(priceRange.max !== '' && { max_price: parseFloat(priceRange.max) }),
      }),
    staleTime: 30_000,
  })

  // Create listing mutation
  const createListingMutation = useMutation({
    mutationFn: (data) => apiClient.marketplaceCreateListing(data),
    onSuccess: () => {
      // Invalidate cached listings so the new listing appears
      queryClient.invalidateQueries({ queryKey: ['marketplace-listings'] })
      setShowCreateForm(false)
      setCreateFormData(EMPTY_FORM)
    },
  })

  // Create order mutation
  const createOrderMutation = useMutation({
    mutationFn: ({ listingId, quantityKg }) =>
      apiClient.marketplaceCreateOrder({ listing_id: listingId, quantity_kg: quantityKg }),
    onSuccess: (order) => {
      // Refresh listings (quantities changed) and show confirmation
      queryClient.invalidateQueries({ queryKey: ['marketplace-listings'] })
      window.alert(
        `Order created! Total: $${order.total_price.toFixed(2)} (10% platform fee: $${order.platform_fee.toFixed(2)}). Seller earns: $${order.seller_earnings.toFixed(2)}`
      )
    },
    onError: (err) => {
      window.alert(err.message || 'Failed to create order')
    },
  })

  const handleCreateListing = (e) => {
    e.preventDefault()
    if (!createFormData.material_type || !createFormData.quantity_kg || !createFormData.price_per_kg) {
      return
    }
    createListingMutation.mutate({
      material_type: createFormData.material_type,
      quantity_kg: parseFloat(createFormData.quantity_kg),
      price_per_kg: parseFloat(createFormData.price_per_kg),
      location_city: createFormData.location_city || null,
      description: createFormData.description || null,
      images: createFormData.images,
    })
  }

  const handleCreateOrder = (listing) => {
    const quantityKg = Math.min(5, parseFloat(listing.quantity_kg))
    createOrderMutation.mutate({ listingId: listing.id, quantityKg })
  }

  // Handle camera capture / file selection for listing images
  const handleImageCapture = (e) => {
    const file = e.target.files?.[0]
    if (!file) return
    // Create a local object URL as a preview placeholder.
    // In production this would upload to Supabase Storage and store the public URL.
    const objectUrl = URL.createObjectURL(file)
    setCreateFormData((prev) => ({ ...prev, images: [...prev.images, objectUrl] }))
    // Reset input so the same file can be picked again
    e.target.value = ''
  }

  const removeImage = (index) => {
    setCreateFormData((prev) => {
      const next = [...prev.images]
      next.splice(index, 1)
      return { ...prev, images: next }
    })
  }

  // Get material config (exact match first, then category prefix match)
  const getMaterialConfig = (materialType) => {
    if (MATERIAL_CONFIG[materialType]) return MATERIAL_CONFIG[materialType]
    const prefix = materialType?.split('_')[0]
    const key = Object.keys(MATERIAL_CONFIG).find((k) => k === prefix)
    if (key) return MATERIAL_CONFIG[key]
    return { label: materialType || 'Unknown', category: 'other', color: 'gray', bgColor: 'bg-gray-100', textColor: 'text-gray-600', borderColor: 'border-gray-200' }
  }

  const formatPrice = (price) => `$${parseFloat(price).toFixed(2)}/kg`

  const badgeBg = (color) =>
    color === 'pet' ? 'bg-pet/10' : color === 'steel' ? 'bg-steel/10' : color === 'soil' ? 'bg-soil/10' : color === 'paper' ? 'bg-paper/10' : 'bg-gray-100'

  return (
    <div className="min-h-screen bg-background">
      {/* Header */}
      <header className="bg-surface border-b border-border sticky top-0 z-10">
        <div className="max-w-4xl mx-auto px-4 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              {onBack && (
                <button
                  onClick={onBack}
                  className="p-2 rounded-md hover:bg-forest-pale text-forest focus:outline-none focus:ring-2 focus:ring-forest"
                  aria-label="Back to main app"
                >
                  <Icons.x className="w-5 h-5" />
                </button>
              )}
              <h1 className="font-display text-2xl font-bold text-text-primary">Marketplace</h1>
            </div>
            <button
              onClick={() => setShowCreateForm(true)}
              className="px-4 py-2 bg-forest text-white rounded-md text-sm font-medium hover:bg-forest-light focus:outline-none focus:ring-2 focus:ring-forest focus:ring-offset-2 transition-colors flex items-center gap-2"
            >
              <Icons.upload className="w-4 h-4" />
              Create Listing
            </button>
          </div>
        </div>
      </header>

      {/* Filters */}
      <section className="bg-surface border-b border-border">
        <div className="max-w-4xl mx-auto px-4 py-4">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {/* Material Filter */}
            <div>
              <label className="text-xs text-text-secondary mb-1 block" htmlFor="filter-material">Material Type</label>
              <select
                id="filter-material"
                value={materialFilter}
                onChange={(e) => setMaterialFilter(e.target.value)}
                className="w-full px-3 py-2 border border-border rounded-md bg-surface text-text-primary text-sm focus:outline-none focus:ring-2 focus:ring-forest"
              >
                <option value="">All Materials</option>
                {MATERIAL_OPTIONS.map((opt) => (
                  <option key={opt.value} value={opt.value}>{opt.label}</option>
                ))}
              </select>
            </div>

            {/* City Filter */}
            <div>
              <label className="text-xs text-text-secondary mb-1 block" htmlFor="filter-city">City</label>
              <select
                id="filter-city"
                value={cityFilter}
                onChange={(e) => setCityFilter(e.target.value)}
                className="w-full px-3 py-2 border border-border rounded-md bg-surface text-text-primary text-sm focus:outline-none focus:ring-2 focus:ring-forest"
              >
                <option value="">All Cities</option>
                {CITIES.map((c) => (
                  <option key={c.value} value={c.value}>{c.label}</option>
                ))}
              </select>
            </div>

            {/* Price Range */}
            <div>
              <label className="text-xs text-text-secondary mb-1 block">Price Range ($/kg)</label>
              <div className="flex gap-2">
                <input
                  type="number"
                  placeholder="Min"
                  min="0"
                  value={priceRange.min}
                  onChange={(e) => setPriceRange({ ...priceRange, min: e.target.value })}
                  className="flex-1 px-3 py-2 border border-border rounded-md bg-surface text-text-primary text-sm focus:outline-none focus:ring-2 focus:ring-forest"
                  aria-label="Minimum price per kg"
                />
                <input
                  type="number"
                  placeholder="Max"
                  min="0"
                  value={priceRange.max}
                  onChange={(e) => setPriceRange({ ...priceRange, max: e.target.value })}
                  className="flex-1 px-3 py-2 border border-border rounded-md bg-surface text-text-primary text-sm focus:outline-none focus:ring-2 focus:ring-forest"
                  aria-label="Maximum price per kg"
                />
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Listings Grid */}
      <main className="max-w-4xl mx-auto px-4 py-6">
        {loading ? (
          <div className="grid gap-4 md:grid-cols-2" role="status" aria-label="Loading listings">
            {[...Array(6)].map((_, i) => (
              <div key={i} className="bg-surface rounded-lg border border-border p-4 animate-pulse">
                <div className="h-4 bg-gray-200 rounded mb-2"></div>
                <div className="h-3 bg-gray-200 rounded mb-3"></div>
                <div className="h-3 bg-gray-200 rounded w-1/3"></div>
              </div>
            ))}
          </div>
        ) : error ? (
          <div className="bg-surface rounded-lg border border-error/20 bg-error/5 p-4 text-center" role="alert">
            <p className="text-error">{error.message || 'Failed to load listings'}</p>
          </div>
        ) : listings.length === 0 ? (
          <div className="text-center py-12">
            <div className="w-16 h-16 mx-auto mb-4 rounded-full bg-forest-pale flex items-center justify-center">
              <Icons.search className="w-8 h-8 text-forest" />
            </div>
            <h3 className="font-display text-xl font-medium text-text-primary mb-2">No listings found</h3>
            <p className="text-text-secondary mb-4">
              {materialFilter || cityFilter || priceRange.min || priceRange.max ? 'Try adjusting your filters' : 'Be the first to create a listing!'}
            </p>
            <button
              onClick={() => setShowCreateForm(true)}
              className="px-4 py-2 bg-forest text-white rounded-md text-sm font-medium hover:bg-forest-light focus:outline-none focus:ring-2 focus:ring-forest"
            >
              Create Listing
            </button>
          </div>
        ) : (
          <div className="grid gap-4 md:grid-cols-2">
            {listings.map((listing) => {
              const config = getMaterialConfig(listing.material_type)
              return (
                <div key={listing.id} className="bg-surface rounded-lg border border-border p-4 hover:shadow-md transition-shadow">
                  {listing.images && listing.images.length > 0 && (
                    <img
                      src={listing.images[0]}
                      alt={config.label}
                      className="w-full h-32 object-cover rounded-md mb-3"
                    />
                  )}
                  <div className="flex items-start justify-between mb-3">
                    <div className="flex items-start gap-3">
                      <div className={`w-10 h-10 rounded-lg flex items-center justify-center ${config.bgColor}`}>
                        <Icons.bottle className={config.textColor} aria-hidden="true" />
                      </div>
                      <div>
                        <h3 className="font-display text-lg font-medium text-text-primary">{config.label}</h3>
                        <p className="text-sm text-text-secondary">
                          {parseFloat(listing.quantity_kg).toFixed(1)} kg @ {formatPrice(listing.price_per_kg)}
                        </p>
                      </div>
                    </div>
                    <span className={`inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium border ${config.borderColor} ${badgeBg(config.color)} ${config.textColor}`}>
                      {config.label}
                    </span>
                  </div>

                  {listing.location_city && (
                    <div className="flex items-center gap-2 text-sm text-text-secondary mb-3">
                      <Icons.location className="w-4 h-4" />
                      {listing.location_city.replace('_', ' ').replace(/\b\w/g, (l) => l.toUpperCase())}
                    </div>
                  )}

                  {listing.description && (
                    <p className="text-sm text-text-secondary mb-3 line-clamp-2">{listing.description}</p>
                  )}

                  <div className="flex items-center justify-between pt-3 border-t border-border">
                    <div className="text-xs text-text-secondary">
                      Listed {new Date(listing.created_at).toLocaleDateString()}
                    </div>
                    <button
                      onClick={() => handleCreateOrder(listing)}
                      disabled={createOrderMutation.isPending}
                      className="px-3 py-1.5 bg-forest text-white text-xs rounded-md font-medium hover:bg-forest-light focus:outline-none focus:ring-2 focus:ring-forest focus:ring-offset-2 disabled:opacity-50 transition-colors"
                    >
                      {createOrderMutation.isPending ? 'Ordering...' : 'Buy Now'}
                    </button>
                  </div>
                </div>
              )
            })}
          </div>
        )}
      </main>

      {/* Create Listing Modal */}
      {showCreateForm && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4" role="dialog" aria-modal="true" aria-labelledby="create-listing-title">
          <div className="bg-surface rounded-lg border border-border w-full max-w-md mx-auto max-h-[90vh] overflow-y-auto">
            <div className="p-5 border-b border-border flex items-center justify-between sticky top-0 bg-surface">
              <h2 id="create-listing-title" className="font-display text-xl font-medium text-text-primary">
                Create New Listing
              </h2>
              <button
                type="button"
                onClick={() => setShowCreateForm(false)}
                className="p-1 rounded-md hover:bg-gray-100 text-text-secondary focus:outline-none focus:ring-2 focus:ring-forest"
                aria-label="Close form"
              >
                <Icons.x className="w-5 h-5" />
              </button>
            </div>
            <form onSubmit={handleCreateListing} className="p-5 space-y-4">
              {/* Camera capture / image upload */}
              <div>
                <label className="text-xs text-text-secondary mb-1 block">Photos</label>
                <input
                  ref={fileInputRef}
                  type="file"
                  accept="image/*"
                  capture="environment"
                  onChange={handleImageCapture}
                  className="hidden"
                  aria-label="Capture or select photo of items"
                />
                <div className="flex flex-wrap gap-2 mb-2">
                  {createFormData.images.map((img, i) => (
                    <div key={i} className="relative">
                      <img src={img} alt={`Listing photo ${i + 1}`} className="w-16 h-16 object-cover rounded-md border border-border" />
                      <button
                        type="button"
                        onClick={() => removeImage(i)}
                        className="absolute -top-1.5 -right-1.5 w-5 h-5 bg-error text-white rounded-full flex items-center justify-center focus:outline-none focus:ring-2 focus:ring-error"
                        aria-label={`Remove photo ${i + 1}`}
                      >
                        <Icons.x className="w-3 h-3" />
                      </button>
                    </div>
                  ))}
                </div>
                <button
                  type="button"
                  onClick={() => fileInputRef.current?.click()}
                  className="w-full px-3 py-2 border border-dashed border-border rounded-md text-text-secondary hover:border-forest/50 hover:bg-forest-pale/50 transition-colors flex items-center justify-center gap-2 text-sm"
                >
                  <Icons.camera className="w-4 h-4" />
                  Take photo or select image
                </button>
              </div>

              <div>
                <label className="text-xs text-text-secondary mb-1 block" htmlFor="material-type">Material Type</label>
                <select
                  id="material-type"
                  value={createFormData.material_type}
                  onChange={(e) => setCreateFormData({ ...createFormData, material_type: e.target.value })}
                  className="w-full px-3 py-2 border border-border rounded-md bg-surface text-text-primary text-sm focus:outline-none focus:ring-2 focus:ring-forest"
                  required
                >
                  <option value="">Select material</option>
                  {MATERIAL_OPTIONS.map((opt) => (
                    <option key={opt.value} value={opt.value}>{opt.label}</option>
                  ))}
                </select>
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="text-xs text-text-secondary mb-1 block" htmlFor="quantity">Quantity (kg)</label>
                  <input
                    id="quantity"
                    type="number"
                    step="0.01"
                    min="0.01"
                    value={createFormData.quantity_kg}
                    onChange={(e) => setCreateFormData({ ...createFormData, quantity_kg: e.target.value })}
                    className="w-full px-3 py-2 border border-border rounded-md bg-surface text-text-primary text-sm focus:outline-none focus:ring-2 focus:ring-forest"
                    placeholder="0.00"
                    required
                  />
                </div>
                <div>
                  <label className="text-xs text-text-secondary mb-1 block" htmlFor="price">Price/kg ($)</label>
                  <input
                    id="price"
                    type="number"
                    step="0.01"
                    min="0"
                    value={createFormData.price_per_kg}
                    onChange={(e) => setCreateFormData({ ...createFormData, price_per_kg: e.target.value })}
                    className="w-full px-3 py-2 border border-border rounded-md bg-surface text-text-primary text-sm focus:outline-none focus:ring-2 focus:ring-forest"
                    placeholder="0.00"
                    required
                  />
                </div>
              </div>

              <div>
                <label className="text-xs text-text-secondary mb-1 block" htmlFor="location-city">City</label>
                <select
                  id="location-city"
                  value={createFormData.location_city}
                  onChange={(e) => setCreateFormData({ ...createFormData, location_city: e.target.value })}
                  className="w-full px-3 py-2 border border-border rounded-md bg-surface text-text-primary text-sm focus:outline-none focus:ring-2 focus:ring-forest"
                >
                  <option value="">Select city (optional)</option>
                  {CITIES.map((c) => (
                    <option key={c.value} value={c.value}>{c.label}</option>
                  ))}
                </select>
              </div>

              <div>
                <label className="text-xs text-text-secondary mb-1 block" htmlFor="description">Description</label>
                <textarea
                  id="description"
                  value={createFormData.description}
                  onChange={(e) => setCreateFormData({ ...createFormData, description: e.target.value })}
                  className="w-full px-3 py-2 border border-border rounded-md bg-surface text-text-primary text-sm focus:outline-none focus:ring-2 focus:ring-forest"
                  rows="2"
                  placeholder="Describe your items..."
                />
              </div>

              {createListingMutation.isError && (
                <p className="text-sm text-error" role="alert">
                  {createListingMutation.error?.message || 'Failed to create listing'}
                </p>
              )}

              <div className="flex gap-3 justify-end pt-2">
                <button
                  type="button"
                  onClick={() => setShowCreateForm(false)}
                  className="px-4 py-2 border border-border rounded-md text-text-secondary hover:bg-surface transition-colors focus:outline-none focus:ring-2 focus:ring-forest"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={createListingMutation.isPending}
                  className="px-4 py-2 bg-forest text-white rounded-md text-sm font-medium hover:bg-forest-light focus:outline-none focus:ring-2 focus:ring-forest focus:ring-offset-2 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  {createListingMutation.isPending ? 'Creating...' : 'Create Listing'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}
