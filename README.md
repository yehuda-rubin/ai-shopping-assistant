# AI Shopping Assistant — Local MVP

> NLP-powered product finder with Best Value Engine, stateful clarification agent, mock visual search, and live price comparison.  
> **Hebrew + English** · **FastAPI + React** · **No Docker** · **Runs locally in VS Code**

---

## Features

| Feature | Status | Notes |
|---|---|---|
| Free-text NLP search (Hebrew + English) | ✅ Live | Rule-based + AI adapter abstraction |
| Best Value Engine (formal scoring) | ✅ Live | `score = 0.5×fit + 0.3×quality + 0.2×(1−price)` |
| Clarification agent (stateful) | ✅ Live | Per-session state, option buttons + free text |
| Visual search (mock CV pipeline) | ✅ Live | CLIP-ready architecture |
| Live price comparison | ✅ Live | SERPAPI-compatible schema, 4 mock stores |
| Direct purchase links | ✅ Live | Per product card |
| Voice search | 🔲 Placeholder | UI button present, Web Speech API ready |

---

## Local Setup

### Prerequisites
- Python 3.11+
- Node.js 18+
- VS Code (recommended)

### 1. Clone / unzip project

```bash
cd ai-shopping-assistant
```

### 2. Backend

```bash
cd backend
pip install -r requirements.txt
uvicorn backend.main:app --reload --port 8000
```

API available at: `http://localhost:8000`  
Interactive docs: `http://localhost:8000/docs`

### 3. Frontend (new terminal)

```bash
cd frontend
npm install
npm run dev
```

UI available at: `http://localhost:5173`

> The Vite dev server proxies `/api/*` → `http://localhost:8000` automatically.

---

## API Endpoints

| Method | Path | Description |
|---|---|---|
| `POST` | `/search/` | NLP product search |
| `POST` | `/clarify/` | Start or continue clarification flow |
| `DELETE` | `/clarify/{session_id}` | Reset session |
| `POST` | `/visual-search/` | Upload image (multipart) |
| `GET` | `/compare/{product_id}` | Price comparison across stores |
| `GET` | `/compare/` | List all comparable products |
| `GET` | `/health` | Health check |

### Example: Search

```bash
curl -X POST http://localhost:8000/search/ \
  -H "Content-Type: application/json" \
  -d '{"query": "אוזניות לריצה שלא נופלות עד 300 שקל"}'
```

```json
{
  "total_found": 4,
  "query_understood": "running headphones under 300.0 ILS",
  "best_overall": {
    "name": "Anker Soundcore Sport X10",
    "price": 159.0,
    "value_score": 0.9244,
    "value_reason": "Best overall because: matches your needs very well (fit 87%); within your ₪300 budget; includes secure fit."
  },
  "cheapest_good": { "name": "Jabra Elite 4 Active", "price": 249.0 },
  "best_quality": { "name": "Sony WF-SP800N", "quality_score": 0.81 }
}
```

### Example: Clarification flow

```bash
# Step 1: Start
curl -X POST http://localhost:8000/clarify/ \
  -d '{"query": "I need something for running"}'
# → Returns: session_id, question about category

# Step 2: Answer
curl -X POST http://localhost:8000/clarify/ \
  -d '{"session_id": "abc...", "field": "category", "answer": "headphones"}'
# → Next question or search results if complete
```

### Example: Compare

```bash
curl http://localhost:8000/compare/hp-001
```

```json
{
  "cheapest_store": {"store_name": "KSP", "price": 299.0, "shipping_cost": 0},
  "offers": [
    {"store_name": "KSP",       "price": 299, "total_price": 299, "availability": "in_stock"},
    {"store_name": "Amazon IL", "price": 319, "total_price": 319, "availability": "in_stock"},
    {"store_name": "iDigital",  "price": 329, "total_price": 358, "availability": "limited"},
    {"store_name": "Ivory",     "price": 289, "total_price": 328, "availability": "in_stock"}
  ]
}
```

---

## Architecture

