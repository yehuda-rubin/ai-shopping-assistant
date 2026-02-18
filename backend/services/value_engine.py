"""
Best Value Engine
=================
Formal scoring model:
    score = 0.5 * fit_score + 0.3 * quality_score + 0.2 * (1 - normalized_price)

fit_score     — how well the product matches intent (category, features, usage)
quality_score — derived from rating + review_count
normalized_price — product price scaled to [0,1] within result set

Returns three labeled recommendations:
    best_overall   — highest composite score
    cheapest_good  — lowest price with fit_score >= 0.5
    best_quality   — highest quality_score
"""
from typing import Optional
from backend.models.product import Product, ProductSearchResult
from backend.models.intent import UserIntent


# Minimum fit threshold to qualify as "cheapest good option"
CHEAPEST_GOOD_MIN_FIT = 0.45


def compute_fit_score(product: Product, intent: UserIntent) -> float:
    """Returns 0.0–1.0 based on how well product matches intent."""
    score = 0.0
    weight_total = 0.0

    # Category match (required)
    if intent.category and product.category == intent.category:
        score += 1.0
    elif intent.category:
        score += 0.0
    weight_total += 1.0

    # Usage context match
    if intent.usage_context:
        if intent.usage_context in product.tags:
            score += 1.0
        weight_total += 1.0

    # Required features match (each feature ±)
    if intent.required_features:
        matched = sum(1 for f in intent.required_features if f in product.features)
        score += matched / len(intent.required_features)
        weight_total += 1.0

    # Budget compliance (hard filter handled upstream, but still signal fit)
    if intent.budget_max is not None:
        if product.price <= intent.budget_max:
            score += 1.0
        else:
            score += max(0, 1 - (product.price - intent.budget_max) / intent.budget_max)
        weight_total += 1.0

    if weight_total == 0:
        return 0.5  # neutral if no signals

    return round(score / weight_total, 4)


def compute_quality_score(product: Product) -> float:
    """
    Normalized quality: 60% from rating (0–5 scale), 40% from review popularity.
    Review popularity saturates at 5000 reviews.
    """
    rating_score = product.rating / 5.0
    review_score = min(product.review_count / 5000, 1.0)
    return round(0.6 * rating_score + 0.4 * review_score, 4)


def normalize_prices(products: list[Product]) -> dict[str, float]:
    """Min-max normalize prices across the product set."""
    prices = [p.price for p in products]
    min_p, max_p = min(prices), max(prices)
    if max_p == min_p:
        return {p.id: 0.5 for p in products}
    return {p.id: (p.price - min_p) / (max_p - min_p) for p in products}


def score_products(products: list[Product], intent: UserIntent) -> list[Product]:
    """Compute and attach scores to each product in-place. Returns sorted list."""
    price_map = normalize_prices(products)

    for product in products:
        fit = compute_fit_score(product, intent)
        quality = compute_quality_score(product)
        norm_price = price_map[product.id]

        composite = 0.5 * fit + 0.3 * quality + 0.2 * (1 - norm_price)

        product.fit_score = round(fit, 3)
        product.quality_score = round(quality, 3)
        product.normalized_price = round(norm_price, 3)
        product.value_score = round(composite, 4)

    return sorted(products, key=lambda p: p.value_score or 0, reverse=True)


def select_recommendations(
    scored: list[Product], intent: UserIntent
) -> tuple[Optional[Product], Optional[Product], Optional[Product]]:
    """
    Returns (best_overall, cheapest_good, best_quality).
    Each receives a label and reason explaining its selection.
    """
    if not scored:
        return None, None, None

    # Best overall = top composite score
    best_overall = scored[0]
    best_overall.value_label = "best_overall"
    best_overall.value_reason = _explain_best_overall(best_overall, intent)

    # Cheapest good = min price among products with fit >= threshold
    eligible = [p for p in scored if (p.fit_score or 0) >= CHEAPEST_GOOD_MIN_FIT]
    cheapest_good: Optional[Product] = None
    if eligible:
        cheapest_good = min(eligible, key=lambda p: p.price)
        if cheapest_good.id != best_overall.id:
            cheapest_good.value_label = "cheapest_good"
            cheapest_good.value_reason = _explain_cheapest(cheapest_good, intent)
        else:
            # If they're the same, pick second cheapest
            remaining = [p for p in eligible if p.id != best_overall.id]
            if remaining:
                cheapest_good = min(remaining, key=lambda p: p.price)
                cheapest_good.value_label = "cheapest_good"
                cheapest_good.value_reason = _explain_cheapest(cheapest_good, intent)
            else:
                cheapest_good = best_overall

    # Best quality = highest quality score
    best_quality = max(scored, key=lambda p: p.quality_score or 0)
    if best_quality.id not in {best_overall.id, cheapest_good.id if cheapest_good else None}:
        best_quality.value_label = "best_quality"
        best_quality.value_reason = _explain_quality(best_quality)

    return best_overall, cheapest_good, best_quality


def _explain_best_overall(p: Product, intent: UserIntent) -> str:
    reasons = []
    if (p.fit_score or 0) >= 0.8:
        reasons.append(f"matches your needs very well (fit {int((p.fit_score or 0)*100)}%)")
    if (p.quality_score or 0) >= 0.7:
        reasons.append(f"highly rated ({p.rating}★, {p.review_count:,} reviews)")
    if intent.budget_max and p.price <= intent.budget_max:
        reasons.append(f"within your ₪{intent.budget_max:.0f} budget")
    matched_features = [f for f in p.features if f in (intent.required_features or [])]
    if matched_features:
        readable = [f.replace("_", " ") for f in matched_features[:2]]
        reasons.append(f"includes {', '.join(readable)}")
    if not reasons:
        reasons.append("best balance of fit, quality, and price in this category")
    return "Best overall because: " + "; ".join(reasons) + "."


def _explain_cheapest(p: Product, intent: UserIntent) -> str:
    return (
        f"Best budget pick: lowest price at ₪{p.price:.0f} while still meeting "
        f"your core requirements (fit score {int((p.fit_score or 0)*100)}%)."
    )


def _explain_quality(p: Product) -> str:
    return (
        f"Highest quality option: rated {p.rating}★ from {p.review_count:,} reviews, "
        f"with premium build and features. Worth it if quality is your top priority."
    )


def run_value_engine(products: list[Product], intent: UserIntent) -> ProductSearchResult:
    """Entry point — score all products and return full result with recommendations."""
    if not products:
        return ProductSearchResult(
            products=[],
            total_found=0,
            query_understood=intent.normalized_query,
            extracted_intent=intent.model_dump(),
        )

    # Filter by budget if specified (hard cap at 30% over max to still show alternatives)
    if intent.budget_max is not None:
        soft_cap = intent.budget_max * 1.3
        products = [p for p in products if p.price <= soft_cap]

    scored = score_products(list(products), intent)
    best_overall, cheapest_good, best_quality = select_recommendations(scored, intent)

    return ProductSearchResult(
        products=scored,
        best_overall=best_overall,
        cheapest_good=cheapest_good,
        best_quality=best_quality,
        total_found=len(scored),
        query_understood=intent.normalized_query or intent.raw_query,
        extracted_intent=intent.model_dump(),
    )
