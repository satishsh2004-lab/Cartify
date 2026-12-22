
import { useState } from "react";
import { Link } from "react-router-dom";

function ProductCard({
  product,
  onAddToCart,
  isWishlisted = false,
  onToggleWishlist,
}) {
  const [added, setAdded] = useState(false);
  const [imageError, setImageError] = useState(false);

  const productImage = product.image_url || product.image;
  const isAvailable = product.is_available && product.stock > 0;

  const averageRating = Number(product.average_rating || 0);
  const reviewCount = Number(product.review_count || 0);

  const handleAdd = () => {
    if (!isAvailable) return;

    onAddToCart(product);
    setAdded(true);

    setTimeout(() => setAdded(false), 1200);
  };

  return (
    <div className="product-card">
      <div className="product-image-wrapper">
        <Link to={`/product/${product.id}`} className="product-details-link">
          <div className="product-image">
            {productImage && !imageError ? (
              <img
                src={productImage}
                alt={product.name}
                loading="lazy"
                onError={() => setImageError(true)}
              />
            ) : (
              <span>🛍️</span>
            )}
          </div>
        </Link>

        <button
          type="button"
          className={`wishlist-button ${isWishlisted ? "wishlisted" : ""}`}
          onClick={() => onToggleWishlist?.(product)}
          aria-label={isWishlisted ? "Remove from wishlist" : "Add to wishlist"}
          title={isWishlisted ? "Remove from Wishlist" : "Add to Wishlist"}
        >
          {isWishlisted ? "♥" : "♡"}
        </button>
      </div>

      <Link to={`/product/${product.id}`} className="product-details-link">
        <h3>{product.name}</h3>
      </Link>

      <div className="product-rating-summary">
        {reviewCount > 0 ? (
          <>
            <span className="review-stars">
              {"★".repeat(Math.round(averageRating))}
              {"☆".repeat(5 - Math.round(averageRating))}
            </span>
            <span>{averageRating.toFixed(1)}</span>
            <span className="rating-count">({reviewCount})</span>
          </>
        ) : (
          <span className="no-reviews-label">No reviews yet</span>
        )}
      </div>

      {product.image_url && !imageError && (
        <p className="image-credit">
          Photo by{" "}
          <a
            href={product.image_credit_url || "#"}
            target="_blank"
            rel="noopener noreferrer"
          >
            {product.image_credit_name || "Unsplash photographer"}
          </a>{" "}
          on Unsplash
        </p>
      )}

      <p className="product-description">{product.description}</p>

      <h2 className="product-price">
        ₹{Number(product.price).toLocaleString("en-IN")}
      </h2>

      <p className="product-stock">
        {isAvailable ? `In Stock: ${product.stock}` : "Out of Stock"}
      </p>

      <button
        type="button"
        className={`add-button ${added ? "added-animation" : ""}`}
        onClick={handleAdd}
        disabled={!isAvailable}
      >
        {added ? "✓ Added to Cart" : isAvailable ? "Add to Cart" : "Out of Stock"}
      </button>

      <Link to={`/product/${product.id}`} className="view-details-btn">
        View Details
      </Link>
    </div>
  );
}

export default ProductCard;
