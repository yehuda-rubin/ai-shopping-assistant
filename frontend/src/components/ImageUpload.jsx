import { useRef, useState } from 'react'
import { Upload, Camera, Loader2, X, Package } from 'lucide-react'
import useStore from '../store/useShoppingStore'

export default function ImageUpload() {
  const { runVisualSearch, isVisualSearching, visualResult, visualError } = useStore()
  const fileRef = useRef(null)
  const [preview, setPreview] = useState(null)
  const [dragOver, setDragOver] = useState(false)

  const handleFile = (file) => {
    if (!file || !file.type.startsWith('image/')) return
    const url = URL.createObjectURL(file)
    setPreview(url)
    runVisualSearch(file)
  }

  const onFileChange = (e) => handleFile(e.target.files?.[0])
  const onDrop = (e) => {
    e.preventDefault()
    setDragOver(false)
    handleFile(e.dataTransfer.files?.[0])
  }

  const clear = () => {
    setPreview(null)
    if (fileRef.current) fileRef.current.value = ''
  }

  return (
    <div className="w-full max-w-2xl mx-auto space-y-4">
      {/* Drop zone */}
      <div
        onDragOver={(e) => { e.preventDefault(); setDragOver(true) }}
        onDragLeave={() => setDragOver(false)}
        onDrop={onDrop}
        onClick={() => fileRef.current?.click()}
        className={`relative border-2 border-dashed rounded-2xl p-10 cursor-pointer transition-all duration-300
          flex flex-col items-center gap-3 group
          ${dragOver
            ? 'border-accent bg-accent/10 scale-[1.01]'
            : 'border-text-muted/30 hover:border-accent/50 hover:bg-surface-elevated'
          }`}
      >
        <input
          ref={fileRef}
          type="file"
          accept="image/jpeg,image/png,image/webp"
          onChange={onFileChange}
          className="hidden"
        />

        {preview ? (
          <div className="relative">
            <img src={preview} alt="Upload preview" className="w-40 h-40 object-cover rounded-xl" />
            <button
              onClick={(e) => { e.stopPropagation(); clear() }}
              className="absolute -top-2 -right-2 w-6 h-6 rounded-full bg-accent-red text-white flex items-center justify-center"
            >
              <X className="w-3.5 h-3.5" />
            </button>
          </div>
        ) : (
          <div className="w-14 h-14 rounded-2xl bg-surface-elevated border border-text-muted/20 flex items-center justify-center group-hover:border-accent/40 transition-colors">
            <Camera className="w-6 h-6 text-text-secondary group-hover:text-accent transition-colors" />
          </div>
        )}

        {isVisualSearching ? (
          <div className="flex items-center gap-2 text-accent">
            <Loader2 className="w-4 h-4 animate-spin" />
            <span className="text-sm font-body">Analyzing image...</span>
          </div>
        ) : (
          <>
            <p className="text-text-secondary text-sm font-body text-center">
              {preview ? 'Image uploaded — results below' : 'Drop a product image here, or click to browse'}
            </p>
            {!preview && (
              <p className="text-text-muted text-xs">JPEG, PNG, WebP · Mock CV pipeline</p>
            )}
          </>
        )}
      </div>

      {/* Error */}
      {visualError && (
        <div className="rounded-xl bg-accent-red/10 border border-accent-red/30 px-4 py-3 text-sm text-accent-red">
          {visualError}
        </div>
      )}

      {/* Results */}
      {visualResult && !isVisualSearching && (
        <div className="space-y-4 animate-slide-up">
          {/* Recognized product */}
          <div className="bg-surface-card rounded-2xl border border-text-muted/15 p-5">
            <div className="flex items-start gap-4">
              <div className="w-10 h-10 rounded-xl bg-accent/15 flex items-center justify-center shrink-0">
                <Package className="w-5 h-5 text-accent" />
              </div>
              <div className="flex-1">
                <p className="text-xs text-text-muted mb-1 font-body uppercase tracking-wider">
                  Recognized · {Math.round(visualResult.recognized.confidence * 100)}% confidence
                </p>
                <h3 className="font-display font-bold text-text-primary text-lg">
                  {visualResult.recognized.product_name}
                </h3>
                <p className="text-text-secondary text-sm mt-0.5">
                  {visualResult.recognized.brand} · {visualResult.recognized.category.replace('_', ' ')}
                </p>
                <span className="inline-block mt-2 px-2 py-0.5 rounded-full text-xs bg-surface border border-text-muted/20 text-text-muted font-mono">
                  pipeline: {visualResult.recognized.pipeline_stage}
                </span>
              </div>
            </div>
          </div>

          {/* Similar products */}
          {visualResult.similar_products?.length > 0 && (
            <div>
              <h4 className="text-xs text-text-muted uppercase tracking-wider mb-3 font-body">Similar products in catalog</h4>
              <div className="grid grid-cols-2 gap-3">
                {visualResult.similar_products.map((p) => (
                  <div
                    key={p.id}
                    className="bg-surface-card rounded-xl border border-text-muted/10 p-3 flex items-center gap-3 hover:border-accent/30 transition-colors"
                  >
                    <img
                      src={p.image_url}
                      alt={p.name}
                      className="w-12 h-12 object-cover rounded-lg"
                      onError={(e) => { e.target.style.display = 'none' }}
                    />
                    <div className="min-w-0">
                      <p className="text-xs text-text-muted">{p.brand}</p>
                      <p className="text-text-primary text-sm font-display font-semibold truncate">{p.name}</p>
                      <p className="text-accent text-sm font-mono">₪{p.price}</p>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