```
ai-shopping-assistant/
├── backend/
│   ├── main.py                    ← FastAPI app, CORS, router registration
│   ├── requirements.txt
│   ├── models/
│   │   ├── product.py             ← Product, StoreOffer, ProductSearchResult
│   │   ├── intent.py              ← UserIntent, VisualSearchResult
│   │   └── session.py             ← UserSession, SessionStore (in-memory)
│   ├── routers/
│   │   ├── search.py              ← POST /search/
│   │   ├── clarify.py             ← POST /clarify/, DELETE /clarify/{id}
│   │   ├── visual_search.py       ← POST /visual-search/
│   │   └── compare.py             ← GET /compare/{product_id}
│   ├── services/
│   │   ├── nlp_service.py         ← Intent extraction (regex + vocab maps)
│   │   ├── value_engine.py        ← Scoring + recommendation labeling
│   │   ├── search_service.py      ← Catalog filter by intent
│   │   ├── clarify_service.py     ← Question generation + answer parsing
│   │   └── visual_service.py      ← Mock CV pipeline
│   ├── adapters/
│   │   ├── ai_adapter.py          ← AIAdapter ABC + MockAIAdapter
│   │   └── serpapi_adapter.py     ← SERPAPIAdapter ABC + MockSERPAPIAdapter
│   └── data/
│       └── mock_products.py       ← 13 realistic products + store offers
│
└── frontend/
    ├── index.html
    ├── vite.config.js             ← Vite + /api proxy to :8000
    ├── tailwind.config.js
    └── src/
        ├── main.jsx
        ├── App.jsx                ← Tabs, routing, page orchestration
        ├── index.css              ← Tailwind + custom keyframes
        ├── components/
        │   ├── SearchBar.jsx      ← Free-text input, example queries
        │   ├── ProductCard.jsx    ← Card with scores, badges, compare button
        │   ├── BestValueBadge.jsx ← best_overall / cheapest_good / best_quality
        │   ├── ClarifyChat.jsx    ← Conversational UI with option buttons
        │   ├── ImageUpload.jsx    ← Drag-drop + visual search results
        │   └── CompareModal.jsx   ← Price comparison table
        ├── services/
        │   └── api.js             ← Axios calls to all backend endpoints
        └── store/
            └── useShoppingStore.js ← Zustand global state
```

### Key Architectural Decisions

**1. No business logic in controllers**  
Routers call service methods only. All scoring, NLP, and state logic lives in `/services/`.

**2. Adapter pattern for AI and SERPAPI**  
Both `AIAdapter` and `SERPAPIAdapter` are abstract base classes. Swap `MockAIAdapter` for `ClaudeAIAdapter` (anthropic SDK) or `MockSERPAPIAdapter` for a real SERPAPI call with one line change in the factory function.

**3. Formal scoring model — no magic numbers hidden in logic**  
```
score = 0.5 × fit_score + 0.3 × quality_score + 0.2 × (1 − normalized_price)
```
All weights are constants at the top of `value_engine.py`. The three recommendation slots (best_overall, cheapest_good, best_quality) each have a deterministic selection algorithm with explicit reasoning strings.

**4. Session store is dependency-injectable**  
`session_store` is a singleton. Replace with `RedisSessionStore(SessionStore)` for production without touching any router code.

**5. CV pipeline is designed for real model plug-in**  
`VisualSearchService.recognize()` accepts raw bytes (currently unused). Connect CLIP, Google Vision, or AWS Rekognition by replacing `_pick_recognition()`. The rest of the pipeline (similar product search, API response shape) stays the same.

**6. SERPAPI schema is pre-built**  
Every `StoreOffer` includes `serpapi_store_id` and `serpapi_merchant_name`. The compare response includes a `data_source` field (`"mock"` → `"serpapi"`). Swap the adapter implementation; no schema changes needed.

---

## Value Engine — Scoring Explained

```
fit_score     = weighted match of: category + usage + features + budget compliance
quality_score = 0.6 × (rating/5) + 0.4 × min(review_count/5000, 1)
normalized_price = (price − min_price) / (max_price − min_price)  [within result set]

composite = 0.5×fit + 0.3×quality + 0.2×(1 − normalized_price)
```

| Label | Selection rule |
|---|---|
| **Best Overall** | Highest composite score |
| **Cheapest Good** | Lowest price where `fit_score ≥ 0.45` |
| **Best Quality** | Highest `quality_score` |

---

## Example User Flows

### Flow 1: Hebrew NLP → Direct Results
1. User types: `"אוזניות לריצה שלא נופלות עד 300 ₪"`
2. NLP extracts: `category=headphones, usage=running, features=[secure_fit], budget_max=300`
3. Value engine scores 4 matching products
4. Cards render with Best Overall (₪159 Anker), Cheapest Good (₪249 Jabra), Best Quality (₪299 Sony)

### Flow 2: Clarification Agent
1. User types: `"I need something for running"`
2. Agent asks: "What type of product?" → user picks "Headphones"
3. Agent asks: "What's your budget?" → user picks "₪200–₪500"
4. Full search executes, results shown inline

### Flow 3: Visual Search
1. User drops product image
2. Mock CV identifies: "Sony WF-SP800N Earbuds · headphones · 89% confidence"
3. 4 similar catalog products shown below

### Flow 4: Price Compare
1. User clicks 📊 on any product card
2. Modal shows comparison table across 3–4 stores
3. Best total price highlighted, direct links per store

---

## Roadmap

| Priority | Item |
|---|---|
| 🔥 High | Swap `MockAIAdapter` → Claude API for richer NLP extraction |
| 🔥 High | Add SERPAPI_KEY env var support in `serpapi_adapter.py` |
| ⚡ Medium | Redis session store for multi-instance deployment |
| ⚡ Medium | CLIP visual search (plug into `VisualSearchService`) |
| ⚡ Medium | Voice search via Web Speech API (UI placeholder ready) |
| 🔲 Low | PostgreSQL product catalog |
| 🔲 Low | User favorites / wishlist |
| 🔲 Low | A/B test scoring weights |
